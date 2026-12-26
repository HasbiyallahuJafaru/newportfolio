import * as THREE from "three";
import { picture } from "./load";

// Real surfaces for a model that only stores flat colours.
//
// blender/surfaces.mjs packs a dozen scanned materials into two strips; the
// fourth byte of each vertex colour says which one a face is made of. They are
// projected straight on from the model's own coordinates, so nothing needs
// texture UVs, and the whole site shares one set: 130 KB on a phone.

const LAYERS = 13;
/** Metres per repeat, normal strength, share of the scan's own colour, sheen. */
const SPEC: [number, number, number, number][] = [
  [1, 0, 0, 0.42], // paint, plastic, skin
  [3.2, 0.7, 0.75, 1], // painted plaster
  [2.6, 1.5, 1.0, 1], // earth render
  [3.4, 0.9, 1.0, 1], // asphalt
  [1.9, 1.1, 0.8, 1], // interlocking pavers
  [2.6, 1.0, 0.85, 1], // grass
  [1.3, 0.5, 0.95, 0.8], // oak
  [0.42, 0.7, 0.8, 1], // linen
  [2.4, 1.3, 0.9, 1], // laterite
  [0.9, 1.1, 0.7, 1], // bark
  [2.6, 0.7, 0.8, 1], // concrete
  [1.3, 1.0, 0.7, 0.8], // corrugated iron
  [1.2, 0.3, 0.8, 0.5], // terrazzo
  [1, 0, 0, 0.62], // leaf
  [1, 0, 0, 0.3], // brass and steel
  [1, 0, 0, 0.5], // skin
];

export type Surfaces = { c: THREE.DataArrayTexture; n: THREE.DataArrayTexture; dispose(): void };

const strip = async (url: string, aniso: number) => {
  const res = await fetch(await picture(url));
  if (!res.ok) throw new Error(`${res.status} ${url}`);
  const img = await createImageBitmap(await res.blob(), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const w = img.width, h = img.height;
  const cv = document.createElement("canvas");
  cv.width = w;
  cv.height = h;
  const g = cv.getContext("2d", { willReadFrequently: true })!;
  g.drawImage(img, 0, 0);
  img.close();
  const t = new THREE.DataArrayTexture(new Uint8Array(g.getImageData(0, 0, w, h).data.buffer), w, w, LAYERS);
  cv.width = cv.height = 0;
  t.format = THREE.RGBAFormat;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = aniso;
  t.needsUpdate = true;
  return t;
};

export async function loadSurfaces(small: boolean, aniso: number): Promise<Surfaces> {
  const tag = small ? "-256" : "";
  const [c, n] = await Promise.all([strip(`/town/surf-c${tag}.webp`, aniso), strip(`/town/surf-n${tag}.webp`, small ? 2 : aniso)]);
  return { c, n, dispose() { c.dispose(); n.dispose(); } };
}

type Shader = { vertexShader: string; fragmentShader: string; uniforms: Record<string, THREE.IUniform> };

/**
 * @param metres how many metres one model unit stands for
 * @param rigid false for figures, whose limbs turn: they keep a smooth normal
 * @param skin the photographed skin, for figures seen close to
 * @param indoors walls are clean and floors are polished; outside, walls
 *   darken where they meet the ground
 */
export function dress(s: Shader, surf: Surfaces, metres: number, rigid: boolean, indoors: boolean, skin?: THREE.Texture) {
  s.uniforms.uSurfC = { value: surf.c };
  s.uniforms.uSurfN = { value: surf.n };
  if (skin) s.uniforms.uSkin = { value: skin };
  s.vertexShader = s.vertexShader
    .replace("#include <common>", `#include <common>\nvarying vec3 vSP; varying vec3 vSN;${skin ? "attribute vec2 skinUv; varying vec2 vSkin;" : ""}`)
    .replace("#include <begin_vertex>", `#include <begin_vertex>\nvSP = position * ${metres.toFixed(3)}; vSN = normal;${skin ? "vSkin = skinUv;" : ""}`);
  const spec = SPEC.map((v) => `vec4(${v.map((x) => x.toFixed(3)).join(",")})`).join(",");
  s.fragmentShader = s.fragmentShader
    .replace("#include <common>", /* glsl */ `#include <common>
      precision highp sampler2DArray;
      uniform sampler2DArray uSurfC, uSurfN;
      ${rigid ? "uniform mat3 normalMatrix;" : ""}
      varying vec3 vSP; varying vec3 vSN;
      ${skin ? "uniform sampler2D uSkin; varying vec2 vSkin;" : ""}
      const vec4 SPEC[16] = vec4[16](${spec});
      vec3 surfBump = vec3(0.0); float surfRough = 0.6; float surfId = 0.0;`)
    .replace("#include <color_fragment>", /* glsl */ `
      diffuseColor.rgb *= vColor.rgb;
      {
        surfId = floor(vColor.a * 15.0 + 0.5);
        vec4 sp = SPEC[int(surfId)];
        surfRough = sp.w;
        ${skin ? "if (surfId == 15.0) diffuseColor.rgb = min(vec3(1.0), texture2D(uSkin, vSkin).rgb * vColor.rgb * 2.1);" : ""}
        if (surfId > 0.5 && surfId < 12.5) {
          vec3 a = abs(vSN), px = dFdx(vSP), py = dFdy(vSP), T, B; vec2 uv, dx, dy;
          if (a.y > max(a.x, a.z)) { uv = vSP.xz; dx = px.xz; dy = py.xz; T = vec3(1.,0.,0.); B = vec3(0.,0.,1.); }
          else if (a.x > a.z) { uv = vSP.zy; dx = px.zy; dy = py.zy; T = vec3(0.,0.,1.); B = vec3(0.,1.,0.); }
          else { uv = vSP.xy; dx = px.xy; dy = py.xy; T = vec3(1.,0.,0.); B = vec3(0.,1.,0.); }
          float k = 1.0 / sp.x;
          vec3 c = textureGrad(uSurfC, vec3(uv * k, surfId), dx * k, dy * k).rgb; c *= c * 4.0;
          vec3 n = textureGrad(uSurfN, vec3(uv * k, surfId), dx * k, dy * k).rgb;
          c = mix(vec3(dot(c, vec3(0.3, 0.59, 0.11))), c, 0.45);
          diffuseColor.rgb *= mix(vec3(1.0), c, sp.z${indoors ? " * (surfId == 1.0 ? 0.35 : 1.0)" : ""});
          surfBump = (T * (n.x * 2.0 - 1.0) + B * (n.y * 2.0 - 1.0)) * sp.y;
          surfRough = clamp(n.z * sp.w, 0.08, 1.0);
          // the same wall is never one even shade across its whole length
          float slow = textureGrad(uSurfC, vec3(uv * k * 0.13, 1.0), dx * k * 0.13, dy * k * 0.13).g; slow *= slow * 4.0;
          diffuseColor.rgb *= mix(1.0, slow, surfId == 3.0 || surfId == 5.0 || surfId == 8.0 ? 1.3 : ${indoors ? "0.2" : "0.7"});
          ${!indoors && rigid ? "if (surfId < 2.5) diffuseColor.rgb *= mix(vec3(0.80, 0.735, 0.66), vec3(1.0), smoothstep(0.1, 1.5, vSP.y + (slow - 1.0) * 2.5));" : ""}
        }
        ${indoors ? "if (vSN.y > 0.9 && vSP.y < 0.012 && surfId != 7.0) { surfRough = surfRough * 0.3 + 0.06; surfBump *= 0.25; }" : ""}
      }`)
    .replace("#include <metalnessmap_fragment>", "float metalnessFactor = surfId == 14.0 ? 1.0 : surfId == 11.0 ? 0.5 : 0.0;")
    .replace("#include <roughnessmap_fragment>", "float roughnessFactor = surfRough;")
    .replace("#include <normal_fragment_maps>", rigid ? "normal = normalize( normal + normalMatrix * surfBump );" : "normal = normalize( normal + mat3( viewMatrix ) * surfBump * 0.6 );");
}

/** Packed files keep quantised positions; projection needs plain ones. */
export function unpack(m: THREE.Mesh, base?: THREE.Matrix4) {
  const g = m.geometry, p = g.getAttribute("position"), v = new THREE.Vector3();
  const mat = base ? base.clone().multiply(m.matrixWorld) : m.matrixWorld;
  const pos = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) v.fromBufferAttribute(p, i).applyMatrix4(mat).toArray(pos, i * 3);
  const out = new THREE.BufferGeometry();
  for (const [k, a] of Object.entries(g.attributes)) if (k !== "position") out.setAttribute(k, a);
  out.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  out.setIndex(g.index);
  return out;
}
