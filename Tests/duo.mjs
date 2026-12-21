// node Tests/duo.mjs
// Real sessions, transport, collision map and WebAssembly game logic. Only
// rendering and audio are omitted. No edits to puzzle state or puzzle seed.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {existsSync} from 'node:fs';
import {mkdtemp,rm,writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createInterface} from 'node:readline';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {chromium} from '@playwright/test';
import {build} from 'esbuild';

const home=fileURLToPath(new URL('../',import.meta.url));
const harness=`
import {startSession,readSave} from './Web/session.js';
import {aim,createSpace} from './Web/space.js';
import {campaign} from './Web/logic.js';
import world from './Content/Data/World.json';
import targets from './Content/Data/Targets.json';
import binary from './Web/rules.wasm';
const space=createSpace(world);
const logic=campaign(binary);
const wait=ms=>new Promise(r=>setTimeout(r,ms));
window.make=({mode,code,resume})=>{
    window.sesh?.close();
    window.logs=[];window.notices=[];window.sounds=[];
    window.sesh=startSession({mode,code,space,targets,logic,
        save:resume?readSave(logic.state.length):null,
        noise:{action:(id,dir)=>sounds.push([id,dir])},
        onStatus:(key,message)=>logs.push([key,message]),
        report:s=>notices.push(s)
    });
    return sesh.code;
};
window.words=logic.state;
window.saved=()=>readSave(words.length);
window.focusBell=id=>{
    const p=sesh.me, t=targets.find(t=>t[0]===id);
    p.yaw=Math.atan2(t[2]-p.y,t[1]-p.x);
    if(aim(p,targets)?.[0]!==id) throw Error('Cannot reach '+id);
    return logic.card(sesh.who,id);
};

// Find a physical route with no corner cutting. The end must let this
// player look left or right to reach either of their two bells.
function path(me,ids) {
    const start={x:me.x,y:me.y};
    const queue=[start],seen=new Set();
    const pair=targets.filter(t=>ids.includes(t[0]));
    function clearSegment(a,b) {
        const p={...a};
        space.move(p,b.x-a.x,b.y-a.y);
        return Math.hypot(p.x-b.x,p.y-b.y)<.0001;
    }
    for(let i=0;i<queue.length;i++) {
        let cur=queue[i];
        if(pair.every(([id,x,y])=>{
            const dx=x-cur.x,dy=y-cur.y;
            return Math.hypot(dx,dy)<2.42 &&
                aim({...cur,yaw:Math.atan2(dy,dx)},targets)?.[0]===id;
        })) {
            const route=[];
            while(cur.prev){
                route.unshift({x:cur.x,y:cur.y});
                let prev=cur.prev;
                while(prev.prev && clearSegment(prev.prev,cur)) prev=prev.prev;
                cur=prev;
            }
            return route;
        }
        for(const [x,y] of [[.5,0],[0,.5],[-.5,0],[0,-.5]]){
            const next={x:cur.x+x,y:cur.y+y,prev:cur};
            const key=next.x*1000+next.y;
            if (seen.has(key)||!space.clear(next.x,next.y)||!clearSegment(cur,next)) continue;
            seen.add(key); queue.push(next);
        }
    }
    throw Error('No path to '+ids.join(','));
}
// Probe each peer's actual collision map independently. A long sweep must
// stop at a closed gate, even when it would end beyond the other side.
window.gateProbe=()=>{
    const south={x:0,y:-60.5}, high={x:0,y:16.5};
    space.move(south,0,5);
    space.move(high,0,5);
    return {mask:words[216],chapter:logic.chapter(),south:south.y,
        entry:space.clear(0,-58),high:high.y};
};
window.approach=async(ids)=>{
    const p=sesh.me, waypoints=path(p,ids || (sesh.host?[21,22]:[23,24]));
    let travel=0;
    for(const goal of waypoints){
        for(;;) {
            const dx=goal.x-p.x,dy=goal.y-p.y;
            const d=Math.hypot(dx,dy);
            if(d<.001)break;
            p.yaw=Math.atan2(dy,dx);
            const stride=Math.min(.29,d);
            p.moving=true;
            space.move(p,dx*stride/d,dy*stride/d);
            if(!space.clear(p.x,p.y))throw Error('Unsafe position');
            sesh.advance(.05);
            if((travel+=stride)>100)throw Error('Unexpected server correction or blocked path');
            await wait(50);
        }
    }
    p.moving=false;
    sesh.advance(.11);
    return {x:p.x,y:p.y,travel};
};
`;

function melody(low,high) {
    const [,a,b]=low.match(/Calls (\d) & (\d) share/).map(Number);
    const rises=high.match(/pair:\s+(\d)\s+(\d)\s+(\d)/).slice(1).map(Number);
    // The call repeated in the two indicated pairs is the only unknown.
    const options=[1,2].map(repeat=>rises.flatMap((offset,i)=>{
        const value=(i+1===a||i+1===b)?repeat:3-repeat;
        return [20+value,20+value+offset];
    })).filter(seq=>seq.every((id,i)=>!(i%2)||id===23||id===24));
    assert.equal(options.length,1);
    return options[0];
}

test('Two wardens restore the Belfry and Foundry, open Southgate and resume together', {timeout:120000},async t=>{
    const temp=await mkdtemp(join(tmpdir(),'frostwake-duo-'));
    t.after(()=>rm(temp,{recursive:true,force:true}));
    const html=join(temp,'duo.html');
    const result=await build({stdin:{contents:harness,resolveDir:home},bundle:true,
        format:'iife',loader:{'.wasm':'binary'},write:false,minify:true});
    await writeFile(html,'<!doctype html><script>'+result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')+'</script>');
    const server=spawn(process.execPath,[join(home,'Tools','serve.mjs'),html],{
        env:{...process.env,PORT:'0'},stdio:['ignore','pipe','inherit']
    });
    t.after(()=>server.kill());
    const lines=createInterface({input:server.stdout});
    const url=(await lines[Symbol.asyncIterator]().next()).value.match(/http:\/\/localhost:\d+/)[0];
    const executablePath=process.env.CHROME||
        [chromium.executablePath(),'/usr/bin/chromium'].find(p=>existsSync(p));
    const browser=await chromium.launch({executablePath,headless:true});
    t.after(()=>browser.close());

    for(const mode of ['local','relay']) await t.test(mode,async sub=>{
        const contexts=[await browser.newContext()];
        if (mode==='relay') contexts.push(await browser.newContext());
        sub.after(()=>Promise.all(contexts.map(context=>context.close())));
        const errors=[];
        for (const context of contexts) context.on('weberror',e=>errors.push(e.error().message));
        const [host,guest,wrong]=await Promise.all([0,1,1].map(async index=>{
            const tab=await contexts[index%contexts.length].newPage();
            await tab.goto(url);
            tab.setDefaultTimeout(14000);
            return tab;
        }));
        const open=(p,code,resume=false)=>p.evaluate(opts=>make(opts),{mode,code,resume});
        const until=async(p,key)=>{
            await p.waitForFunction(wanted=>[wanted,'error'].includes(logs.at(-1)?.[0]),key);
            const [actual,message]=await p.evaluate(()=>logs.at(-1));
            assert.equal(actual,key,message);
            return message;
        };
        const snapshot=p=>p.evaluate(()=>Array.from(words));
        const checkSync=async()=>{
            const expected=await snapshot(host);
            await guest.waitForFunction(state=>state.every((v,i)=>words[i]===v),expected);
            assert.deepEqual(await snapshot(guest),expected);
        };
        const checkGates=async unlocked=>{
            for (const tab of [host,guest]) {
                const state=await tab.evaluate(()=>gateProbe());
                assert.equal(state.mask,unlocked?1:0);
                assert.equal(state.chapter,unlocked?2:1);
                assert.equal(state.entry,unlocked);
                if(unlocked)assert.ok(Math.abs(state.south+55.5)<1e-5,'Southgate still blocks travel');
                else assert.ok(state.south > -60.5 && state.south < -58,'Closed Southgate skipped');
                assert.ok(state.high > 16.5 && state.high < 19,'High Ward must remain locked');
            }
        };
        const code=await open(host);
        await until(host,'waiting');
        await open(wrong,code==='ABCDEF'?'FEDCBA':'ABCDEF');
        await open(guest,code);
        await Promise.all([until(host,'connected'),until(guest,'connected')]);
        await checkSync();
        assert.equal(await host.evaluate(()=>sesh.who),0);
        assert.equal(await guest.evaluate(()=>sesh.who),1);

        await checkGates(false);
        // Test out-of-reach input and a stale position arriving from the guest.
        assert.match(await guest.evaluate(()=>{sesh.use(1);return notices.at(-1)}),/closer/i);
        await guest.evaluate(()=>{
            Object.assign(sesh.me,{x:36,y:-90.5});
            focusBell(24);
            sesh.use(1);
        });
        await guest.waitForFunction(()=>sesh.me.x===1&&sesh.me.y===-110);
        assert.equal(await host.evaluate(()=>sounds.length),0);

        const distances=await Promise.all([host,guest].map(p=>p.evaluate(()=>approach())));
        for(const [i,tab] of [host,guest].entries()){
            await tab.waitForFunction(({x,y})=>Math.hypot(sesh.other.x-x,sesh.other.y-y)<.01,distances[1-i]);
        }
        assert.match(await until(wrong,'error'),/no host/i);
        const point=await guest.evaluate(()=>{sesh.ping();return sesh.signal});
        await host.waitForFunction(({x,y})=>sesh.signal?.x===x&&sesh.signal?.y===y,point);

        const low=await host.evaluate(()=>focusBell(21));
        const high=await guest.evaluate(()=>focusBell(24));
        const calls=melody(low,high);
        await guest.evaluate(()=>sesh.use(1));
        await guest.waitForFunction(()=>notices.at(-1)?.includes('low bell first'));
        assert.equal((await snapshot(host))[25],0);
        for(const [i,id] of calls.entries()){
            const player=i%2 ? guest : host;
            await player.waitForTimeout(80);
            await player.evaluate(id=>{focusBell(id);sesh.use(1)},id);
            for(const tab of [host,guest]) await tab.waitForFunction(n=>words[25]===n,i+1);
        }
        await checkSync();
        const after=await snapshot(host);
        assert.equal(after[0],2);
        assert.deepEqual(after.slice(70,76),calls);
        assert.deepEqual(await host.evaluate(()=>saved()),after);
        assert.equal(await guest.evaluate(()=>sesh.ready),true);

        // Exercise both the held run and fresh sessions resumed from disk.
        await guest.evaluate(()=>sesh.close());
        await until(host,'disconnected');
        assert.equal(await host.evaluate(()=>sesh.ready),false);
        await open(guest,code);
        await Promise.all([until(host,'connected'),until(guest,'connected')]);
        await checkSync();
        assert.equal((await snapshot(guest))[0],2);
        await host.evaluate(()=>sesh.close());
        assert.match(await until(guest,'error'),/ended/i);
        const resumed=await open(host,'',true);
        await until(host,'waiting');
        await open(guest,resumed);
        await Promise.all([until(host,'connected'),until(guest,'connected')]);
        await checkSync();
        assert.equal((await snapshot(guest))[0],2);
        await checkGates(false);
        // Use the restored run, with no injected checkpoint. Walk both players
        // to opposite consoles. The left operates the first two columns, the
        // right the last. The first pipe distinguishes the two possible coils.
        await Promise.all([host,guest].map((p,i)=>p.evaluate(id=>approach([id]),10+i)));
        const start=await snapshot(host);
        const coil=[5,10].includes(start[10]) ? [10,10,12,6,10,9,3,10,10]
                                              : [12,6,12,5,5,5,3,9,3];
        for(const [side,tab] of [host,guest].entries()){
            const index=19+side;
            for(const cell of side?[2,5,8]:[0,1,3,4,6,7]){
                for(let tries=0;;++tries){
                    const state=await snapshot(host);
                    if(state[0]&1 || state[10+cell]===coil[cell])break;
                    assert.ok(tries<10,'Failed to align fitting '+cell);
                    const rotate=state[index]===cell;
                    const change=rotate ? 10+cell : index;
                    await tab.waitForTimeout(85);
                    await tab.evaluate(([id,dir])=>{focusBell(id);sesh.use(dir)},[10+side,rotate?1:-1]);
                    for(const peer of [host,guest])await peer.waitForFunction(
                        ([k,old])=>words[k]!==old,[change,state[change]]);
                }
            }
        }
        await checkSync();
        await checkGates(true);
        const completed=await snapshot(host);
        assert.equal(completed[0],3);
        assert.deepEqual(await host.evaluate(()=>saved()),completed);
        // A guest joining an active run starts with a new collision map.
        // Its first world snapshot must open the same doors as the host's.
        await guest.evaluate(()=>sesh.close());
        await until(host,'disconnected');
        await open(guest,resumed);
        await Promise.all([until(host,'connected'),until(guest,'connected')]);
        await checkSync();
        await checkGates(true);
        assert.deepEqual(await snapshot(guest),completed);
        // Now close the host too. The saved run has to restore the unlock.

        await host.evaluate(()=>sesh.close());
        assert.match(await until(guest,'error'),/ended/i);
        const unlocked=await open(host,'',true);
        await until(host,'waiting');
        await open(guest,unlocked);
        await Promise.all([until(host,'connected'),until(guest,'connected')]);
        await checkSync();
        assert.deepEqual(await snapshot(guest),completed);
        await checkGates(true);
        assert.deepEqual(errors,[]);
        sub.diagnostic('Walked '+distances.map(v=>v.travel.toFixed(1)).join(' and ')+
            ' metres. Played '+calls.join(', ')+'. Both peers passed Southgate after rejoining and resuming.');
    });
});
