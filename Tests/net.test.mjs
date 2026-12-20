import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import { createInterface } from 'node:readline';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';
import { build } from 'esbuild';

const modes = ['local', 'relay'];
// Opt in explicitly. The regular test suite never contacts the public broker.
if (process.env.FROSTWAKE_ONLINE === '1') modes.push('online');

test('browser transport', {timeout: 180000}, async t => {
    const page = await build({
        entryPoints: [fileURLToPath(new URL('../Web/net.js', import.meta.url))],
        bundle: true, write: false, format: 'iife', globalName: 'Network'
    });
    const scratch = await mkdtemp(join(tmpdir(), 'frostwake-'));
    t.after(() => rm(scratch, {recursive: true, force: true}));
    const game = join(scratch, 'test.html');
    await writeFile(game, '<!doctype html><script>' + page.outputFiles[0].text + '</script>');
    const server = spawn(process.execPath, [
        fileURLToPath(new URL('../Tools/serve.mjs', import.meta.url)), game
    ], {env: {...process.env, PORT: '0'}, stdio: ['ignore', 'pipe', 'inherit']});
    t.after(() => server.kill());
    const lines = createInterface({input: server.stdout});
    const banner = (await lines[Symbol.asyncIterator]().next()).value;
    const url = banner?.match(/http:\/\/localhost:\d+/)?.[0];
    assert.ok(url, 'The relay must start on a free port');
    const executablePath = process.env.CHROME ||
        [chromium.executablePath(), '/usr/bin/chromium'].find(path => existsSync(path));
    const browser = await chromium.launch({executablePath, headless: true});
    t.after(() => browser.close());

    for (const mode of modes) await t.test(mode, async subtest => {
        const context = await browser.newContext();
        subtest.after(() => context.close());
        const errors = [];
        context.on('weberror', e => errors.push(e.error().message));
        const [host, guest, extra] = await Promise.all([0, 1, 2].map(async () => {
            const tab = await context.newPage();
            await tab.goto(url);
            return tab;
        }));
        if (mode === 'relay') for (const tab of [host,guest]) await tab.evaluate(() => {
            // Simulate a broken TCP connection without closing the game.
            window.WebSocket = class extends WebSocket {
                constructor(...args) { super(...args); window.socket = this; }
            };
        });
        const start = (tab, code) => tab.evaluate(([mode, code]) => {
            window.events = [];
            window.received = [];
            window.net = Network.connect({
                mode, code,
                onStatus(state, message) {
                    events.push({state, message});
                    if (state === 'connected') net.send({hello: true});
                },
                onMessage(payload) { received.push(payload); }
            });
            return net.code;
        }, [mode, code]);
        async function until(tab, state) {
            await tab.waitForFunction(want => [want, 'error'].includes(events.at(-1)?.state), state);
            const result = await tab.evaluate(() => events.at(-1));
            assert.equal(result.state, state, result.message);
            return result.message;
        }
        const code = await start(host);
        assert.equal(code.length, 6);
        await until(host, 'waiting');
        await start(guest, code.toLowerCase());
        await until(guest, 'connected');
        await until(host, 'connected');
        await start(extra, code);
        assert.match(await until(extra, 'error'), /already here/);
        await guest.evaluate(() => {
            for (let i = 0; i < 120; i++) {
                if (!net.send({i, cargo: '🚃'.repeat(500)})) throw Error('send failed');
            }
        });
        await host.waitForFunction(() => received.length === 121);
        assert.ok(await host.evaluate(() => received.slice(1).every(
            ({i, cargo}, n) => i === n && cargo === '🚃'.repeat(500)
        )));
        assert.ok(await guest.evaluate(() => received[0].hello));

        if (mode === 'relay') {
            let broken = 0;
            for (const fault of [guest,host]) {
                await fault.evaluate(() => socket.close());
                ++broken;
                for (const tab of [guest, host]) {
                    await tab.waitForFunction(n => events.filter(
                        e => e.state === 'disconnected').length === n, broken);
                    await until(tab, 'connected');
                    await tab.waitForFunction(n => received.filter(e => e.hello).length === n, broken+1);
                }
            }
        }
        await guest.evaluate(() => net.close());
        await until(host, 'disconnected');
        await start(extra, code);
        await until(extra, 'connected');
        await until(host, 'connected');
        await host.evaluate(() => net.close());
        assert.deepEqual(errors, []);
    });
});
