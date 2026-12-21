import { Peer } from 'peerjs';

// The host alone owns the run. Each new 'connected' event starts with a state
// snapshot from the host. A guest reconnect never needs to replay old inputs.
const alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
const randomID = n => Array.from(crypto.getRandomValues(new Uint8Array(n)),
    byte => alphabet[byte & 31]).join('');
const protocol = 'frostwake-v2';
const full = 'Both wardens are already here. Ask the host for another code.';
const missing = 'No host found. Check the code and make sure both players chose the same connection mode.';
const unreachable = 'Online connection failed. Check your Internet connection or try LAN / VPN.';

/**
 * Blank code creates a room. A guest joins with the six characters shown by
 * the host. All transports deliver ordered JSON and have the same lifetime.
 * onStatus(state, message) fires asynchronously. 'error' ends this session.
 */
export function connect({mode = 'online', code = '', onStatus, onMessage}) {
    code = String(code ?? '').replace(/[\s-]/g, '').toUpperCase();
    const host = !code;
    if (host) code = randomID(6);

    let state, stopped = false, playing = false, lastHeard = 0;
    let retryUntil = 0, retryTimer, connectionTimer, heartbeat, startupRetries = 0;
    let transport = null;
    function status(next, message) {
        if (stopped || state === next) return;
        state = next;
        onStatus(next, message);
    }
    function write(packet) {
        if (!transport || stopped) return false;
        try { return transport.send(packet); }
        catch { return false; }
    }
    function release() {
        clearTimeout(connectionTimer);
        clearTimeout(retryTimer);
        clearInterval(heartbeat);
        const previous = transport;
        transport = null; // Ignore late events from a superseded session.
        previous?.close?.();
    }
    function close() {
        if (stopped) return;
        if (state === 'connected') write('leave');
        stopped = true;
        removeEventListener('pagehide', close);
        release();
    }
    function fail(message) {
        if (stopped) return;
        close();
        onStatus('error', message);
    }
    function retry(message, transient = false) {
        if (stopped) return;
        if (!playing && state !== 'waiting' && !retryUntil) {
            // A temporary loss of the public broker during setup can be
            // shorter than one retry. A bad invite, by contrast, is final.
            if (!transient || startupRetries >= 2) return fail(message);
            release();
            retryTimer = setTimeout(start, 1000 * ++startupRetries);
            return;
        }
        if (!retryUntil) retryUntil = Date.now() + 45000;
        if (Date.now() >= retryUntil) return fail(message);
        release();
        retryTimer = setTimeout(start, 1400);
        status('disconnected', 'Connection lost. Reconnecting…');
    }
    function waiting() {
        clearTimeout(connectionTimer);
        retryUntil = 0;
        status('waiting', 'Waiting for your partner. Share the code over Discord.');
    }
    function connected() {
        if (state === 'connected') return;
        clearTimeout(connectionTimer);
        retryUntil = 0;
        playing = true;
        lastHeard = Date.now();
        heartbeat = setInterval(() => {
            if (Date.now() - lastHeard > 30000 || !write('ping')) {
                if (host) transport?.drop();
                else retry('Your host stopped responding.');
            }
        }, 3000);
        status('connected', 'Your partner has arrived.');
    }
    function lost() {
        if (state !== 'connected') return;
        clearInterval(heartbeat);
        if (!host) return retry('The host left. Ask for a new code.');
        status('disconnected', 'Partner disconnected. They can rejoin with the same code.');
    }
    function receive(packet) {
        if (state !== 'connected' || typeof packet !== 'string' || packet.length > 16384) return;
        lastHeard = Date.now();
        if (packet === 'ping') return void write('pong');
        if (packet === 'leave') {
            if (!host) return fail('The host ended the expedition.');
            transport.drop();
        } else if (packet.startsWith('game:')) {
            let payload;
            try { payload = JSON.parse(packet.slice(5)); }
            catch { return; }
            onMessage(payload);
        }
    }
    function start() {
        if (stopped) return;
        if (code.length !== 6 || [...code].some(letter => !alphabet.includes(letter))) {
            return fail('Use the six letters and numbers shown by the host.');
        }
        if (mode === 'relay' && !/^https?:$/.test(location.protocol)) {
            return fail('LAN / VPN requires both players to open the host’s server URL.');
        }
        if (!state) status('connecting', host ? 'Creating a room…' : 'Looking for the host…');
        if (stopped) return;
        const session = {};
        transport = session;
        const bind = fn => (...args) => { if (transport === session) fn(...args); };
        const hooks = {
            host, code, waiting: bind(waiting), connected: bind(connected),
            lost: bind(lost), receive: bind(receive), fail: bind(fail), retry: bind(retry)
        };
        const timeout = mode === 'online' ? unreachable : missing;
        connectionTimer = setTimeout(bind(() => retry(timeout)), mode === 'online' ? 18000 : 5500);
        try {
            const factory = {local: localTabs, relay: lanRelay, online: internet}[mode];
            Object.assign(session, factory(hooks));
        } catch {
            fail('Connection mode unavailable. Try a recent desktop browser.');
        }
    }
    addEventListener('pagehide', close);
    queueMicrotask(start);
    return {
        code, close,
        send(data) {
            if (state !== 'connected' || stopped) return false;
            let packet;
            try { packet = 'game:' + JSON.stringify(data); }
            catch { return false; }
            return packet.length <= 16384 && write(packet);
        }
    };
}

function localTabs({code, host, waiting, connected, lost, receive, fail}) {
    const channel = new BroadcastChannel(protocol + '-' + code);
    const id = host ? 'host' : randomID(12);
    let partner = host ? null : 'host';
    const post = (to, packet) => channel.postMessage([id, to, packet]);
    channel.onmessage = ({data}) => {
        if (!Array.isArray(data) || data.length !== 3) return;
        const [from, to, packet] = data;
        if (to !== id) return;
        if (host && packet === 'join') {
            if (partner && from !== partner) return post(from, 'full');
            partner = from;
            post(partner, 'ready');
            connected();
        } else if (from === partner) {
            if (!host && packet === 'full') fail(full);
            else if (!host && packet === 'ready') connected();
            else receive(packet);
        }
    };
    if (host) queueMicrotask(waiting);
    else post(partner, 'join');
    return {
        send(packet) { if (!partner) return false; post(partner, packet); return true; },
        drop() { partner = null; lost(); },
        close() { channel.close(); }
    };
}

function lanRelay({host, code, waiting, connected, lost, receive, retry}) {
    const url = new URL('/frostwake/' + code + (host ? '/host' : '/join'), location.href);
    url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const ws = new WebSocket(url);
    ws.onclose = () => retry('Relay unavailable. Open the host’s server URL and try again.');
    ws.onmessage = ({data}) => {
        switch (data) {
            case 'waiting': waiting(); break;
            case 'ready': connected(); break;
            case 'lost': lost(); break;
            // On a reconnect, the original half-open socket may still
            // occupy our seat until the relay's next ping expires.
            case 'full': retry(full); break;
            case 'missing': retry(missing); break;
            default: receive(data);
        }
    };
    return {
        send(packet) {
            if (ws.readyState !== WebSocket.OPEN || ws.bufferedAmount > 512 * 1024) return false;
            ws.send(packet);
            return true;
        },
        drop() { this.send('drop'); lost(); },
        close() { ws.close(); }
    };
}

function internet({host, code, waiting, connected, lost, receive, retry, fail}) {
    const room = protocol + '-' + code;
    const peer = new Peer(host ? room : protocol + '-guest-' + randomID(16), {secure: true, debug: 0});
    let partner, stopped = false, reconnectTimer;
    function drop() {
        const old = partner;
        partner = null;
        old?.close();
        lost();
    }
    function attach(connection) {
        if (connection.label !== protocol || connection.serialization !== 'raw') {
            connection.close();
            return;
        }
        connection.on('open', () => {
            if (stopped) return connection.close();
            if (host && partner) {
                connection.send('full');
                setTimeout(() => connection.close(), 500);
                return;
            }
            partner = connection;
            if (host) {
                connection.send('ready');
                connected();
            }
        });
        connection.on('data', packet => {
            if (partner !== connection) return;
            if (!host && packet === 'full') retry(full);
            else if (!host && packet === 'ready') connected();
            else receive(packet);
        });
        const ended = () => {
            if (partner === connection) drop();
            else connection.close();
        };
        connection.on('close', ended);
        connection.on('error', ended);
    }
    peer.on('open', () => {
        if (stopped || partner) return;
        if (host) waiting();
        else attach(peer.connect(room, {label: protocol, reliable: true, serialization: 'raw'}));
    });
    peer.on('connection', connection => host ? attach(connection) : connection.close());
    peer.on('call', call => call.close());
    // Losing the signalling service does not necessarily end the data channel.
    peer.on('disconnected', () => {
        if (stopped) return;
        if (!partner) return retry(unreachable, true);
        clearTimeout(reconnectTimer);
        reconnectTimer = setTimeout(() => {
            if (!stopped && !peer.destroyed && peer.disconnected) peer.reconnect();
        }, 3000);
    });
    peer.on('error', error => {
        if (stopped || partner) return;
        if (error.type === 'unavailable-id') retry('Code already in use. Please try again.');
        else if (error.type === 'peer-unavailable') retry(missing);
        else if (error.type === 'browser-incompatible') fail('WebRTC unavailable. Try LAN / VPN.');
        else if (error.type !== 'webrtc' || !host) retry(unreachable, true);
    });
    return {
        send(packet) {
            if (!partner?.open || partner.dataChannel.bufferedAmount > 512 * 1024) return false;
            partner.send(packet);
            return true;
        },
        drop,
        close() { stopped = true; clearTimeout(reconnectTimer); peer.destroy(); }
    };
}
