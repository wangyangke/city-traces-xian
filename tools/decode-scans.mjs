/* Convert publicly licensed Scan the World meshes to portable, uncompressed LOD source. */
import {readFileSync, writeFileSync, mkdirSync} from "node:fs";
import {createRequire} from "node:module";
import {resolve} from "node:path";

const require = createRequire(new URL("../design/package.json", import.meta.url));
const {createDecoderModule} = require("draco3d");
const {MeshoptSimplifier} = require("meshoptimizer");
const decoderModule = await createDecoderModule({});
await MeshoptSimplifier.ready;
const [input, output] = process.argv.slice(2);
if (!input || !output) throw new Error("node tools/decode-scans.mjs SCAN_DIRECTORY MESH_DIRECTORY");
mkdirSync(output, {recursive: true});

function decode(filename) {
  const file = readFileSync(filename);
  const jsonLength = file.readUInt32LE(12);
  const metadata = JSON.parse(file.toString("utf8",20,20+jsonLength));
  const primitive = metadata.meshes[0].primitives[0];
  const clip = primitive.extensions.KHR_draco_mesh_compression;
  const view = metadata.bufferViews[clip.bufferView];
  const start = 28 + jsonLength + (view.byteOffset || 0);
  const raw = file.subarray(start, start + view.byteLength);
  const source = new decoderModule.DecoderBuffer();
  const engine = new decoderModule.Decoder();
  const mesh = new decoderModule.Mesh();
  try {
    source.Init(new Int8Array(raw.buffer, raw.byteOffset, raw.length), raw.length);
    const status = engine.DecodeBufferToMesh(source, mesh);
    if (!status.ok()) throw new Error(status.error_msg());
    const attribute = engine.GetAttributeByUniqueId(mesh, clip.attributes.POSITION);
    const floats = new decoderModule.DracoFloat32Array();
    const triplet = new decoderModule.DracoInt32Array();
    try {
      engine.GetAttributeFloatForAllPoints(mesh, attribute, floats);
      const positions = Float32Array.from({length: floats.size()}, (_, i) => floats.GetValue(i));
      const indices = new Uint32Array(mesh.num_faces() * 3);
      for (let i = 0; i < mesh.num_faces(); i++) {
        engine.GetFaceFromMesh(mesh, i, triplet);
        indices.set([triplet.GetValue(0), triplet.GetValue(1), triplet.GetValue(2)], i * 3);
      }
      return {positions, indices};
    } finally {
      decoderModule.destroy(triplet);
      decoderModule.destroy(floats);
    }
  } finally {
    decoderModule.destroy(mesh);
    decoderModule.destroy(engine);
    decoderModule.destroy(source);
  }
}

for (const name of ["guard","officer","infantry"]) {
  for (const [lod, size, maxTriangles] of [["near","500",24500],["mid","100",2900],["far","100",710]]) {
    const {positions, indices} = decode(resolve(input, name + "-" + size + ".glb"));
    const [simplified] = MeshoptSimplifier.simplify(indices, positions, 3,
      Math.min(maxTriangles * 3, indices.length), 0.055);
    const compact = [];
    const remap = new Map();
    const indexBuffer = Array.from(simplified, source => {
      if (!remap.has(source)) {
        remap.set(source, compact.length / 3);
        compact.push(...positions.subarray(source * 3, source * 3 + 3));
      }
      return remap.get(source);
    });
    writeFileSync(resolve(output, name + "-" + lod + ".json"), JSON.stringify({positions: compact, indices: indexBuffer}));
    console.log(name, lod, indexBuffer.length / 3, "triangles");
  }
}
