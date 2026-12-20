// Original score for Vespera. Six quavers per bar, with a low viol, double
// courses of gut strings and an answering recorder. No fetches or timers.
// The audio clock schedules the score even when the renderer drops frames.
const harmony = {
    d: [50, 57, 62, 65, 69], c: [48, 55, 60, 64, 67],
    g: [43, 55, 59, 62, 67], a: [45, 52, 57, 60, 64],
    f: [41, 53, 57, 60, 65], e: [40, 52, 55, 59, 64],
    A: [45, 52, 57, 61, 64], D: [50, 57, 62, 66, 69]
};
const ground = [
    'dcgadfAd', 'fgcagcad', 'dgcedgaA', 'fcgadgAd'
].join('');
// Each phrase is written [bar, pulse, pitch, duration]. The long empty
// spaces let players talk and hear their own footsteps over the stone.
const answers = [
    [0, 3, 69, 2.7], [1, 0, 67, 1.6], [1, 2, 64, .9], [1, 3, 67, 2.8],
    [2, 0, 71, 4.5], [3, 0, 69, 3.8], [4, 0, 65, 2.5], [4, 3, 64, 1.8],
    [4, 5, 62, .9], [5, 0, 60, 4.6], [6, 1, 61, 1.9], [6, 3, 57, 2.9],
    [7, 0, 62, 4.2], [12, 0, 67, 4], [12, 4, 69, 1.8], [13, 0, 72, 2.7],
    [13, 3, 71, .8], [13, 4, 69, .8], [13, 5, 67, .9], [14, 0, 64, 3.7],
    [14, 4, 60, 1.9], [15, 0, 62, 4], [20, 0, 62, 5.4], [21, 0, 59, 3.8],
    [21, 4, 62, 1.7], [22, 0, 64, 4.8], [23, 0, 61, 3.3], [24, 0, 60, 3],
    [24, 3, 65, 2.8], [25, 0, 64, 2.7], [25, 3, 60, 2.9],
    [26, 0, 59, 3.6], [27, 0, 57, 2.8], [27, 3, 60, 2.7], [28, 0, 62, 4.5]
];
const notes = new Map(answers.map(([bar,pulse,pitch,len]) => [6*bar+pulse,[pitch,len]]));
const patterns = [[0, null, 2, 3, 1, null], [0, 1, 3, null, 2, 1],
    [0, null, 1, 4, null, 3], [0, 1, null, 2, 3, null]];
const hz = midi => 440 * 2 ** ((midi-69)/12);
const between = (lo, hi) => lo + Math.random() * (hi-lo);
const tau = 2 * Math.PI;

// Ringing bodies are rendered just once at unlock. Each mode has its own
// decay time and beating rate. The two lute courses differ by four cents.
function instrument(ctx, hz0, length, modes, attack) {
    const sampleRate = 24000;
    const buffer = ctx.createBuffer(1, Math.ceil(sampleRate*length), sampleRate);
    const out = buffer.getChannelData(0);
    for (const [ratio, gain, decay] of modes) {
        const radians = tau * hz0 * ratio / sampleRate;
        const damp = Math.exp(-1/(decay*sampleRate));
        const x = Math.cos(radians)*damp, y = Math.sin(radians)*damp;
        let a = 0, b = gain;
        for (let n=0; n<out.length; n++) {
            out[n] += a;
            const v = a*x + b*y;
            b = b*x - a*y;
            a = v;
        }
    }
    let peak = 1e-5;
    for (let n=0; n<out.length; n++) {
        out[n] *= Math.min(1,n/(sampleRate*attack),(out.length-n)/800);
        peak = Math.max(peak,Math.abs(out[n]));
    }
    for (let n=0; n<out.length; n++) out[n] /= peak;
    return {buffer,hz0};
}

function room(ctx) {
    // Stone arcade. Sparse early reflections and a dark, diffuse tail.
    const sr = ctx.sampleRate;
    const impulse = ctx.createBuffer(2, Math.floor(sr*1.7), sr);
    for (let side=0; side<2; side++) {
        const out = impulse.getChannelData(side);
        let sample = 0;
        for (let n=Math.floor(sr*.041); n<out.length; n++) {
            sample = sample*.79 + between(-.21,.21);
            out[n] = sample * Math.exp(-5*n/sr) * Math.sqrt(320/sr);
        }
        for (const [delay,gain] of [[.022,.22],[.034,-.17],[.061,.11],[.088,.086]])
            out[Math.floor((delay+between(0,.008))*sr)] += gain;
    }
    const reverb = ctx.createConvolver();
    reverb.normalize = false;
    reverb.buffer = impulse;
    return reverb;
}

export function createSound() {
    let ctx, master, sound, score, ambience, breeze, stream, furnace;
    let lute, bronze, knock, noise, viol, flute, vibrato;
    let muted = false, unavailable = false, timeStep = 0, birdTime = 0, nextBeat = 0;
    let left = true, pulse = 0, zone = -1, nextAction = 0, songCycle = 0;
    let nextCrackle = 0;
    const ready = () => !!ctx && !muted && !unavailable;
    const gain = (volume, target) => {
        const n = ctx.createGain();
        n.gain.value = volume;
        if (target) n.connect(target);
        return n;
    };
    function pan(bus, position) {
        if (!position || !ctx.createStereoPanner) return bus;
        const n = ctx.createStereoPanner();
        n.pan.value = position;
        n.connect(bus);
        return n;
    }
    function shape(node, start, attack, duration, volume, release = .5) {
        const p = node.gain;
        p.setValueAtTime(0, start);
        p.linearRampToValueAtTime(volume, start+attack);
        p.setValueAtTime(volume, start + Math.max(attack,duration*(1-release)));
        p.exponentialRampToValueAtTime(.00001, start+duration);
    }
    function filter(kind, freq, q, bus) {
        const node=ctx.createBiquadFilter();
        node.type = kind;
        node.frequency.value = freq;
        node.Q.value = q;
        node.connect(bus);
        return node;
    }
    function soundBed(kind, freq, q, volume) {
        const out = gain(volume,ambience);
        const source = ctx.createBufferSource();
        source.buffer = noise;
        source.loop = true;
        source.connect(filter(kind, freq, q, out));
        source.start(0,between(0,2));
        return out.gain;
    }

    function setup() {
        const Context = window.AudioContext || window.webkitAudioContext;
        ctx = new Context({latencyHint:'interactive'});
        master = gain(muted ? 0 : .84,ctx.destination);
        // Only hot transients enter the compressor's knee.
        const comp = ctx.createDynamicsCompressor();
        comp.threshold.value = -10;
        comp.ratio.value = 4;
        comp.knee.value = 7;
        comp.attack.value = .003;
        comp.release.value = .17;
        comp.connect(master);
        const reflections = room(ctx);
        reflections.connect(comp);
        sound = gain(1,comp);
        score = gain(.63,comp);
        ambience = gain(.86,comp);
        sound.connect(gain(.32,reflections));
        score.connect(gain(.53,reflections));
        ambience.connect(gain(.13,reflections));
        noise = ctx.createBuffer(1,96000,24000);
        const random = noise.getChannelData(0);
        for (let i=0;i<random.length;i++) random[i] = between(-1,1);
        breeze = soundBed('bandpass',396,.85,0);
        stream = soundBed('bandpass',2170,.72,0);
        furnace = soundBed('lowpass',236,1.5,0);
        lute = instrument(ctx,220,2.55,[
            [1,1,.43],[1.0023,.68,.38],[2.001,.53,.32],[2.005,.35,.28],
            [3.004,.53,.173],[4.009,.137,.10],[5.027,.2,.064],[7.052,.124,.036],
            [8.074,.067,.028],[11.102,.057,.021]
        ],.002);
        bronze = instrument(ctx,294,4.3,[
            [.499,.36,.94],[1,.9,.72],[1.004,.30,.53],[1.19,.56,.44],[1.503,.27,.54],
            [2.006,.61,.58],[2.63,.34,.25],[3.07,.25,.18],[3.966,.32,.13],[5.73,.21,.08]
        ],.0017);
        knock = instrument(ctx,145,.38,[
            [1,.73,.042],[1.62,.52,.029],[2.18,.37,.027],[3.8,.21,.024],[5.03,.12,.017]
        ],.001);
        const voice = partials => ctx.createPeriodicWave(new Float32Array(partials.length),
            new Float32Array(partials));
        viol = voice([0,1,.58,.44,.14,.15,.16,.035,.08,.04,.01]);
        flute = voice([0,1,.176,.098,.032,.04,.009]);
        vibrato = ctx.createOscillator();
        vibrato.frequency.value = 4.78;
        vibrato.start();
        nextBeat = ctx.currentTime + .18;
        birdTime = ctx.currentTime + between(3,6);
    }
    function unlock() {
        if (unavailable) return;
        try {
            if (!ctx) setup();
            if (!muted && ctx.state !== 'running') ctx.resume().catch(()=>{});
        } catch {
            // Lack of an audio device should never block joining the game.
            unavailable = true;
            if (ctx) ctx.close().catch(()=>{});
        }
    }
    function mute(on) {
        muted = !!on;
        if (!ctx || unavailable) return;
        master.gain.setTargetAtTime(muted ? 0 : .84,ctx.currentTime,.017);
        if (!muted && ctx.state !== 'running') ctx.resume().catch(()=>{});
    }

    function strike(inst, freq, at, volume, position=0, bus=sound) {
        const source = ctx.createBufferSource();
        source.buffer = inst.buffer;
        source.playbackRate.value = freq / inst.hz0;
        source.connect(gain(volume,pan(bus,position)));
        source.start(at);
    }
    function rustle(freq, at, duration, volume, position=0, q=.75, bus=sound) {
        const source = ctx.createBufferSource();
        source.buffer = noise;
        const fade = gain(0,pan(bus,position));
        shape(fade,at,Math.min(.015,duration*.16),duration,volume,.76);
        source.connect(filter('bandpass',freq,q,fade));
        source.start(at,between(0,2));
        source.stop(at+duration);
    }
    // A small, smooth portamento keeps the opening of each bow stroke alive.
    function sustain(wave, freq, at, duration, volume, position, attack) {
        const osc=ctx.createOscillator();
        osc.setPeriodicWave(wave);
        osc.frequency.value=freq;
        osc.detune.setValueAtTime(-7,at);
        osc.detune.linearRampToValueAtTime(0,at+.11);
        const wobble = gain(0,osc.detune);
        wobble.gain.setTargetAtTime(6,at+.18,.29);
        vibrato.connect(wobble);
        const tail = gain(0,pan(score,position));
        shape(tail,at,attack,duration,volume,.27);
        osc.connect(tail);
        osc.start(at);
        osc.stop(at+duration);
        osc.onended = () => vibrato.disconnect(wobble);
    }

    function music(at, mask) {
        const index = Math.floor(pulse/6), beat = pulse%6;
        const final = (mask & 32) !== 0;
        const chord = harmony[final && ground[index]==='d' ? 'D' : ground[index]];
        const pattern = patterns[(index+songCycle)%4];
        const quiet = (index+songCycle*3)%16 >= 13;
        const sparse = zone === 2 && !final;
        const beatSeconds = final ? .36 : .411;
        const intensity = (quiet ? .53 : 1) * (sparse ? .4 : 1);
        if (pattern[beat] !== null && (!quiet || beat===0 || beat===3)) {
            const note = chord[pattern[beat]];
            strike(lute,hz(note)*between(.998,1.002),at+between(.001,.024),
                intensity * (beat ? .076 : .116),-.22,score);
            if (beat===0 && index%2===0)
                strike(lute,hz(chord[2]),at+.04,.052*intensity,.18,score);
        }
        if (!beat && index%4!==3 && !quiet && !sparse) {
            sustain(viol,hz(chord[0]),at,beatSeconds*(index%2 ? 4.7 : 6.4),
                final ? .049 : .031,.08,.42);
        }
        const answer = notes.get(pulse);
        if (answer && !sparse && !quiet) {
            const [pitch,len] = answer;
            if ((songCycle+Math.floor(index/8))%3 !== 1 || final)
                sustain(flute,hz(final && pitch===65 ? 66 : pitch),at+.031,
                    beatSeconds*len+.156,.046,.33,.083);
            else
                strike(lute,hz(pitch),at+.026,.088,.32,score);
        }
        if (mask && !quiet && !sparse && (beat===2 || beat===5) &&
            (index+songCycle)%5===2) {
            strike(lute,hz(chord[beat===2 ? 3 : 4]+12),at+.023,.037,.43,score);
        }
        nextBeat += beatSeconds * (beat%2 ? .978 : 1.022);
        if (++pulse === ground.length*6) { pulse=0; songCycle++; }
    }

    function bird(at) {
        const pitch = between(1650,2320), side = between(-.84,.84);
        const call = (offset,a,b,len,volume) => {
            const osc = ctx.createOscillator();
            osc.frequency.setValueAtTime(a*pitch,at+offset);
            osc.frequency.exponentialRampToValueAtTime(b*pitch,at+offset+len*.54);
            osc.frequency.exponentialRampToValueAtTime(b*.93*pitch,at+offset+len);
            const envelope=gain(0,pan(ambience,side));
            shape(envelope,at+offset,.026,len,volume,.57);
            osc.connect(envelope);
            osc.start(at+offset);
            osc.stop(at+offset+len);
        };
        call(0,.85,1.2,.152,.014);
        call(.192,1.17,.868,.118,.011);
        if (Math.random()>.42) call(.396,.832,1.035,.216,.008);
    }

    function tick(time, dt, walking, site, mask) {
        if (!ready() || ctx.state!=='running') return;
        const t=ctx.currentTime;
        if (nextBeat<t-.12) nextBeat=t+.02;
        while (nextBeat<t+.18) music(Math.max(t,nextBeat),mask);
        if (zone!==site) {
            zone=site;
            // Slowly blend the canal and the breathing furnaces at a boundary.
            stream.setTargetAtTime([64,128,512].includes(zone) ? .052 : .008,t,.95);
            furnace.setTargetAtTime(zone===1 || zone===2048 ? .128 : 0,t,.84);
        }
        // Setting the automation point just once per half second is enough.
        if (t>=nextCrackle) {
            const gust=.056+.019*Math.sin(t*.39)+.014*Math.sin(t*.97);
            breeze.setTargetAtTime(gust*([8,512].includes(zone) ? 1.5 : 1),t,.5);
            if (zone===1 || zone===2048) {
                rustle(between(800,2400),t+.025,.052,.049,.36);
                rustle(3100,t+between(.1,.23),.031,.041,-.48);
            }
            nextCrackle=t+between(.41,.72);
        }
        if (t>=birdTime) {
            if (zone!==2 && zone!==2048) bird(t+.012);
            birdTime=t+between(11,27);
        }
        if (!walking || dt<=0 || t<timeStep) return;
        const foot=left ? -.16 : .16;
        const wood=zone===128 || zone===256 || zone===512;
        strike(knock,between(98,114)*(wood ? 1.44 : 1),t,.106,foot);
        rustle(wood ? 860 : 1530,t,.108,.09,foot);
        rustle(zone===64 ? 4100 : 2400,t+.053,.124,.048,-foot);
        timeStep=t+between(.326,.371);
        left=!left;
    }

    function bell(id) {
        if (!ready() || id<21 || id>24) return;
        const at = ctx.currentTime, pos = (id-22.5)*.19;
        strike(bronze,hz([50,53,57,62][id-21]),at,.32,pos);
        strike(knock,between(285,306),at,.096,pos);
        rustle(2370,at,.07,.073,pos);
    }

    function action(id, dir) {
        if (!ready()) return;
        const at=ctx.currentTime;
        if (at<nextAction) return;
        nextAction=at+.045;
        const e=dir>0;
        const click = (pitch,delay=0,level=.15) => strike(knock,pitch,at+delay,level);
        if (id>=21 && id<=24) {
            // The replicated bell serial calls bell() for BOTH players.
            if (!e) rustle(1660,at,.22,.136);
        } else if (id<10 || id===111 || id===112) {
            rustle(2190,at,.17,.13,-.19);
            rustle(1040,at+.089,.31,.12,.12);
        } else if (id<20 || id===141 || id===142) {
            click(e ? 295 : 365);
            if (e) rustle(2050,at+.013,.41,.172);
            click(180,.079,.097);
        } else if (id<40 || (id>=61 && id<=62) || (id>=81 && id<90)) {
            for (let i=0;i<4;i++) click(162+17*(e ? i : 3-i),i*.058,.114);
            rustle(640,at,.39,.21);
            click(102,.239,.152);
        } else if (id<50 || (id>=130 && id<=140)) {
            click(387);
            strike(bronze,hz(e ? 81 : 76),at+.038,.079,.18);
        } else if (id<60) {
            click(177);
            strike(lute,hz(62+[0,2,3,5,7,9,12][id-50]),at+.028,.233);
        } else if (id<80) {
            click(98);
            click(124,.065,.09);
            rustle(3100,at,.4,.088,.1);
        } else if (id<120) {
            click(241);
            rustle(1300,at,.203,.139);
            click(161,.094,.164);
            if (id===110 && e) strike(bronze,740,at+.12,.125);
        } else if (id===120 && e) {
            click(101);
            strike(lute,98,at+.02,.18);
            rustle(823,at+.017,.53,.204);
        } else {
            for (let i=0;i<3;i++) click(194+i*32,.061*i,.098);
        }
    }

    function complete(bit) {
        if (!ready()) return;
        const at=ctx.currentTime;
        const home=!!(bit & 32);
        const tune=home ? [50,57,62,66,69,74,73,69,74] : [50,57,62,65,69];
        tune.forEach((note,i) => strike(lute,hz(note),at+i*(home?.303:.147),
            .216-i*.008,i%2 ? .18 : -.14));
        strike(bronze,hz(home ? 50 : 74),at+.027,home ? .25 : .129,-.16);
        if (home) {
            strike(bronze,hz(57),at+1.18,.214,.22);
            strike(bronze,hz(62),at+2.43,.276,0);
            for (const pitch of [50,57,66,69])
                sustain(viol,hz(pitch),at+1.86,5.75,.057,between(-.37,.37),.86);
        }
    }
    return {unlock,mute,tick,action,complete,bell};
}
