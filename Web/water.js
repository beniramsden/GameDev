// Vespera | The aqueduct. Draw moving water AFTER the opaque pass so
// reflection and refraction can sample the scene without reading a target
// that is being written. Ponds, streams and fountains all use the same pass.
import * as T from 'three';

export function isWater(row) {
  return !row[13] && row[0]!=='light' && (row[7]==='#4fadaa'||row[0].startsWith('m:water'));
}

const depthFunctions=`
  uniform sampler2D wallDepth;
  uniform vec2 pixel, clip;
  float distanceAt(vec2 st){
    float z=texture2D(wallDepth,st).r;
    return clip.x/(1.-z*(1.-clip.x/clip.y));
  }
`;
const waterVertex=`
  uniform float clock;
  varying vec3 world, normalW;
  uniform float cascade;
  void main(){
    world=position;
    normalW=normal;
    if(cascade>.5) {
      float g=sin(world.z*14.+clock*8.4)+.6*cos(world.z*27.+clock*14.);
      world.xy+=normal.xy*g*.0042;
    }
    gl_Position=projectionMatrix*viewMatrix*vec4(world,1.);
  }
`;
const waterPixel=`
  varying vec3 world, normalW;
  uniform vec3 sunDir;
  uniform float clock, cascade;
  uniform sampler2D stone, patina, shadeMap;
  uniform mat4 screenClip, sunClip;
  ${depthFunctions}
  float noiseAt(vec2 p){return texture2D(patina,p).r;}
  vec3 indoorReflection(vec3 r){
    float angle=length(r-sunDir);
    vec3 sky=mix(vec3(.546,.693,.726),vec3(.293,.533,.707),clamp(r.z,0.,1.));
    sky+=vec3(.51,.343,.201)*exp(-angle*4.);
    float town=1.-smoothstep(.03,.241,r.z);
    return mix(sky,vec3(.433,.346,.21),town);
  }
  vec3 reflected(vec3 d,vec3 sky){
    float t=.119;
    vec3 finalColor=sky;
    // Screen-space march. Fall back to the horizon where the reflected
    // ray exits the view, or lands behind the nearest visible surface.
    for(int i=0;i<STEPS;i++){
      t*=STRIDE;
      vec4 q=screenClip*vec4(world+d*t,1.);
      if(q.w<=.05)break;
      vec2 uv=q.xy/q.w*.5+.5;
      vec2 boundary=min(uv,1.-uv);
      float border=min(boundary.x,boundary.y);
      if(border<.003)break;
      float hit=q.w-distanceAt(uv);
      if(hit>.014&&hit<.14+.36*t){
        finalColor=mix(sky,texture2D(stone,uv).rgb,smoothstep(.004,.077,border));
        break;
      }
    }
    return finalColor;
  }
  // Cells of focused sunlight moving over submerged masonry.
  float caustics(vec2 p){
    vec2 id=floor(p),f=fract(p);
    vec2 pair=vec2(8.);
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
      vec2 k=vec2(float(i),float(j)),q=id+k;
      vec2 r=fract(vec2(q.x*.56984+q.y*.71288,q.x*.43872-q.y*.9314));
      vec2 pt=k+.5+.36*sin(6.283*r+clock*vec2(1.08,.97))-f;
      float a=dot(pt,pt);
      pair=vec2(min(pair.x,a),min(pair.y,max(pair.x,a)));
    }
    return 1.-smoothstep(.0,.109+fwidth(pair.y-pair.x)*.85,pair.y-pair.x);
  }
  void main(){
    vec2 uv=gl_FragCoord.xy*pixel;
    float z=1./gl_FragCoord.w;
    float behind=distanceAt(uv)-z;
    if(behind<=.001)discard;
    vec3 e=world-cameraPosition;
    float dist=length(e);
    vec3 ray=e/dist;
    vec2 dir=vec2(.48,.871);
    bool stream=cascade>.5;
    vec2 p=stream ? vec2(world.x+world.y,world.z*.63+clock*1.65) : world.xy;
    p*=mix(1.,.23,smoothstep(12.,55.,dist));
    float w=clock*.042;
    vec2 ripples=vec2(noiseAt(p*.23+w*dir),noiseAt(p*.271-w*dir.yx))-.5;
    ripples+=.37*(vec2(noiseAt(p*.73-ripples*.061-w),noiseAt(p*.63+w))-.5);
    ripples+=.082*cos(vec2(11.,7.)*p+clock*vec2(1.34,-1.81));
    vec3 n=normalize(normalW+vec3(ripples*(stream?1.28:.52),stream?ripples.x*.74:0.));
    if(dot(n,ray)>0.) n=-n;
    float angle=clamp(-dot(n,ray),0.,1.);
    float fresnel=.072+.883*pow(1.-angle,4.6);
    vec3 refl=reflect(ray,n);
    vec3 reflection=indoorReflection(refl);
    if(dist<58. && !stream)reflection=reflected(refl,reflection);
    vec3 refracted=refract(ray,n,.749);
    float height=stream?.046:clamp(behind*.49,.012,2.56);
    vec4 q=screenClip*vec4(world+height*refracted,1.);
    vec2 displaced=clamp(q.xy/q.w*.5+.5,pixel,1.-pixel);
    if(distanceAt(displaced)<z)displaced=uv;
    vec3 floorColor=texture2D(stone,displaced).rgb;
    vec3 extinction=exp(-height*vec3(3.4,1.82,1.24));
    vec3 absorption=mix(vec3(.079,.226,.278),vec3(.136,.484,.466),exp(-height*.93));
    vec3 bodyColor=mix(absorption,floorColor,extinction);
    vec3 sunPos=(sunClip*vec4(world,1.)).xyz*.5+.5;
    float light=step(sunPos.z-.001,texture2D(shadeMap,sunPos.xy).r);
    float haze=1.-exp(-dist*.005);
    float foam=stream?.21+.12*sin(p.y*37.+ripples.y*3.):1.-smoothstep(.0,.056,behind);
    float breakUp=clamp(.64+ripples.x*1.78,0.,1.);
    vec3 color=mix(bodyColor,reflection,fresnel);
    if(stream) {
      vec2 warp=uv+vec2(.008,-.004)*n.xy;
      color=mix(texture2D(stone,warp).rgb,reflection,.38+.42*fresnel);
      color=mix(color,vec3(.53,.711,.731),.16+.11*breakUp);
    }
    float caustic=0.;
    if(!stream&&dist<28.)caustic=caustics((world.xy+height*refracted.xy)*4.6+ripples*.19);
    float sunSpot=max(0.,dot(refl,sunDir));
    color+=light*vec3(1.,.89,.67)*(pow(sunSpot,384.)*2.1+.22*pow(sunSpot,19.));
    color+=vec3(.21,.225,.209)*caustic*(.33+.73*light)*(1.-haze);
    color+=vec3(.45,.512,.53)*foam*breakUp;
    color+=vec3(.012,.077,.087)*(1.-haze)*(.54+.46*light);
    gl_FragColor=vec4(mix(color,vec3(.651,.748,.779),haze),1.);
  }
`;

// Replace the static fountain spout markers with tapered sheets that follow
// a gravitational arc. Drops peel away at the lip and a second spray rises
// from each impact, with independent phase at every outlet.
function cascade(row,positions,seeds) {
  const [,x,y,z,w,,h,,angle]=row;
  const a=angle*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
  // Begin inside the raised water disk and clear its wider stone rim before
  // gravity pulls the stream down. Both tiers drain into the basin below.
  const dy=h*.987, rate=.41, drag=.155, radius=w*.493;
  const path=t=>{
    const d=t*(rate-drag*t)*dy-w*1.65;
    return new T.Vector3(x+c*d,y+s*d,z+dy*(.5-t*t)+.021*(1-t));
  };
  const rings=17,slices=8;
  const verts=[],indices=[];
  for(let k=0;k<=rings;k++){
    const t=k/rings,pt=path(t);
    const lean=Math.atan2(2*t,rate-2*drag*t);
    const r=radius*(.56+.78*Math.exp(-t*3.2));
    for(let j=0;j<slices;j++){
      const phi=Math.PI*2*j/slices;
      const along=Math.sin(phi)*r*Math.sin(lean);
      verts.push(pt.x+c*along-s*r*Math.cos(phi),
                 pt.y+s*along+c*r*Math.cos(phi),
                 pt.z+Math.cos(lean)*Math.sin(phi)*r);
      if(k<rings){
        const lo=k*slices+j,hi=k*slices+(j+1)%slices;
        indices.push(lo,lo+slices,hi,hi,lo+slices,hi+slices);
      }
    }
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(verts,3));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  for(let j=0;j<26;j++){
    const origin=path(j<11?.56:1);
    positions.push(origin.x,origin.y,origin.z);
    seeds.push(j*.61803+x*.117+y*.03,j*2.39996+a,j<11?0:1);
  }
  return geo;
}

function waterfallSpray(positions,seeds,uniforms){
  const geometry=new T.BufferGeometry();
  geometry.setAttribute('position',new T.Float32BufferAttribute(positions,3));
  geometry.setAttribute('seed',new T.Float32BufferAttribute(seeds,3));
  return new T.Points(geometry,new T.ShaderMaterial({
    uniforms,
    vertexShader:`
      attribute vec3 seed;
      uniform float clock,pixels;
      varying float fade;
      void main(){
        float t=fract(clock*(1.81+.28*sin(seed.y))+seed.x);
        vec3 p=position;
        p.xy+=vec2(cos(seed.y),sin(seed.y))*t*(.125+.17*seed.z);
        p.z+=mix(-.98*t*t,.66*t*(1.-t),seed.z);
        vec4 v=viewMatrix*vec4(p,1.);
        fade=(1.-smoothstep(8.,25.,-v.z))*sin(t*3.14159);
        gl_Position=projectionMatrix*v;
        gl_PointSize=clamp(.013*pixels/max(.25,-v.z),1.,6.);
      }
    `,
    fragmentShader:`
      ${depthFunctions}
      varying float fade;
      void main(){
        if(distanceAt(gl_FragCoord.xy*pixel)<1./gl_FragCoord.w)discard;
        if(length(gl_PointCoord-.5)>.46)discard;
        gl_FragColor=vec4(.841,.963,1.,fade*.71);
      }
    `,
    transparent:true,depthWrite:false
  }));
}

export function waterLayer(renderer,camera,world,meshes,opaque,pixel,shared,small) {
  const frame=new T.WebGLRenderTarget(1,1);
  const scene=new T.Scene();
  const uniforms={
    ...shared,pixel:{value:pixel},clip:{value:new T.Vector2(camera.near,camera.far)},
    screenClip:{value:new T.Matrix4()},stone:{value:opaque.texture},wallDepth:{value:opaque.depthTexture}
  };
  const settings={vertexShader:waterVertex,fragmentShader:waterPixel,
    defines:{STEPS:small?5:11,STRIDE:small?'2.34':'1.57'},side:T.DoubleSide};
  const pool=new T.ShaderMaterial({...settings,uniforms:{...uniforms,cascade:{value:0}}});
  const jet=new T.ShaderMaterial({...settings,uniforms:{...uniforms,cascade:{value:1}}});
  const positions=[],seeds=[];
  for(const row of world){
    if(!isWater(row)||row[0]==='ball')continue;
    const [kind,x,y,z,w,d,h,,yaw,pitch,roll]=row;
    let geometry;
    const falling=kind==='cyl'&&h>.35&&w<.24;
    if(falling)geometry=cascade(row,positions,seeds);
    else {
      if(kind==='cyl')geometry=new T.CylinderGeometry(.5,.5,1,40).rotateX(Math.PI/2);
      else if(meshes[kind]){
        geometry=new T.BufferGeometry();
        geometry.setAttribute('position',new T.Float32BufferAttribute(meshes[kind].p,3));
        geometry.setAttribute('normal',new T.Float32BufferAttribute(meshes[kind].n,3));
        geometry.setIndex(meshes[kind].i);
      } else geometry=new T.BoxGeometry();
      const rad=Math.PI/180;
      geometry.scale(w,d,h);
      geometry.applyMatrix4(new T.Matrix4().makeRotationFromEuler(new T.Euler(roll*rad,pitch*rad,yaw*rad,'ZYX')));
      geometry.translate(x,y,z);
    }
    scene.add(new T.Mesh(geometry,falling?jet:pool));
  }
  if(positions.length)scene.add(waterfallSpray(positions,seeds,uniforms));
  const restoreColor=new T.Color();
  return {
    target:frame,
    draw(){
      uniforms.screenClip.value.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
      renderer.setRenderTarget(frame);
      renderer.getClearColor(restoreColor);
      const alpha=renderer.getClearAlpha();
      renderer.setClearColor(0x000000,0);
      renderer.render(scene,camera);
      renderer.setClearColor(restoreColor,alpha);
    },
    dispose(){
      scene.traverse(obj=>{
        if(obj.geometry)obj.geometry.dispose();
        if(obj.isPoints)obj.material.dispose();
      });
      pool.dispose();jet.dispose();frame.dispose();
    }
  };
}
