import * as THREE from "three";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";

const cachedScenes = new Map();
function loadModel(asset, payload) {
  if (!cachedScenes.has(asset)) {
    const model = Promise.resolve().then(() => {
      if (!payload) throw new Error(`Missing scene ${asset}`);
      const modelBytes = Uint8Array.from(atob(payload), c => c.charCodeAt(0));
      return new GLTFLoader().parseAsync(modelBytes.buffer, "");
    }).catch(error => { cachedScenes.delete(asset); throw error; });
    cachedScenes.set(asset, model);
  }
  return cachedScenes.get(asset);
}

export function mount(host, site, payload, onLoad, onFailure, onProject) {
  const outdoors = site.environment === "outdoor";
  const captured = site.photogrammetry === true;
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({antialias:true, alpha:false, powerPreference:"high-performance"});
  } catch (error) {
    queueMicrotask(() => onFailure(error));
    return {view() {}, dispose() {}};
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));
  renderer.setClearColor(outdoors ? 0xc9d7d9 : 0x8c806f);
  renderer.toneMapping = captured ? THREE.NoToneMapping : THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = outdoors ? 1.09 : 1.08;
  renderer.shadowMap.enabled = !captured;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  host.append(renderer.domElement);
  const scene = new THREE.Scene();
  if (!outdoors) scene.fog = new THREE.FogExp2(0x9da4a4,.010);
  const fill = new THREE.HemisphereLight(0xe5edf4,0x6f6960,outdoors ? 1.88 : 1.84);
  const key = new THREE.DirectionalLight(0xf9f4eb,outdoors ? 2.62 : 2.17);
  if (outdoors) key.position.set(-59,88,65);
  else key.position.set(-11,19,5);
  key.target.position.set(0,0,-8);
  key.castShadow = true;
  key.shadow.mapSize.set(1536,1536);
  const extent = outdoors ? 95 : 18;
  Object.assign(key.shadow.camera,{left:-extent,right:extent,top:extent,bottom:-extent,near:1,far:outdoors ? 240 : 47});
  key.shadow.normalBias = .036;
  key.shadow.bias = -.00014;
  const back = new THREE.DirectionalLight(0xc2d8f0,.80);
  back.position.set(7,11,-23);
  scene.add(fill,key,key.target,back);
  const camera = new THREE.PerspectiveCamera(49,1,.05,captured ? 900 : outdoors ? 360 : 92);
  const direction = new THREE.Vector3();
  const angles = new THREE.Spherical();
  const anchor = new THREE.Vector3();
  let pointer;
  let activePoint;
  let disposed = false;
  let ready = false;
  let lastWidth = 0;
  let lastHeight = 0;
  function paint() {
    if (disposed || !ready) return;
    const width = host.clientWidth, height = host.clientHeight;
    if (!width || !height) return;
    if (width !== lastWidth || height !== lastHeight) {
      camera.aspect = width/height;
      camera.updateProjectionMatrix();
      renderer.setSize(width,height,false);
      lastWidth = width;
      lastHeight = height;
    }
    renderer.render(scene,camera);
    if (!activePoint || !onProject) return;
    anchor.fromArray(activePoint.anchor).project(camera);
    const visible = Math.abs(anchor.x) < .96 && Math.abs(anchor.y) < .92 && Math.abs(anchor.z) < 1;
    onProject(visible ? [(anchor.x+1)*50,(1-anchor.y)*50] : null);
  }
  function view(viewpoint) {
    activePoint = viewpoint.discovery;
    camera.position.fromArray(viewpoint.eye);
    direction.fromArray(viewpoint.look).sub(camera.position).normalize();
    angles.setFromVector3(direction);
    camera.lookAt(direction.add(camera.position));
    paint();
  }
  const ray = renderer.domElement;
  ray.addEventListener("pointerdown", event => {
    pointer = [event.clientX,event.clientY];
    ray.setPointerCapture(event.pointerId);
  });
  ray.addEventListener("pointermove", event => {
    if (!pointer) return;
    angles.theta -= (event.clientX-pointer[0])*.004;
    angles.phi += (event.clientY-pointer[1])*.004;
    angles.makeSafe();
    camera.lookAt(direction.setFromSpherical(angles).add(camera.position));
    pointer = [event.clientX,event.clientY];
    paint();
  });
  function release() { pointer = undefined; }
  ray.addEventListener("pointerup",release);
  ray.addEventListener("lostpointercapture",release);
  const resize = new ResizeObserver(paint);
  resize.observe(host);
  view(site.views[0]);
  loadModel(site.asset,payload).then(file => {
    if (disposed) return;
    const model = file.scene.clone(true);
    model.traverse(object => {
      if (object.isMesh) {
        const sky = object.name.includes("Open_sky") || object.name.includes("Open sky");
        object.castShadow = !sky && (outdoors || object.name.includes("Warrior"));
        object.receiveShadow = !sky;
      }
    });
    scene.add(model);
    renderer.shadowMap.needsUpdate = true;
    ready = true;
    paint();
    onLoad();
  }).catch(error => { if (!disposed) onFailure(error); });
  return {view, repaint: paint, dispose() {
    disposed = true; resize.disconnect(); renderer.dispose(); renderer.forceContextLoss(); ray.remove();
  }};
}
