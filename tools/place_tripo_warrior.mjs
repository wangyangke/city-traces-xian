/** Fit one Tripo sculpture in meters and instantiate it at selected foreground stations. */
import {createRequire} from "node:module";
import {mkdirSync} from "node:fs";
import {dirname} from "node:path";

const require = createRequire(new URL("../design/package.json", import.meta.url));
const {NodeIO, getBounds} = require("@gltf-transform/core");
const {ALL_EXTENSIONS} = require("@gltf-transform/extensions");
const {mergeDocuments, prune, textureCompress, unpartition} = require("@gltf-transform/functions");
const {MeshoptDecoder} = require("meshoptimizer");
const draco = require("draco3d");
const sharp = require("sharp");

const [raw, layout, standalone, composed, angle="0"] = process.argv.slice(2);
if (!raw || !layout || !standalone || !composed) {
  throw new Error("Usage: node tools/place_tripo_warrior.mjs tripo.glb pit-layout.glb warrior.glb pit-one.glb [yaw-degrees]");
}
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  "draco3d.decoder": await draco.createDecoderModule(),
  "meshopt.decoder": MeshoptDecoder,
});
const warrior = await io.read(raw);
for (const extension of warrior.getRoot().listExtensionsUsed()) {
  if (["KHR_draco_mesh_compression","EXT_meshopt_compression"].includes(extension.extensionName)) extension.dispose();
}
const source = warrior.getRoot().getDefaultScene() || warrior.getRoot().listScenes()[0];
const {min, max} = getBounds(source);
const height = 1.77;
const sourceHeight = max[1]-min[1];
if (!(sourceHeight > 0)) throw new Error("Empty statue geometry");
const fit = height / sourceHeight;
const pivot = warrior.createNode("Sculpture scale and foot origin")
  .setScale([fit, fit, fit])
  .setTranslation([-(min[0]+max[0])/2*fit, -min[1]*fit, -(min[2]+max[2])/2*fit]);
const rad = Number(angle) * Math.PI / 180;
const statue = warrior.createNode("Tripo Qin warrior").setRotation([0, Math.sin(rad/2), 0, Math.cos(rad/2)]);
for (const node of [...source.listChildren()]) {
  source.removeChild(node);
  pivot.addChild(node);
}
source.addChild(statue.addChild(pivot));
for (const material of warrior.getRoot().listMaterials()) {
  material.setMetallicFactor(0).setRoughnessFactor(.89);
}
await warrior.transform(
  textureCompress({encoder:sharp, resize:[2048, 2048], quality:92, effort:5}),
  prune(),
);
for (const file of [standalone,composed]) mkdirSync(dirname(file),{recursive:true});
await io.write(standalone,warrior);
console.log("Unit-scaled warrior bounds",JSON.stringify(getBounds(source)));

const world = await io.read(layout);
const stage = world.getRoot().getDefaultScene();
const imported = mergeDocuments(world, warrior);
const trunk = imported.get(statue);

function duplicate(node) {
  const copy = world.createNode(node.getName()).setTranslation(node.getTranslation())
    .setRotation(node.getRotation()).setScale(node.getScale()).setMesh(node.getMesh());
  for (const child of node.listChildren()) copy.addChild(duplicate(child));
  return copy;
}

for (const address of ["Warrior 053","Warrior 080"]) {
  const base = stage.listChildren().find(node=>node.getName()===address);
  if (!base) throw new Error("Missing foreground station " + address);
  const root=world.createNode("Tripo "+address).setTranslation(base.getTranslation());
  root.addChild(duplicate(trunk));
  stage.addChild(root);
  base.dispose();
}
imported.get(source).dispose();
await world.transform(prune(), unpartition());
await io.write(composed,world);
console.log("Tripo meshes placed at the two foreground stations");
