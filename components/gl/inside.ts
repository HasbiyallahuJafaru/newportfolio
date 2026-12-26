import * as THREE from "three";
import type { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { loadModel, loadPicture } from "./load";
import { dress, unpack, type Surfaces } from "./surface";
import { createCrowd, isChild, type Crowd, type Figure, type Person } from "./people";

// The insides. One room per building, modelled and lit in blender/rooms.py and
// fetched only when somebody walks up to the door. A room never turns, so its
// light is entirely baked; the people in it get a cheap match of that light.

const RANGE = 1.6; // same as rooms.py
const D = 6;
/** Rooms share the town's screens; the shop on the last plot shows number 11. */
export const roomScreen = (room: number) => (room === 10 ? 11 : room);

type Spot = { who: Figure; x: number; z: number; yaw: number; arm?: number };

// x to the right, z towards the visitor, in metres; yaw 0 faces the visitor.
const STAFF: Spot[][] = [
  [{ who: "dress", x: -1.35, z: 1.55, yaw: 0.35, arm: 0.5 }, { who: "girl", x: -2.35, z: 1.45, yaw: 2.7 }, { who: "boy", x: 2.05, z: 0.75, yaw: -0.35 }],
  [{ who: "blazer", x: 2.05, z: 0.75, yaw: -0.15, arm: 0.35 }, { who: "riga", x: -1.05, z: 1.7, yaw: 0.5 }],
  [{ who: "trader", x: 1.5, z: 1.3, yaw: -0.25, arm: 0.55 }],
  [{ who: "office", x: -1.7, z: 1.7, yaw: 0.6, arm: 0.3 }, { who: "hijab", x: 2.75, z: 1.35, yaw: -0.5 }],
  [{ who: "student", x: -1.55, z: 1.35, yaw: 0.5, arm: 0.4 }],
  [{ who: "ankara", x: 1.95, z: 1.5, yaw: 2.3 }, { who: "shirt", x: -1.45, z: 1.75, yaw: 0.4 }],
  [{ who: "hijab", x: -1.55, z: 1.5, yaw: 0.45 }, { who: "kaftan", x: 2.1, z: 1.45, yaw: -0.35 }],
  [{ who: "office", x: -1.35, z: 1.4, yaw: 0.35, arm: 0.45 }],
  [{ who: "blazer", x: 2.3, z: 0.8, yaw: -0.2, arm: 0.35 }, { who: "riga", x: -0.95, z: 1.35, yaw: 0.3 }],
  [{ who: "student", x: -1.6, z: 1.5, yaw: 0.45, arm: 0.45 }, { who: "ankara", x: 2.7, z: 1.4, yaw: -0.5 }],
  [{ who: "trader", x: 1.6, z: 1.2, yaw: -0.2, arm: 0.6 }, { who: "dress", x: -1.35, z: 1.75, yaw: 0.45 }],
];
/** How bright the people are: the edit suite and the hotel keep the lights low. */
const DIM: Record<number, number> = { 4: 0.66, 8: 0.86 };

/** The stock room is white on white: hold it back a little. */
const EXPOSE: Record<number, number> = { 2: 0.86 };

export type Room = {
  scene: THREE.Scene;
  /** Point the camera. look is -1..1 on both axes; arrive runs 0..1. */
  frame(camera: THREE.PerspectiveCamera, aspect: number, look: THREE.Vector2, arrive: number, time: number, still: boolean): void;
  dispose(): void;
};

let skin: Promise<THREE.Texture> | null = null;
let blob: THREE.CanvasTexture | null = null;
const contact = () => {
  if (blob) return blob;
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d")!;
  const r = g.createRadialGradient(32, 32, 2, 32, 32, 32);
  r.addColorStop(0, "rgba(30,20,16,0.55)");
  r.addColorStop(0.45, "rgba(30,20,16,0.26)");
  r.addColorStop(1, "rgba(30,20,16,0)");
  g.fillStyle = r;
  g.fillRect(0, 0, 64, 64);
  return (blob = new THREE.CanvasTexture(c));
};

export async function loadRoom(
  room: number,
  loader: GLTFLoader,
  tex: THREE.TextureLoader,
  screen: THREE.Material,
  figures: Promise<Record<Figure, THREE.BufferGeometry>>,
  surf: Surfaces,
  renderer: THREE.WebGLRenderer,
  small: boolean,
): Promise<Room> {
  const id = String(room).padStart(2, "0");
  // One skin for every room, kept once fetched.
  skin ??= loadPicture(tex, small ? "/town/skin-1024.webp" : "/town/skin.webp").then((t) => {
    t.flipY = false;
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    return t;
  }).catch((e) => { skin = null; throw e; });
  const [gltf, light, cast, face] = await Promise.all([
    loadModel(loader, `/town/rooms/${id}.glb`),
    loadPicture(tex, `/town/rooms/${id}.webp`),
    figures,
    skin,
  ]);
  light.flipY = false;
  light.channel = 1;
  light.colorSpace = THREE.SRGBColorSpace;
  light.anisotropy = 4;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xdcebf4); // the sky in the window
  // Everything the eye reads as light is in the bake. What the bake can't hold
  // is added here: grain that catches the window, and a soft mirror of the room.
  const power = (RANGE * (EXPOSE[room] ?? 1) * 0.95).toFixed(3);
  const baked = new THREE.MeshStandardMaterial({ vertexColors: true, lightMap: light });
  baked.onBeforeCompile = (s) => {
    dress(s, surf, 1, true, true);
    s.fragmentShader = s.fragmentShader
      .replace("#include <lights_fragment_begin>", `#include <lights_fragment_begin>
        reflectedLight.directDiffuse = vec3( 0.0 ); reflectedLight.directSpecular = vec3( 0.0 );`)
      .replace("#include <lights_fragment_maps>", `
        vec3 lm = texture2D( lightMap, vLightMapUv ).rgb;
        lm *= ${power} * ( 0.55 + 0.6 * lm.g ); // deepen the corners, keep the window
        irradiance = lm * PI * max( 0.35, 1.0 + dot( surfBump, vec3( -0.5, 0.75, 0.45 ) ) * 0.9 );
        #ifdef USE_ENVMAP
          // Bend the reflection to the walls, so it sits still as you move.
          vec3 r = inverseTransformDirection( normalize( mix( reflect( -geometryViewDir, geometryNormal ), geometryNormal, pow2( material.roughness ) ) ), viewMatrix );
          vec3 lo = ( vec3( -3.6, 0.0, 0.0 ) - vSP ) / r, hi = ( vec3( 3.6, 3.5, 6.6 ) - vSP ) / r, far = max( lo, hi );
          r = vSP + r * max( 0.0, min( min( far.x, far.y ), far.z ) ) - vec3( 0.0, 1.5, 3.0 );
          radiance += textureCubeUV( envMap, normalize( r ), material.roughness ).rgb * smoothstep( 0.0, 0.45, lm.g );
        #endif`);
  };
  baked.customProgramCacheKey = () => `room-baked-${power}`;
  const glow = new THREE.MeshBasicMaterial({ vertexColors: true, color: new THREE.Color(4, 3.7, 3.2) });
  gltf.scene.updateMatrixWorld(true);
  const shellGroup = new THREE.Group();
  gltf.scene.traverse((n) => {
    const m = n as THREE.Mesh;
    if (!m.isMesh) return;
    const name = (m.material as THREE.Material).name;
    shellGroup.add(new THREE.Mesh(unpack(m), name.startsWith("screen") ? screen : name === "lamp" ? glow : baked));
  });
  scene.add(shellGroup);
  // The room, seen from its middle, is what its floor and tables reflect.
  const pm = new THREE.PMREMGenerator(renderer);
  const mirror = pm.fromScene(scene, 0.015, 0.1, 30, { size: 256, position: new THREE.Vector3(0, 1.5, 3) });
  pm.dispose();
  baked.envMap = mirror.texture;
  baked.needsUpdate = true;

  const dim = DIM[room] ?? 1;
  const window_ = new THREE.DirectionalLight(0xfff0dc, 2.6 * dim);
  window_.position.set(-3, 3.2, 3.4);
  scene.add(window_);
  const people: Person[] = STAFF[room].map((p, i) => ({
    who: p.who, pos: new THREE.Vector3(p.x, 0, p.z), yaw: p.yaw, scale: isChild(p.who) ? 0.72 : 1,
    phase: i * 2.4 + room, walk: 0, arm: p.arm ?? 0, turn: 0,
  }));
  const crowd: Crowd = createCrowd(cast, people, (m) => {
    m.onBeforeCompile = (s) => {
      dress(s, surf, 1, false, true, face);
      s.fragmentShader = s.fragmentShader.replace(
        "#include <lights_fragment_maps>",
        `irradiance += vec3( ${(0.92 * dim).toFixed(3)}, ${(0.88 * dim).toFixed(3)}, ${(0.85 * dim).toFixed(3)} ) * PI * ( 0.8 + 0.2 * normal.y );`,
      );
    };
    m.customProgramCacheKey = () => `room-${dim}`;
    return m;
  }, false);
  scene.add(crowd.group);
  const shade = new THREE.MeshBasicMaterial({ map: contact(), transparent: true, depthWrite: false });
  const disc = new THREE.PlaneGeometry(1.05, 0.95).rotateX(-Math.PI / 2);
  for (const p of people) {
    const s = new THREE.Mesh(disc, shade);
    s.position.set(p.pos.x + 0.05, 0.026, p.pos.z);
    s.scale.setScalar(p.scale);
    scene.add(s);
  }

  const at = new THREE.Vector3();
  return {
    scene,
    frame(camera, aspect, look, arrive, time, still) {
      const tall = aspect < 1;
      // Wide enough for the website to fit across a phone.
      const across = 2 * Math.atan(2.02 / (D - 0.35));
      camera.fov = THREE.MathUtils.radToDeg(tall ? 2 * Math.atan(Math.tan(across / 2) / aspect) : Math.max(0.78, 2 * Math.atan(3.35 / D / aspect)));
      camera.position.set(look.x * 0.75, 1.62 + look.y * 0.12, D - 0.35 + (1 - arrive) * 0.9);
      at.set(camera.position.x + Math.sin(look.x * 0.95) * 5, camera.position.y - 0.02 - look.y * 1.1, camera.position.z - Math.cos(look.x * 0.95) * 5);
      camera.lookAt(at);
      camera.updateProjectionMatrix();
      for (const p of people) {
        // They notice you: heads follow, within reason.
        const to = Math.atan2(camera.position.x - p.pos.x, camera.position.z - p.pos.z) - p.yaw;
        const want = THREE.MathUtils.clamp(Math.atan2(Math.sin(to), Math.cos(to)), -0.9, 0.9);
        p.turn += (want * (Math.abs(to) < 1.7 ? 1 : 0) - p.turn) * (still ? 1 : 0.05);
      }
      crowd.flush(still ? 0 : time);
    },
    dispose() {
      mirror.dispose();
      shellGroup.traverse((n) => (n as THREE.Mesh).geometry?.dispose());
      crowd.dispose();
      disc.dispose();
      [baked, glow, shade].forEach((m) => m.dispose());
      light.dispose();
    },
  };
}
