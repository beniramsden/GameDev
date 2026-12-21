// Each edge links two reachable districts. If an area has three entrances,
// aim at the one with the shortest trip through it to the selected site.
export const entrances=[
  [0,1,0,-58,'Southgate'],[1,2,-65,0,'West lock'],[1,4,65,0,'East lock'],
  [1,8,-32,12,'The High Ward'],[1,8,0,19,'The High Ward'],[1,8,32,12,'The High Ward'],
  [8,16,0,31,'The Last Crossing']
].map(([from,to,x,y,name])=>({from,to,x,y,name}));
function region({x,y}){
  if(y < -58)return 0;
  if(x < -65)return 2;
  if(x > 65)return 4;
  if(y>=31&&Math.abs(x)<11.35)return 16;
  if(y>=(Math.abs(x)<16?19:12))return 8;
  return 1;
}
const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
export function waypoint(me,site,flags){
  const from=region(me), to=site.requires;
  if(from===to)return site;
  const queue=[{id:to}],seen=new Set([to]);
  for(const {id} of queue){
    for(const gate of entrances){
      if(!(flags&gate.to)||(id!==gate.from&&id!==gate.to))continue;
      const next=id===gate.from?gate.to:gate.from;
      if(next===from){
        const options=entrances.filter(g=>g.to===gate.to&&g.from===gate.from);
        const cost=g=>distance(me,g)+distance(g,site);
        const best=options.reduce((a,b)=>cost(a)<cost(b)?a:b);
        if(distance(me,best)<2.6)return site;
        return {...best,name:next===0?'Southgate':next===1?'The Commons':best.name};
      }
      if(!seen.has(next)){queue.push({id:next});seen.add(next)}
    }
  }
  return site;
}
