// Meters in the common east/north plane. Use short sweeps, even on slow frames,
// and project out of each oriented box. Reject a pinched corner if it did
// not converge, preserving the last valid position instead of tunnelling.
export function createSpace(world) {
    const obstacles=[], grid=new Map(), r=.34, cell=5;
    const index=(x,y)=>Math.floor(x/cell)*1000+Math.floor(y/cell);
    for(const [kind,x,y,z,w,d,h,,angle,,,solid] of world) {
        if(!solid || kind!=='box' || z+h/2<=.18 || z-h/2>=1.82) continue;
        const rad=angle*Math.PI/180, c=Math.cos(rad),s=Math.sin(rad);
        const box={x,y,c,s,hw:w/2,hd:d/2};
        obstacles.push(box);
        const dx=(Math.abs(w*c)+Math.abs(d*s))/2+r+.1, dy=(Math.abs(w*s)+Math.abs(d*c))/2+r+.1;
        for(let a=Math.floor((x-dx)/cell);a<=Math.floor((x+dx)/cell);a++)
            for(let b=Math.floor((y-dy)/cell);b<=Math.floor((y+dy)/cell);b++){
                const k=a*1000+b;
                if(!grid.has(k)) grid.set(k,[]);
                grid.get(k).push(box);
            }
    }
    const clamp=(v,max)=>v < -max ? -max : v>max ? max : v;
    function clear(x,y){
        if(!Number.isFinite(x+y)||Math.abs(x)>64.66||Math.abs(y)>57.66) return false;
        for(const b of grid.get(index(x,y))||[]){
            let dx=x-b.x, dy=y-b.y;
            let u=Math.max(0,Math.abs(dx*b.c+dy*b.s)-b.hw);
            let v=Math.max(0,Math.abs(dy*b.c-dx*b.s)-b.hd);
            if(u*u+v*v < r*r-1e-7) return false;
        }
        return true;
    }
    function move(p,dx,dy){
        const n=Math.ceil(Math.hypot(dx,dy)/.085);
        if(!n || n>2000) return;
        dx/=n; dy/=n;
        for(let k=0;k<n;++k){
            let x=clamp(p.x+dx,64.66), y=clamp(p.y+dy,57.66);
            for(let i=0;i<4;++i){
                let hit=false;
                for(const b of grid.get(index(x,y))||[]){
                    const u=(x-b.x)*b.c+(y-b.y)*b.s, v=(y-b.y)*b.c-(x-b.x)*b.s;
                    const a=u-clamp(u,b.hw), d=v-clamp(v,b.hd), len2=a*a+d*d;
                    if(len2>=r*r) continue;
                    if(!len2) return;
                    const scale=(r+.00001)/Math.sqrt(len2)-1;
                    x+=(a*b.c-d*b.s)*scale; y+=(a*b.s+d*b.c)*scale;
                    hit=true;
                }
                if(!hit) break;
            }
            if(!clear(x,y)) return;
            p.x=x;p.y=y;
        }
    }
    return {obstacles,move,clear};
}
export function aim(p,targets){
    const c=Math.cos(p.yaw),s=Math.sin(p.yaw);
    let best=Infinity,choice=null;
    for(const t of targets){
        const x=t[1]-p.x,y=t[2]-p.y,d=Math.hypot(x,y);
        if(d>2.55) continue;
        const dot=d<.29?1:(c*x+s*y)/d;
        const score=d+(1-dot)*3.5;
        if(dot>.66 && score<best){ choice=t; best=score; }
    }
    return choice;
}
