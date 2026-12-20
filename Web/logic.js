export function campaign(binary) {
  const api = new WebAssembly.Instance(new WebAssembly.Module(binary)).exports;
  const state=new Int32Array(api.memory.buffer,api.words(),api.wordCount());
  const bytes=new Uint8Array(api.memory.buffer), utf8=new TextDecoder();
  const text=ptr=>utf8.decode(bytes.subarray(ptr,bytes.indexOf(0,ptr)));
  const sites=Array.from({length:12},(_,i)=>({
    bit:api.point(i,0),x:api.point(i,1),y:api.point(i,2),
    name:text(api.district(i,0)),mission:text(api.district(i,1)),evidence:text(api.district(i,2))
  }));
  return {state,sites, start:api.begin, place:api.positions, tick:api.step, leave:api.left,
    card:(who,id)=>text(api.readCard(who,id)), act:(who,id,dir)=>text(api.input(who,id,dir))};
}
