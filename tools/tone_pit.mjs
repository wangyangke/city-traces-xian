/** Calibrate the modeled Pit One hall and clay to the neutral colors in gallery photographs. */
import {createRequire} from 'node:module';
const require = createRequire(new URL('../design/package.json', import.meta.url));
const {NodeIO} = require('@gltf-transform/core');
const {ALL_EXTENSIONS} = require('@gltf-transform/extensions');
const {prune} = require('@gltf-transform/functions');
const sharp = require('sharp');

const [input, output] = process.argv.slice(2);
if (!input || !output) throw new Error('Usage: node tools/tone_pit.mjs source.glb output.glb');
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const document = await io.read(input);
const root = document.getRoot();
const space = root.getDefaultScene();
const findMaterial = name => root.listMaterials().find(material => material.getName() === name);
const colors = {
  'Excavation ground':'8B8174', 'Rammed earth · worn strata':'84796D', 'Broken ridge cap':'A29686',
  'Deep earthen seams':'726555', 'Paving 1':'8C8072', 'Paving 2':'847B71', 'Paving 3':'92877A',
  'Paving 4':'7D746A', 'Paving 5':'746D61', 'Concrete viewing deck':'757D7B',
  'Roof sheeting':'354047', 'Steel trusses':'778286', 'Exhibition hall plaster':'A3A9A6',
  'Clerestory panes':'D3E5ED', 'Balustrade':'444B4D', 'Exposed timber remnants':'594D3F',
  'guard · aged terracotta':'918779', 'officer · aged terracotta':'928C86', 'infantry · aged terracotta':'9A8E81',
};
function linearRGB(hex) {
  return hex.match(/../g).map(component => {
    const s = Number.parseInt(component,16)/255;
    return s <= .04045 ? s/12.92 : ((s+.055)/1.055)**2.4;
  });
}
for (const [name, tone] of Object.entries(colors)) {
  const material = findMaterial(name);
  if (!material) throw new Error(`Expected Pit One material ${name}`);
  material.setBaseColorFactor([...linearRGB(tone), 1]);
}
findMaterial('Roof sheeting').setEmissiveFactor(linearRGB('1A242C'));
findMaterial('Clerestory panes').setEmissiveFactor(linearRGB('A7C3D3'));

const size = 512;
const specks = Buffer.alloc(size*size*3);
const relief = Buffer.alloc(size*size*3);
let seed = 287148372;
const field = new Float32Array(size*size);
for (let y=0; y<size; y++) {
  for (let x=0; x<size; x++) {
    seed = (Math.imul(1664525,seed) + 1013904223) >>> 0;
    const fine = seed / 4294967296 - .5;
    const xx = x / size * Math.PI * 2;
    const yy = y / size * Math.PI * 2;
    const seam = Math.sin(7*yy + Math.sin(2*xx)*.35);
    const broad = Math.sin(3*xx + 2*yy)*.44 + Math.cos(5*xx - 3*yy)*.32;
    const value = 213 + broad*19 + seam*3 + fine*39;
    const index=y*size+x;
    specks.set([value, value, value],3*index);
    field[index]=fine*.62 + broad*.3 + seam*.11;
  }
}
const clamp8 = value => Math.max(0, Math.min(255, Math.round(value)));
for(let y=0; y<size; y++) {
  for(let x=0; x<size; x++) {
    const dx = field[y*size+(x+1)%size]-field[y*size+(x+size-1)%size];
    const dy = field[((y+1)%size)*size+x]-field[((y+size-1)%size)*size+x];
    relief.set([clamp8(128-dx*38),clamp8(128+dy*38), 253],3*(y*size+x));
  }
}
const textureOptions = {raw:{width:size,height:size,channels:3}};
const grain = document.createTexture('Fine loess aggregate').setMimeType('image/jpeg')
  .setImage(await sharp(specks,textureOptions).jpeg({quality:87}).toBuffer());
const rough = document.createTexture('Fine loess relief').setMimeType('image/jpeg')
  .setImage(await sharp(relief,textureOptions).jpeg({quality:92,chromaSubsampling:'4:4:4'}).toBuffer());
for (const name of ['Excavation ground','Rammed earth · worn strata','Broken ridge cap','Deep earthen seams']) {
  findMaterial(name).setBaseColorTexture(grain).setNormalTexture(rough).setNormalScale(.62);
}

if (!space.listChildren().some(node => node.getName()==='Roof daylight strip')) {
  const vertices=[];
  for(let z=-51; z<12; z+=1.65) {
    const start=z+.12;
    const end=z+1.55;
    vertices.push(-.62,14.24,start, .62,14.24,start, .62,14.24,end,
      -.62,14.24,start, .62,14.24,end, -.62,14.24,end);
  }
  const buffer=root.listBuffers()[0];
  const position=document.createAccessor().setType('VEC3').setArray(Float32Array.from(vertices)).setBuffer(buffer);
  const normal=document.createAccessor().setType('VEC3')
    .setArray(Float32Array.from({length:vertices.length},(_, i) => i%3===1 ? -1 : 0)).setBuffer(buffer);
  const panel=document.createMaterial('Roof daylight').setBaseColorFactor([.28,.35,.40,1])
    .setMetallicFactor(0).setDoubleSided(true).setEmissiveFactor([.58,.70,.75]);
  const primitive=document.createPrimitive().setAttribute('POSITION',position).setAttribute('NORMAL',normal).setMaterial(panel);
  const mesh=document.createMesh('Glazed roof ridge').addPrimitive(primitive);
  space.addChild(document.createNode('Roof daylight strip').setMesh(mesh));
}
await document.transform(prune());
await io.write(output,document);
