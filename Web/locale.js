import rules from '../Content/Data/de-rules.json' with {type:'json'};
import games from '../Content/Data/de-games.json' with {type:'json'};
import story from '../Content/Data/de-story.json' with {type:'json'};
import ui from '../Content/Data/de-ui.json' with {type:'json'};

// Player-facing text stays local. The host sends canonical English feedback,
// so language changes never modify the run or the other player's clues.
const de={...games,...rules,...story,...ui};
const buckets=new Map();
for(const key of Object.keys(de).sort((a,b)=>b.length-a.length)){
  if(!key.trim()) continue;
  if(!buckets.has(key[0]))buckets.set(key[0],[]);
  buckets.get(key[0]).push(key);
}
const letter=c=>c && /[a-zA-Z]/.test(c);
const cache=new Map();
export let german=false;
try{ german=localStorage.getItem('frostwake.lang')==='de' }catch{}
export function tr(s){
  if(!german||!s)return s;
  if(Object.hasOwn(de,s))return de[s];
  if(cache.has(s))return cache.get(s);
  // Only one pass. A translated word must never be parsed as another clue.
  let out='';
  for(let i=0;i<s.length;){
    const key=buckets.get(s[i])?.find(k=>s.startsWith(k,i)
      && !(letter(k[0])&&letter(s[i-1]))
      && !(letter(k.at(-1))&&letter(s[i+k.length])));
    if(key){out+=de[key];i+=key.length}
    else out+=s[i++];
  }
  if(cache.size>3000)cache.clear();
  cache.set(s,out);return out;
}
export function initLanguage(){
  const originals=new Map(),picker=document.getElementById('language');
  const nodes=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  while(nodes.nextNode()){
    const node=nodes.currentNode;
    if(node.parentElement.tagName!=='SCRIPT'&&node.data.trim())originals.set(node,node.data);
  }
  function apply(){
    document.documentElement.lang=german?'de':'en';
    document.title='Frostwake · '+tr('The Last Crossing');
    picker.value=document.documentElement.lang;
    for(const [node,source] of originals){
      if(node.isConnected)node.data=source.replace(source.trim(),()=>tr(source.trim()));
    }
  }
  picker.onchange=()=>{
    german=picker.value==='de';
    try{localStorage.setItem('frostwake.lang',picker.value)}catch{}
    apply();
  };
  apply();
}
