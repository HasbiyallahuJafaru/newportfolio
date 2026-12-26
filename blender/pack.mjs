import { NodeIO } from '@gltf-transform/core';import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { dedup, weld, prune, quantize, reorder, simplifyPrimitive, joinPrimitives } from '@gltf-transform/functions';import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';import fs from 'fs';
// node pack.mjs in.glb out.glb [ratio]   ratio thins the mesh, for figures seen from across the town
const [,,i,o,ratio]=process.argv;await MeshoptEncoder.ready;await MeshoptSimplifier.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder});
const d=await io.read(i);
const figures=d.getRoot().listNodes().every(n=>n.getName().startsWith('who_'));
// The screens are the only parts that use the first UV set for a texture.
// Figures keep theirs: it says which limb a vertex belongs to.
if(!figures)for(const m of d.getRoot().listMeshes())for(const p of m.listPrimitives()){
  const n=p.getMaterial().getName();if(!n.startsWith('screen'))p.setAttribute('TEXCOORD_0',null);
  if(n.startsWith('screen')||n==='glass')p.setAttribute('COLOR_0',null);
  if(n.startsWith('screen')||n==='glass'||n==='lamp')p.setAttribute('TEXCOORD_1',null);
}
// Which scanned surface a face gets is decided by its colour (surfaces.json)
// and travels in the colour's spare fourth byte, as layer / 15.
const T=JSON.parse(fs.readFileSync(new URL('./surfaces.json',import.meta.url),'utf8'));
const lin=v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4;
const scheme=T[figures?'people':d.getRoot().listNodes().some(n=>n.getName()==='tower')?'town':'room'];
const pal=Object.entries(T.colours).map(([n,h])=>[n,[0,2,4].map(k=>lin(parseInt(h.slice(k,k+2),16)/255))]);
const layer=(r,g,b,seen)=>{const key=(r*4096|0)+','+(g*4096|0)+','+(b*4096|0);if(seen.has(key))return seen.get(key);
  // Two names can share a colour, so prefer one this scheme mentions.
  const near=pal.map(([n,c])=>[Math.abs(c[0]-r)+Math.abs(c[1]-g)+Math.abs(c[2]-b)-(n in scheme?1e-4:0),n]).sort((a,b)=>a[0]-b[0])[0];
  const v=near[0]<.004?(scheme[near[1]]??scheme['*']??0):0;seen.set(key,v);return v};
const seen=new Map(),plain=new Set(['keke','car','cube']);
for(const node of d.getRoot().listNodes()){const m=node.getMesh();if(!m)continue;
  for(const p of m.listPrimitives()){if(figures&&!p.getAttribute('TEXCOORD_1')?.getArray().some((v,i)=>i%2===0&&v))p.setAttribute('TEXCOORD_1',null); // from afar, skin is in the vertex colours
    const c=p.getAttribute('COLOR_0');if(!c)continue;const skin=figures&&p.getAttribute('TEXCOORD_1'),t=[0,0];
    const n=c.getCount(),out=new Uint8Array(n*4),e=[];const mat=p.getMaterial().getName();
    for(let i=0;i<n;i++){c.getElement(i,e);for(let k=0;k<3;k++)out[i*4+k]=Math.round(Math.min(1,e[k])*255);
      if(skin)skin.getElement(i,t);
      out[i*4+3]=(t[0]?15:mat==='leaf'?13:plain.has(node.getName())?0:node.getName().startsWith('tree_')?9:layer(e[0],e[1],e[2],seen))*17}
    p.setAttribute('COLOR_0',d.createAccessor().setType('VEC4').setArray(out).setNormalized(true).setBuffer(d.getRoot().listBuffers()[0]))}}
// Thin everything but the faces, then make each figure one mesh again.
const thin=doc=>{for(const m of doc.getRoot().listMeshes()){const all=m.listPrimitives();
  for(const p of all)if(p.getMaterial().getName()!=='face')simplifyPrimitive(p,{simplifier:MeshoptSimplifier,ratio:+ratio,error:0.012,lockBorder:false});
  if(all.length>1){const one=all.find(p=>p.getMaterial().getName()!=='face').getMaterial();all.forEach(p=>p.setMaterial(one));const j=joinPrimitives(all);all.forEach(p=>{m.removePrimitive(p);p.dispose()});m.addPrimitive(j)}}};
await d.transform(prune({keepAttributes:true,keepLeaves:true}),dedup({propertyTypes:['Accessor']}),weld(),...(ratio?[thin]:[]),reorder({encoder:MeshoptEncoder}),quantize({quantizePosition:figures?12:14,quantizeTexcoord:16,quantizeColor:8,quantizeNormal:8}));
d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.FILTER});
await io.write(o,d);
for(const n of d.getRoot().listNodes())if(n.getMesh())console.log(n.getName(),n.getMesh().listPrimitives().map(p=>p.getMaterial().getName()+':'+p.getAttribute('POSITION').getCount()+(p.getAttribute('TEXCOORD_1')?'L':p.getAttribute('TEXCOORD_0')?'u':'')).join(' '));
console.log((fs.statSync(o).size/1024|0)+'KB');
