// npm run build && node Tests/play.mjs
// Optional: set FROSTWAKE_CAPTURE to an existing directory for screenshots.
// Exercises the complete shipped HTML with WebGL 2, WebAssembly, DOM input
// and the bundled relay. It never modifies the state of the running game.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {existsSync} from 'node:fs';
import {join} from 'node:path';
import {createInterface} from 'node:readline';
import {fileURLToPath} from 'node:url';
import {chromium,expect} from '@playwright/test';

const filename=process.argv[2] || fileURLToPath(new URL('../Frostwake.html',import.meta.url));
const captures=process.env.FROSTWAKE_CAPTURE;
const executablePath=process.env.CHROME ||
    [chromium.executablePath(),'/usr/bin/chromium'].find(p=>existsSync(p));
assert.ok(existsSync(filename),'First build the game with npm run build');
const server=spawn(process.execPath,[
    fileURLToPath(new URL('../Tools/serve.mjs',import.meta.url)),filename
],{env:{...process.env,PORT:'0'},stdio:['ignore','pipe','inherit']});
let browser;
const failures=[];
async function open(url,width=1152,height=720) {
    const page=await browser.newPage({viewport:{width,height}});
    page.setDefaultTimeout(60000);
    page.on('pageerror',e=>failures.push(e.message));
    page.on('console',e=>{
        if(e.type()==='error' && !e.text().includes('404')) failures.push(e.text());
    });
    page.on('request',r=>{
        if(r.url().startsWith('http') && !r.url().startsWith(url+'/'))
            failures.push('Unexpected external dependency: '+r.url().slice(0,80));
    });
    await page.goto(url);
    await page.waitForSelector('#loading',{state:'hidden'});
    assert.deepEqual(failures,[]);
    await expect(page.locator('#host')).toBeEnabled({timeout:30000});
    assert.ok(await page.evaluate(()=>{
        const canvas=document.querySelector('#game');
        const gl=canvas.getContext('webgl2');
        return gl && !gl.isContextLost() && canvas.width>=480 && canvas.height>=270;
    }),'Missing WebGL frame');
    return page;
}
async function capture(page,name,measure=false) {
    const options={timeout:60000};
    if(captures) options.path=join(captures,name+'.png');
    const image=await page.screenshot(options);
    if (!measure) return;
    // Sample sky, architecture and foreground, excluding menu and HUD text.
    const stats=await page.evaluate(async encoded=>{
        const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
        const bitmap=await createImageBitmap(new Blob([bytes],{type:'image/png'}));
        const ctx=new OffscreenCanvas(64,64).getContext('2d');
        ctx.drawImage(bitmap,bitmap.width*.52,bitmap.height*.24,bitmap.width*.43,bitmap.height*.48,0,0,64,64);
        const pixels=ctx.getImageData(0,0,64,64).data;
        const colors=new Set();
        let sum=0,squares=0;
        for(let j=0;j<pixels.length;j+=4){
            const y=.2126*pixels[j]+.7152*pixels[j+1]+.0722*pixels[j+2];
            colors.add((pixels[j]>>3)*1024+(pixels[j+1]>>3)*32+(pixels[j+2]>>3));
            sum+=y; squares+=y*y;
        }
        const mean=sum/4096;
        return {mean,contrast:Math.sqrt(squares/4096-mean*mean),colors:colors.size};
    },image.toString('base64'));
    console.log(name,stats);
    assert.ok(stats.contrast>8 && stats.colors>32,'Empty or flat frame at '+name);
}

async function practice(page) {
    await capture(page,'menu',true);
    await page.selectOption('#language','de');
    await expect(page.locator('#host')).toHaveText('Expedition starten');
    await expect(page.locator('html')).toHaveAttribute('lang','de');
    assert.equal(await page.evaluate(()=>localStorage.getItem('frostwake.lang')),'de');
    await capture(page,'menu-de');
    await page.click('#guide');
    await page.waitForSelector('#overlay');
    await expect(page.locator('#guideText')).toContainText('Herzog Ohnepixel');
    await capture(page,'guide');
    await page.click('#backToGame');
    await page.click('#practice');
    await page.waitForSelector('#hud');
    await expect(page.locator('#identity')).toContainText('Südtor',{timeout:30000});
    await capture(page,'arrival',true);
    await page.keyboard.press('m');
    await page.waitForSelector('#atlas');
    assert.equal(await page.locator('#pins button:visible').count(),2);
    const places=page.locator('#places button:visible');
    assert.equal(await places.count(),2);
    await places.nth(1).click();
    await expect(places.nth(1)).toHaveClass(/active/);
    await expect(page.locator('#record')).toHaveText('Glockenturm');
    await expect(page.locator('#entry')).toContainText('Südtor');
    await capture(page,'journal');
    const pos=()=>page.locator('#persons .person').first().evaluate(el=>parseFloat(el.style.top));
    const start=await pos();
    await page.click('#closeMap');
    await page.waitForSelector('#atlas',{state:'hidden'});
    await page.keyboard.down('w');
    await page.evaluate(()=>new Promise(resolve=>{
        let n=0;
        const advance=()=>++n>=8?resolve():requestAnimationFrame(advance);
        requestAnimationFrame(advance);
    }));
    await page.keyboard.up('w');
    await page.keyboard.press('m');
    await page.waitForSelector('#atlas');
    const end=await pos();
    assert.ok(start>end,'Walking north should move the map marker');
    console.log('Northward map movement in percentage points',start-end);
    await page.click('#closeMap');
    await page.keyboard.press('v');
    await expect(page.locator('#identity')).toContainText(/frost/i,{timeout:30000});
    await page.keyboard.press('f');
    await capture(page,'partner',true);
    await page.keyboard.press('Escape');
    await page.waitForSelector('#overlay');
    await page.click('#sound');
    await page.click('#quit');
    await page.waitForSelector('#home');
    await page.selectOption('#language','en');
    await expect(page.locator('#host')).toHaveText('Host expedition');
    assert.deepEqual(failures,[]);
}
try {
    const lines=createInterface({input:server.stdout});
    const banner=(await lines[Symbol.asyncIterator]().next()).value;
    const url=banner?.match(/http:\/\/localhost:\d+/)?.[0];
    assert.ok(url,'Relay startup failed');
    browser=await chromium.launch({executablePath,headless:true,
        args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
    const page=await open(url);
    await practice(page);
    await page.close();
    console.log('Standalone WebGL play test passed');
} catch (e) {
    for(const context of browser?.contexts()||[]) for(const page of context.pages()) {
        console.error((await page.locator('body').innerText()).slice(0,1000));
        if(captures) await capture(page,'failure');
    }
    if(failures.length) console.error(failures);
    throw e;
} finally {
    await browser?.close();
    server.kill();
}
