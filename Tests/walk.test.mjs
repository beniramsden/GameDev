// Run with node --test Tests/walk.test.mjs. This suite checks the paths
// between interactions, independently of the native puzzle replays.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {campaign} from '../Web/logic.js';
import {aim, createSpace} from '../Web/space.js';

const asset = async file => JSON.parse(await readFile(
    new URL('../Content/Data/'+file+'.json',import.meta.url), 'utf8'));
const pitch = .5, width = 459, height = 359;
const dx = [-pitch,pitch,0,0], dy = [0,0,-pitch,pitch];
const index = (x,y) => Math.round((x+114.5)/pitch) + width*Math.round((y+121.5)/pitch);

// Make an undirected graph. Every edge must be walkable both there and back,
// using game movement in both directions. A cell with clear ground inside a
// closed shed must not count as reachable just because a prompt is near it.
function walkGrid(space) {
    const edges = new Uint8Array(width*height);
    function crosses(x,y,vx,vy) {
        const p = {x,y};
        space.move(p,vx,vy);
        return Math.abs(p.x-x-vx)<1e-5 && Math.abs(p.y-y-vy)<1e-5;
    }
    for (let k=0;k<edges.length;k++) {
        const x=(k%width)*pitch-114.5, y=Math.floor(k/width)*pitch-121.5;
        if (!space.clear(x,y)) continue;
        for (const d of [1,3]) {
            const tx=x+dx[d],ty=y+dy[d];
            if (!space.clear(tx,ty)) continue;
            if (!crosses(x,y,dx[d],dy[d]) || !crosses(tx,ty,-dx[d],-dy[d])) continue;
            edges[k] |= 1<<d;
            edges[index(tx,ty)] |= 1<<(d-1);
        }
    }
    const queue = new Int32Array(edges.length);
    const delta = [-1,1,-width,width];
    return starts => {
        const steps = new Int32Array(edges.length).fill(-1);
        let count=0;
        for (const k of starts) { queue[count++]=k; steps[k]=0; }
        for (let i=0;i<count;i++) {
            const k=queue[i];
            for (let d=0;d<4;d++) {
                if (!(edges[k] & (1<<d))) continue;
                const dest=k+delta[d];
                if (steps[dest]!==-1) continue;
                queue[count++]=dest;
                steps[dest]=steps[k]+1;
            }
        }
        return steps;
    };
}

test('Both spawns connect to every usable interaction and every timed relay', async t => {
    const targets=await asset('Targets');
    const space=createSpace(await asset('World'));
    const logic=campaign(await readFile(new URL('../Web/rules.wasm',import.meta.url)));
    for(const bits of [0,1,3,5,7,15,31]){
    space.setGates(bits);
    const flood=walkGrid(space);
    const steps=flood([index(-1,-110)]);
    assert.ok(steps[index(1,-110)]>0,'Second spawn is disconnected');
    const poses=new Map();
    for (const [id,cx,cy,,title] of targets) {
        const cells=[];
        for (let u=-5;u<=5;u++) for (let v=-5;v<=5;v++) {
            const x=Math.round(cx/pitch)*pitch+u*pitch, y=Math.round(cy/pitch)*pitch+v*pitch;
            const k=index(x,y);
            if (steps[k]<0) continue;
            const yaw=Math.atan2(cy-y,cx-x);
            if (aim({x,y,yaw},targets)?.[0]===id) cells.push(k);
        }
        const gate=logic.targetGate(id);
        assert.ok(gate>=0);
        if(gate && !(bits&gate)){
            assert.equal(cells.length,0,'Reached locked '+title+' with gates '+bits);
            continue;
        }
        assert.ok(cells.length, 'No path from spawn to '+title+' ('+id+')');
        poses.set(id,cells);
    }
    t.diagnostic('Gate mask '+bits+' opens '+poses.size+' interactions');
    if(bits!==31) continue;
    // Verify room for two players on either side of the same exchange bench.
    assert.ok(poses.get(110).some(k=>poses.get(110).some(q=>
        Math.hypot((k%width-q%width)*pitch,(Math.floor(k/width)-Math.floor(q/width))*pitch)>2)));
    // Check walkable distances for the runner. Every post can follow any
    // other one. Reserve two seconds of each 15s window for communication.
    let longest=0;
    for (let i=51;i<=56;i++) {
        const relaySteps=flood(poses.get(i));
        for (let j=51;j<=56;j++) {
            const distance=pitch*Math.min(...poses.get(j).map(k=>relaySteps[k]));
            assert.ok(distance>=0 && distance/6<=13,'Relay route '+i+' to '+j+' too long');
            longest=Math.max(longest,distance);
        }
    }
    t.diagnostic(poses.size+' targets, '+steps.filter(v=>v>=0).length+
        ' reachable half-metre cells, longest relay route '+longest+' m');
    }
});

const wall = (x,y,z,w,d,h,yaw=0) => ['box',x,y,z,w,d,h,'#ffffff',yaw,0,0,true,0,''];

test('Sprint and slow-frame sweeps stop at thin walls at every angle', () => {
    for (let angle=0;angle<180;angle+=5) {
        const scene=createSpace([wall(0,0,1,.01,30,2,angle)]);
        const c=Math.cos(angle*Math.PI/180), s=Math.sin(angle*Math.PI/180);
        for (const sign of [-1,1]) for (const side of [-.2,0,.2]) {
            const p={x:sign*c*2,y:sign*s*2};
            scene.move(p,-16*sign*c-side*16*s,-16*sign*s+side*16*c);
            assert.ok(scene.clear(p.x,p.y));
            const depth=sign*(p.x*c+p.y*s);
            assert.ok(depth>=.34499 && depth<.346, 'tunnel or snag at '+angle);
        }
    }
});

test('Steps, headroom, pinched corners and bounds preserve a clear player capsule', () => {
    const scene=createSpace([
        wall(0,-3,.085,5,.5,.17),       // step passes underfoot
        wall(0,-2,2.12,5,.5,.54),       // lintel over player
        wall(0,0,.115,10,.01,.23),      // raised threshold stops player
        wall(2,-2,1,.01,4,2)
    ]);
    const p={x:0,y:-4};
    scene.move(p,0,3);
    assert.ok(Math.abs(p.y+1)<1e-5,'Traversable step snagged');
    for (let n=0;n<250;n++) {
        scene.move(p,.6,.6);
        assert.ok(scene.clear(p.x,p.y) && p.x<=1.65501 && p.y<=-.34499);
    }
    scene.move(p,-140,-40);
    assert.ok(scene.clear(p.x,p.y) && p.x===-114.66);
    scene.move(p,0,-140);
    assert.ok(scene.clear(p.x,p.y) && p.y===-121.66);
    const old={...p};
    scene.move(p,NaN,1);
    scene.move(p,Infinity,2);
    scene.move(p,10000,10000);
    assert.deepEqual(p,old);
});
