// node --test Tests/campaign.test.mjs
// The native solvers produce player actions. Replay them through the browser
// API with no writes to the WASM state. Travel between sites is abbreviated.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {basename, join} from 'node:path';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {campaign} from '../Web/logic.js';
import {aim, createSpace} from '../Web/space.js';

const root = fileURLToPath(new URL('../', import.meta.url));
const suites = ['rules', 'ice', 'cargo', 'flame'];
const all = 4095;

function nativeSuite(dir, name) {
    const exe = join(dir, name + (process.platform === 'win32' ? '.exe' : ''));
    const src = join(root, 'Tests', name + '.cpp');
    const compiler = process.env.CXX || (process.platform === 'win32' ? 'cl' : 'c++');
    const flags = /^cl(\.exe)?$/i.test(basename(compiler))
        ? ['/nologo','/std:c++17','/EHsc','/O2',src,'/Fe:' + exe]
        : ['-std=c++17','-O2','-Wall','-Wextra','-Werror',src,'-o',exe];
    const options = {cwd:dir, encoding:'utf8', timeout:60000};
    execFileSync(compiler,flags,options);
    execFileSync(exe,[],options);
    if(name==='checkpoint') return (seed,rows) => {
        const input=rows.map(row=>row.join(',')).join('\n')+'\n';
        execFileSync(exe,[String(seed)],{...options,input});
    };
    return seed => {
        const csv = execFileSync(exe,['--trace',String(seed)],options);
        return csv.trim().split(/\r?\n/).map(line => {
            const row = line.split(',').map(Number);
            assert.equal(row.length, name === 'rules' ? 3 : 7);
            assert.ok(row.every(Number.isFinite));
            return row;
        });
    };
}

function posesForTargets(targets, space) {
    const poses = new Map();
    for (const [id,cx,cy] of targets) {
        // Every interactive target, including NPCs, needs a standing point
        // from which the actual targeting algorithm can select it.
        for (let i=0; i<128; i++) {
            const yaw = Math.PI/2 + Math.PI*(i%32)/16;
            const radius = [1.45,2.1,.85,2.5][Math.floor(i/32)];
            const x=cx-radius*Math.cos(yaw), y=cy-radius*Math.sin(yaw);
            if (space.clear(x,y) && aim({x,y,yaw},targets)?.[0]===id) {
                poses.set(id,[x,y]);
                break;
            }
        }
        assert.ok(poses.has(id),'No usable standing point for target ' + id);
    }
    return poses;
}

// Assemble independent native puzzle solutions in a legal chapter order.
function journey(traces, seed) {
    const groups = new Map();
    const add = (bit,row) => {
        if (!groups.has(bit)) groups.set(bit,[]);
        groups.get(bit).push(row);
    };
    for(const row of traces.rules(seed)) {
        const id=row[1];
        add(id<20 ? 1 : id<30 ? 2 : id<40 ? 4 : id<50 ? 8 : id<60 ? 16 : 32,row);
    }
    for(const row of traces.ice(seed)) add(row[3]<0 ? 64 : 128,row);
    for(const row of traces.flame(seed)) add(row[3]<0 ? 1024 : 2048,row);
    let lines=false;
    for(const row of traces.cargo(seed)) {
        if (row[1]>=120) lines=true;
        add(lines ? 512 : 256,row);
    }
    assert.equal(groups.size,12);
    let key=seed>>>0;
    function permute(bits) {
        const result=[];
        while(bits.length) {
            const n=bits.length;
            result.push(...bits.splice(key%n,1));
            key=Math.floor(key/n);
        }
        return result;
    }
    const order=[...permute([1,2]),...permute([16,64,128]),...permute([1024,2048]),
        ...permute([4,8,256,512]),32];
    return order.map(bit=>[bit,groups.get(bit)]);
}

function doors(mask) {
    return [[3,1],[83,2],[147,4],[3283,8],[4063,16]]
        .reduce((flags,[needs,bit])=>flags|((mask&needs)===needs ? bit:0),0);
}

test('native puzzle suites and complete rescue through the browser WebAssembly API', {timeout:180000}, async t => {
    const dir=await mkdtemp(join(tmpdir(),'vespera-campaign-'));
    t.after(() => rm(dir,{force:true,recursive:true}));
    const traces=Object.fromEntries(suites.map(name=>[name,nativeSuite(dir,name)]));
    const checkpoint=nativeSuite(dir,'checkpoint');
    const game=campaign(await readFile(join(root,'Web','rules.wasm')));
    const data=async file => JSON.parse(await readFile(join(root,'Content','Data',file+'.json'),'utf8'));
    const targets=await data('Targets');
    const centers=new Map(targets.map(([id,x,y])=>[id,[x,y]]));
    const space=createSpace(await data('World'));
    space.setGates(31);
    const poses=posesForTargets(targets,space);
    assert.equal(game.sites.length,12);
    assert.equal(game.sites.reduce((mask,site)=>mask|site.bit,0),all);
    assert.equal(game.state.length,224);

    // Vary the order of repairs inside each chapter and exercise signed seeds.
    const seeds=[...Array.from({length:120},(_,i)=>i),-2147483648,2147483647,999999,20260101];
    const orders=new Set();
    for (const seed of seeds) {
        game.start(seed);
        const state=game.state;
        assert.equal(state[0],0);
        assert.equal(state[1],0);
        const order=[];
        const xy=[-1,-110,1,-110];
        space.setGates(0);
        function replay(rows,expected) {
            for (const [slot,id,dir,...coords] of rows) {
                const before=state[0];
                if (coords.length) xy.splice(0,4,...coords);
                else xy.splice(slot*2,2,...poses.get(id));
                game.place(...xy);
                if (slot<0) {
                    assert.equal(id,-1);
                    assert.equal(dir,0);
                } else {
                    assert.ok((slot===0 || slot===1) && Math.abs(dir)===1);
                    const [cx,cy]=centers.get(id);
                    const x=xy[slot*2], y=xy[slot*2+1], yaw=Math.atan2(cy-y,cx-x);
                    assert.ok(space.clear(x,y),'Blocked target pose ' + id);
                    assert.equal(aim({x,y,yaw},targets)?.[0],id,'Cannot focus target ' + id);
                    const card=game.card(slot,id);
                    assert.ok(card.length && card.length<=270 && !card.includes('\uFFFD'),'Bad card ' + id);
                    game.act(slot,id,dir);
                }
                game.tick();
                assert.equal(state[0]&before,before);
                assert.equal(state[216],doors(state[0]));
                if (state[0]!==before) {
                    order.push(state[0]^before);
                    space.setGates(state[216]);
                }
            }
            assert.equal(state[0],expected,'Wrong restoration mask at seed ' + seed);
        }

        const route=journey(traces,seed);
        if (seed>0 && seed<=1000000) checkpoint(seed,route.flatMap(([,rows])=>rows));
        let mask=0;
        for(const [bit,rows] of route){
            const old=state.slice();
            for(const [gate,id] of [[1,50],[1,71],[1,81],[2,130],[4,141],[8,31],[8,120],[16,61]]) {
                if(!(state[216]&gate)){
                    assert.ok(game.act(0,id,1).length);
                    assert.deepEqual(state,old,'locked control altered the campaign: '+id);
                }
            }
            mask|=bit;
            replay(rows,mask);
            if (seed%2===0) game.leave(1);
            assert.equal(state[0],mask);
        }
        orders.add(order.join(','));
        assert.equal(mask,all);
        assert.equal(state[216],31);
        assert.equal(state[6],3);
        assert.equal(state[1],1);
        for (let k=1;k<150;k++) game.tick();
        assert.equal(state[1],150);
        game.leave(0);
        game.tick();
        assert.equal(state[0],all);
        assert.equal(state[1],150);
        assert.match(game.card(1,-2),/Ohnepixel/);
    }
    assert.ok(orders.size>=120);
    t.diagnostic(seeds.length+' complete rescues, '+orders.size+' chapter orders, '+poses.size+' interactive targets');
});
