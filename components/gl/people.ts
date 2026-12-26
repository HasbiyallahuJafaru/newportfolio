import * as THREE from "three";
import type { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

import { loadModel } from "./load";

// The cast, modelled in blender/people.py. Everybody's joints sit at the same
// heights; the first UV set says which limb each vertex follows and how much,
// and the vertex shader does the walking. One draw call per outfit,
// however many people are wearing it.

export const FIGURES = [
  "kaftan", "riga", "shirt", "office", "student", "trader", "hijab", "ankara", "dress", "blazer", "boy", "girl",
] as const;
export type Figure = (typeof FIGURES)[number];

/** Model units are metres; the town is built at roughly 0.43 of that. */
export const TOWN_SCALE = 0.43;
export const isChild = (f: Figure) => f === "boy" || f === "girl";

const HEAD = /* glsl */ `
attribute vec2 limb;      // x: limb / 8, y: 1 - how much it follows
attribute vec4 act;       // x: phase, y: walking 0..1, z: arm raised 0..1, w: head turn
uniform float uTime;
vec2 swing(vec2 yz, float a){ float c = cos(a), s = sin(a); return vec2(yz.x * c - yz.y * s, yz.x * s + yz.y * c); }
void pose(inout vec3 p, inout vec3 n){
  float id = floor(limb.x * 8.0 + 0.5), k = 1.0 - limb.y;
  float ph = act.x, w = act.y, idle = 1.0 - w;
  float side = (id == 1.0 || id == 4.0) ? 1.0 : -1.0;
  if (id == 1.0 || id == 2.0) {
    float s = sin(ph) * side;
    // the knee gives as the leg comes through
    float bend = max(0.0, cos(ph) * side) * 0.95 * w * smoothstep(0.57, 0.43, p.y);
    vec2 b = swing(vec2(p.y - 0.5, p.z), bend);
    p.y = b.x + 0.5; p.z = b.y; n.yz = swing(n.yz, bend);
    float a = -s * 0.46 * w * k;
    vec2 q = swing(vec2(p.y - 0.93, p.z), a);
    p.y = q.x + 0.93; p.z = q.y; n.yz = swing(n.yz, a);
  } else if (id == 3.0 || id == 4.0) {
    float a = sin(ph) * side * 0.42 * w + sin(uTime * 1.1 + ph) * 0.025 * idle;
    if (id == 4.0) a -= act.z * (0.95 + 0.16 * sin(uTime * 3.1 + ph));
    float elbow = smoothstep(1.22, 1.1, p.y) * -(0.22 * w + (id == 4.0 ? act.z * 0.75 : 0.0));
    vec2 b = swing(vec2(p.y - 1.16, p.z), elbow);
    p.y = b.x + 1.16; p.z = b.y; n.yz = swing(n.yz, elbow);
    a *= k;
    vec2 q = swing(vec2(p.y - 1.44, p.z), a);
    p.y = q.x + 1.44; p.z = q.y; n.yz = swing(n.yz, a);
  } else if (id == 5.0) {
    float a = (act.w + sin(uTime * 0.37 + ph * 1.7) * 0.22 * idle) * k;
    float c = cos(a), s = sin(a);
    p.xz = vec2(p.x * c + p.z * s, -p.x * s + p.z * c);
    n.xz = vec2(n.x * c + n.z * s, -n.x * s + n.z * c);
  } else if (id == 6.0) {
    float drop = clamp((0.93 - p.y) / 0.8, 0.0, 1.0);
    // cloth follows whichever leg is forward on each side
    p.z += drop * (sin(ph) * 0.075 * w * clamp(-p.x * 9.0, -1.0, 1.0) + sin(uTime * 1.3 + ph) * 0.006);
    p.x += drop * sin(ph) * 0.012 * w;
  }
  p.y += (abs(cos(ph)) * 0.028 - 0.014) * w;
  if (id == 0.0 || id >= 3.0) p.y += sin(uTime * 1.7 + ph) * 0.0035 * idle * smoothstep(0.8, 1.3, p.y);
}`;

const inject = (s: { vertexShader: string; uniforms: Record<string, THREE.IUniform> }, uTime: THREE.IUniform, normals: boolean) => {
  s.uniforms.uTime = uTime;
  s.vertexShader = s.vertexShader.replace("#include <common>", `#include <common>\n${HEAD}`);
  s.vertexShader = normals
    ? s.vertexShader
        .replace("#include <beginnormal_vertex>", "#include <beginnormal_vertex>\nvec3 posed = position; pose( posed, objectNormal );")
        .replace("#include <begin_vertex>", "vec3 transformed = posed;")
    : s.vertexShader.replace("#include <begin_vertex>", "vec3 transformed = position; vec3 unusedN = vec3( 0.0 ); pose( transformed, unusedN );");
};

export type Person = {
  who: Figure;
  pos: THREE.Vector3;
  /** Heading: 0 faces +Z. */
  yaw: number;
  scale: number;
  phase: number;
  walk: number;
  arm: number;
  turn: number;
};

export type Crowd = {
  group: THREE.Group;
  people: Person[];
  /** Write everyone's position and pose to the GPU. */
  flush(time: number): void;
  dispose(): void;
};

export async function loadFigures(loader: GLTFLoader, url: string) {
  const gltf = await loadModel(loader, url);
  gltf.scene.updateMatrixWorld(true);
  const out: Partial<Record<Figure, THREE.BufferGeometry>> = {};
  gltf.scene.traverse((n) => {
    const m = n as THREE.Mesh;
    if (!m.isMesh) return;
    // A node with several primitives nests its meshes one level down.
    const name = (m.name.startsWith("who_") ? m.name : m.parent!.name).slice(4) as Figure;
    // The file stores quantised positions; the shader needs real metres.
    const src = m.geometry, p = src.getAttribute("position"), v = new THREE.Vector3();
    const pos = new Float32Array(p.count * 3);
    for (let i = 0; i < p.count; i++) v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld).toArray(pos, i * 3);
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.setAttribute("normal", src.getAttribute("normal"));
    g.setAttribute("color", src.getAttribute("color"));
    g.setAttribute("limb", src.getAttribute("uv"));
    if (src.getAttribute("uv1")) g.setAttribute("skinUv", src.getAttribute("uv1"));
    g.setIndex(src.index);
    out[name] = g;
  });
  return out as Record<Figure, THREE.BufferGeometry>;
}

/**
 * @param light patches the material the way the surrounding scene is lit.
 */
export function createCrowd(
  figures: Record<Figure, THREE.BufferGeometry>,
  people: Person[],
  light: (m: THREE.MeshStandardMaterial) => THREE.MeshStandardMaterial,
  shadows: boolean,
): Crowd {
  const uTime = { value: 0 };
  const mat = light(new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide }));
  const lit = mat.onBeforeCompile.bind(mat), key = mat.customProgramCacheKey();
  mat.onBeforeCompile = (s, r) => { lit(s, r); inject(s, uTime, true); };
  mat.customProgramCacheKey = () => `${key}-walk`;
  const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  depth.onBeforeCompile = (s) => inject(s, uTime, false);

  const group = new THREE.Group();
  const sets: { mesh: THREE.InstancedMesh; act: THREE.InstancedBufferAttribute; list: Person[] }[] = [];
  for (const who of FIGURES) {
    const list = people.filter((p) => p.who === who);
    if (!list.length) continue;
    const geo = figures[who].clone();
    const act = new THREE.InstancedBufferAttribute(new Float32Array(list.length * 4), 4);
    act.setUsage(THREE.DynamicDrawUsage);
    geo.setAttribute("act", act);
    const mesh = new THREE.InstancedMesh(geo, mat, list.length);
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    mesh.frustumCulled = false;
    mesh.castShadow = mesh.receiveShadow = shadows;
    mesh.customDepthMaterial = depth;
    group.add(mesh);
    sets.push({ mesh, act, list });
  }

  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), up = THREE.Object3D.DEFAULT_UP;
  return {
    group,
    people,
    flush(time) {
      uTime.value = time;
      for (const { mesh, act, list } of sets) {
        list.forEach((p, i) => {
          mesh.setMatrixAt(i, m.compose(p.pos, q.setFromAxisAngle(up, p.yaw), s.setScalar(p.scale)));
          act.setXYZW(i, p.phase, p.walk, p.arm, p.turn);
        });
        mesh.instanceMatrix.needsUpdate = act.needsUpdate = true;
      }
    },
    dispose() {
      for (const { mesh } of sets) { mesh.geometry.dispose(); mesh.dispose(); }
      mat.dispose();
      depth.dispose();
    },
  };
}
