// worxboard studio: the still images of the site, rendered from the same model as the 3D viewer (model.js)
// with lighting the live viewer cannot afford. The metal reflects a room of soft boxes, the key light moves
// across its own soft box between samples so its shadows come out soft, and every image is the mean of many
// jittered samples. site/studio/render.py serves this page at the root of a built site and asks for each
// shot in three passes, which it composites over a backdrop:
//   beauty  the model on black, with bloom and tone mapping
//   matte   how much of each pixel the model covers, white on black
//   shadow  the shadow the model throws on the floor, black on white
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { FullScreenQuad } from "three/addons/postprocessing/Pass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { TexturePass } from "three/addons/postprocessing/TexturePass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { LAYERS, buildModel } from "./model.js";

const FLOOR_LAYER = 1;        // the shadow catcher: only the shadow pass looks at this layer
const ROOM = 100;             // size of the soft-box room, in the units of the shot's `env.boxes`
const LIGHT_DISTANCE = 4000;  // mm from the subject to the key and rim lights
const GOLDEN_ANGLE = Math.PI * (3 - Math.sqrt(5));
const BLACK = new THREE.Color(0x000000), WHITE = new THREE.Color(0xffffff);

const canvas = document.getElementById("canvas");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping;   // Khronos PBR Neutral keeps the anodize colours true

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(20, 1, 1, 20000);
camera.up.set(0, 0, 1);

const key = new THREE.DirectionalLight(0xffffff, 1);
key.castShadow = true;
key.shadow.mapSize.set(4096, 4096);
key.shadow.bias = -0.0003;
const rim = new THREE.DirectionalLight(0xdde6ff, 0);
const fill = new THREE.HemisphereLight(0xffffff, 0x1a1a1a, 0);
scene.add(key, key.target, rim, rim.target, fill);

const floor = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShadowMaterial({ color: 0x000000, opacity: 1 }));
floor.receiveShadow = true;
floor.layers.set(FLOOR_LAYER);
scene.add(floor);

const model = await buildModel(() => {});
scene.add(model.root);
const modelMaterials = new Set();
model.root.traverse((o) => { if (o.material) modelMaterials.add(o.material); });
const coverage = new THREE.MeshBasicMaterial({ color: 0xffffff });

const environments = new Map();
/** A black room with soft boxes in it: what the metal and the keycaps reflect. Cached per box list. */
function environment(boxes) {
  const id = JSON.stringify(boxes);
  if (environments.has(id)) return environments.get(id);
  const room = new THREE.Scene();
  room.add(new THREE.Mesh(new THREE.BoxGeometry(ROOM, ROOM, ROOM), new THREE.MeshBasicMaterial({ color: 0x030303, side: THREE.BackSide })));
  for (const { at, size, power } of boxes) {
    const panel = new THREE.Mesh(new THREE.PlaneGeometry(...size), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
    panel.material.color.setScalar(power);
    panel.position.set(...at);
    panel.lookAt(0, 0, 0);
    room.add(panel);
  }
  const pmrem = new THREE.PMREMGenerator(renderer);
  const texture = pmrem.fromScene(room, 0.015).texture;
  pmrem.dispose();
  environments.set(id, texture);
  return texture;
}

// ---------- sampling ----------
/** Point i of n, spread evenly over the unit disc (a Vogel spiral). */
function disc(i, n) {
  const r = Math.sqrt((i + 0.5) / n), a = i * GOLDEN_ANGLE;
  return [r * Math.cos(a), r * Math.sin(a)];
}

/** The i-th value of the van der Corput sequence in `base`, in [0, 1): a sub-pixel offset. */
function radicalInverse(i, base) {
  let f = 1, x = 0;
  for (let k = i + 1; k > 0; k = Math.floor(k / base)) { f /= base; x += f * (k % base); }
  return x;
}

/** Two unit vectors at right angles to `axis` and to each other. */
function basis(axis) {
  const side = new THREE.Vector3().crossVectors(axis, new THREE.Vector3(0, 0, 1));
  if (side.lengthSq() < 1e-6) side.set(1, 0, 0);
  side.normalize();
  return [side, new THREE.Vector3().crossVectors(side, axis).normalize()];
}

// ---------- one shot ----------
/** Centre of the whole visible model ("model"), or of the first part whose description starts with `at`. */
function anchor(at) {
  model.root.updateMatrixWorld(true);
  if (at === "model") return model.box().getCenter(new THREE.Vector3());
  const part = model.pickable.find((m) => m.userData.info.startsWith(at));
  if (!part) throw new Error(`studio: no part is described as "${at}…"`);
  return new THREE.Box3().setFromObject(part).getCenter(new THREE.Vector3());
}

function poseModel(spec) {
  model.setFinish(spec.finish);
  model.setPose({ scene: spec.scene, spread: 0, explode: spec.explode, legs: spec.legs, swing: spec.swing });
  model.setVisible({ ...Object.fromEntries(LAYERS.map((l) => [l, true])), legs: true, legends: true, edges: false });
  model.setSection(false);
  model.setGlow(spec.glow.effect, spec.glow.hue, spec.glow.level, spec.glow.time);
  const box = model.box();
  const size = box.getSize(new THREE.Vector3());
  const centre = box.getCenter(new THREE.Vector3());
  const reach = Math.max(size.x, size.y) * 1.2;
  floor.position.set(centre.x, centre.y, box.min.z - 0.05);
  floor.scale.setScalar(reach * 8);
  Object.assign(key.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: LIGHT_DISTANCE * 2 });
  key.shadow.camera.updateProjectionMatrix();
}

/** The camera and lights of a shot, and the jitter of each sample: sub-pixel, lens aperture, key soft box. */
function rig(spec, w, h) {
  const view = spec.camera;
  const target = anchor(view.at).add(new THREE.Vector3(...view.offset));
  const back = new THREE.Vector3(...view.dir).normalize();
  const [lensX, lensY] = basis(back);
  const keyDir = new THREE.Vector3(...spec.key.dir).normalize();
  const [softX, softY] = basis(keyDir);
  camera.fov = view.fov;
  camera.aspect = w / h;
  camera.near = view.dist / 20;
  camera.far = view.dist * 20;
  key.intensity = spec.key.intensity;
  rim.intensity = spec.rim.intensity;
  rim.position.copy(target).addScaledVector(new THREE.Vector3(...spec.rim.dir).normalize(), LIGHT_DISTANCE);
  rim.target.position.copy(target);
  fill.intensity = spec.fill;
  scene.environment = environment(spec.env.boxes);
  scene.environmentIntensity = spec.env.intensity;
  return (i, n) => {
    const [ax, ay] = disc(i, n);
    camera.position.copy(target).addScaledVector(back, view.dist)
      .addScaledVector(lensX, ax * view.aperture / 2).addScaledVector(lensY, ay * view.aperture / 2);
    camera.lookAt(target);
    camera.setViewOffset(w, h, -view.shift[0] * w + radicalInverse(i, 2) - 0.5, -view.shift[1] * h + radicalInverse(i, 3) - 0.5, w, h);
    const [kx, ky] = disc((i * 37) % n, n);   // a different order than the lens, so the two do not correlate
    const dir = keyDir.clone().addScaledVector(softX, kx * spec.key.soft).addScaledVector(softY, ky * spec.key.soft).normalize();
    key.position.copy(target).addScaledVector(dir, LIGHT_DISTANCE);
    key.target.position.copy(target);
    key.target.updateMatrixWorld();
  };
}

// ---------- accumulation and output ----------
const shaderQuad = (fragmentShader, uniforms) => new FullScreenQuad(new THREE.ShaderMaterial({
  uniforms,
  vertexShader: "varying vec2 vUv;\nvoid main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader,
}));
// ("sample" would be the natural name for the new frame, but GLSL ES 3.00 reserves it)
const average = shaderQuad("uniform sampler2D sum, frame; uniform float weight; varying vec2 vUv;\n" +
  "void main() { gl_FragColor = mix(texture2D(sum, vUv), texture2D(frame, vUv), weight); }",
{ sum: { value: null }, frame: { value: null }, weight: { value: 1 } });
const copy = shaderQuad("uniform sampler2D map; varying vec2 vUv;\nvoid main() { gl_FragColor = texture2D(map, vUv); }",
  { map: { value: null } });

let targets = null;
/** The render targets and the post-processing chain of one image size, made once per size. */
function sizeTargets(w, h) {
  if (targets?.w === w && targets?.h === h) return;
  if (targets) { targets.sample.dispose(); targets.sums.forEach((t) => t.dispose()); targets.composer.dispose(); targets.bloom.dispose(); }
  const sample = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType });
  const sums = [0, 1].map(() => new THREE.WebGLRenderTarget(w, h, { type: THREE.FloatType, depthBuffer: false }));
  const composer = new EffectComposer(renderer);
  composer.setPixelRatio(1);
  composer.setSize(w, h);
  const source = new TexturePass(null);
  const bloom = new UnrealBloomPass(new THREE.Vector2(w, h), 1, 0, 1);
  composer.addPass(source);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());
  targets = { w, h, sample, sums, composer, source, bloom };
}

/** Render n jittered samples of the scene; returns the render target that holds their mean. */
function accumulate(place, n) {
  const u = average.material.uniforms;
  let [read, write] = targets.sums;
  for (let i = 0; i < n; i++) {
    place(i, n);
    renderer.setRenderTarget(targets.sample);
    renderer.render(scene, camera);
    u.sum.value = read.texture;
    u.frame.value = targets.sample.texture;
    u.weight.value = 1 / (i + 1);
    renderer.setRenderTarget(write);
    average.render(renderer);
    [read, write] = [write, read];
  }
  renderer.setRenderTarget(null);
  return read;
}

/** The mean on the canvas as it is: a mask, linear 0..1, no tone mapping. */
function showRaw(mean) {
  copy.material.uniforms.map.value = mean.texture;
  copy.render(renderer);
  return canvas.toDataURL("image/png");
}

/** The mean on the canvas with bloom over the lit LEDs, tone-mapped and in sRGB. */
function showBeauty(mean, spec) {
  targets.source.map = mean.texture;
  Object.assign(targets.bloom, spec.bloom);
  renderer.toneMappingExposure = spec.exposure;
  targets.composer.render();
  return canvas.toDataURL("image/png");
}

function beautyPass(place, spec) {
  scene.background = BLACK;
  camera.layers.set(0);
  return showBeauty(accumulate(place, spec.samples), spec);
}

function mattePass(place, spec) {
  scene.background = BLACK;
  camera.layers.set(0);
  scene.overrideMaterial = coverage;
  model.setGlow(spec.glow.effect, spec.glow.hue, 0, spec.glow.time);   // the light is not a solid
  try {
    return showRaw(accumulate(place, spec.samples));
  } finally {
    scene.overrideMaterial = null;
    model.setGlow(spec.glow.effect, spec.glow.hue, spec.glow.level, spec.glow.time);
  }
}

/** The floor alone, with the model hidden from the camera but still in the light's shadow map. */
function shadowPass(place, spec) {
  scene.background = WHITE;
  camera.layers.set(0);
  camera.layers.enable(FLOOR_LAYER);
  const saved = [...modelMaterials].map((m) => [m, m.colorWrite, m.depthWrite]);
  for (const [m] of saved) { m.colorWrite = false; m.depthWrite = false; }
  try {
    return showRaw(accumulate(place, spec.samples));
  } finally {
    for (const [m, colorWrite, depthWrite] of saved) Object.assign(m, { colorWrite, depthWrite });
  }
}

window.studio = {
  /** Render one shot (render.py writes the spec); returns its three passes as PNG data URLs. */
  shot(spec) {
    const [w, h] = spec.size;
    renderer.setSize(w, h, false);
    sizeTargets(w, h);
    poseModel(spec);
    const place = rig(spec, w, h);
    return { beauty: beautyPass(place, spec), matte: mattePass(place, spec), shadow: shadowPass(place, spec) };
  },
};
document.documentElement.dataset.studio = "ready";
