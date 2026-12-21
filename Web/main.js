import {Vector3} from 'three';
import {initLanguage,translate} from './i18n.js';
import {createView} from './view.js';
import {createSound} from './music.js';
import {createSpace,aim} from './space.js';
import {campaign} from './logic.js';
import {createJournal} from './journal.js';
import {startSession,readSave} from './session.js';
import binary from './rules.wasm';
import world from '../Content/Data/World.json';
import meshes from '../Content/Data/Meshes.json';
import targets from '../Content/Data/Targets.json';

const $=id=>document.getElementById(id);
const show=(id,on=true)=>{$(id).hidden=!on};
const text=(id,t)=>{t=translate(t);if($(id).textContent!==t)$(id).textContent=t};
const click=(id,fn)=>$(id).onclick=fn;
initLanguage();
const canvas=$('game'),logic=campaign(binary),{sites,state}=logic,space=createSpace(world);
const noise=createSound(),keys=new Set();
logic.start(42);
let selected=0,seenChapter=0,view,session,phase='home',paused=false,mute=false,warning=0,
    lastBits=0,serial=0,ended=false,bob=0,drag=false,screenTime=0;
const now=()=>performance.now()/1000;
const journal=createJournal(sites,targets,space.obstacles,n=>{selected=n});
const dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
const placeNames=['E','NE','N','NW','W','SW','S','SE'];
const direction=a=>placeNames[(Math.round(a*4/Math.PI)%8+8)%8];
const statusLabels={online:'Online',relay:'LAN / VPN',local:'Two tabs'};
function report(message,seconds=4){
  if(!message)return;
  text('report',message);warning=now()+seconds;show('report');
}
function ui(mode){
  keys.clear();drag=false;
  phase=mode;
  for(const s of ['home','busy','codeform'])show(s,mode===s);
  show('overlay',mode==='dialog');
  show('atlas',mode==='atlas');
  show('hud',mode==='game');
  document.body.classList.toggle('play',!!session&&(phase==='game'||phase==='dialog'||phase==='atlas'));
  if(mode!=='game'&&document.pointerLockElement)document.exitPointerLock();
  if(mode==='home'){
    text('error','');show('resume',!!readSave(state.length));$('host').disabled=!view;
  }
}
function leave(note=''){
  session?.close();session=null;lastBits=0;serial=0;ended=false;paused=false;otherView=null;
  ui('home');text('error',note);
}
function start(mode,code='',save=null){
  noise.unlock();ui('busy');text('progress','Opening the watch…');text('error','');
  selected=0;seenChapter=0;screenTime=0;lastBits=save?.[0]||0;
  if(save)selected=Math.max(0,sites.findIndex(d=>!(lastBits&d.bit)));
  show('invite',!code&&mode!=='practice');
  session=startSession({logic,mode,space,targets,code,save,noise,report,onStatus(key,message){
    if(key==='error')return leave(message);
    if(key==='connecting'){text('progress',message);return}
    if(!session)return;
    if(phase==='busy')ui('game');
    if(key==='waiting')report('Share '+session.code+' with your friend. They should choose '+statusLabels[mode]+' and Join a friend.',9);
    else if(key==='connected')report(mode==='practice'?'Practice · Press V to switch wardens. Both stay where you leave them.':message,5);
    else report(message);
  }});
}
async function copyInvite(){
  if(!session?.host||session.solo)return;
  const {code,mode}=session;
  const link=mode==='online'&&location.protocol==='https:'?location.origin+location.pathname+'#join='+code:code;
  let message;
  try{
    await navigator.clipboard.writeText(link);
    message=link===code?'Copied the room code':'Copied a link for your friend';
  }catch{ message='Share code '+code; }
  if(phase==='dialog')text('copyInvite',message);
  else report(message,3);
}
click('copyInvite',copyInvite);
function dialog(help=false,ending=false){
  paused=!!session;ui('dialog');
  text('eyebrow',ending?'The last crossing':help?'Watch handbook':'Frostwake');
  text('topic',ending?'Twenty-seven voices':help?'Two wardens':'Expedition menu');
  $('guideText').innerHTML='';
  const para=t=>{const p=document.createElement('p');p.textContent=t;$('guideText').append(p)};
  if(ending){para(logic.card(0,-2));para(sites[11].evidence)}
  else{
    if(session)para(session.solo?'Practice · V switches between the two wardens.':'Room '+session.code+' · '+statusLabels[session.mode]+'. Timers keep running while this menu is open.');
    if(help)para('Both choose Online. One hosts and shares the six-character code. The other chooses Join a friend. Keep Discord open for voice. Direct connections may reveal your IP address to your friend.');
    para('Talk to Steward Mara by the market entrance. Restore Southgate first; each chapter opens another part of the city. Follow the evidence against Duke Ohnepixel. Compare what each warden sees.');
    para(logic.story());
    $('guideText').insertAdjacentHTML('beforeend','<dl><dt>W A S D</dt><dd>Move · Shift to walk</dd><dt>Mouse / arrows</dt><dd>Look · click to capture</dd><dt>E / Q</dt><dd>Use / alternate</dd><dt>F</dt><dd>Mark a spot</dd><dt>M / Tab</dt><dd>Map and evidence</dd><dt>Esc</dt><dd>Release mouse / menu</dd></dl>');
    if(help)para('For a local test choose Two tabs in both windows. LAN / VPN requires the included relay. Practice lets you control both players with V.');
    if(session?.host&&!session.solo)para('Repairs save automatically in this browser. A new expedition replaces the previous save at the first completed repair.');
  }
  show('settings',!ending);show('quit',!!session);
  show('copyInvite',!!session?.host&&!session.solo&&!ending);
  text('copyInvite','Copy invitation');text('backToGame',ending?'Explore Vespera':session?'Return to town':'Close guide');
  text('quit',session?.host&&!session.solo?'End for both wardens':'Leave expedition');
}
function back(){
  paused=false;ui(session?'game':'home');
}
function map(){
  if(phase==='atlas')return back();
  ui('atlas');journal.open(state[0],selected,session.who,state[216]);
  journal.update(session.people,session.who,session.ready,state[0],state[216]);
}
click('host',()=>start($('mode').value));click('practice',()=>start('practice'));
click('resume',()=>start($('mode').value,'',readSave(state.length)));
click('guide',()=>dialog(true));click('closeMap',back);click('backToGame',back);
click('quit',()=>leave());click('join',()=>{ui('codeform');$('code').value='';$('code').focus()});
click('sound',()=>{mute=!mute;noise.unlock();noise.mute(mute);text('sound',mute?'Sound off':'Sound on')});
$('codeform').onsubmit=e=>{
  e.preventDefault();const code=$('code').value.replace(/[\s-]/g,'').toUpperCase();
  if(code.length!==6)return text('error','Enter the six characters your friend sees.');
  start($('mode').value,code);
};
document.querySelectorAll('.back').forEach(b=>b.onclick=()=>leave());
if(location.protocol==='file:'||location.hostname.endsWith('.github.io'))$('mode').querySelector('[value=relay]').disabled=true;
addEventListener('keydown',e=>{
  const k=e.code;
  if(k==='Escape'){
    if(e.repeat)return;
    if(phase==='dialog'||phase==='atlas')back();
    else if(phase==='game')dialog();
    else if(phase!=='home')leave();
    return;
  }
  if(!session||!['game','atlas'].includes(phase))return;
  if(k==='KeyM'||k==='Tab'){e.preventDefault();if(!e.repeat)map();return}
  if(phase!=='game'||e.ctrlKey||e.metaKey||e.altKey)return;
  keys.add(k);if(e.repeat)return;
  if(k==='KeyE')session.use(1);
  if(k==='KeyQ')session.use(-1);
  if(k==='KeyF')session.ping();
  if(k==='KeyV')session.switch();
  if(k==='KeyC')copyInvite();
  if(k==='KeyP')dialog();
});
addEventListener('keyup',e=>keys.delete(e.code));
addEventListener('blur',()=>{keys.clear();drag=false});
addEventListener('resize',()=>view?.resize());
canvas.addEventListener('mousedown',e=>{
  if(phase!=='game')return;
  noise.unlock();
  if(document.pointerLockElement===canvas)session.use(e.button===2?-1:1);
  else{drag=true;try{canvas.requestPointerLock()?.catch(()=>{})}catch{}}
});
addEventListener('mouseup',()=>drag=false);
canvas.oncontextmenu=e=>e.preventDefault();
function turn(x,y){
  const p=session.me;
  p.yaw=(p.yaw-x)%(Math.PI*2);
  p.pitch=Math.max(-1.43,Math.min(1.41,p.pitch-y));
}
addEventListener('mousemove',e=>{
  if(phase==='game'&&(document.pointerLockElement===canvas||drag)){
    const s=Number($('sensitivity').value)*.0002;
    turn(e.movementX*s,e.movementY*s);
  }
});
const down=k=>+keys.has(k);
function move(dt){
  const p=session.me;
  if(phase!=='game'){p.moving=false;return}
  turn((down('ArrowRight')-down('ArrowLeft'))*dt*2,(down('ArrowDown')-down('ArrowUp'))*dt*1.55);
  const a=down('KeyW')-down('KeyS'),b=down('KeyD')-down('KeyA');
  const length=Math.hypot(a,b);p.moving=false;
  if(!length)return;
  const speed=(down('ShiftLeft')||down('ShiftRight')?2.1:6)*dt/length;
  const c=Math.cos(p.yaw),s=Math.sin(p.yaw),x=p.x,y=p.y;
  space.move(p,(a*c+b*s)*speed,(a*s-b*c)*speed);
  p.moving=Math.hypot(x-p.x,y-p.y)>.0001;
  if(p.moving)bob+=dt*length*speed/Math.max(dt,.001)*1.5;
}
const mark=(cls='')=>{
  const el=document.createElement('div');el.className='tag '+cls;$('markers').append(el);
  return (x,y,z,label,enabled=true)=>{
    const v=new Vector3(x,y,z).project(view.camera);
    el.hidden=!enabled||v.z>1||v.z<0||Math.abs(v.x)>.98||Math.abs(v.y)>.92;
    if(el.hidden)return;
    el.style.left=(v.x+1)*50+'%';el.style.top=(1-v.y)*50+'%';
    if(el.textContent!==label)el.textContent=label;
  };
};
const partnerMark=mark('other'),track=mark(),ping=mark('other');
const hints=targets.map(()=>mark());
function hud(t){
  const {me,ready,who,other,signal,solo}=session,mask=state[0],site=sites[selected];
  const complete=sites.reduce((n,d)=>n+!!(mask&d.bit),0);
  const chapter=logic.chapter(), chapterTitle=logic.chapterName(chapter);
  const open=state[216];
  if(chapter!==seenChapter){
    seenChapter=chapter;
    if(screenTime>0)report('Chapter '+chapter+' · '+chapterTitle+'\n'+logic.story(chapter),12);
  }
  if(!(mask&sites[selected].bit)&&sites[selected].requires&&!(open&sites[selected].requires)){
    const next=sites.findIndex(d=>!(mask&d.bit)&&(!d.requires||(open&d.requires)));
    if(next>=0)selected=next;
  }
  text('identity',(who?'Frost':'Ember')+' · Chapter '+Math.min(chapter,5)+' · '+complete+' / 12');
  text('goal',mask&32?'The crossing is safe':complete===11?'Take the twin brakes':me.y< -32&&!mask?'Speak to Steward Mara':chapterTitle+' · '+sites[selected].name+' · '+Math.round(dist(me,sites[selected]))+' m');
  text('room',solo?'V   ·   Switch wardens':(ready?'Together':'Waiting')+'   ·   '+session.code);
  text('hint',document.pointerLockElement?'':screenTime<18?'Click to look around · WASD to move':'Click to look · P for menu');
  text('bearing',direction(me.yaw));
  text('course',mask&32?'':direction(Math.atan2(sites[selected].y-me.y,sites[selected].x-me.x))+' · '+sites[selected].name);
  partnerMark(other.x,other.y,2.15,(who?'Ember':'Frost')+' · '+Math.round(dist(me,other))+' m',ready&&dist(me,other)>1.7);
  track(sites[selected].x,sites[selected].y,4.2,sites[selected].name,dist(me,sites[selected])>11);
  ping(signal?.x||0,signal?.y||0,1.6,'Signal',!!signal);
  const target=aim(me,targets);
  targets.forEach(([id,x,y,z,title],i)=>{
    const d=Math.hypot(me.x-x,me.y-y);
    hints[i](x,y,Math.max(1.25,z+.64),title,d<(id<8?10:5)&&d>1&&id!==target?.[0]);
  });
  $('hud').classList.toggle('aim',!!target);
  let body=logic.card(who,target?.[0]||-3),title=target?.[4]||sites.find(d=>dist(me,d)<8)?.name||'The watch';
  if(!body&&!mask&&screenTime<18){
    title='The watch begins';
    body='Find Mara by the market. Face people or tools to inspect them.\nM   Choose a destination     E / Q   Interact';
  }
  if(mask&32&&state[1]<150){title='The crossing';body='Look north. The cars are coming home.'}
  show('prompt',!!body);text('station',title);text('lines',body);
  show('report',warning>t);
}
let last=now(),nextDraw=0,otherView=null;
// A background tab stops receiving animation frames in most browsers.
// Keep authority and snapshots alive when the host opens Discord.
setInterval(()=>{
  if(session?.host&&!session.solo&&document.hidden){
    const t=now();
    session.me.moving=false;
    session.advance(Math.min(1,t-last));
    last=t;
  }
},100);

function frame(){
  const time=now(),dt=Math.min(.25,Math.max(0,time-last));last=time;
  if(session){
    move(Math.min(dt,.1));
    if(!(paused&&session.solo))session.advance(dt);
    const {who,people,ready,me,other}=session;
    if(phase==='atlas')journal.update(people,who,ready,state[0],state[216]);
    if(phase==='game')screenTime+=dt;
    if(ready){
      if(state[4]!==serial&&state[3]>=21&&state[3]<=24)noise.bell(state[3]);
      serial=state[4];
      if(state[0]!==lastBits){
        for(const d of sites)if((state[0]&d.bit)&&!(lastBits&d.bit)){
          noise.complete(d.bit);report(d.name+'  ·  Complete\n'+d.evidence,8);
        }
        if(state[0]&sites[selected].bit) selected=Math.max(0,sites.findIndex(d=>!(state[0]&d.bit)));
        lastBits=state[0];
      }
      if(!ended&&state[1]>=150&&phase==='game'){ended=true;dialog(false,true)}
    }
    const near=sites.find(d=>dist(me,d)<8);
    noise.tick(time,dt,me.moving,near?.bit||0,state[0]);
    if(ready){
      if(!otherView||otherView.slot!==other.slot||dist(otherView,other)>4)otherView={...other};
      const a=1-Math.exp(-22*dt);
      otherView.x+=(other.x-otherView.x)*a;otherView.y+=(other.y-otherView.y)*a;
      otherView.yaw+=Math.atan2(Math.sin(other.yaw-otherView.yaw),Math.cos(other.yaw-otherView.yaw))*a;
      otherView.action=other.action;otherView.moving=other.moving;otherView.pitch=other.pitch;
    }else otherView=null;
    if(phase==='game'){
      view.render({...me,z:1.62+(me.moving?.024*Math.sin(2*bob):0)},otherView,state,time,dt);
      hud(time);
    }
  }else if(time>=nextDraw){
    nextDraw=time+1/24;
    view.render({x:21+Math.sin(time*.04)*.9,y:-17,z:15,yaw:2.22,pitch:-.019},null,state,time,dt);
  }
  requestAnimationFrame(frame);
}
try{
  view=createView(canvas,world,meshes);frame();show('loading',false);ui('home');
  const invite=location.hash.match(/^#join=([A-HJ-NP-Z2-9]{6})$/i);
  if(invite){
    $('mode').value='online';ui('codeform');$('code').value=invite[1].toUpperCase();
    if(location.protocol==='https:')history.replaceState(null,'',location.pathname+location.search);
  }
}catch(err){
  console.error(err);$('loading').textContent='Could not start the 3D view. Enable WebGL 2 and hardware acceleration in a current desktop browser.';
}
