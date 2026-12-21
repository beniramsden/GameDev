// Verify that the actual title screen accepts a private room-link fragment.
// Serve the standalone artifact on a loopback origin with no external requests.
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {existsSync} from 'node:fs';
import {chromium,expect} from '@playwright/test';
import assert from 'node:assert/strict';
const server=spawn(process.execPath,['Tools/serve.mjs'],{env:{...process.env,PORT:'0'},stdio:['ignore','pipe','inherit']});
let browser;
try{
  const lines=createInterface({input:server.stdout});
  const url=(await lines[Symbol.asyncIterator]().next()).value.match(/http:\/\/localhost:\d+/)[0];
  const executablePath=process.env.CHROME||[chromium.executablePath(),'/usr/bin/chromium'].find(p=>existsSync(p));
  browser=await chromium.launch({executablePath,headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
  const page=await browser.newPage({viewport:{width:960,height:640},permissions:['clipboard-read','clipboard-write']});
  page.setDefaultTimeout(60000);
  const errors=[];
  page.on('pageerror',err=>errors.push(err.message));
  await page.goto(url+'/#join=BCR234');
  await page.waitForSelector('#codeform');
  await expect(page.locator('#code')).toHaveValue('BCR234');
  await page.locator('#codeform .back').click();
  await page.selectOption('#mode','local');
  await page.click('#host');
  await page.waitForSelector('#hud');
  await page.waitForFunction(()=>/Waiting.*[A-Z0-9]{6}/.test(document.getElementById('room').textContent));
  await page.keyboard.press('c');
  await page.waitForFunction(()=>document.getElementById('report').textContent.includes('Copied'));
  const code=await page.evaluate(()=>navigator.clipboard.readText());
  assert.equal(code,(await page.textContent('#room')).slice(-6));
  assert.deepEqual(errors,[]);
  console.log('PASS invite, title screen, host and copy code');
} finally{
  await browser?.close();
  server.kill();
}
