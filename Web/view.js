// Frostwake | The winter court. The view never mutates the authority's state.
// All art comes from the same metre-scale, Z-up scene used by Unreal.
import * as T from 'three';

const TAU = Math.PI * 2, radians = Math.PI / 180;
const sun = new T.Vector3(-0.82,-0.39,0.76).normalize();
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
// R: cloud/tarnish. G: carved stonework. B: woodgrain. A: frost crystals.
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
// so every wall, cobblestone and flake can share dozens of local sources.
function makeLightField(rows) {
  const size=768, ppm=size/160;
  const field = new Uint8ClampedArray(size*size*4);
  for (const [shape,x,y,z,w,d,h,hex,yaw,,,solid] of rows) {
    if (shape !== 'light' && (!solid || z-h/2>0.3 || z+h/2<0.24)) continue;
    const light = shape === 'light';
    const cs = Math.cos(yaw*radians), sn = Math.sin(yaw*radians);
    const radius = light ? w : 1.45;
    const extent = (radius+(light?0:Math.hypot(w,d)*0.5))*ppm;
    const cx=(x+80)*ppm,cy=(y+80)*ppm;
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
  float dawn = pow(max(0.,dot(ray,vec3(-.48,.863,.13))),4.);
  return mix(vec3(.668,.761,.846),vec3(1.,.773,.644),dawn);
}
`;
const viewVertex = `
  #ifndef USE_INSTANCING
  attribute vec3 bakedColor;
  attribute vec2 uvTiled;
  #endif
  attribute vec4 surface;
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
    edge = local;
    limit = extent*.5+face;
    vec3 axis = abs(normalW);
    if(axis.z>.67) tiled = world.xy;
    else if(axis.x>axis.y) tiled = world.yz;
    else tiled = world.xz;
    if(surface.y==2.){
      if(face.z>.67) tiled=extent.x>extent.y ? local.xy : local.yx;
      else if(face.x>face.y) tiled=extent.y>extent.z ? local.yz : local.zy;
      else tiled=extent.x>extent.z ? local.xz : local.zx;
    }
    base = instanceColor;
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
  uniform float clock, sunrise;
  varying vec3 normalW, world, base, edge, limit;
  varying vec4 finish;
  varying vec2 tiled;
  varying vec3 shadePos;
  ${horizonGLSL}
  float sunlight(float incidence) {
    if (incidence<=0.) return 0.;
    if(max(abs(shadePos.x-.5),abs(shadePos.y-.5))>.498) return 1.;
    vec2 f = fract(shadePos.xy*2048.-.5);
    vec2 q = shadePos.xy-f/2048.;
    float z = shadePos.z-(.00011+.00031*(1.-incidence));
    vec4 taps = vec4(texture2D(shadeMap,q).r,texture2D(shadeMap,q+vec2(1./2048.,0.)).r,
       texture2D(shadeMap,q+vec2(0.,1./2048.)).r,texture2D(shadeMap,q+vec2(1./2048.)).r);
    taps = step(vec4(z),taps);
    return mix(mix(taps.x,taps.y,f.x),mix(taps.z,taps.w,f.x),f.y);
  }
  void main(){
    vec3 delta = world - cameraPosition;
    float dist=length(delta);
    vec3 ray = delta/dist;
    vec3 n = normalize(normalW);
    float facing = max(0.,dot(n,-ray));
    float direct = max(0.,dot(n,sunDir));
    float light = sunlight(direct);
    float sky = .5+.5*n.z;
    vec3 ambient = mix(vec3(.318,.289,.36),vec3(.621,.723,.864),sky);
    ambient += vec3(.045,.065,.095)*max(0.,n.x);
    vec3 sunlightColor = mix(vec3(.441,.316,.227),vec3(.59,.46,.33),sunrise);
    vec3 illumination = ambient + direct*light*sunlightColor;
    vec4 pool = texture2D(lightMap, world.xy/160.+.5);
    float ground = 1.-smoothstep(0.,1.45,world.z);
    float ao = 1.-pool.a*.61*ground;
    vec2 offset = world.xy-player.xy;
    ao *= 1.-.59*max(0.,1.-dot(offset,offset)*3.75)*(1.-smoothstep(.0,.12,world.z-player.z));
    float flicker = 1.+.033*sin(clock*9.8+world.x)+.018*cos(clock*14.+world.y);
    vec3 warm = pool.rgb * (1.-smoothstep(2.4,6.,world.z))*flicker;
    illumination += warm*vec3(1.52,1.25,.84);
    vec4 grit = texture2D(patina,tiled*.28);
    float type = finish.y;
    float pat = grit.r-.5;
    float sheen = .0;
    if(type==1.) pat = grit.g-.5;
    if(type==2.) pat = grit.b-.5;
    if(type==3.) {
      pat = (grit.a-.5)*.66;
      sheen = smoothstep(.78,1.,grit.a)*.39;
    }
    vec3 halfRay = normalize(sunDir-ray);
    if(type==4.) sheen = .47*pow(max(0.,dot(n,halfRay)),11.)+.17*pow(1.-facing,3.);
    vec3 border = limit-abs(edge);
    float nearest = min(border.x,min(border.y,border.z));
    float bevel = finish.z*(1.-smoothstep(.0,.021,nearest));
    vec3 albedo = base*(1.+pat*finish.w+bevel*.18);
    vec3 shaded = albedo*illumination*ao + sheen*vec3(1.,.9,.77);
    shaded += (warm*.21+vec3(.05,.07,.11))*pow(1.-facing,3.);
    float glow = finish.x;
    shaded = mix(shaded,base*1.22+vec3(.13,.036,.0)*glow,min(1.,glow*flicker));
    vec3 mist = mix(vec3(.31,.427,.609),horizon(ray),smoothstep(15.,122.,dist));
    float air = max(0.,dist-3.)*.00648;
    float fog = min(.98,1.-exp(-air*(.59+air*.46))) * (1.-.24*smoothstep(14.,70.,world.z));
    vec3 finalColor = mix(shaded,mist,fog);
    gl_FragColor = vec4(finalColor,1.);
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
      uniform float clock, sunrise;
      ${horizonGLSL}
      void main() {
        vec3 d = normalize(look);
        float up = max(.0,d.z);
        vec3 deep = mix(vec3(.048,.098,.196),vec3(.117,.237,.367),sunrise);
        vec3 sky = mix(horizon(d),vec3(.217,.343,.527),smoothstep(-.07,.59,up));
        sky = mix(sky,deep,smoothstep(.35,.98,up));
        vec2 cloudUv = d.xy/(.21+up)*.14+clock*vec2(-.0013,.00021);
        float cloud = texture2D(patina,cloudUv).r + .31*texture2D(patina,cloudUv*2.4).r;
        sky = mix(sky,mix(vec3(.83,.679,.673),vec3(.336,.436,.58),up),
                  .33*smoothstep(.6,.86,cloud)*smoothstep(.03,.27,up));
        // Wind-driven curtains of green light high above the snow line.
        float curtain = d.z+.22*sin(d.x*3.+clock*.054)+.08*sin(d.y*7.+clock*.092);
        float fade = (1.-smoothstep(.32,.73,curtain))*smoothstep(.25,.341,curtain);
        float veil = texture2D(patina,vec2(.61*d.x+.31*d.y+d.z*.027+clock*.0043,.023*d.z)).r;
        sky += vec3(.046,.256,.149)*fade*veil*smoothstep(.11,.48,up)*(1.-sunrise);
        float star = texture2D(patina,d.xy/(.73+up)*.86).a;
        sky += smoothstep(.925,1.,star)*smoothstep(.35,.81,up)*.69;
        vec3 moon = normalize(vec3(-.37,.84,.55));
        float arc = length(d-moon);
        sky += vec3(.445,.316,.172)*exp(-arc*7.);
        sky = mix(sky,vec3(1.,.975,.862),1.-smoothstep(.038,.04,arc));
        sky += vec3(.056,.058,.07)*(1.-smoothstep(.0,.002,abs(arc-.091)));
        gl_FragColor = vec4(sky,1.);
      }
    `
  }));
  dome.frustumCulled = false;
  dome.renderOrder = 99;
  return dome;
}

function driftingSnow(uniforms,count) {
  const rand=randomSource(141);
  const geo = new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(Float32Array.from({length:count*3},rand),3));
  const flakes = new T.Points(geo,new T.ShaderMaterial({
    uniforms,transparent:true,depthWrite:false,
    vertexShader:`
      uniform float clock, pixels, sunrise;
      varying float alpha;
      void main(){
        vec3 p = position*vec3(32.,32.,19.);
        p.x += clock*(.38+position.x*.73) + .29*sin(clock+position.z*13.);
        p.y += clock*.31+.56*sin(clock*.63+position.x*11.);
        p.z -= clock*(.61+position.y);
        vec3 span = vec3(32.,32.,19.);
        vec3 pos = mod(p-cameraPosition+.5*span,span)-.5*span+cameraPosition;
        vec4 v = viewMatrix*vec4(pos,1.);
        gl_Position = projectionMatrix*v;
        gl_PointSize = clamp(pixels*(.006+.008*position.y)/max(.1,-v.z),1.,7.);
        alpha = (.26+position.x*.59)*smoothstep(.0,.47,pos.z)*smoothstep(.35,2.1,-v.z)
               *(1.-smoothstep(7.,16.,length(pos-cameraPosition)))*(1.-.74*sunrise);
      }
    `,
    fragmentShader:`
      varying float alpha;
      void main(){
        gl_FragColor = vec4(.915,.966,1.,alpha*(1.-smoothstep(.11,.53,length(gl_PointCoord-.5))));
      }
    `
  }));
  flakes.frustumCulled=false;
  return flakes;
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
  let material=0, strength=.28;
  const id = color.replace('#','').toLowerCase();
  if(['38415a','5c6980','8492a7','b7c2cb'].includes(id)) {
    material = kind==='box' && Math.max(w,d,h)>2.3 ? 1:0;
    strength = .51;
  } else if(['553935','845342','bc885c'].includes(id)) {
    material=2; strength=.49;
  } else if(['d8e7ef','a5b6c2','83b9d1'].includes(id)) {
    material=3; strength=.44;
  } else if(['dfad62','95633c','283140','151c29'].includes(id)) {
    material=4; strength=.39;
  }
  return [glow,material,kind==='box' && Math.min(w,d,h)>.08 ? 1:0,strength];
}
function geometryFor(shape) {
  if(shape==='box') return new T.BoxGeometry();
  let base;
  if(shape==='cyl') base = new T.CylinderGeometry(.5,.5,1,12);
  else if(shape==='cone') base = new T.ConeGeometry(.5,1,10);
  else base = new T.SphereGeometry(.5,10,7);
  const flat=base.rotateX(Math.PI/2).toNonIndexed();
  flat.computeVertexNormals();
  return flat;
}
function batch(rows,shape,material,dynamic) {
  const geo = geometryFor(shape);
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
    parts.push({pose, color:new T.Color().fromArray(rgba(color)), finish:finishFor(shape,color,glow,w,d,h),tag});
  }
  function update(lookup) {
    let index = 0;
    const tmp = new T.Matrix4();
    for(const piece of parts) {
      const transform = lookup.get(piece.tag);
      if(dynamic && !transform) continue;
      mesh.setMatrixAt(index,transform ? tmp.multiplyMatrices(transform,piece.pose):piece.pose);
      mesh.setColorAt(index,piece.color);
      finish.setXYZW(index,...piece.finish);
      index++;
    }
    mesh.count = index;
    mesh.instanceMatrix.needsUpdate = true;
    if(mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    finish.needsUpdate = true;
  }
  if(dynamic) {
    mesh.frustumCulled = false;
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
  const source = geometryFor(shape);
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
      const {x:lx,y:ly,z:lz}=point;
      direction.fromBufferAttribute(source.attributes.normal,j);
      const {x:nx,y:ny,z:nz}=direction;
      direction.divide(size).normalize().applyQuaternion(rotation);
      point.applyQuaternion(rotation);
      const a=point.x+x,c=point.y+y,e=point.z+z;
      attrs.position.setXYZ(index,a,c,e);
      attrs.normal.setXYZ(index,direction.x,direction.y,direction.z);
      attrs.bakedColor.setXYZ(index,r,g,b);
      attrs.surface.setXYZW(index,power,type,0,strength);
      if(type===2) {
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
  const camera = new T.OrthographicCamera(-90,90,90,-90,1,360);
  camera.position.copy(sun).multiplyScalar(180);
  camera.position.z+=11;
  camera.up.set(0,0,1);
  camera.lookAt(0,0,11);
  camera.updateMatrixWorld();
  uniforms.sunClip.value.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
  const target = new T.WebGLRenderTarget(2048,2048);
  target.depthTexture = new T.DepthTexture(2048,2048,T.UnsignedIntType);
  const onlyDepth = new T.MeshBasicMaterial({colorWrite:false,side:T.DoubleSide});
  scene.overrideMaterial = onlyDepth;
  renderer.setRenderTarget(target);
  renderer.render(scene,camera);
  renderer.setRenderTarget(null);
  scene.overrideMaterial=null;
  onlyDepth.dispose();
  uniforms.shadeMap.value=target.depthTexture;
  return target;
}

export function createView(canvas,world) {
  const renderer = new T.WebGLRenderer({canvas,antialias:false,powerPreference:'high-performance'});
  const gl=renderer.getContext(), debug=gl.getExtension('WEBGL_debug_renderer_info');
  const software=debug && /swiftshader|llvmpipe|software/i.test(gl.getParameter(debug.UNMASKED_RENDERER_WEBGL));
  const camera = new T.PerspectiveCamera(68,1,.088,480);
  camera.up.set(0,0,1);
  const scene = new T.Scene();
  const surfaces = new T.Scene();
  const uniforms = {
    clock:{value:0},pixels:{value:1},sunrise:{value:0},sunDir:{value:sun},
    sunClip:{value:new T.Matrix4()},shadeMap:{value:null},
    patina:{value:makePatina()},lightMap:{value:makeLightField(world)},
    player:{value:new T.Vector3(0,0,999)}
  };
  const material = new T.ShaderMaterial({uniforms,vertexShader:viewVertex,fragmentShader:viewFragment});
  const bins = new Map(), conditions=new Map();
  for(const row of world) {
    const [kind,x,y,,,,,,,,,,,tag]=row;
    if(kind==='light') continue;
    let group;
    if(!tag) group='s'+Math.round(x/36)+','+Math.round(y/36);
    else if(tag[0]==='p') group='player';
    else if(tag==='car') group=tag;
    else {
      group='devices';
      if(!conditions.has(tag)){
        const [slot,val] = tag.slice(1).split(':').map(Number);
        conditions.set(tag,{mode:tag[0],slot,val});
      }
    }
    const key=group+'/'+kind;
    if(!bins.has(key)) bins.set(key,{group,kind,rows:[]});
    bins.get(key).rows.push(row);
  }
  const moving={player:[],car:[],devices:[]};
  for(const {group,kind,rows} of bins.values()){
    const animated = !!moving[group];
    const result = software && !animated ? staticGeometry(rows,kind,material) : batch(rows,kind,material,animated);
    if(animated) {
      moving[group].push(result.update);
      scene.add(result.mesh);
    } else surfaces.add(result.mesh);
  }
  const shade = captureSun(renderer,surfaces,uniforms);
  scene.add(surfaces,skyDome(uniforms),driftingSnow(uniforms,software?920:1860),lanternBlooms(world,uniforms));
  const poseActor = actorRenderer();
  const origin = new T.Matrix4(), lift = new T.Matrix4();
  const devices = new Map(),cars=new Map([['car',lift]]);
  let first = true, lastLift=-1;
  function render(eye,actor,state,time,dt) {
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
    const motion = poseActor(actor,time,Math.min(.12,dt||0));
    for(const update of moving.player) update(motion);
    if(actor) uniforms.player.value.set(actor.x,actor.y,actor.z);
    else uniforms.player.value.set(0,0,999);
    uniforms.sunrise.value=t;
    uniforms.clock.value=time;
    camera.position.set(eye.x,eye.y,eye.z);
    camera.rotation.set(Math.PI/2+eye.pitch,0,eye.yaw-Math.PI/2,'ZXY');
    renderer.render(scene,camera);
  }
  function resize() {
    const width=canvas.clientWidth||window.innerWidth,height=canvas.clientHeight||window.innerHeight;
    const dpr = Math.min(window.devicePixelRatio||1,1.6,Math.sqrt((software?535000:3400000)/(width*height)));
    camera.aspect=width/height;
    camera.fov=68+18*Math.max(0,Math.min(1,1.8-camera.aspect*1.8));
    camera.updateProjectionMatrix();
    const realHeight = Math.max(1,Math.floor(height*dpr));
    renderer.setSize(Math.max(1,Math.floor(width*dpr)),realHeight,false);
    uniforms.pixels.value=realHeight;
  }
  function dispose() {
    scene.traverse(obj=>{if(obj.geometry) obj.geometry.dispose(); if(obj.material) obj.material.dispose(); if(obj.isInstancedMesh)obj.dispose();});
    shade.dispose();
    uniforms.patina.value.dispose();
    uniforms.lightMap.value.dispose();
    renderer.dispose();
  }
  resize();
  return {render,resize,camera,dispose};
}
