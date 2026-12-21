// Vespera | The valley at golden hour. The view never mutates the authority's state.
// All art comes from the same metre-scale, Z-up scene used by Unreal.
import * as T from 'three';
import {isWater,waterLayer} from './water.js';

const TAU = Math.PI * 2, radians = Math.PI / 180;
const sun = new T.Vector3(-.68,.78,.343).normalize();
import brick from './textures/brick.jpg';
import paving from './textures/paving.jpg';
import roof from './textures/roof.jpg';
import grass from './textures/grass.jpg';
import stucco from './textures/stucco.jpg';
import timber from './textures/timber.jpg';
import brickRelief from './textures/brickHeight.jpg';
import pavingRelief from './textures/pavingHeight.jpg';
import roofRelief from './textures/roofHeight.jpg';

const maps = {brick,paving,roof,grass,stucco,timber,brickRelief,pavingRelief,roofRelief};
function loadPhotos(uniforms,software) {
  const loader=new T.TextureLoader();
  let remaining=Object.keys(maps).length;
  for(const [key,url] of Object.entries(maps)) {
    const tex=loader.load(url,()=>{ if(!--remaining) uniforms.scanned.value=true; });
    tex.wrapS=tex.wrapT=T.RepeatWrapping;
    tex.anisotropy=software?1:4;
    uniforms[key]={value:tex};
  }
}
const rgba = hex => {
  const c = parseInt(hex.replace('#',''), 16);
  return [(c >> 16) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255];
};
function randomSource(seed) {
  return () => ((seed = Math.imul(seed,1664525) + 1013904223 >>> 0) / 4294967296);
}
function mapTexture(buffer, size, repeat=false) {
  const map = new T.DataTexture(buffer,size,size);
  map.wrapS = map.wrapT = repeat ? T.RepeatWrapping : T.ClampToEdgeWrapping;
  map.magFilter = T.LinearFilter;
  map.minFilter = T.LinearMipMapLinearFilter;
  map.generateMipmaps = true;
  map.needsUpdate = true;
  return map;
}

// One seamless, mipmapped atlas of hand-shaped material functions.
// R: cloud/tarnish. G: carved stonework. B: woodgrain. A: micrograin.
function makePatina() {
  const rand = randomSource(823);
  const grid = Float32Array.from({length:256*256},rand);
  function field(x,y,n) {
    x *= n; y *= n;
    const a = x|0, b = y|0, m = n-1;
    const l = a&m, r = (a+1)&m, s = (b&m)*256, t = ((b+1)&m)*256;
    x -= a; y -= b;
    x *= x * (3-2*x); y *= y * (3-2*y);
    return (grid[s+l]*(1-x) + grid[s+r]*x)*(1-y)
         + (grid[t+l]*(1-x) + grid[t+r]*x)*y;
  }
  const size = 512, texels = new Uint8ClampedArray(size*size*4);
  for(let i=0; i<size*size; i++) {
    const u = (i%size)/size, v = (i/size|0)/size;
    const coarse = field(u,v,8), medium = field(u,v,32), fine = field(u,v,128);
    const sandy = rand(), noise = 0.48*coarse+0.26*medium+0.18*fine+0.08*sandy;
    const my = v*8 + (noise-0.5)*0.10 + 2;
    const mx = u*4 + (Math.floor(my)%2)*0.5 + (medium-0.5)*0.052 + 2;
    const dx = (mx%1)*2, dy = my%1;
    const seam = Math.min(dx,dy,2-dx,1-dy);
    const joint = seam<0.023 ? -88 : seam<0.05 ? (dy<0.4? -31:36) : 0;
    const stone = grid[(Math.floor(my)%8)*256+(Math.floor(mx)%4)];
    const rings = Math.sin(TAU*(v*44+coarse*0.63+medium*0.18+field(u,v,4)));
    texels[i*4] = 255*noise;
    texels[i*4+1] = 22 + 84*stone + 105*noise + (sandy-0.5)*32 + joint;
    texels[i*4+2] = 120 + 39*rings+ (field(u*0.1+0.6,v,128)-0.5)*98 + (fine-0.5)*48;
    texels[i*4+3] = 54 + noise*124 + (sandy-0.5)*80 + (sandy>0.979?96:0);
  }
  return mapTexture(new Uint8Array(texels.buffer),size,true);
}

// Low-altitude pools of torchlight and ambient contact shadows. Baked once
// so every wall, cobblestone and door can share dozens of local sources.
function makeLightField(rows) {
  const size=1152, ppm=size/280;
  const field = new Uint8ClampedArray(size*size*4);
  for (const [shape,x,y,z,w,d,h,hex,yaw,,,solid] of rows) {
    if (shape !== 'light' && (!solid || z-h/2>0.3 || z+h/2<0.24)) continue;
    const light = shape === 'light';
    const cs = Math.cos(yaw*radians), sn = Math.sin(yaw*radians);
    const radius = light ? w : 1.45;
    const extent = (radius+(light?0:Math.hypot(w,d)*0.5))*ppm;
    const cx=(x+140)*ppm,cy=(y+166)*ppm;
    const color = rgba(hex);
    for(let j=Math.max(0,Math.floor(cy-extent));j<=Math.min(size-1,cy+extent);j++)
      for(let i=Math.max(0,Math.floor(cx-extent));i<=Math.min(size-1,cx+extent);i++){
        const dx=(i+0.5-cx)/ppm,dy=(j+0.5-cy)/ppm,k=(j*size+i)*4;
        if(light) {
          const r=(dx*dx+dy*dy+0.5*(z-1.5)**2)/(radius*radius);
          if(r>1) continue;
          const energy = 210*d*(1-r)**2/(1+8*r);
          field[k] += color[0]*energy;
          field[k+1] += color[1]*energy;
          field[k+2] += color[2]*energy;
        } else {
          const lx=Math.max(0,Math.abs(dx*cs+dy*sn)-w*0.5);
          const ly=Math.max(0,Math.abs(dy*cs-dx*sn)-d*0.5);
          const r=Math.min(1,Math.sqrt(lx*lx+ly*ly)/radius);
          field[k+3] = Math.max(field[k+3],178*(1-r)**3);
        }
      }
  }
  return mapTexture(new Uint8Array(field.buffer),size);
}

const horizonGLSL = `
vec3 horizon(vec3 ray){
  float dawn = pow(max(0.,dot(ray,vec3(-.648,.738,.13))),4.);
  return mix(vec3(.789,.802,.798),vec3(.996,.896,.741),dawn);
}
`;
const viewVertex = `
  #ifndef USE_INSTANCING
  attribute vec3 bakedColor;
  attribute vec2 uvTiled;
  #endif
  attribute vec4 surface;
  attribute vec3 paint;
  uniform float clock;
  uniform mat4 sunClip;
  varying vec3 normalW, world, base, edge, limit;
  varying vec4 finish;
  varying vec2 tiled;
  varying vec3 shadePos;
  void main() {
    #ifdef USE_INSTANCING
    vec4 p = instanceMatrix * vec4(position,1.);
    world = p.xyz;
    mat3 basis = mat3(instanceMatrix);
    vec3 extent = vec3(length(basis[0]),length(basis[1]),length(basis[2]));
    normalW = normalize(basis*(normal/(extent*extent)));
    shadePos = (sunClip * vec4(world+normalW*.038,1.)).xyz*.5+.5;
    vec3 face = abs(normal);
    vec3 local = position*extent;
    if(surface.z>.5){
      float width = min(.034,min(extent.x,min(extent.y,extent.z))*.117);
      local -= width*sign(local)*(1.-face);
      p = instanceMatrix*vec4(local/extent,1.);
      world = p.xyz;
    }
    edge = local;
    limit = extent*.5+face;
    vec3 axis = abs(normalW);
    if(axis.z>.67) tiled = world.xy;
    else if(axis.x>axis.y) tiled = world.yz;
    else tiled = world.xz;
    if(surface.y==5. && face.z>.67) tiled = local.xy;
    if(surface.y==2.){
      if(face.z>.67) tiled=extent.x>extent.y ? local.xy : local.yx;
      else if(face.x>face.y) tiled=extent.y>extent.z ? local.yz : local.zy;
      else tiled=extent.x>extent.z ? local.xz : local.zx;
    }
    base = instanceColor*paint;
    if((surface.y==7. || surface.y==11.) && world.z>.57){
      p.x+=.028*sin(world.z*2.+world.x+clock*1.16);
      p.y+=.016*sin(world.z*4.+world.y+clock*1.8);
    }
    if(surface.y==10.){
      p.x+=.012*sin(world.z*2.+world.x+clock*1.16);
      p.y+=.023*sin(world.z*4.+world.y+clock*1.8);
    }
    if(surface.y==9.){
      // Keep feet firmly on the paving while the chest rises and settles.
      float phase=clock*1.91+instanceMatrix[3].x*2.71;
      float chest=smoothstep(.72,1.31,local.z);
      p.z+=.009*sin(phase)*chest;
      p.xy+=basis[0].xy*.009*cos(phase*.72)*chest;
    }

    #else
    vec4 p = vec4(position,1.);
    base = bakedColor;
    world = position;
    normalW = normal;
    tiled = uvTiled;
    shadePos = (sunClip * vec4(world+normalW*.038,1.)).xyz*.5+.5;
    edge=vec3(0.);
    limit=vec3(1.);
    #endif
    finish = surface;
    gl_Position = projectionMatrix * viewMatrix * p;
  }
`;
const viewFragment = `
  uniform sampler2D patina, shadeMap, lightMap;
  uniform vec3 sunDir, player;
  uniform float clock, sunrise, shadowResolution;
  varying vec3 normalW, world, base, edge, limit;
  varying vec4 finish;
  varying vec2 tiled;
  varying vec3 shadePos;
  ${horizonGLSL}
  float sunlight(float incidence) {
    if (incidence<=0.) return 0.;
    if(max(abs(shadePos.x-.5),abs(shadePos.y-.5))>.498) return 1.;
    vec2 f = fract(shadePos.xy*shadowResolution-.5);
    vec2 q = shadePos.xy-f/shadowResolution;
    float z = shadePos.z-(.00023+.00048*(1.-incidence));
    vec4 taps = vec4(texture2D(shadeMap,q).r,texture2D(shadeMap,q+vec2(1./shadowResolution,0.)).r,
       texture2D(shadeMap,q+vec2(0.,1./shadowResolution)).r,texture2D(shadeMap,q+vec2(1./shadowResolution)).r);
    taps = step(vec4(z),taps);
    return mix(mix(taps.x,taps.y,f.x),mix(taps.z,taps.w,f.x),f.y);
  }
  uniform sampler2D brick, timber, paving, roof, stucco, grass;
  uniform bool scanned;
  vec3 grain(float type,vec2 uv){
    if(type==1.) return texture2D(brick,uv*.2941).rgb*2.19;
    if(type==2.) return texture2D(timber,uv*.588).rgb*2.462;
    if(type==3.) return texture2D(paving,uv*.338).rgb*2.94;
    if(type==5.) return texture2D(roof,uv*.345).rgb*2.85;
    if(type==6.) return texture2D(stucco,uv*.4).rgb*1.207;
    if(type==7.) return texture2D(grass,uv*.323).rgb*2.855;
    return vec3(1.);
  }
  uniform sampler2D brickRelief,pavingRelief,roofRelief,skyDepth;
  float facetHeight(float type,vec2 uv) {
    if(type==1.)return texture2D(brickRelief,uv*.2941).r;
    if(type==3.)return texture2D(pavingRelief,uv*.338).r;
    if(type==5.)return texture2D(roofRelief,uv*.345).r;
    return .67;
  }
  float overhead(vec3 where,vec2 offset) {
    float sampleZ=texture2D(skyDepth,(where.xy+offset+vec2(140.,166.))/280.).r;
    return smoothstep(.24,3.,94.-159.*sampleZ-where.z);
  }
  void main(){
    vec3 delta=world-cameraPosition;
    float dist=length(delta);
    vec3 ray=delta/dist;
    vec3 n=normalize(normalW);
    float facing=max(0.,dot(n,-ray));
    float type=floor(finish.y+.5);
    vec3 a=abs(n);
    vec2 uv=tiled;
    if(type==7.)uv=vec2(world.x+.51*world.y,world.z+.28*world.y);
    vec2 slope= a.z>.67 ? ray.xy : (a.x>a.y?ray.yz:ray.xz);
    // A single relief offset in the direction of view unifies the stone
    // cracks, reflected light and shadows without costly iterative tracing.
    float closeWeight=1.-smoothstep(3.,21.,dist);
    float rise=type==3.?.061:type==5.?.095:.045;
    float displacement=scanned?facetHeight(type,uv)-.67:0.;
    uv-=closeWeight*displacement*slope*rise/max(.41,facing);
    vec3 tex=scanned?grain(type,uv):vec3(1.);
    vec4 grit=texture2D(patina,uv*.28);
    float grey=dot(tex,vec3(.3,.55,.15));
    vec3 dx=dFdx(world),dy=dFdy(world);
    vec3 tangent=cross(dy,n),bitangent=cross(n,dx);
    float area=max(.000001,abs(dot(tangent,dx)));
    float height=displacement*rise + (grey-1.)*.004+grit.a*.00033;
    vec3 bump=dFdx(height)*tangent+dFdy(height)*bitangent;
    n=normalize(n-clamp(bump*(.16+.84*closeWeight)/area,vec3(-.56),vec3(.56)));
    vec3 sampleAt=world+normalW*.41;
    float cover=overhead(sampleAt,vec2(1.28,.21))+overhead(sampleAt,vec2(-.34,1.34))
                +overhead(sampleAt,vec2(-1.44,-.47))+overhead(sampleAt,vec2(.22,-1.51));
    float skyVisibility=1.-cover*.145;
    float direct=max(0.,dot(n,sunDir));
    float light=sunlight(max(0.,dot(normalW,sunDir)));
    vec4 pool=texture2D(lightMap,(world.xy+vec2(140.,166.))/280.);
    float ground=1.-smoothstep(0.,1.45,world.z);
    float ao=(1.-pool.a*.81*ground)*clamp(1.+displacement*.64,.61,1.04);
    vec2 offset=world.xy-player.xy;
    float shadowLength=clamp(dot(offset,-sunDir.xy)*1.16,0.,3.1);
    vec2 projected=offset+sunDir.xy*shadowLength;
    float silhouette=1.-smoothstep(.041,.162,dot(projected,projected));
    float foot=1.-smoothstep(.0,.14,world.z-player.z);
    light*=1.-silhouette*foot;
    ao*=1.-.56*max(0.,1.-dot(offset,offset)*2.2)*foot;
    float flicker=1.+.04*sin(clock*9.8+world.x)+.023*cos(clock*14.+world.y);
    vec3 warm=pool.rgb*(1.-smoothstep(2.4,6.,world.z))*flicker;
    vec3 skyLight=mix(vec3(.336,.223,.155),vec3(.218,.293,.387),.5+.5*n.z);
    skyLight+=max(0.,-n.y)*vec3(.073,.076,.091);
    vec3 directLight=vec3(2.48,1.92,1.25);
    vec3 illumination=skyLight*skyVisibility*ao+light*direct*directLight;
    illumination+=warm*vec3(.71,.429,.21);
    vec3 halfRay=normalize(sunDir-ray);
    float ndh=max(0.,dot(n,halfRay));
    float edgeLight=pow(1.-facing,4.);
    vec3 sheen=directLight*light*pow(ndh,37.)*.075+skyLight*skyVisibility*edgeLight*.071;
    if(type==4.) sheen+=.499*pow(ndh,23.)*directLight*(.06+light)+skyLight*edgeLight*.41;
    if(type==3.) sheen+=.062*pow(ndh,16.)*directLight*light;
    if(type==8.) {
      vec2 ripple=vec2(sin(clock*1.4+world.y),sin(clock*.8+world.x))*.14;
      float wave=texture2D(patina,world.xy*.097+ripple).x;
      grey=.54+wave;
      sheen=vec3(pow(wave,4.))+skyLight*edgeLight*1.36;
    }
    if(type==7. || type==11.){
      float scattered=pow(max(0.,dot(ray,sunDir)),2.);
      illumination+=vec3(.513,.539,.124)*scattered+.073;
      illumination*=.89+grit.r*.27;
    }
    if(type==9.) {
      float side=max(0.,dot(n,vec3(.767,-.135,.627)));
      illumination+=vec3(.092,.083,.08)+side*vec3(.246,.206,.171);
      sheen+=vec3(.064,.043,.022)*edgeLight*skyVisibility;
    }
    vec3 border=limit-abs(edge);
    float nearest=min(border.x,min(border.y,border.z));
    float bevel=finish.z*(1.-smoothstep(.0,.023,nearest));
    vec3 fabric=mix(vec3(grey),tex,.24);
    float stains=texture2D(patina,tiled*.043).r-.5;
    float dust=(grit.r-.5)*.26+(grit.a-.5)*.051+stains*.16;
    if(type==9.) dust*=.29;
    vec3 natural=base;
    if(type==3.)natural=mix(base,vec3(.829,.782,.693),.57);
    if(type==1.)natural=mix(base,vec3(.815,.749,.631),.233);
    if(type==5.)natural=mix(base,vec3(.682,.37,.233),.28);
    if(type==6.)natural=mix(base,vec3(.868,.733,.558),.304);
    vec3 pigment=natural*clamp(vec3(1.+dust+bevel*.12)+finish.w*(fabric-1.),vec3(.23),vec3(1.74));
    vec3 shaded=pow(max(pigment,vec3(.01)),vec3(2.1))*illumination+sheen;
    float glow=finish.x;
    shaded+=glow*flicker*base*base*vec3(1.66,1.27,1.02);
    // Film response in linear light. Preserve fine sunlit material detail.
    vec3 lit=pow(shaded*(1.+shaded*.166)/(shaded+.963),vec3(.4545));
    vec3 mist=mix(vec3(.642,.677,.701),horizon(ray),smoothstep(1.,151.,dist));
    float air=max(0.,dist-2.)*.00635;
    float fog=min(.93,1.-exp(-air*(.67+air*.38)));
    float rim=pow(max(0.,dot(ray,sunDir)),9.);
    mist+=vec3(.281,.199,.089)*rim;
    vec3 color=mix(lit,mist,fog);
    color+=vec3(.178,.128,.068)*rim*(.17+smoothstep(4.,83.,dist));
    gl_FragColor=vec4(color,1.);
  }
`;
function skyDome(uniforms) {
  const dome = new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
    uniforms,depthWrite:false,
    vertexShader:`
      varying vec3 look;
      void main() {
        look = vec3(position.x/projectionMatrix[0][0],position.y/projectionMatrix[1][1],-1.)*mat3(viewMatrix);
        gl_Position = vec4(position.xy,1.,1.);
      }
    `,
    fragmentShader:`
      varying vec3 look;
      uniform sampler2D patina;
      uniform vec3 sunDir;
      uniform float clock;
      ${horizonGLSL}
      void main() {
        vec3 d = normalize(look);
        float up = max(.0,d.z);
        vec3 sky=mix(horizon(d),vec3(.428,.613,.73),smoothstep(-.03,.57,up));
        sky=mix(sky,vec3(.19,.376,.54),smoothstep(.32,.99,up));
        float angle = length(d-sunDir);
        vec2 st = d.xy/(.12+up)*.141+clock*vec2(-.00097,.00043);
        vec2 warp = texture2D(patina,st*.5).rg*.063;
        float clouds = texture2D(patina,st+warp).r
                      + .44*texture2D(patina,st*2.94+warp).r
                      + .19*texture2D(patina,st*9.49).r;
        float body = smoothstep(.76,1.14,clouds)*smoothstep(.06,.26,up);
        float edge = smoothstep(.79,1.01,clouds)-smoothstep(1.,1.42,clouds);
        vec3 cloud = mix(vec3(.81,.802,.776),vec3(1.,.911,.779),edge);
        sky=mix(sky,cloud,body*.65);
        sky += vec3(.321,.191,.073)*exp(-angle*2.8);
        sky += vec3(.544,.431,.224)*exp(-angle*19.);
        sky += vec3(.63,.61,.731)*(1.-smoothstep(.029,.032,angle));
        gl_FragColor=vec4(sky,1.);
      }
    `
  }));
  dome.frustumCulled=false;
  dome.renderOrder=99;
  return dome;
}

// The gorge, olive hills and distant Apennines are a continuous height field.
// Its radial mesh recedes from the cadastral boundary into the haze.
function valley(uniforms,small) {
  const rand = randomSource(9133);
  const table = Float32Array.from({length:65536},rand);
  const hash=(x,y)=>table[(x&255)+((y&255)<<8)];
  function noise(x,y){
    const a=Math.floor(x),b=Math.floor(y);
    x-=a;y-=b;
    x*=x*(3-2*x);y*=y*(3-2*y);
    return (hash(a,b)*(1-x)+hash(a+1,b)*x)*(1-y)+(hash(a,b+1)*(1-x)+hash(a+1,b+1)*x)*y;
  }
  const count=small?380:650, levels=small?42:80;
  const vertices=[],index=[];
  for(let j=0;j<=levels;j++) {
    const v=j/levels, radius=181+408*v;
    for(let k=0;k<count;k++){
      const k1=(k+1)%count;
      const a=k*TAU/count;
      const x=Math.cos(a)*radius,y=Math.sin(a)*radius-26;
      let height=0;
      for(let i=0;i<6;i++){
        const f=2**i;
        const ridge = 1-Math.abs(noise(x*f/144+9,y*f/138+11)-.5)*2;
        height+= ridge/Math.pow(f,.91);
      }
      const z=-45+Math.min(v*7,1)*27+(height-.69)*(.58+Math.sin(v*9)*.21)*(24*v+18)
             +v*53+Math.max(0,v-.31)*height*22+12*Math.sin(a*7)*v;
      vertices.push(x,y,z);
      if(j<levels) {
        const a=j*count+k,b=j*count+k1;
        index.push(a,a+count,b,b,a+count,b+count);
      }
    }
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3));
  geo.setIndex(index);
  geo.computeVertexNormals();
  const mat=new T.ShaderMaterial({
    uniforms,side:T.DoubleSide,
    vertexShader:`
      varying vec3 location,n;
      void main(){
        location=position;
        n=normal;
        gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);
      }
    `,
    fragmentShader:`
      varying vec3 location,n;
      uniform vec3 sunDir;
      uniform sampler2D patina;
      ${horizonGLSL}
      void main(){
        vec3 delta=location-cameraPosition;
        float dist=length(delta);
        vec3 ray=delta/dist;
        vec2 st=location.xy+location.z*.41;
        vec4 h=texture2D(patina,st*.009);
        float grain=texture2D(patina,st*.091).a;
        float direct=dot(normalize(n),sunDir);
        float forest=smoothstep(.33,.69,h.r+grain*.16);
        vec3 trees=mix(vec3(.137,.255,.197),vec3(.521,.53,.344),forest);
        vec3 rock=mix(vec3(.167,.19,.225),vec3(.416,.421,.449),h.b);
        float peak=location.z+39.*h.r+grain*14.;
        vec3 color=mix(trees,rock,smoothstep(48.,112.,peak));
        color=mix(color,vec3(.968,.917,.826),smoothstep(130.,159.,peak)*smoothstep(.41,.87,n.z));
        color *= (.75+grain*.36)*mix(vec3(.372,.523,.683),vec3(1.53,1.27,.83),max(0.,direct));
        float haze = min(.94,1.-exp(-dist*(.0041-max(0.,ray.z)*.0019)));
        vec3 fog=mix(vec3(.649,.709,.737),horizon(ray),smoothstep(139.,575.,dist));
        gl_FragColor=vec4(mix(color,fog,haze)+vec3(.152,.104,.065)*pow(max(0.,dot(ray,sunDir)),8.),1.);
      }
    `
  });
  return new T.Mesh(geo,mat);
}

function swifts(uniforms) {
  const rand = randomSource(981);
  const shape=[],swarm=[],origin=[];
  // Forked tails and swept, hinged wings.
  for(let i=0;i<49;i++) {
    const seed=[rand()*TAU,20+rand()*32,15+rand()*19,.098+rand()*.075];
    for(const side of [-1,1]) {
      shape.push(.16,0,0,-.23,side*.085,0,-.045,0,.062,
                 .066,0,.04,-.092,side*.46,0,-.175,side*.143,0,
                 -.092,side*.46,0,-.33,side*.68,0,-.175,side*.143,0);
      for(let j=0;j<9;j++){
        swarm.push(...seed);
        origin.push(...(i<20?[0,0]:i<32?[0,-90]:i<40?[-83,-12]:[83,-12]));
      }
    }
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(shape,3));
  geo.setAttribute('bird',new T.Float32BufferAttribute(swarm,4));
  geo.setAttribute('origin',new T.Float32BufferAttribute(origin,2));
  const birds=new T.Mesh(geo,new T.ShaderMaterial({
    uniforms,side:T.DoubleSide,
    vertexShader:`
      attribute vec4 bird;
      attribute vec2 origin;
      uniform float clock;
      void main(){
        float a=bird.x+bird.w*clock;
        vec3 center=vec3(cos(a)*bird.y,sin(a)*bird.y,bird.z+sin(a*4.)*2.7);
        center.xy+=origin;
        float stroke=.88*sin(a*84.)*smoothstep(-.68,.43,sin(a*7.))-.15;
        vec3 p=position;
        p.z+=sin(stroke)*abs(p.y);
        p.y*=cos(stroke);
        vec3 offset=vec3(-sin(a)*p.x-cos(a)*p.y,cos(a)*p.x-sin(a)*p.y,p.z);
        gl_Position=projectionMatrix*viewMatrix*vec4(center+offset,1.);
      }
    `,
    fragmentShader:`void main(){ gl_FragColor=vec4(.127,.113,.124,1.); }`
  }));
  birds.frustumCulled=false;
  return birds;
}
function pollen(uniforms,count) {
  const rand=randomSource(141);
  const geo = new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(Float32Array.from({length:count*3},rand),3));
  const motes = new T.Points(geo,new T.ShaderMaterial({
    uniforms,transparent:true,depthWrite:false,
    vertexShader:`
      uniform float clock, pixels, sunrise;
      varying float alpha;
      void main(){
        vec3 p = position*vec3(32.,32.,19.);
        p.x += clock*(.38+position.x*.73) + .29*sin(clock+position.z*13.);
        p.y += clock*.31+.56*sin(clock*.63+position.x*11.);
        p.z += .8*sin(clock*.41+position.z*23.)-clock*(.05+position.y*.16);
        vec3 span = vec3(32.,32.,19.);
        vec3 pos = mod(p-cameraPosition+.5*span,span)-.5*span+cameraPosition;
        vec4 v = viewMatrix*vec4(pos,1.);
        gl_Position = projectionMatrix*v;
        gl_PointSize = clamp(pixels*(.009+.013*position.y)/max(.1,-v.z),1.,7.);
        alpha = (.26+position.x*.59)*smoothstep(.0,.47,pos.z)*smoothstep(.35,2.1,-v.z)
               *(1.-smoothstep(7.,16.,length(pos-cameraPosition)))*(1.-.74*sunrise);
      }
    `,
    fragmentShader:`
      varying float alpha;
      void main(){
        gl_FragColor = vec4(1.,.899,.595,alpha*(1.-smoothstep(.11,.53,length(gl_PointCoord-.5))));
      }
    `
  }));
  motes.frustumCulled=false;
  return motes;
}

function lanternBlooms(rows,uniforms) {
  const loc=[], tint=[];
  for(const [kind,x,y,z,w,d,h,hex,,,,,glow,tag] of rows) {
    if(tag || kind==='light'||glow<.58 || Math.max(w,d,h)>2.4) continue;
    const radius=Math.min(2.1,.33+Math.hypot(w,d,h));
    loc.push(x,y,z);
    tint.push(...rgba(hex),radius);
  }
  const points = new T.BufferGeometry();
  points.setAttribute('position',new T.Float32BufferAttribute(loc,3));
  points.setAttribute('tint',new T.Float32BufferAttribute(tint,4));
  const lanterns=new T.Points(points,new T.ShaderMaterial({
    uniforms, transparent:true, depthWrite:false, blending:T.AdditiveBlending,
    vertexShader:`
      uniform float clock, pixels;
      attribute vec4 tint;
      varying vec3 amber;
      void main() {
        vec4 v = viewMatrix*vec4(position,1.);
        amber = tint.rgb*(.52+.037*sin(clock*7.38+position.y))*
                (1.-smoothstep(54.,106.,-v.z))*smoothstep(.47,1.6,-v.z);
        gl_PointSize = clamp(pixels*tint.a*1.18/max(.5,-v.z),2.,192.);
        v.xyz *= 1.-min(.33,tint.a*.44/max(.1,-v.z));
        gl_Position=projectionMatrix*v;
      }
    `,
    fragmentShader:`
      varying vec3 amber;
      void main(){
        float r = length(gl_PointCoord-.5)*2.;
        float intensity = pow(max(0.,1.-r),3.);
        gl_FragColor = vec4(amber,intensity);
      }
    `
  }));
  lanterns.frustumCulled=false;
  return lanterns;
}

// Material family is derived from the common art palette. The underlying
// enamel and player colours must remain distinguishable in shaded areas.
function finishFor(kind, color, glow, w, d, h) {
  let material=0, strength=.0;
  if(kind.startsWith('m:')){
    const name=kind.slice(2).toLowerCase();
    if(name.startsWith('human'))return [glow,9,0,0];
    if(name.startsWith('cloth'))return [glow,10,0,0];
    if(name.startsWith('leaf'))return [glow,7,0,.92];
    if(name.startsWith('petal'))return [glow,11,0,.0];
    if(name.startsWith('plaster')||name.startsWith('stucco'))return [glow,6,0,2.7];
    if(name.startsWith('stone'))return [glow,1,0,.36];
    if(name.startsWith('brick'))return [glow,1,0,.9];
    if(name.startsWith('roof'))return [glow,5,0,.86];
    if(name.startsWith('metal'))return [glow,4,0,.45];
    if(name.startsWith('timber'))return [glow,2,0,.86];
  }
  const id = color.replace('#','').toLowerCase();
  if(['564842','a68c74','c1a887','e8d5b1','38415a','5c6980','8492a7'].includes(id)) {
    material=1; strength=Math.max(w,d,h)>1.95 ? .84:.46;
  } else if(['553935','845342','bc885c'].includes(id)) {
    material=2; strength=.87;
  } else if(['beaa92','a08d7a'].includes(id)) {
    material=3; strength=.98;
  } else if(['dfad62','95633c','283140','151c29'].includes(id)) {
    material=4; strength=.39;
  } else if(['ba5535','99402b'].includes(id)) {
    material=5; strength=.94;
  } else if(['dab577','bb6947','dc996f','ead9b7','c36857','90a18b'].includes(id)){
    material=6; strength=3.14;
  } else if(['254536','80904c','507542','98a15b'].includes(id)){
    material=7; strength=2.14;
  } else if(id==='4fadaa'){
    material=8; strength=1.;
  }
  return [glow,material,kind==='box' && Math.min(w,d,h)>.047 ? 1:0,strength];
}
// Twenty-four shared corner vertices. Each edge has a narrow, smoothly
// shaded chamfer. Actual inset is in metres so long beams stay straight.
function chamferedCube() {
  const geo=new T.BoxGeometry();
  const coord=geo.getAttribute('position'),norm=geo.getAttribute('normal');
  const index=[...geo.index.array];
  const groups=new Map(), verts=[];
  for(let i=0;i<24;i++){
    const p=new T.Vector3().fromBufferAttribute(coord,i);
    const n=new T.Vector3().fromBufferAttribute(norm,i);
    const key=(p.x>0?1:0)+(p.y>0?2:0)+(p.z>0?4:0);
    if(!groups.has(key))groups.set(key,[]);
    groups.get(key)[n.x?0:n.y?1:2]=i;
    verts.push(p.multiplyScalar(.87).addScaledVector(n,.065));
  }
  function tri(i,j,k) {
    const a=verts[j].clone().sub(verts[i]),b=verts[k].clone().sub(verts[i]);
    if(a.cross(b).dot(verts[i])>0) index.push(i,j,k);
    else index.push(k,j,i);
  }
  for(const [key,corner] of groups){
    tri(...corner);
    for(let axis=0;axis<3;axis++){
      if(key&(1<<axis))continue;
      const end=groups.get(key|(1<<axis));
      const a=(axis+1)%3,b=(axis+2)%3;
      tri(corner[a],corner[b],end[b]);
      tri(corner[a],end[b],end[a]);
    }
  }
  geo.clearGroups();
  geo.setIndex(index);
  return geo;
}

function geometryFor(shape,source,low=false) {
  if(source) {
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(source.p,3));
    geo.setAttribute('normal',new T.Float32BufferAttribute(source.n,3));
    geo.setIndex(source.i);
    if(source.c?.length) geo.setAttribute('paint',new T.Uint8BufferAttribute(source.c,3,true));
    return geo;
  }
  if(shape==='box') return chamferedCube();
  if(shape==='cyl')return new T.CylinderGeometry(.5,.5,1,low?10:16).rotateX(Math.PI/2);
  if(shape==='cone')return new T.ConeGeometry(.5,1,low?10:16).rotateX(Math.PI/2);
  return new T.SphereGeometry(.5,low?8:10,low?5:7).rotateX(Math.PI/2);
}
// Feet stay attached to a common moving root. The phase, speed and
// turning points are shared by every limb of each crowd member.
function pedestrian(row) {
  const [,x,y,z,w,d,h,,,,,,,tag]=row;
  const [,length,angle,speed,phase,limb]=tag.split(':');
  const heading=Number(angle)*radians, run=Number(length);
  const dx=Math.cos(heading)*run, dy=Math.sin(heading)*run;
  const sign=limb==='l'||limb==='b'?1:limb==='r'||limb==='a'?-1:0;
  const pivot=limb==='l'||limb==='r'?.86:1.39;
  const joint=new T.Matrix4(), move=new T.Matrix4();
  const size=new T.Vector3(w,d,h);
  return function pose(matrix,time) {
    const clock=time+Number(phase);
    const progress=clock*Number(speed)/run, walk=Math.sin(progress);
    const stride=Math.sin(clock*6.);
    matrix.makeRotationZ(heading+(Math.cos(progress)<0?Math.PI:0));
    matrix.setPosition(x+dx*walk,y+dy*walk,z+.022*Math.abs(stride));
    if(sign){
      matrix.multiply(move.makeTranslation(0,0,pivot))
            .multiply(joint.makeRotationY(17*radians*sign*stride))
            .multiply(move.makeTranslation(0,0,-pivot));
    }
    matrix.scale(size);
    return matrix;
  };
}
function batch(rows,shape,material,dynamic,source) {
  const geo = geometryFor(shape,source);
  if(!geo.getAttribute('paint')){
    geo.setAttribute('paint',new T.Uint8BufferAttribute(new Uint8Array(geo.attributes.position.count*3).fill(255),3,true));
  }
  const count = rows.length;
  const mesh = new T.InstancedMesh(geo,material,count);
  mesh.instanceColor = new T.InstancedBufferAttribute(new Float32Array(count*3),3);
  const finish = new T.InstancedBufferAttribute(new Float32Array(count*4),4);
  geo.setAttribute('surface',finish);
  const parts=[];
  for(const row of rows) {
    const [,x,y,z,w,d,h,color,yaw,pitch,roll,,glow,tag]=row;
    const pose = new T.Matrix4().makeRotationFromEuler(new T.Euler(roll*radians,pitch*radians,yaw*radians,'ZYX'));
    pose.scale(new T.Vector3(w,d,h)).setPosition(x,y,z);
    const walk=tag.startsWith('walk:')?pedestrian(row):null;
    parts.push({pose,walk,color:new T.Color().fromArray(rgba(color)), finish:finishFor(shape,color,glow,w,d,h),tag});
  }
  function update(lookup,time) {
    let index = 0;
    const tmp = new T.Matrix4();
    for(const piece of parts) {
      const transform = lookup?.get(piece.tag);
      if(dynamic && !transform && !piece.walk) continue;
      mesh.setMatrixAt(index,piece.walk ? piece.walk(tmp,time) :
        transform ? tmp.multiplyMatrices(transform,piece.pose) : piece.pose);
      mesh.setColorAt(index,piece.color);
      finish.setXYZW(index,...piece.finish);
      index++;
    }
    mesh.count = index;
    mesh.visible=!!index;
    if(dynamic && index)mesh.computeBoundingSphere();
    mesh.instanceMatrix.needsUpdate = true;
    if(mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    finish.needsUpdate = true;
  }
  if(dynamic) {
    mesh.instanceMatrix.setUsage(T.DynamicDrawUsage);
    mesh.count=0;
  } else {
    update(new Map());
    mesh.computeBoundingSphere();
  }
  return {mesh,update};
}

// Software WebGL executes instanced draws serially. Pre-transform the
// unchanging walls in that mode to keep each district a single draw.
function staticGeometry(rows,shape,material) {
  const source = geometryFor(shape,null,true);
  const count = source.attributes.position.count;
  const attrs = {}, geometry = new T.BufferGeometry();
  for(const [key,n] of Object.entries({position:3,normal:3,bakedColor:3,surface:4,uvTiled:2})) {
    attrs[key]=new T.BufferAttribute(new Float32Array(n*count*rows.length),n);
    geometry.setAttribute(key,attrs[key]);
  }
  const point = new T.Vector3(), direction = new T.Vector3();
  const size = new T.Vector3(), euler=new T.Euler(), rotation=new T.Quaternion();
  const src = source.index?.array;
  if(src) {
    const idx=new Uint32Array(src.length*rows.length);
    for(let r=0; r<rows.length; r++) for(let j=0;j<src.length;j++) idx[r*src.length+j]=src[j]+r*count;
    geometry.setIndex(new T.BufferAttribute(idx,1));
  }
  let index=0;
  for(const [,x,y,z,w,d,h,color,yaw,pitch,roll,,glow] of rows) {
    const [r,g,b]=rgba(color);
    const [power,type,,strength]=finishFor(shape,color,glow,w,d,h);
    size.set(w,d,h);
    rotation.setFromEuler(euler.set(roll*radians,pitch*radians,yaw*radians,'ZYX'));
    for(let j=0;j<count;j++,index++) {
      point.fromBufferAttribute(source.attributes.position,j).multiply(size);
      direction.fromBufferAttribute(source.attributes.normal,j);
      const {x:nx,y:ny,z:nz}=direction;
      if(shape==='box' && Math.min(w,d,h)>.047) {
        const inset=Math.min(.034,Math.min(w,d,h)*.117);
        point.x-=inset*Math.sign(point.x)*(1-Math.abs(nx));
        point.y-=inset*Math.sign(point.y)*(1-Math.abs(ny));
        point.z-=inset*Math.sign(point.z)*(1-Math.abs(nz));
      }
      const {x:lx,y:ly,z:lz}=point;
      direction.divide(size).normalize().applyQuaternion(rotation);
      point.applyQuaternion(rotation);
      const a=point.x+x,c=point.y+y,e=point.z+z;
      attrs.position.setXYZ(index,a,c,e);
      attrs.normal.setXYZ(index,direction.x,direction.y,direction.z);
      attrs.bakedColor.setXYZ(index,r,g,b);
      attrs.surface.setXYZW(index,power,type,0,strength);
      if(type===5 && Math.abs(nz)>.67) attrs.uvTiled.setXY(index,lx,ly);
      else if(type===2) {
        if(Math.abs(nz)>.67) attrs.uvTiled.setXY(index,w>d?lx:ly,w>d?ly:lx);
        else {
          const left=Math.abs(nx)>Math.abs(ny), flat=(left?d:w)>h;
          const u=left?ly:lx;
          attrs.uvTiled.setXY(index,flat?u:lz,flat?lz:u);
        }
      } else if(Math.abs(direction.z)>.67) attrs.uvTiled.setXY(index,a,c);
      else attrs.uvTiled.setXY(index,Math.abs(direction.x)>Math.abs(direction.y)?c:a,e);
    }
  }
  source.dispose();
  return {mesh:new T.Mesh(geometry,material)};
}

function actorRenderer() {
  let weight=0, stride=0, hand=0;
  const body = new T.Matrix4(), joint = new T.Matrix4(), pivot=new T.Matrix4();
  const transforms = new Map();
  return function pose(actor,time,dt) {
    transforms.clear();
    if(!actor) {
      weight=hand=0;
      return transforms;
    }
    const id='p'+actor.slot;
    weight += ((actor.moving?1:0)-weight)*(1-Math.exp(-13*dt));
    hand += ((actor.action||0)-hand)*(1-Math.exp(-22*dt));
    stride = (stride+dt*10.5*weight)%TAU;
    const swing=Math.sin(stride)*.54*weight;
    const breath=Math.sin(time*2.1)*.008;
    body.makeRotationZ(actor.yaw);
    body.setPosition(actor.x,actor.y,actor.z+Math.abs(Math.cos(stride))*.045*weight+breath);
    transforms.set(id,body);
    function limb(tag,z,angle) {
      const local = new T.Matrix4().makeTranslation(0,0,z)
        .multiply(joint.makeRotationY(angle))
        .multiply(pivot.makeTranslation(0,0,-z));
      transforms.set(id+':'+tag,local.premultiply(body));
    }
    limb('L',.86,swing);
    limb('R',.86,-swing);
    limb('A',1.39,-swing*.7-breath*3);
    limb('B',1.39,swing*.7*(1-hand)-hand*(1.31+(actor.pitch||0))+breath*3);
    return transforms;
  };
}

// The masonry never moves, so a single depth capture gives distant shadows
// the same quality as nearby ones without adding a second pass every frame.
function captureSun(renderer,scene,uniforms) {
  const camera = new T.OrthographicCamera(-164,164,164,-164,1,560);
  camera.position.copy(sun).multiplyScalar(280);
  camera.position.y-=29;
  camera.position.z+=11;
  camera.up.set(0,0,1);
  camera.lookAt(0,-29,11);
  camera.updateMatrixWorld();
  uniforms.sunClip.value.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
  const resolution = uniforms.shadowResolution.value;
  const target = new T.WebGLRenderTarget(resolution,resolution);
  target.depthTexture = new T.DepthTexture(resolution,resolution,T.UnsignedIntType);
  const onlyDepth = new T.MeshBasicMaterial({colorWrite:false,side:T.DoubleSide});
  scene.overrideMaterial = onlyDepth;
  renderer.setRenderTarget(target);
  renderer.render(scene,camera);
  // Second orthographic capture measures shelter from indirect skylight.
  const overhead=new T.OrthographicCamera(-140,140,140,-140,1,160);
  overhead.position.set(0,-26,95);
  overhead.lookAt(0,-26,0);
  const roofline = new T.WebGLRenderTarget(1024,1024);
  roofline.depthTexture = new T.DepthTexture(1024,1024,T.UnsignedIntType);
  renderer.setRenderTarget(roofline);
  renderer.render(scene,overhead);
  uniforms.skyDepth.value=roofline.depthTexture;
  renderer.setRenderTarget(null);
  scene.overrideMaterial=null;
  onlyDepth.dispose();
  uniforms.shadeMap.value=target.depthTexture;
  return {dispose(){target.dispose();roofline.dispose();}};
}

// Shade contacts using opposing depth samples. Opposite pairs cancel the
// first-order slope of the plaza and keep wide flat surfaces clean.
function filmPass(renderer,camera,world,meshes,uniforms,software) {
  const frame=new T.WebGLRenderTarget(1,1,{depthBuffer:true,stencilBuffer:false});
  frame.depthTexture=new T.DepthTexture(1,1,T.UnsignedIntType);
  const screen=new T.Scene();
  const pixel=new T.Vector2(1,1);
  const water=waterLayer(renderer,camera,world,meshes,frame,pixel,uniforms,software);
  const quad=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
    uniforms:{
      clip:{value:new T.Vector2(camera.near,camera.far)},
      liquid:{value:water.target.texture},px:{value:pixel}, picture:{value:frame.texture}, depth:{value:frame.depthTexture}
    },
    depthTest:false,depthWrite:false,
    vertexShader:`varying vec2 st; void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`
      uniform sampler2D picture,depth,liquid;
      uniform vec2 clip,px;
      varying vec2 st;
      float depthAt(vec2 uv) {
        float sampleZ=texture2D(depth,uv).r;
        return clip.x/(1.-sampleZ*(1.-clip.x/clip.y));
      }
      float cavity(float z,vec2 offset,float radius){
        vec2 pair=z-vec2(depthAt(st+offset),depthAt(st-offset));
        vec2 v=pair/radius;
        v=clamp(v*4.,-.8,1.)*(1.-smoothstep(.28,1.14,abs(v)));
        return clamp(v.x+v.y,0.,1.);
      }
      float grey(vec3 c){return dot(c,vec3(.26,.59,.15));}
      void main(){
        float z=depthAt(st);
        vec3 c=texture2D(picture,st).rgb;
        vec3 a=texture2D(picture,st+vec2(px.x,0.)).rgb;
        vec3 b=texture2D(picture,st-vec2(px.x,0.)).rgb;
        vec3 u=texture2D(picture,st+vec2(0.,px.y)).rgb;
        vec3 v=texture2D(picture,st-vec2(0.,px.y)).rgb;
        float contrast=abs(grey(a-b))+abs(grey(u-v));
        c=mix(c,(c*3.+a+b+u+v)/7.,.19+.66*smoothstep(.065,.42,contrast));
        float radius=.58+z*.015;
        vec2 d=px*clamp(.093/(px.y*z),1.18,36.);
        float ao = cavity(z,d*vec2(.51,.07),radius)
                  +cavity(z,d*vec2(-.03,.49),radius)
                  +cavity(z,d*vec2(.81,.73),radius*1.4)
                  +cavity(z,d*vec2(.69,-.78),radius*1.4);
        c*=1.-.106*ao*(1.-smoothstep(36.,132.,z));
        // Warm highlights spill onto neighbouring pixels.
        vec3 bloom=vec3(0.);
        for(int i=0;i<6;i++){
          float angle=float(i)*2.4;
          vec2 delta=px*vec2(sin(angle),cos(angle))*(2.3+float(i)*1.12);
          bloom+=max(vec3(0.),texture2D(picture,st+delta).rgb-.76);
        }
        c+=bloom*.065;
        vec4 surface=texture2D(liquid,st);
        c=mix(c,surface.rgb,surface.a);
        vec2 lens=st-.5;
        c=(c-.395)*1.084+.42;
        c*=1.019-.54*dot(lens,lens);
        c=mix(vec3(grey(c)),c,1.046);
        gl_FragColor=vec4(c,1.);
      }
    `
  }));
  quad.frustumCulled=false;
  screen.add(quad);
  return {
    draw(scene){
      renderer.setRenderTarget(frame);
      renderer.render(scene,camera);
      water.draw();
      renderer.setRenderTarget(null);
      renderer.render(screen,camera);
    },
    resize(w,h){
      frame.setSize(w,h);
      water.target.setSize(w,h);
      pixel.set(1/w,1/h);
    },
    dispose(){
      frame.dispose();
      water.dispose();
      quad.material.dispose();
      quad.geometry.dispose();
    }
  };
}

// Individual leaves add irregular silhouettes to the cypresses and lemon
// trees without changing the collision shapes shared by the two builds.
function foliage(rows,uniforms,small) {
  const rand=randomSource(6813), points=[],colors=[];
  const q=new T.Quaternion(), p=new T.Vector3(), n=new T.Vector3(), s=new T.Vector3();
  for(const [kind,x,y,z,w,d,h,hex,rz,ry,rx,,,,] of rows){
    if(kind!=='ball' || Math.max(Math.abs(x),Math.abs(y))>132 || !['#254536','#507542','#98a15b'].includes(hex))continue;
    const count=Math.ceil(Math.min(510,26+94*h*w)*(small?.46:1));
    const c=rgba(hex);
    q.setFromEuler(new T.Euler(rx*radians,ry*radians,rz*radians,'ZYX'));
    for(let j=0;j<count;j++){
      const a=j*2.39996,b=1-2*(j+.5)/count,r=Math.sqrt(1-b*b);
      n.set(r*Math.cos(a),r*Math.sin(a),b);
      p.set(n.x*w*.49,n.y*d*.49,n.z*h*.49).applyQuaternion(q);
      p.x+=x;p.y+=y;p.z+=z;
      n.applyQuaternion(q);
      const len=(.047+.087*rand())*Math.min(1.21,.47+h*.28);
      const green=.47+Math.max(0,n.dot(sun))*.68+.33*rand()+.21*b;
      const extent=.41*len;
      s.set(Math.sin(a)*extent,-Math.cos(a)*extent,(rand()-.5)*extent);
      points.push(p.x-s.x,p.y-s.y,p.z-s.z,
                  p.x+s.x,p.y+s.y,p.z+s.z,
                  p.x+n.x*len,p.y+n.y*len,p.z+n.z*len+len*.51);
      colors.push(c[0]*green,c[1]*green,c[2]*green,c[0]*green,c[1]*green,c[2]*green,
                  c[0]*green+.108,c[1]*green+.13,c[2]*green+.014);
    }
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(points,3));
  geo.setAttribute('leaf',new T.Float32BufferAttribute(colors,3));
  return new T.Mesh(geo,new T.ShaderMaterial({
    uniforms,side:T.DoubleSide,
    vertexShader:`
      uniform float clock;
      attribute vec3 leaf;
      varying vec3 tint;
      void main(){
        vec3 p=position;
        p.x+=.035*sin(.75*clock+p.y*.84+p.z*2.);
        p.z+=.011*cos(2.*clock+p.x*4.);
        float d=length(p-cameraPosition);
        tint=mix(leaf,vec3(.642,.609,.522),smoothstep(10.,170.,d)*.77);
        gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
      }
    `,
    fragmentShader:`varying vec3 tint; void main(){gl_FragColor=vec4(tint,1.);}`
  }));
}

export function createView(canvas,world,meshes={}) {
  const renderer = new T.WebGLRenderer({canvas,antialias:false,powerPreference:'high-performance'});
  const gl=renderer.getContext(), debug=gl.getExtension('WEBGL_debug_renderer_info');
  const software=debug && /swiftshader|llvmpipe|software/i.test(gl.getParameter(debug.UNMASKED_RENDERER_WEBGL));
  const camera = new T.PerspectiveCamera(68,1,.098,770);
  camera.up.set(0,0,1);
  const scene = new T.Scene();
  const surfaces = new T.Scene();
  const uniforms = {
    shadowResolution:{value:software?2048:Math.min(renderer.capabilities.maxTextureSize,4096)},
    scanned:{value:false},clock:{value:0},pixels:{value:1},sunrise:{value:0},sunDir:{value:sun},
    sunClip:{value:new T.Matrix4()},skyDepth:{value:null},shadeMap:{value:null},
    patina:{value:makePatina()},lightMap:{value:makeLightField(world)},
    player:{value:new T.Vector3(0,0,999)}
  };
  loadPhotos(uniforms,software);
  const material = new T.ShaderMaterial({uniforms,vertexShader:viewVertex,fragmentShader:viewFragment});
  const bins = new Map(), conditions=new Map();
  for(const row of world) {
    const [kind,x,y,,,,,,,,,,,tag]=row;
    if(kind==='light'||isWater(row)) continue;
    if(!tag && Math.max(Math.abs(x),Math.abs(y))>=160) continue;
    let group;
    if(!tag) group=kind.startsWith('m:') ? 'custom' : 's'+Math.round(x/36)+','+Math.round(y/36);
    else if(tag[0]==='p') group='player';
    else if(tag==='car') group=tag;
    else if(tag.startsWith('walk:'))group='crowd';
    else {
      group='devices';
      if(!conditions.has(tag)){
        const [slot,val] = tag.slice(1).split(':').map(Number);
        conditions.set(tag,{mode:tag[0],slot,val});
      }
    }
    const key=group+'/'+kind+(group==='crowd'?'/'+Math.round(x/58)+','+Math.round(y/58):'');
    if(!bins.has(key)) bins.set(key,{group,kind,rows:[]});
    bins.get(key).rows.push(row);
  }
  const moving={player:[],car:[],devices:[],crowd:[]};
  for(const {group,kind,rows} of bins.values()){
    const animated = !!moving[group];
    const source = meshes[kind];
    if(kind.startsWith('m:') && !source) continue;
    const result = software && !animated && !source ? staticGeometry(rows,kind,material) : batch(rows,kind,material,animated,source);
    if(animated) {
      moving[group].push(result.update);
      scene.add(result.mesh);
    } else surfaces.add(result.mesh);
  }
  const shade = captureSun(renderer,surfaces,uniforms);
  scene.add(surfaces,swifts(uniforms),valley(uniforms,software),skyDome(uniforms),pollen(uniforms,software?360:670),lanternBlooms(world,uniforms));
  scene.add(foliage(world,uniforms,software));
  const film=filmPass(renderer,camera,world,meshes,uniforms,software);
  const poseActor = actorRenderer();
  const origin = new T.Matrix4(), lift = new T.Matrix4();
  const devices = new Map(),cars=new Map([['car',lift]]);
  let first = true, lastLift=-1;
  let inMotion=false, fullAt=0, previousYaw=0, previousPitch=0;
  let quality=1, frameAverage=.018, sampled=0;
  function render(eye,actor,state,time,dt) {
    // Keep the compositor and controls responsive on integrated graphics.
    // Avoid including the menu's deliberately capped animation cadence.
    if(software) {
      const moving=eye.z<2.1 && !first && (eye.moving ||
          Math.abs(previousYaw-eye.yaw)+Math.abs(previousPitch-eye.pitch)>.03);
      if(moving)fullAt=time+.34;
      if(inMotion!==(time<fullAt)){
        inMotion=time<fullAt;
        resize();
      }
      previousYaw=eye.yaw;previousPitch=eye.pitch;
    }else if(eye.z<2.1 && dt>0 && dt<.22){
      frameAverage=frameAverage*.945+dt*.055;
      if(++sampled>72){
        sampled=0;
        const next=frameAverage>.037?Math.max(.55,quality-.15):
                   frameAverage<.019?Math.min(1,quality+.07):quality;
        if(next!==quality){quality=next;resize();}
      }
    }
    let refresh=first;
    for(const [key,{mode,slot,val}] of conditions){
      const v=state[slot]||0;
      const on = mode==='R' ? v===val : mode==='B' ? !!(v&val) : !(v&val);
      if(devices.has(key)!==on) {
        refresh=true;
        if(on) devices.set(key,origin); else devices.delete(key);
      }
    }
    if(refresh) for(const update of moving.devices) update(devices);
    first=false;
    const raw = Math.max(0,Math.min(1,(state[1]||0)/150));
    const t = raw*raw*(3-2*raw);
    if(lastLift!==t) {
      lift.makeTranslation(0,-45*t,-5.4*t);
      for(const update of moving.car) update(cars);
      lastLift=t;
    }
    for(const update of moving.crowd)update(null,time);
    const motion = poseActor(actor,time,Math.min(.12,dt||0));
    for(const update of moving.player) update(motion);
    if(actor) uniforms.player.value.set(actor.x,actor.y,actor.z);
    else uniforms.player.value.set(0,0,999);
    uniforms.sunrise.value=t;
    uniforms.clock.value=time;
    camera.position.set(eye.x,eye.y,eye.z);
    camera.rotation.set(Math.PI/2+eye.pitch,0,eye.yaw-Math.PI/2,'ZXY');
    film.draw(scene);
  }
  function resize() {
    const width=canvas.clientWidth||window.innerWidth,height=canvas.clientHeight||window.innerHeight;
    const budget=software?(inMotion?205000:774000):2830000;
    const dpr = quality*Math.min(window.devicePixelRatio||1,1.6,Math.sqrt(budget/(width*height)));
    camera.aspect=width/height;
    camera.fov=68+18*Math.max(0,Math.min(1,1.8-camera.aspect*1.8));
    camera.updateProjectionMatrix();
    const realHeight = Math.max(1,Math.floor(height*dpr));
    renderer.setSize(Math.max(1,Math.floor(width*dpr)),realHeight,false);
    uniforms.pixels.value=realHeight;
    film.resize(renderer.domElement.width,renderer.domElement.height);
  }
  function dispose() {
    scene.traverse(obj=>{if(obj.geometry) obj.geometry.dispose(); if(obj.material) obj.material.dispose(); if(obj.isInstancedMesh)obj.dispose();});
    for (const key of Object.keys(maps)) uniforms[key].value.dispose();
    shade.dispose();
    uniforms.patina.value.dispose();
    uniforms.lightMap.value.dispose();
    film.dispose();
    renderer.dispose();
  }
  resize();
  return {render,resize,camera,dispose};
}
