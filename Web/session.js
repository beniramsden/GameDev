import {aim} from './space.js';
import {connect} from './net.js';
const avatar = slot=>({x:slot?1:-1,y:-110,z:0,yaw:Math.PI/2,pitch:.075,slot,moving:false,action:0});
const pose=p=>[p.x,p.y,p.yaw,p.pitch,Number(p.moving),p.action];
const idFor='frostwake.save.v2';
function valid(words,size){
  return Array.isArray(words)&&words.length===size&&words.every(v=>v===(v|0))&&
    words[0]>=0 && words[0]<=4095 && words[1]>=0 && words[1]<=150;
}
export function readSave(size,check=()=>true){
  try{
    const s=JSON.parse(localStorage.getItem(idFor));
    if(valid(s,size)&&check(s[0],s[6])&&s[0]&&!(s[0]&32))return s;
  }catch{}
  return null;
}
function unpack(p,a){
  if(!Array.isArray(a)||a.length!==6||!a.every(Number.isFinite)||Math.abs(a[0])>115||a[1]<-122||a[1]>58) return false;
  Object.assign(p,{x:a[0],y:a[1],yaw:a[2]%(2*Math.PI),pitch:Math.max(-1.5,Math.min(1.5,a[3])),moving:a[4]===1,action:Math.max(0,Math.min(1,a[5]))});
  return true;
}
export function startSession({logic,space,targets,mode,code,save,onStatus,report,noise}){
  const solo=mode==='practice',host=!code;
  const {state}=logic,people=[avatar(0),avatar(1)];
  let who=+!host,connected=solo,net,clock=0,nextPose=0,age=0,saved=0,savedCars=0,closed=false,warningSent=false;
  let budget=.6,lastPose=performance.now(),lastAct=-1000,signal=null;
  const now=()=>performance.now()/1000;
  const msg=(...fields)=>net?.send(fields);
  function place(){logic.place(people[0].x,people[0].y,people[1].x,people[1].y)}
  function snap(){
    space.setGates(state[216]);
    if(host&&connected&&!solo) msg('world',Array.from(state),pose(people[0]));
  }
  function checkpoint(){
    if(!host||solo||!state[0]||(saved===state[0]&&savedCars===state[6]))return;
    try{
      if(state[0]&32)localStorage.removeItem(idFor);
      else localStorage.setItem(idFor,JSON.stringify(Array.from(state)));
      saved=state[0];savedCars=state[6];
    }catch{
      if(!warningSent) report('This browser blocked local saves. Keep your room open to preserve the run.');
      warningSent=true;
    }
  }
  function apply(slot,id,dir){
    if(aim(people[slot],targets)?.[0]!==id||Math.abs(dir)!==1)return;
    if(!connected&&id>7){report('Waiting for your partner to join.');return}
    place();
    const note=logic.act(slot,id,dir);
    people[slot].action=1;
    noise.action(id,dir);
    if(slot===who){if(note)report(note)}
    else if(note&&!solo)msg('feedback',note);
    snap();checkpoint();
  }
  function status(key,message){
    if(closed)return;
    connected=key==='connected';
    if(key==='disconnected'&&host){logic.leave(1);people[1]=avatar(1)}
    if(connected){budget=.6;lastPose=performance.now();snap()}
    onStatus(key,message);
  }
  function receive(packet){
    if(!connected||!Array.isArray(packet))return;
    const [kind,a,b,c]=packet;
    if(kind==='mark'&&Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a)<119&&b>-126&&b<62){
      signal={x:a,y:b,until:now()+10}; report('Your partner marked a location.');return;
    }
    if(host){
      if(kind!=='pose'&&kind!=='act')return;
      const proposed={};if(!unpack(proposed,a))return;
      const p=people[1],t=performance.now();
      budget=Math.min(3,budget+(t-lastPose)*.007);lastPose=t;
      const dx=proposed.x-p.x,dy=proposed.y-p.y,d=Math.hypot(dx,dy),test={...p};
      if(d>budget+.01){msg('fix',pose(p));return}
      space.move(test,dx,dy);
      if(!space.clear(proposed.x,proposed.y)||Math.hypot(test.x-proposed.x,test.y-proposed.y)>.12){
        msg('fix',pose(p));return;
      }
      budget=Math.max(0,budget-d);
      Object.assign(p,proposed);
      if(kind==='act'&&t-lastAct>48&&Number.isInteger(b)&&(c===1||c===-1)){lastAct=t;apply(1,b,c)}
    }else if(kind==='world'&&valid(a,state.length)&&unpack(people[0],b)){
      if(!logic.validProgress(a[0],a[6]))return;
      state.set(a);logic.refresh();space.setGates(state[216]);
    }else if(kind==='fix'){unpack(people[1],a)}
    else if(kind==='feedback'&&typeof a==='string'){report(a.slice(0,271))}
  }
  logic.start(crypto.getRandomValues(new Uint32Array(1))[0]&0x7fffffff);
  if(valid(save,state.length)&&logic.validProgress(save[0],save[6])){
    state.set(save);logic.leave(0);logic.leave(1);saved=state[0];savedCars=state[6];
  }
  logic.refresh();space.setGates(state[216]);
  if(solo)queueMicrotask(()=>status('connected','Switch wardens with V.'));
  else net=connect({mode,code,onStatus:status,onMessage:receive});
  return {
    host,solo,people,mode,
    get signal(){return signal?.until>now()?signal:null},
    get code(){return net?.code||''},
    get ready(){return connected},
    get who(){return who},get me(){return people[who]},get other(){return people[1-who]},
    use(dir){
      const id=aim(people[who],targets)?.[0];
      if(!id)return report('Move closer and face a person or mechanism.',1.8);
      if(host)apply(who,id,dir);
      else if(connected){people[1].action=1;noise.action(id,dir);msg('act',pose(people[1]),id,dir)}
    },
    switch(){if(solo){people[who].moving=false;who=1-who;report(who?'Frost takes the watch.':'Ember takes the watch.',1.5)}},
    ping(){
      const p=people[who],x=p.x+Math.cos(p.yaw)*3,y=p.y+Math.sin(p.yaw)*3;
      signal={x,y,until:now()+10};msg('mark',x,y);report('Location marked.',1.5);
    },
    advance(dt){
      age+=dt;
      for(const p of people)p.action=Math.max(0,p.action-dt*2);
      if(!connected&&!(host&&(state[0]&32)))return;
      if(host){
        clock+=dt;
        if(clock>=.1){
          place();
          while(clock>=.1){clock-=.1;logic.tick()}
          snap();checkpoint();
        }
      }else if(age>=nextPose){msg('pose',pose(people[1]));nextPose=age+.045}
    },
    close(){closed=true;checkpoint();net?.close()}
  };
}
