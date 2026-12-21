import {translate} from './i18n.js';
export function createJournal(sites,targets,obstacles,choose){
  const $=s=>document.getElementById(s);
  const canvas=$('paper'),ctx=canvas.getContext('2d');
  let current=0, openGates=0;
  const xy=(e,x,y)=>{e.style.left=(50+x/1.32)+'%';e.style.top=(50-y/1.15)+'%'};
  ctx.fillStyle='#172f30';ctx.fillRect(0,0,1320,1150);
  ctx.save();ctx.translate(660,575);ctx.scale(10,-10);
  ctx.lineWidth=.13;
  for(let i=-60;i<=60;i+=5){
    ctx.strokeStyle=i%10?'#a19a7040':'#bdaa7850';
    ctx.beginPath();ctx.moveTo(i,-60);ctx.lineTo(i,60);ctx.moveTo(-66,i);ctx.lineTo(66,i);ctx.stroke();
  }
  ctx.strokeStyle='#d1ac6a83';ctx.lineWidth=.44;
  for(const [x,y,X,Y] of [[0,-48,0,42],[-54,0,54,0],[-39,-20,39,-20],[-34,20,34,20],[-32,-32,-32,32],[32,-32,32,32]]){
    ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(X,Y);ctx.stroke();
  }
  for(const {x,y,c,s,hw,hd} of obstacles){
    ctx.save();ctx.translate(x,y);ctx.rotate(Math.atan2(s,c));ctx.lineWidth=.11;
    ctx.fillStyle='#365052';ctx.strokeStyle='#c5bd935c';
    ctx.fillRect(-hw,-hd,2*hw,2*hd);ctx.strokeRect(-hw,-hd,2*hw,2*hd);ctx.restore();
  }
  ctx.restore();ctx.textAlign='center';ctx.font='24px Barlow, sans-serif';
  for (const [id,x,y,,name] of targets){
    const a=660+x*10,b=575-y*10;
    if(id<=7){ctx.fillStyle='#f9cd80';ctx.save();ctx.translate(a,b);ctx.rotate(.785);ctx.fillRect(-6,-6,12,12);ctx.restore()}
    if(id>=51 && id<=56){ctx.fillStyle='#efe4c8';ctx.fillText(name.split(' ')[0],a,b+8)}
  }
  ctx.fillStyle='#f5e6c2';ctx.font='34px Georgia';ctx.fillText('N',660,48);
  ctx.fillText('S',660,1120);ctx.fillText('W',36,586);ctx.fillText('E',1284,586);
  const players=[0,1].map(()=>{let p=document.createElement('div');p.className='person';$('persons').append(p);return p});
  const buttons=sites.map((site,i)=>{
    const make=(where,style,title)=>{
      const b=document.createElement('button');b.textContent=title;b.className=style;b.title=site.name;
      b.onclick=()=>{if(site.requires&&!(openGates&site.requires))return;choose(i);current=i;refresh(lastMask)};$(where).append(b);return b;
    };
    const pin=make('pins','pin',i+1); xy(pin,site.x,site.y);
    return [pin,make('places','',site.name)];
  });
  let lastMask=0;
  function refresh(mask){
    lastMask=mask;
    let n=0;
    buttons.forEach(([p,b],i)=>{
      const done=!!(sites[i].bit&mask),locked=!!(sites[i].requires&&!(openGates&sites[i].requires));
      if(done) n++;
      for(const node of [b,p]){node.classList.toggle('active',i===current);node.classList.toggle('done',done);node.classList.toggle('locked',locked);node.disabled=locked}
      b.textContent=(locked?'🔒':done?'✓':i+1)+'   '+sites[i].name;
    });
    $('summary').textContent=translate(n+' of 12 complete');
    const t=sites[current],won=mask&t.bit;
    $('record').textContent=t.name+(won?' · Evidence':'');
    $('entry').textContent=t.requires&&!(openGates&t.requires)?'This district is sealed. Restore the earlier chapters to open its gates.':won?t.evidence:t.mission;
  }
  function update(people,who,together,mask,gates){
    if(gates!==undefined&&gates!==openGates){openGates=gates;refresh(lastMask)}
    if(mask!==undefined && lastMask!==mask)refresh(mask);
    const overlap=together&&Math.hypot(people[0].x-people[1].x,people[0].y-people[1].y)<13;
    people.forEach((p,i)=>{
      const el=players[i];el.hidden=i!==who&&!together;
      xy(el,p.x,p.y);
      el.style.transform=overlap?(i===who?'translate(-50%,-120%)':'translate(-50%,35%)'):'translate(-50%,-50%)';
      el.style.color=i?'#8feede':'#ffc070';
      el.textContent=i===who?'▲ You':i?'● Frost':'● Ember';
    });
  }
  return {open(mask,selected,who,gates=0){
    openGates=gates;
    current=selected;refresh(mask);$('atlas').hidden=false;
    $('mapRole').textContent=who?'You are Frost':'You are Ember';
  },update};
}
