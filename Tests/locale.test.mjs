// Run against the cards each player will actually see, including cards built
// from seeded clues. No DOM, browser storage or network is needed.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {campaign} from '../Web/logic.js';

const binary = readFileSync(new URL('../Web/rules.wasm', import.meta.url));
const targets = JSON.parse(readFileSync(new URL('../Content/Data/Targets.json', import.meta.url)));
async function language(lang) {
    const original = Object.getOwnPropertyDescriptor(globalThis,'localStorage');
    Object.defineProperty(globalThis,'localStorage',{configurable:true,
        value:{getItem:key=>key==='frostwake.lang' ? lang : null}});
    try { return await import('../Web/locale.js?lang='+lang); }
    finally {
        if(original) Object.defineProperty(globalThis,'localStorage',original);
        else delete globalThis.localStorage;
    }
}
const en = await language('en'), de = await language('de');
const masks = [0,3,211,3283,4063,4095];
const byGate = {0:0,1:3,2:211,4:211,8:3283,16:4063};
function game(mask=0,seed=42) {
    const g=campaign(binary);
    g.start(seed);
    g.state[0]=mask;
    g.refresh();
    return g;
}

const bindings = s=>Array.from(s.matchAll(/(?:^| {3})(Q \/ E|[EQ])   /gm),m=>m[1]);
function translated(s) {
    assert.ok(s.trim());
    assert.equal(en.tr(s),s);
    const out=de.tr(s);
    assert.ok(out.trim());
    assert.notEqual(out,s);
    assert.doesNotMatch(out,/�|Ã|Â|undefined|\[object Object\]/);
    assert.doesNotMatch(out,/\b(the|your|and|to|chest|missed|call|scope|strokes|guide|take|other|both|press|bell|of|you|my|east|blue|car|once|reply|asked|is|inlet|post|brake|match|record|duke|wait|high|low|next|slide|arrow|clutch|tint|heat|mirror|windlass)\b/i);
    assert.deepEqual(bindings(out),bindings(s),s+' → '+out);
    return out;
}

test('German chapters, gate conditions and all journal evidence keep English intact',()=>{
    assert.equal(de.german,true);
    assert.equal(en.german,false);
    const names=['Südtor','Stadtmitte','Kanalviertel','Oberstadt','Die letzte Überfahrt','Vespera ist frei'];
    for(const [i,mask] of masks.entries()) {
        const g=game(mask);
        assert.equal(translated(g.chapterName()),names[i]);
        translated(g.story());
        translated(g.card(0,-1));
        translated(g.card(0,1));
    }
    const g=game();
    for(const bit of [1,2,4,8,16]) translated(g.closed(bit));
    assert.equal(g.sites.length,12);
    for(const {name,mission,evidence} of g.sites) [name,mission,evidence].forEach(translated);
    assert.match(translated(g.card(0,1)),/Herzog Ohnepixel/);
});

test('both players receive translated prompts, NPC hints and solved cards at every target',()=>{
    assert.equal(targets.length,63);
    const solved=game(4095);
    for(const [id,,,,title] of targets) {
        translated(title);
        const mask=byGate[solved.targetGate(id)];
        assert.notEqual(mask,undefined);
        for(const seed of [42,173,90210]) {
            const g=game(mask,seed);
            for(const slot of [0,1]) {
                translated(g.card(slot,id));
                translated(solved.card(slot,id));
                if(id<=7) translated(g.act(slot,id,1));
            }
        }
    }
    assert.equal(de.tr('Ember console'),'Ember-Konsole');
    assert.equal(de.tr('Frost console'),'Frost-Konsole');
});

test('German clues distinguish the E key, east bearings and column E',()=>{
    const g=game();
    assert.match(translated(g.card(0,10)),/Q   Nächstes Rohr     E   Rechts drehen/);
    assert.match(translated(g.card(0,21)),/Rufe 1 & 3/);
    assert.match(translated(g.card(1,24)),/hoch minus tief: +2 +1 +2/);
    const slip=translated(game(3).card(1,82));
    assert.match(slip,/nach E5/);
    assert.match(slip,/Pfeil O   E   Hilfe   Q   Neustart/);
    const scope=game(3283);
    for(const dir of ['N','NO','O','SO','S','SW','W','NW']) {
        const clue=translated(scope.card(0,41));
        assert.ok(clue.startsWith('Peilung '+dir+' '),clue);
        assert.match(clue,/ (Rot|Gold|Blau) - (Rot|Gold|Blau) - (Rot|Gold|Blau)\n/);
        scope.act(0,41,1);
    }
    scope.act(0,41,-1);
    assert.match(translated(scope.card(1,42)),/Westblende/);
});

test('a German-speaking pair can run all six relays from the displayed instructions',()=>{
    const g=game(3);
    const posts=['Tanne  /  SW','Mühle  /  S','Fuchs  /  SO','Sonne  /  NO','Stern  /  N','Krähe  /  NW'];
    for(let i=0;i<6;i++) {
        const name=translated(g.card(0,50)).split('\n')[1].split(': ')[1].trim();
        const post=posts.indexOf(name)+51;
        assert.ok(post>=51,name);
        const [,inlet]=translated(g.card(1,post)).match(/Zulauf (\d)/);
        for(let n=0;n<3 && !de.tr(g.card(0,50)).includes('Leitung '+inlet);n++) g.act(0,50,-1);
        translated(g.act(0,50,1));
        const calls=translated(g.card(0,50)).match(/\b(AUF|ZU)\b/g);
        assert.match(translated(g.card(1,post)),/E   AUF     Q   ZU/);
        for(const call of calls) g.act(1,post,call==='AUF'?1:-1);
        assert.equal(g.state[50],i+1);
    }
    assert.ok(g.state[0]&16);
});

test('read all twelve exhibits, file matching pairs and rescue three cars in German',()=>{
    const g=game(4063);
    const pairs=[[/Fünf Kerben/,/fünf Zähnen/],[/90 Zoll.*55/,/35 Zollkronen/],[/Gondel III/,/Ring des Herzogs/]];
    const papers=new Set();
    for(const [car,pair] of pairs.entries()) {
        for(const [slot,match] of pair.entries()) {
            const id=61+slot;
            for(let i=0;i<6;i++) {
                const card=translated(g.card(slot,id));
                assert.match(card,/^Ohnepixel: /);
                assert.match(card,/Q   Nächster Beleg     E   Vorlegen/);
                papers.add(card.split('\n')[2]);
                g.act(slot,id,-1);
            }
            for(let i=0;i<6 && !match.test(de.tr(g.card(slot,id)));i++) g.act(slot,id,-1);
            assert.match(translated(g.card(slot,id)),match);
            translated(g.act(slot,id,1));
            if(slot===0) assert.match(translated(g.card(slot,id)),/E   Zurückziehen/);
        }
        const [east,west]=[translated(g.card(0,61)),translated(g.card(1,62))];
        assert.match(east,/Ostseil: (LOSE|STRAFF)/);
        assert.match(west,/Westseil: (LOSE|STRAFF)/);
        translated(g.act(0,61,west.includes('LOSE')?1:-1));
        assert.match(translated(g.card(1,62)),/Westbremse/);
        translated(g.act(1,62,east.includes('LOSE')?1:-1));
        assert.equal(g.state[6],car+1);
    }
    assert.equal(papers.size,12);
    assert.equal(g.state[0],4095);
    assert.match(translated(g.card(0,-2)),/Mara zählt siebenundzwanzig Stimmen/);
});
