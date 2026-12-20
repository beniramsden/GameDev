import {build} from 'esbuild';
import {readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('../',import.meta.url)));
const options={bundle:true,write:false,minify:true,target:'es2021',legalComments:'inline',
  loader:{'.wasm':'binary','.jpg':'dataurl','.webp':'dataurl','.png':'dataurl','.ttf':'dataurl'}};
const js=await build({...options,entryPoints:['Web/main.js'],format:'iife'});
const css=await build({...options,entryPoints:['Web/app.css']});
let page=await readFile('Web/index.html','utf8');
page=page.replace('/*STYLE*/',()=>css.outputFiles[0].text)
         .replace('/*SCRIPT*/',()=>js.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'));
const licenses=await Promise.all(['node_modules/three/LICENSE','node_modules/peerjs/LICENSE','Web/fonts/cinzel-LICENSE.txt','Web/fonts/barlowcondensed-LICENSE.txt','Web/textures/CREDITS.md'].map(async f=>f+'\n'+await readFile(f,'utf8')));
page+='\n<!--\n'+licenses.join('\n').replaceAll('--','—')+'\n-->\n';
await writeFile('Frostwake.html',page);
console.log('Standalone Frostwake.html built, '+(Buffer.byteLength(page)/1048576).toFixed(2)+' MiB');
