// No npm install needed. Run with Node 20+ on one trusted LAN or private VPN.
// Only the standalone game and the two-seat relay are exposed.
import { createServer } from 'node:http';
import { createHash } from 'node:crypto';
import { isUtf8 } from 'node:buffer';
import { readFileSync, existsSync } from 'node:fs';
import { networkInterfaces } from 'node:os';

const sibling = new URL('./Frostwake.html', import.meta.url);
const filename = process.argv[2] || (existsSync(sibling) ? sibling : new URL('../Frostwake.html', import.meta.url));
let page;
try { page = readFileSync(filename); }
catch {
    console.error('Frostwake.html not found. Run npm run build or pass the path to the game as the first argument.');
    process.exit(1);
}
const server = createServer((request, response) => {
    const path = request.url.split('?')[0];
    if (!['GET', 'HEAD'].includes(request.method) || !['/', '/index.html', '/Frostwake.html'].includes(path)) {
        response.writeHead(404).end();
        return;
    }
    response.writeHead(200, {
        'Content-Type': 'text/html; charset=utf-8',
        'Content-Length': page.length,
        'Cache-Control': 'no-store',
        'X-Content-Type-Options': 'nosniff',
        'Referrer-Policy': 'no-referrer'
    });
    response.end(request.method === 'HEAD' ? undefined : page);
});

// Minimal RFC 6455 for short UTF-8 game messages. No extensions or binary data.
// A browser must mask every client frame. Control frames may interrupt a
// fragmented message, and TCP may split the two-byte header between reads.
const maxBytes = 65535;
function sendFrame(socket, payload, opcode = 1) {
    if (!socket.writable || socket.writableLength > 512 * 1024) return socket.destroy();
    const bytes = Buffer.from(payload);
    if (bytes.length > maxBytes) return socket.destroy();
    const header = bytes.length < 126
        ? Buffer.from([0x80 | opcode, bytes.length])
        : Buffer.from([0x80 | opcode, 126, bytes.length >> 8, bytes.length & 255]);
    socket.write(Buffer.concat([header, bytes]));
}

function listen(socket, head, onText) {
    let input = Buffer.alloc(0);
    let pieces = null, size = 0;
    function parse(chunk) {
        input = input.length ? Buffer.concat([input, chunk]) : chunk;
        while (input.length >= 2 && socket.writable) {
            const fin = !!(input[0] & 128), op = input[0] & 15;
            const control = op >= 8;
            let n = input[1] & 127, start = 2;
            if ((input[0] & 112) || !(input[1] & 128) || n === 127 ||
                (control && (!fin || n > 125))) return socket.destroy();
            if (n === 126) {
                if (input.length < 4) break;
                n = input.readUInt16BE(2);
                if (n < 126) return socket.destroy();
                start = 4;
            }
            const offset = start + 4;
            if (input.length < offset + n) break;
            const data = input.subarray(offset, offset + n);
            for (let i = 0; i < n; i++) data[i] ^= input[start + (i & 3)];
            input = input.subarray(offset + n);
            if (op === 8) {
                sendFrame(socket, Buffer.from([3, 232]), 8);
                return socket.end();
            }
            if (op === 9) { sendFrame(socket, data, 10); continue; }
            if (op === 10) continue;
            if (op === 1 && !pieces) pieces = [];
            else if (op !== 0 || !pieces) return socket.destroy();
            size += n;
            if (size > maxBytes || pieces.length > 128) return socket.destroy();
            pieces.push(data);
            if (fin) {
                const message = pieces.length === 1 ? data : Buffer.concat(pieces, size);
                if (!isUtf8(message)) return socket.destroy();
                pieces = null;
                size = 0;
                onText(message.toString());
            }
        }
    }
    socket.on('data', parse);
    if (head.length) parse(head);
}

const rooms = new Map();
const guid = '258EAFA5-E914-47DA-95CA-C5AB0DC85B11';
server.maxConnections = 128;
server.on('upgrade', (request, socket, head) => {
    socket.on('error', () => socket.destroy());
    const h = request.headers;
    const key = h['sec-websocket-key'] || '';
    const path = /^\/frostwake\/([A-HJ-NP-Z2-9]{6})\/(host|join)$/.exec(request.url);
    if (request.method !== 'GET' || !path || h.upgrade?.toLowerCase() !== 'websocket' ||
        !['https://' + h.host, 'http://' + h.host].includes(h.origin) ||
        h['sec-websocket-version'] !== '13' || !/^[a-zA-Z0-9+/]{22}==$/.test(key)) {
        return socket.end('HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n');
    }
    const accept = createHash('sha1').update(key + guid).digest('base64');
    socket.write('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n' +
        'Sec-WebSocket-Accept: ' + accept + '\r\n\r\n');
    socket.setNoDelay(true);
    socket.setTimeout(75000, () => socket.destroy());
    socket.on('end', () => socket.end());
    const [, code, role] = path;
    const host = role === 'host';
    let room = rooms.get(code);
    if (host ? (room || rooms.size >= 48) : (!room || room.guest)) {
        sendFrame(socket, !host && !room ? 'missing' : 'full');
        sendFrame(socket, Buffer.from([3, 232]), 8);
        return socket.end();
    }
    if (host) {
        room = { host: socket, guest: null };
        rooms.set(code, room);
        sendFrame(socket, 'waiting');
    } else {
        room.guest = socket;
        sendFrame(socket, 'ready');
        sendFrame(room.host, 'ready');
    }
    // Sending a ping itself resets socket.setTimeout. Require traffic in
    // the reverse direction as well, or a dead tab can occupy a seat forever.
    // Browsers answer control pings even if the game loop is throttled.
    let responsive = true;
    socket.on('data', () => { responsive = true; });
    const timer = setInterval(() => {
        if (!responsive) return socket.destroy();
        responsive = false;
        sendFrame(socket, '', 9);
    }, 12000);
    socket.on('close', () => {
        clearInterval(timer);
        if (host) {
            rooms.delete(code);
            room.guest?.destroy();
        } else if (room.guest === socket) {
            room.guest = null;
            if (room.host.writable) sendFrame(room.host, 'lost');
        }
    });
    listen(socket, head, packet => {
        if (!host && room.guest !== socket) return;
        if (host && packet === 'drop') return room.guest?.destroy();
        if (packet === 'leave' && !host) return socket.destroy();
        const other = host ? room.guest : room.host;
        // Only the server may send lobby state transitions.
        if (other && (packet === 'ping' || packet === 'pong' ||
                      packet === 'leave' || packet.startsWith('game:'))) sendFrame(other, packet);
    });
});

server.on('error', error => { console.error(error.message); process.exitCode = 1; });
server.listen(Number(process.env.PORT || 3000), '0.0.0.0', () => {
    const port = server.address().port;
    console.log('Frostwake   http://localhost:' + port);
    console.log('On your trusted LAN or private VPN, share the matching address with your friend.');
    for (const info of Object.values(networkInterfaces()).flat()) {
        if (info.family === 'IPv4' && !info.internal) console.log('  http://' + info.address + ':' + port);
    }
    console.log('Both choose LAN / VPN. Keep this terminal open while playing. Ctrl+C to stop.');
});
