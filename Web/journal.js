import {tr} from './locale.js';

// All contours use the same east/north metre coordinates as the walkable town.
// The ledger reveals a ward only after its actual gate changes state.
const districts=[
  [0,[[-65,-122],[65,-122],[65,-58],[-65,-58]]],
  [1,[[-65,-58],[65,-58],[65,12],[16,12],[16,19],[-16,19],[-16,12],[-65,12]]],
  [2,[[-115,-32],[-65,-32],[-65,32],[-115,32]]],
  [4,[[65,-32],[115,-32],[115,32],[65,32]]],
  [8,[[-65,12],[-16,12],[-16,19],[16,19],[16,12],[65,12],[65,58],[11.35,58],
      [11.35,31],[-11.35,31],[-11.35,58],[-65,58]]],
  [16,[[-11.35,31],[11.35,31],[11.35,58],[-11.35,58]]]
];
const gates=[[0,-58,1,0],[-65,0,2,1],[65,0,4,1],[-32,12,8,0],[0,19,8,0],[32,12,8,0],[0,31,16,0]];
const roads=[
  [0,-120,0,47,6.4],[-58,-90,58,-90,5.5],[-57,-75,57,-75,3.7],
  [-54,-36,54,-36,3.8],[-59,-20,59,-20,4],[-115,0,115,0,5],
  [-58,20,58,20,4.6],[-43,37,43,37,3.6]
];
for(const s of [-1,1]){
  roads.push([32*s,-116,32*s,43,4.6],[6*s,-103,30*s,-90,3.6],[14*s,10,32*s,20,3.4],
    [78*s,-29,78*s,29,4.2],[109*s,-30,109*s,30,4.2]);
}

export function createJournal(logic,targets,obstacles,choose){
  const sites=logic.sites,$=id=>document.getElementById(id);
  const paper=$('paper'),ctx=paper.getContext('2d');
  const W=2400,H=1900;
  paper.width=W; paper.height=H;
  let current=0,lastMask=-1,lastGates=-1,lastLang='',projection;
  const access=bit=>!bit || !!(logic.state[216]&bit);
  const screen=(x,y)=>[W/2+(x-projection.x)*projection.k,H/2-(y-projection.y)*projection.k];
  function position(el,x,y){
    const [a,b]=screen(x,y);
    el.style.left=a*100/W+'%'; el.style.top=b*100/H+'%';
  }
  function chart(){
    const seen=districts.filter(([bit])=>access(bit));
    const verts=seen.flatMap(([,p])=>p);
    const xs=verts.map(v=>v[0]),ys=verts.map(v=>v[1]);
    const l=Math.min(...xs),r=Math.max(...xs),b=Math.min(...ys),t=Math.max(...ys);
    projection={x:(l+r)/2,y:(t+b)/2,k:Math.min((W-176)/(r-l),(H-178)/(t-b))};
    const k=projection.k;
    const line=(x,y,X,Y,w,color)=>{
      ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(X,Y);
      ctx.lineWidth=w;ctx.strokeStyle=color;ctx.stroke();
    };
    const disc=(x,y,r,col,stroke,width=1)=>{
      ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);
      if(col){ctx.fillStyle=col;ctx.fill()}
      if(stroke){ctx.lineWidth=width;ctx.strokeStyle=stroke;ctx.stroke()}
    };
    // Engraved waves, double gilt border and a hand-drawn compass card.
    const field=ctx.createRadialGradient(W*.42,H*.36,40,W*.5,H*.56,1510);
    field.addColorStop(0,'#315456');field.addColorStop(1,'#0b242d');
    ctx.fillStyle=field;ctx.fillRect(0,0,W,H);
    for(let y=45;y<H;y+=36){
      ctx.beginPath();
      for(let x=0;x<W+12;x+=8)ctx.lineTo(x,y+5*Math.sin(x*.025+y*.05)+4*Math.cos(x*.011-y*.08));
      ctx.strokeStyle='#a3c4ae14';ctx.lineWidth=2;ctx.stroke();
    }
    ctx.strokeStyle='#d1b47d88';ctx.lineWidth=3;ctx.strokeRect(15,15,W-30,H-30);
    ctx.lineWidth=1;ctx.strokeRect(26,26,W-52,H-52);
    ctx.save();ctx.translate(W*.5-projection.x*k,H*.5+projection.y*k);ctx.scale(k,-k);
    const outline=new Path2D();
    for(const [,points] of seen){
      points.forEach(([x,y],i)=>i?outline.lineTo(x,y):outline.moveTo(x,y));
      outline.closePath();
    }
    ctx.strokeStyle='#061b20';ctx.lineWidth=22/k;ctx.stroke(outline);
    ctx.strokeStyle='#d7ba80';ctx.lineWidth=10/k;ctx.stroke(outline);
    ctx.fillStyle='#bca77d';ctx.fill(outline);
    ctx.clip(outline);
    for(let x=-120;x<=120;x+=10)line(x,-124,x,60,.1,'#795b4144');
    for(let y=-120;y<=60;y+=10)line(-116,y,116,y,.1,'#795b4144');
    for(const [x,y,X,Y,w] of roads)line(x,y,X,Y,w,'#e0cc9e');
    for(const [x,y,X,Y] of roads)line(x,y,X,Y,.11,'#9277548c');
    for(const site of sites){
      if(!access(site.requires))continue;
      disc(site.x,site.y,7.88,'#ddc79e','#ae885d',.28);
      disc(site.x,site.y,7.21,null,'#a98b61',.13);
    }
    for(const side of [-1,1]){
      for(const z of [-1,1])line(side*81.6,z*9.78,side*105.1,z*9.78,2.8,'#32797b');
      for(const [x,y] of [[19.82,0],[20.3,-89],[50,-1]])disc(x*side,y,2.07,'#498d88','#806748',.37);
    }
    for(const {x,y,c,s,hw,hd,gate} of obstacles){
      if(gate||hw*hd<.068)continue;
      ctx.save();ctx.translate(x,y);ctx.rotate(Math.atan2(s,c));
      ctx.fillStyle='#543d3280';ctx.fillRect(-hw+.35,-hd-.55,2*hw,2*hd);
      ctx.fillStyle=hw*hd>11?'#a5654b':'#70644d';ctx.strokeStyle='#604832';
      ctx.lineWidth=.156;ctx.fillRect(-hw,-hd,2*hw,2*hd);ctx.strokeRect(-hw,-hd,2*hw,2*hd);
      if(Math.min(hw,hd)>1.94){
        ctx.fillStyle='#e2b07e80';ctx.beginPath();ctx.moveTo(-hw,hd);ctx.lineTo(hw,hd);
        ctx.lineTo(hw*.48,0);ctx.lineTo(-hw*.48,0);ctx.closePath();ctx.fill();
        line(-hw*.48,0,hw*.48,0,.19,'#643c2d');
      }
      ctx.restore();
    }
    ctx.restore();
    // Only mark locks whose near side has been visited.
    for(const [x,y,bit,vertical] of gates){
      if(access(bit)||!access(bit===1?0:bit===16?8:1))continue;
      const [a,b]=screen(x,y);
      ctx.save();ctx.translate(a,b);ctx.rotate(vertical?Math.PI/2:0);
      line(-4*k,0,4*k,0,13,'#8c3c26');ctx.restore();
      disc(a,b,31,'#602f25','#f4cb83',4);
      ctx.strokeStyle='#f9dd99';ctx.lineWidth=6;ctx.beginPath();
      ctx.arc(a,b-4,10,Math.PI,2*Math.PI);ctx.stroke();
      ctx.fillStyle='#f9dd99';ctx.fillRect(a-15,b-5,30,20);
    }
    for(const [id,x,y] of targets){
      if(id>7||!access(logic.targetGate(id)))continue;
      const [a,b]=screen(x,y);
      ctx.save();ctx.translate(a,b);ctx.rotate(Math.PI/4);
      ctx.fillStyle='#182e31';ctx.fillRect(-23,-23,46,46);
      ctx.fillStyle='#ffd180';ctx.fillRect(-14,-14,28,28);ctx.restore();
    }
    if(seen.length===1){
      ctx.save();ctx.fillStyle='#f1d7a8';ctx.font='62px Georgia';ctx.textAlign='center';
      ctx.fillText('V E S P E R A',W/2,237);
      for(const side of [-1,1]){
        line(W/2+side*295,216,W/2+side*547,216,3,'#b69a68');
        disc(W/2+side*280,216,7,'#efd8ab');
      }
      ctx.restore();
    }
    // The eastern workshop occupies the upper-right corner once revealed.
    const east=access(4);
    ctx.save();ctx.translate(W-((east&&!access(8))?127:219),east?H-247:208);
    const scale=east&&!access(8) ? .51 : .88;
    ctx.scale(scale,scale);
    disc(0,0,136,'#10282de8','#b69a68',3);disc(0,0,110,null,'#d3b67788',2);
    for(let i=0;i<8;i++){
      const radius=i%2?55:103;
      for(const side of [-1,1]){
        ctx.beginPath();ctx.moveTo(0,-radius);ctx.lineTo(side*18,0);ctx.lineTo(0,20);
        ctx.fillStyle=side===1?'#805938':'#f2cc85';ctx.fill();
      }
      ctx.rotate(Math.PI/4);
    }
    disc(0,0,12,'#ffdf9f','#1c3536',4);
    ctx.fillStyle='#efd8ab';ctx.font='bold 40px Georgia';ctx.textAlign='center';ctx.textBaseline='middle';
    for(const [label,x,y] of [['N',0,-159],[tr('East')==='Osten'?'O':'E',159,0],['S',0,159],['W',-159,0]])ctx.fillText(label,x,y);
    ctx.restore();
  }
  const dots=[0,1].map((i)=>{
    const dot=document.createElement('span');dot.hidden=true;
    dot.style.cssText='position:absolute;width:9px;height:9px;border-radius:50%;border:1px solid #112a2e;transform:translate(-50%,-50%);background:'+(i?'#8feede':'#ffc070');
    $('persons').append(dot);return dot;
  });
  const players=[0,1].map(()=>{
    const p=document.createElement('div');p.className='person';p.hidden=true;
    p.style.cssText='padding:.16em .39em;background:#10252aea;border-radius:3px;font-size:clamp(10px,1vw,14px)';
    $('persons').append(p);return p;
  });
  const buttons=sites.map((site,i)=>{
    function make(where,style){
      const b=document.createElement('button');b.hidden=true;b.className=style;
      b.onclick=()=>{if(!access(site.requires))return;current=i;choose(i);refresh(lastMask)};
      $(where).append(b);return b;
    }
    const pin=make('pins','pin');
    pin.style.cssText='border-radius:50%;border:1px solid #f6d39a;padding:0;font-size:clamp(11px,1.25vw,17px)';
    return [pin,make('places','')];
  });
  function refresh(mask){
    const flags=logic.state[216],lang=document.documentElement.lang;
    if(flags!==lastGates||lang!==lastLang)chart();
    lastMask=mask;lastGates=flags;lastLang=lang;
    const shown=sites.map((s,i)=>i).filter(i=>access(sites[i].requires))
      .sort((a,b)=>sites[a].requires-sites[b].requires||a-b);
    if(!shown.includes(current)){
      current=shown.find(i=>!(sites[i].bit&mask))??shown[0];
      choose(current);
    }
    const doneCount=shown.filter(i=>mask&sites[i].bit).length;
    buttons.forEach(([pin,b],i)=>{
      const site=sites[i],n=shown.indexOf(i)+1,done=!!(site.bit&mask);
      for(const el of [pin,b]){
        el.hidden=!n;el.disabled=!n;
        el.classList.toggle('active',i===current);el.classList.toggle('done',done);
        el.setAttribute('aria-pressed',String(i===current));
        el.title=n?tr(site.name):'';
        el.textContent='';
      }
      if(!n){pin.removeAttribute('aria-label');return}
      position(pin,site.x,site.y);pin.textContent=n;pin.setAttribute('aria-label',tr(site.name));
      b.style.order=n;b.textContent=n+'  '+tr(site.name)+(done?' ✓':'');
    });
    $('summary').textContent=doneCount+' / '+shown.length+'  ·  '+tr('Complete');
    const site=sites[current],done=!!(mask&site.bit);
    $('record').textContent=tr(site.name)+(done?' · '+tr('Evidence'):'');
    $('entry').textContent=tr(done?site.evidence:site.mission);
    $('chapter').textContent=['','I','II','III','IV','V','VI'][logic.chapter()]+' · '+tr(logic.chapterName());
    $('story').textContent=tr(logic.story());
  }
  function update(people,who,together,mask=logic.state[0],selected=current){
    if(mask!==lastMask)current=selected;
    if(mask!==lastMask||lastGates!==logic.state[216]||lastLang!==document.documentElement.lang)refresh(mask);
    const overlap=together&&people[0]&&people[1]&&Math.hypot(people[0].x-people[1].x,people[0].y-people[1].y)*projection.k<186;
    players.forEach((el,i)=>{
      const p=people[i];dots[i].hidden=el.hidden=!p||(i!==who&&!together);if(el.hidden)return;
      position(el,p.x,p.y);position(dots[i],p.x,p.y);
      const up=overlap?i===who:p.y<-106;
      el.style.transform='translate(-50%,'+(up?'-133%':'30%')+')';
      el.style.color=i?'#8feede':'#ffc070';
      const label=i===who?'▲ '+tr('You'):'● '+tr(i?'Frost':'Ember');
      if(el.textContent!==label)el.textContent=label;
    });
  }
  return {open(mask,selected,who){
    current=selected;refresh(mask);$('atlas').hidden=false;
    $('mapRole').textContent=tr(who?'You are Frost':'You are Ember');
  },update};
}
