import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { subscribe } from "@/lib/ticker";
import { loadRoom, roomScreen, type Room } from "./inside";
import { createSky } from "./sky";
import { dress, loadSurfaces, unpack, type Surfaces } from "./surface";
import { loadModel, loadPicture } from "./load";
import { createCrowd, FIGURES, isChild, loadFigures, TOWN_SCALE, type Person } from "./people";

// The town. Modelled in blender/town.py, lit by two things:
//
//  · a lightmap baked in Cycles holding only sky light and bounce, which does
//    not care which way the town is facing, and
//  · one live sun that stays put while the town turns under it, so shadows
//    sweep round the way they would on a turntable by a window.
//
// The camera never leaves its own frame of reference. Moving to a plot turns
// the town until that plot faces us, which is why every building can be framed
// with the same numbers.

export const PLOTS = 11;
const STEP = (Math.PI * 2) / PLOTS;
const FRONT = 10.2;
const FOV = 30;
const TAN = Math.tan(THREE.MathUtils.degToRad(FOV / 2));

/** Screens tall enough to scroll, as a multiple of their own height. */
export const TALL: Record<number, number> = { 0: 4, 1: 4, 3: 4, 8: 4, 9: 4 };

/** Height in pixels of the folded card along the bottom of a phone. */
const STRIP = 140;

/** Where each front door is, left or right of the middle of its building. */
const DOOR = [0, -1.2, 0, 0, -0.95, 0, 0, 0, 0, -1.2, -1.2];

export type TownState = {
  /** 0 = the whole town, 1..10 = a project, 11..15 = building steps. */
  stop: number;
  /** How far the reader is through the current stop, 0..1. */
  local: number;
  dusk: boolean;
  /** Phones: the card along the bottom is unfolded, so look a little lower. */
  lift: boolean;
};

export type Town = {
  set(state: Partial<TownState>): void;
  /** Start fetching a room before anyone asks to go in. */
  warm(room: number): void;
  /** Walk in. Resolves once the visitor is standing inside. */
  enter(room: number): Promise<void>;
  /** Walk back out. Resolves on the pavement. */
  leave(): Promise<void>;
  /** 3D points to pin labels to while inside. */
  pin(points: [number, number, number][], els: (HTMLElement | null)[]): void;
  /** Turn to face one of those points. */
  face(point: [number, number, number]): void;
  dispose(): void;
};

type Options = {
  container: HTMLElement;
  tag: HTMLElement | null;
  names: string[];
  reduceMotion: boolean;
  /** Covers the cut between the street and a room. */
  veil: HTMLElement | null;
  onPick(plot: number): void;
  /** Someone clicked the building they are standing in front of. */
  onDoor(room: number): void;
};

const clamp = THREE.MathUtils.clamp;
const lerp = THREE.MathUtils.lerp;
const smooth = (t: number) => t * t * t * (t * (t * 6 - 15) + 10);
const outBack = (t: number) => 1 + 2.1 * Math.pow(t - 1, 3) + 1.1 * Math.pow(t - 1, 2);
const damp = (a: number, b: number, k: number, dt: number) => lerp(a, b, 1 - Math.exp(-k * dt));

export async function createTown(o: Options): Promise<Town> {
  const { container } = o;
  const small = Math.min(window.innerWidth, window.innerHeight) < 700;

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
  let maxDpr = Math.min(window.devicePixelRatio || 1, small ? 2 : 1.75);
  renderer.setPixelRatio(maxDpr);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const canvas = renderer.domElement;
  canvas.style.cssText = "display:block;width:100%;height:100%";

  const texLoader = new THREE.TextureLoader();
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);

  let gltf, light: THREE.Texture, atlas: THREE.Texture, folk: Awaited<ReturnType<typeof loadFigures>>, skyMap: THREE.Texture, surf: Surfaces;
  const aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  try {
    [gltf, light, atlas, folk, skyMap, surf] = await Promise.all([
      loadModel(loader, "/town/town.glb"),
      loadPicture(texLoader, small ? "/town/light-2048.webp" : "/town/light.webp"),
      loadPicture(texLoader, "/town/screens.webp"),
      loadFigures(loader, "/town/people-lo.glb"),
      loadPicture(texLoader, small ? "/town/sky-2048.webp" : "/town/sky.webp"),
      loadSurfaces(small, aniso),
    ]);
  } catch (e) {
    renderer.dispose();
    throw e;
  }
  container.appendChild(canvas);

  light.flipY = false;
  light.channel = 1;
  light.colorSpace = THREE.SRGBColorSpace;
  atlas.flipY = false;
  atlas.colorSpace = THREE.SRGBColorSpace;
  atlas.anisotropy = aniso;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(FOV, 1, 1, 160);
  const world = new THREE.Group();
  scene.add(world);

  // ── Light ────────────────────────────────────────────────────────
  // Exposed like a photograph: highlights roll off instead of clipping.
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.92;
  const uSky = { value: new THREE.Color() }, uSunC = { value: new THREE.Color() };
  const uSunV = { value: new THREE.Vector3() }, uTime = { value: 0 };
  const sun = new THREE.DirectionalLight(0xffffff, 1);
  sun.castShadow = true;
  sun.shadow.mapSize.setScalar(small ? 1536 : 2048);
  sun.shadow.bias = -0.0006;
  sun.shadow.normalBias = 0.035;
  sun.shadow.radius = 2.4;
  scene.add(sun, sun.target);

  const DAY = {
    sky: new THREE.Color(0.5, 0.6, 0.76), sun: new THREE.Color(1, 0.9, 0.74), power: 5.2,
    glass: new THREE.Color(0x000000), lamp: new THREE.Color(1.6, 1.6, 1.6),
  };
  const DUSK = {
    sky: new THREE.Color(0.22, 0.25, 0.44), sun: new THREE.Color(1, 0.46, 0.24), power: 2.6,
    glass: new THREE.Color(1.0, 0.66, 0.26), lamp: new THREE.Color(5, 3.6, 1.7),
  };

  const sky = createSky(skyMap);
  scene.add(sky.dome);
  const envRT = sky.reflection(renderer);

  // The bake holds sky light only, so its colour is ours to choose: dusk needs
  // no second bake. Reflections are dimmed wherever the sky can't reach.
  type Kind = "baked" | "free" | "folk" | "leaf";
  const tint = (m: THREE.MeshStandardMaterial, kind: Kind) => {
    m.envMap = envRT.texture;
    m.onBeforeCompile = (s) => {
      s.uniforms.uSky = uSky;
      s.uniforms.uTime = uTime;
      s.uniforms.uSunV = uSunV;
      s.uniforms.uSunC = uSunC;
      dress(s, surf, 2.3, kind === "baked" || kind === "free", false);
      s.fragmentShader = s.fragmentShader
        .replace("#include <common>", "#include <common>\nuniform vec3 uSky, uSunV, uSunC;")
        .replace(
          "#include <lights_fragment_maps>",
          kind === "baked"
            ? `vec3 lm = texture2D( lightMap, vLightMapUv ).rgb;
               irradiance += lm * uSky * PI;
               radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * smoothstep( 0.05, 0.9, lm.g );`
            : `irradiance += uSky * PI * ( 0.66 + 0.34 * normal.y );
               radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * ${kind === "leaf" ? "0.35" : "0.7"};`,
        );
      if (kind === "leaf") {
        // Sway, crown-shaped shading on both sides, and sun coming through.
        s.vertexShader = s.vertexShader
          .replace("#include <common>", "#include <common>\nuniform float uTime;")
          .replace("#include <begin_vertex>", `#include <begin_vertex>
            { vec3 o = instanceMatrix[3].xyz; float h = smoothstep(0.3, 2.0, position.y);
              transformed.xz += h * (vec2(sin(uTime * 0.9 + o.x * 1.3), cos(uTime * 0.7 + o.z)) * 0.02 + vec2(sin(uTime * 3.1 + position.x * 9.0 + o.z), sin(uTime * 2.7 + position.z * 8.0)) * 0.006); }`);
        s.fragmentShader = s.fragmentShader
          .replace("#include <normal_fragment_begin>", "#include <normal_fragment_begin>\nnormal = normalize( vNormal );")
          .replace("#include <lights_fragment_end>", `#include <lights_fragment_end>
            reflectedLight.directDiffuse += diffuseColor.rgb * vec3(1.15, 1.25, 0.55) * uSunC * ( 0.10 + 0.5 * pow( max( dot( -geometryViewDir, uSunV ), 0.0 ), 3.0 ) );`);
      }
    };
    m.customProgramCacheKey = () => `town-${kind}`;
    return m;
  };
  const std = (o?: THREE.MeshStandardMaterialParameters) => new THREE.MeshStandardMaterial({ vertexColors: true, ...o });
  const matte = tint(std({ lightMap: light }), "baked");
  const free = tint(std(), "free");
  const leaf = tint(std({ side: THREE.DoubleSide }), "leaf");
  const lamp = new THREE.MeshBasicMaterial({ color: 0xffffff });

  const glass = new THREE.MeshStandardMaterial({
    color: 0xa9cfe0, roughness: 0.08, metalness: 0.55, envMap: envRT.texture, envMapIntensity: 0.9,
  });

  // ── Screens ──────────────────────────────────────────────────────
  const cell = (i: number) => {
    const t = atlas.clone();
    t.repeat.set(1 / 4, 1 / 3);
    t.offset.set((i % 4) / 4, Math.floor(i / 4) / 3);
    t.needsUpdate = true;
    return t;
  };
  type Screen = { mat: THREE.MeshBasicMaterial; hi?: THREE.Texture; asked?: boolean; tall: number; scroll: number };
  const screens: Screen[] = Array.from({ length: 12 }, (_, i) => ({
    mat: new THREE.MeshBasicMaterial({ map: cell(i), color: 0xf7f7f7, toneMapped: false }),
    tall: TALL[i] ?? 1,
    scroll: 0,
  }));
  let dead = false;
  const sharpen = (i: number) => {
    const s = screens[i];
    if (!s || s.asked) return;
    s.asked = true;
    loadPicture(texLoader, `/town/screen-${String(i).padStart(2, "0")}.webp`).then((t) => {
      if (dead) return t.dispose();
      t.flipY = false;
      t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = aniso;
      t.repeat.set(1, 1 / s.tall);
      s.hi = t;
      s.mat.map = t;
    }).catch(() => {}); // the small copy stays up
  };

  // ── Sort the model into its parts ────────────────────────────────
  const part: Record<string, THREE.Object3D> = {};
  const plants: { mesh: THREE.Mesh; at: number[]; kind: string }[] = [];
  gltf.scene.updateMatrixWorld(true);
  for (const node of [...gltf.scene.children]) {
    const g = new THREE.Group();
    node.traverse((n) => {
      const m = n as THREE.Mesh;
      if (!m.isMesh) return;
      const mesh = new THREE.Mesh(unpack(m), m.material);
      if (node.name.startsWith("tree_")) plants.push({ mesh, at: node.userData.at ?? [], kind: node.name.slice(5) });
      else g.add(mesh);
    });
    if (g.children.length) part[node.name] = g;
  }
  const moving = new Set(["keke", "car", "cube"]);
  for (const [name, node] of Object.entries(part)) {
    node.traverse((n) => {
      const m = n as THREE.Mesh;
      if (!m.isMesh) return;
      const mn = (m.material as THREE.Material).name;
      m.castShadow = !mn.startsWith("screen") && name !== "ground";
      m.receiveShadow = mn === "matte";
      if (mn.startsWith("screen")) m.material = screens[Number(mn.slice(7))].mat;
      else m.material = mn === "glass" ? glass : mn === "lamp" ? lamp : moving.has(name) ? free : matte;
      if (name === "ground") m.receiveShadow = true;
    });
    if (!moving.has(name)) world.add(node);
  }
  // Trees: one model of each, set down wherever Blender put them.
  const green = new THREE.Group();
  part.trees = green;
  world.add(green);
  const lawn: number[] = [];
  {
    // Grass stands up along the edges and in the park, clear of the paths.
    let s = 7;
    const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let n = small ? 700 : 2200; n > 0; ) {
      const verge = rnd() < 0.4, a = rnd() * Math.PI * 2, r = verge ? 14.24 + rnd() * 0.6 : 4.1 + rnd() * 3.35;
      let q = 9;
      for (let j = 0; j < 4; j++) q = Math.min(q, Math.abs(((a - (j * Math.PI) / 2 - 0.4 + Math.PI * 5) % (Math.PI * 2)) - Math.PI));
      if (!verge && q * r < 0.46) continue;
      lawn.push(Math.cos(a) * r, 0, -Math.sin(a) * r, a * 7, 0.75 + rnd() * 0.8);
      n--;
    }
  }
  for (const { mesh, at, kind } of plants) {
    const list = kind === "tuft" ? lawn : at, n = list.length / 5;
    if (!n) continue;
    const woody = (mesh.material as THREE.Material).name !== "leaf";
    const im = new THREE.InstancedMesh(mesh.geometry, woody ? free : leaf, n);
    const mx = new THREE.Matrix4(), q = new THREE.Quaternion();
    for (let i = 0; i < n; i++) {
      const [x, y, z, turn, size] = list.slice(i * 5, i * 5 + 5);
      im.setMatrixAt(i, mx.compose(new THREE.Vector3(x, y, z), q.setFromAxisAngle(THREE.Object3D.DEFAULT_UP, turn), new THREE.Vector3(size, size, size)));
    }
    im.castShadow = kind !== "tuft";
    im.receiveShadow = true;
    im.frustumCulled = false;
    // The one on the hub's roof comes up with the building.
    (kind === "baobab" ? part.b_09 : green).add(im);
  }

  const plotScreen = new THREE.Object3D();
  part.plot_s2.traverse((n) => {
    const m = n as THREE.Mesh;
    if (m.isMesh && m.material === screens[10].mat) plotScreen.userData.mesh = m;
  });

  const cube = part.cube;
  cube.position.set(0, 7.75, 0);
  world.add(cube);

  // Traffic: kekes on the inner lane, cars coming the other way.
  const traffic = [
    { k: "keke", a: 0.35, v: 0.085 }, { k: "keke", a: 2.5, v: 0.085 }, { k: "keke", a: 4.35, v: 0.085 },
    { k: "car", a: 1.4, v: -0.12 }, { k: "car", a: 4.9, v: -0.12 },
  ].map((c) => {
    const node = part[c.k].clone();
    world.add(node);
    return { ...c, node, r: c.v > 0 ? 12.06 : 13.18, y: 0.015 };
  });

  // ── People ───────────────────────────────────────────────────────
  // Two streams on the pavement, passing each other, and pairs who have
  // stopped to talk between the buildings, clear of every screen.
  const pick1 = (n: number) => FIGURES[n % FIGURES.length];
  const folkScale = (w: Person["who"]) => TOWN_SCALE * (isChild(w) ? 0.72 : 1);
  type Walker = { p: Person; a: number; r: number; v: number };
  const walkers: Walker[] = Array.from({ length: small ? 13 : 20 }, (_, i) => {
    const who = pick1(i * 5 + 2);
    const out = i % 2 === 0;
    const v = (isChild(who) ? 0.3 : 0.24 + ((i * 7) % 5) * 0.018) * (out ? 1 : -1);
    return {
      a: (i / (small ? 13 : 20)) * Math.PI * 2 + ((i * 13) % 7) * 0.03, r: out ? 11.02 : 10.78, v,
      p: { who, pos: new THREE.Vector3(), yaw: 0, scale: folkScale(who), phase: i * 1.9, walk: 1, arm: 0, turn: 0 },
    };
  });
  const talkers: Person[] = [];
  for (let i = 0; i < PLOTS; i++) {
    if (i % 3 === 2) continue;
    const a = (i + 0.5) * STEP + (i % 2 ? 0.035 : -0.035), r = 10.45;
    for (const s of [-1, 1]) {
      const who = pick1(i * 2 + (s > 0 ? 7 : 0));
      const b = a + s * 0.02;
      talkers.push({
        who, pos: new THREE.Vector3(Math.sin(b) * (r + 0.02 * s), 0.036, Math.cos(b) * (r + 0.02 * s)), yaw: a - s * (Math.PI / 2 - 0.45),
        scale: folkScale(who), phase: i * 2.3 + s, walk: 0, arm: s > 0 ? 0.5 : 0, turn: 0,
      });
    }
  }
  const crowd = createCrowd(folk, [...walkers.map((w) => w.p), ...talkers], (m) => tint(m, "folk"), true);
  world.add(crowd.group);
  const stroll = (dt: number) => {
    for (const w of walkers) {
      w.a += (w.v / w.r) * dt;
      w.p.pos.set(Math.sin(w.a) * w.r, 0.036, Math.cos(w.a) * w.r);
      w.p.yaw = w.a + (w.v > 0 ? Math.PI / 2 : -Math.PI / 2);
      // one full stride covers about 1.3 leg-swings of ground, so feet don't skate
      w.p.phase += (Math.abs(w.v) / (w.p.scale * 1.42)) * Math.PI * 2 * dt;
    }
  };

  // ── Rooms ────────────────────────────────────────────────────────
  const rooms = new Map<number, Promise<Room>>();
  let cast: ReturnType<typeof loadFigures> | null = null;
  let wanted = -1; // the room somebody is in, or on the way into
  const warm = (i: number) => {
    let r = rooms.get(i);
    if (!r) {
      cast ??= loadFigures(loader, "/town/people.glb");
      sharpen(roomScreen(i));
      r = loadRoom(i, loader, texLoader, screens[roomScreen(i)].mat, cast, surf, renderer, small);
      const mine = r;
      r.catch(() => { if (rooms.get(i) === mine) rooms.delete(i); cast = null; });
    }
    // Newest last. Only two rooms stay in memory, plus the one being visited:
    // all eleven at once is more than a cheap phone can hold.
    rooms.delete(i);
    rooms.set(i, r);
    for (const [k, old] of rooms) {
      if (rooms.size <= 2) break;
      if (k === i || k === wanted) continue;
      rooms.delete(k);
      old.then((x) => x.dispose(), () => {});
    }
    return r;
  };
  let going: { room: number; t: number; out: boolean; done: () => void } | null = null;
  let room: Room | null = null, roomId = -1, arrive = 0, reel = 0, reelTo = 0;
  const gaze = new THREE.Vector2(), turned = new THREE.Vector2();
  let settled = 1; // 0 right after turning to something, so the view doesn't drift back
  let pins: { at: THREE.Vector3; el: HTMLElement | null }[] = [];
  const veil = (k: number) => {
    if (!o.veil) return;
    o.veil.style.opacity = String(k);
    o.veil.style.visibility = k > 0.002 ? "visible" : "hidden";
  };
  const wheel = (e: WheelEvent) => {
    if (!room) return;
    e.preventDefault();
    reelTo = clamp(reelTo + e.deltaY * 0.00042, 0, 1);
  };
  canvas.addEventListener("wheel", wheel, { passive: false });

  // ── Input ────────────────────────────────────────────────────────
  const state: TownState = { stop: 0, local: 0.5, dusk: false, lift: false };
  let lifted = 0; // pixels, follows state.lift
  let spin = -0.35;
  let spinV = 0;
  let mood = 0;
  let stop = 0;
  const pointer = new THREE.Vector2();
  const look = new THREE.Vector2();
  let drag: { id: number; x: number; y: number; t: number; moved: number } | null = null;
  let hover = -1;
  const ray = new THREE.Raycaster();
  const boxes = Array.from({ length: PLOTS }, (_, i) => {
    const b = new THREE.Mesh(new THREE.BoxGeometry(4.6, i === 8 ? 7.4 : 5, 3), new THREE.MeshBasicMaterial());
    const a = i * STEP;
    b.position.set(Math.sin(a) * 9, i === 8 ? 3.7 : 2.5, Math.cos(a) * 9);
    b.rotation.y = a;
    b.updateMatrix();
    b.userData.plot = i;
    return b;
  });
  const pick = (e: PointerEvent) => {
    const r = canvas.getBoundingClientRect();
    ray.setFromCamera(
      new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1),
      camera,
    );
    for (const b of boxes) b.matrixWorld.multiplyMatrices(world.matrixWorld, b.matrix);
    const hit = ray.intersectObjects(boxes, false)[0];
    return hit ? (hit.object.userData.plot as number) : -1;
  };
  const atHome = () => stop < 0.35;
  /** The plot in front of the reader, if its door is there to be opened. */
  const facing = () => (stop > 14.6 ? 10 : Math.abs(stop - Math.round(stop)) < 0.2 && stop > 0.8 && stop < 10.3 ? Math.round(stop) - 1 : -2);

  const down = (e: PointerEvent) => {
    if (e.button !== 0) return;
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, t: performance.now(), moved: 0 };
    if (e.pointerType === "mouse") canvas.setPointerCapture(e.pointerId);
  };
  const move = (e: PointerEvent) => {
    pointer.set((e.clientX / window.innerWidth) * 2 - 1, (e.clientY / window.innerHeight) * 2 - 1);
    if (drag && drag.id === e.pointerId) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      drag.x = e.clientX;
      drag.y = e.clientY;
      drag.moved += Math.abs(dx) + Math.abs(dy);
      if (room) {
        // Sideways looks round the room; up and down scrolls the website.
        settled = 1;
        turned.x = clamp(turned.x - dx * (e.pointerType === "mouse" ? 0.0016 : 0.0034), -0.95, 0.95);
        reelTo = clamp(reelTo - dy * 0.0011, 0, 1);
        return;
      }
      if (atHome()) {
        spinV = dx * 0.0042;
        spin += spinV;
      }
      return;
    }
    if (e.pointerType === "mouse") {
      hover = atHome() ? pick(e) : -1;
      canvas.style.cursor = room ? "grab" : atHome() ? (hover >= 0 ? "pointer" : "grab") : pick(e) === facing() ? "pointer" : "default";
    }
  };
  const up = (e: PointerEvent) => {
    if (!drag || drag.id !== e.pointerId) return;
    if (drag.moved < 6 && performance.now() - drag.t < 500 && !room && !going) {
      const p = pick(e);
      if (p >= 0 && atHome()) o.onPick(p);
      else if (p >= 0 && p === facing()) o.onDoor(p);
    }
    drag = null;
  };
  const leave = () => { hover = -1; };
  const cancel = () => { drag = null; };
  canvas.style.touchAction = "pan-y";
  canvas.addEventListener("pointerdown", down);
  window.addEventListener("pointermove", move, { passive: true });
  canvas.addEventListener("pointerup", up);
  canvas.addEventListener("pointercancel", cancel);
  canvas.addEventListener("pointerleave", leave);

  // ── Framing ──────────────────────────────────────────────────────
  let W = 1, H = 1;
  type Pose = { eye: THREE.Vector3; at: THREE.Vector3; sx: number; sy: number };
  const poses: { home: Pose; plot: Pose; tall: Pose; build: Pose } = {} as never;
  const pose = (dist: number, elev: number, side: number, at: THREE.Vector3, sx: number, sy: number): Pose => {
    const e = THREE.MathUtils.degToRad(elev), s = THREE.MathUtils.degToRad(side);
    return {
      at, sx, sy,
      eye: new THREE.Vector3(Math.sin(s) * Math.cos(e), Math.sin(e), Math.cos(s) * Math.cos(e)).multiplyScalar(dist).add(at),
    };
  };
  const resize = () => {
    W = container.clientWidth || 1;
    H = container.clientHeight || 1;
    renderer.setSize(W, H, false);
    const aspect = W / H;
    camera.aspect = aspect;
    const narrow = aspect < 1;
    // sx, sy: how far the subject sits from the middle, in fractions of the frame.
    const homeH = narrow ? 23 / aspect : Math.max(35.5 / aspect, 19.5);
    // A phone on its side has no room above the town, so the copy goes beside it.
    const short = !narrow && H <= 500;
    poses.home = short
      ? pose(66 / aspect / 2 / TAN, 25, 0, new THREE.Vector3(0, 1.2, 0), 0.23, 0.04)
      : pose(homeH / 2 / TAN, narrow ? 27 : 25, 0, new THREE.Vector3(0, 1.2, 0), 0, narrow ? (H < 720 ? 0.3 : 0.2) : 0.19);
    const plotH = narrow ? Math.max(4.9 / aspect, 7) : Math.max(6.3, 4.6 / (aspect * 0.56));
    const sx = narrow ? 0 : 0.17, sy = narrow ? -STRIP / 2 / H : 0.02;
    poses.plot = pose(plotH / 2 / TAN, 4.5, 0, new THREE.Vector3(0, 2.62, FRONT), sx, sy);
    poses.tall = pose((plotH * 1.22) / 2 / TAN, 4.5, 0, new THREE.Vector3(0, 3.2, FRONT), sx, sy);
    poses.build = pose((plotH * 1.12) / 2 / TAN, 13, narrow ? 0 : 14, new THREE.Vector3(0, 2.35, FRONT), sx, sy);
  };
  const ro = new ResizeObserver(resize);
  ro.observe(container);
  resize();

  const eye = new THREE.Vector3(), at = new THREE.Vector3(), v = new THREE.Vector3();
  const poseAt = (i: number): Pose => (i <= 0 ? poses.home : i > 10 ? poses.build : i === 9 ? poses.tall : poses.plot);
  const angleAt = (i: number) => -(Math.min(i, PLOTS) - 1) * STEP;

  // ── Frame ────────────────────────────────────────────────────────
  let visible = true;
  const io = new IntersectionObserver(([e]) => { visible = e.isIntersecting; }, { rootMargin: "100px" });
  io.observe(container);

  let cover = 0, off0 = 1;
  const door = new THREE.Vector3();
  let t = 0, opened = false, slow = 0, frames = 0, yaw = 0;
  const rise = (name: string, delay: number, t: number) => {
    const k = clamp((t - delay) / 0.85, 0, 1);
    const n = part[name];
    n.scale.y = Math.max(0.0001, o.reduceMotion ? 1 : outBack(k));
    n.visible = k > 0 || o.reduceMotion;
  };
  const stage = (name: string, k: number, how: "grow" | "drop") => {
    const n = part[name];
    k = clamp(k, 0, 1);
    n.visible = k > 0.001;
    if (how === "grow") n.scale.y = Math.max(0.0001, 1 - Math.pow(1 - k, 3));
    else n.position.y = (1 - (1 - Math.pow(1 - k, 3))) * 4.5;
  };

  // If the machine can't keep up, spend fewer pixels before fewer frames.
  const pace = (deltaMs: number) => {
    if (t < 3) return;
    frames++;
    if (deltaMs > 24) slow++;
    if (frames < 60) return;
    if (slow > 30 && maxDpr > 0.8) {
      maxDpr = Math.max(0.8, maxDpr * 0.8);
      renderer.setPixelRatio(maxDpr);
      resize();
    }
    frames = slow = 0;
  };

  const frame = (now: number, deltaMs: number) => {
    if (!visible || document.hidden) return;
    const dt = Math.min(deltaMs, 50) / 1000;
    // Time actually drawn, not wall time: a tab opened in the background or a
    // stalled first frame must not skip the opening and leave the ring empty.
    t += dt;

    // Opening: the ring goes up, one address after another.
    if (!opened) {
      opened = t > 3;
      rise("tower", 0, t);
      rise("scenery", 0.25, t);
      rise("trees", 0.35, t);
      for (let i = 0; i < 10; i++) rise(`b_${String(i).padStart(2, "0")}`, 0.15 + i * 0.075, t);
    }

    if (going) {
      const g = going;
      g.t += dt / (o.reduceMotion ? 0.25 : 1.15);
      const k = clamp(g.t, 0, 1);
      veil(smooth(clamp((k - 0.45) / 0.5, 0, 1)));
      if (k >= 1) { going = null; g.done(); }
    } else if (cover > 0) {
      cover = Math.max(0, cover - dt / (o.reduceMotion ? 0.15 : 0.6));
      veil(smooth(cover));
    }
    lifted = damp(lifted, state.lift && W < H ? 60 : 0, 6, dt);
    if (room) {
      if (!going) arrive = damp(arrive, 1, 3.2, dt);
      else if (going.out) arrive = damp(arrive, 0, 5, dt);
      if (!drag && settled) turned.multiplyScalar(Math.exp(-0.12 * dt));
      gaze.x = damp(gaze.x, clamp(turned.x + (o.reduceMotion ? 0 : pointer.x * 0.09), -1, 1), 5, dt);
      gaze.y = damp(gaze.y, o.reduceMotion ? 0 : pointer.y * 0.3, 4, dt);
      reel = o.reduceMotion ? reelTo : damp(reel, reelTo, 8, dt);
      const s = screens[roomScreen(roomId)];
      if (s.hi) s.hi.offset.y = reel * (1 - 1 / s.tall);
      const aspect = W / H, short = H <= 500 && aspect > 1;
      camera.near = 0.1;
      room.frame(camera, aspect, gaze, o.reduceMotion ? 1 : arrive, t, o.reduceMotion);
      camera.setViewOffset(W, H, aspect < 1 ? 0 : -(short ? 0.17 : 0.13) * W, aspect < 1 ? STRIP / 2 + lifted : 0, W, H);
      camera.updateMatrixWorld();
      for (const p of pins) {
        if (!p.el) continue;
        v.copy(p.at).project(camera);
        const on = v.z < 1 && Math.abs(v.x) < 0.97 && Math.abs(v.y) < 0.95;
        p.el.style.transform = `translate(${((v.x + 1) / 2) * W}px, ${((1 - v.y) / 2) * H}px)`;
        p.el.style.visibility = on ? "visible" : "hidden";
      }
      renderer.render(room.scene, camera);
      pace(deltaMs);
      return;
    }

    // The scroll position is the truth; this only takes the edge off it.
    stop = o.reduceMotion ? state.stop : damp(stop, state.stop, 7, dt);
    const i = Math.floor(stop + 1e-4);
    const f = clamp(stop - i, 0, 1);
    const e = smooth(f);
    const a = poseAt(i), b = poseAt(i + 1);

    // Where the town faces. Leaving home, unwind to the nearest full turn.
    if (stop < 0.02 && !drag && !o.reduceMotion) spin += dt * 0.045 + spinV;
    spinV *= Math.pow(0.02, dt);
    if (stop > 0.98) spin = Math.atan2(Math.sin(spin), Math.cos(spin));
    let target: number;
    if (i <= 0) {
      const first = angleAt(1);
      const near = first + Math.round((spin - first) / (Math.PI * 2)) * Math.PI * 2;
      target = lerp(spin, near, e);
    } else target = lerp(angleAt(i), angleAt(i + 1), e);
    yaw = target;
    world.rotation.y = yaw;
    world.updateMatrixWorld();

    // Ease back while passing between plots, so each arrival is an arrival.
    const pull = i >= 1 && i < 11 ? Math.sin(Math.PI * f) : 0;
    eye.lerpVectors(a.eye, b.eye, e);
    at.lerpVectors(a.at, b.at, e);
    v.subVectors(eye, at).multiplyScalar(1 + pull * 0.16);
    look.x = damp(look.x, pointer.x, 3.5, dt);
    look.y = damp(look.y, pointer.y, 3.5, dt);
    if (!o.reduceMotion) {
      v.applyAxisAngle(THREE.Object3D.DEFAULT_UP, -look.x * 0.055);
      v.y += (-look.y * 0.018 + pull * 0.05) * v.length();
      if (i <= 0) v.multiplyScalar(1 + 0.12 * Math.pow(1 - clamp(t / 2.4, 0, 1), 3));
    }
    camera.position.copy(at).add(v);
    // Through the front door, or back out of it.
    if (going || cover > 0) {
      const id = going ? going.room : roomId;
      const k = going ? (going.out ? 1 : smooth(clamp(going.t, 0, 1))) : smooth(cover);
      door.set(DOOR[id], 0.62, FRONT + 0.75);
      // Come in over the traffic, and only drop to the door once past it.
      const high = lerp(camera.position.y, door.y, k ** 5);
      camera.position.lerp(door, k);
      camera.position.y = high;
      at.lerp(door.set(DOOR[id], 0.52, FRONT - 1), k);
      off0 = 1 - k;
    } else off0 = 1;
    camera.fov = FOV;
    camera.near = going || cover > 0 ? 0.2 : 1;
    camera.updateProjectionMatrix();
    camera.lookAt(at);
    camera.setViewOffset(W, H, -lerp(a.sx, b.sx, e) * W * off0, (lifted * clamp(stop, 0, 1) - lerp(a.sy, b.sy, e) * H) * off0, W, H);

    // Light
    mood = damp(mood, state.dusk ? 1 : 0, 2.6, dt);
    uSky.value.lerpColors(DAY.sky, DUSK.sky, mood);
    sun.color.lerpColors(DAY.sun, DUSK.sun, mood);
    sun.intensity = lerp(DAY.power, DUSK.power, mood);
    glass.emissive.lerpColors(DAY.glass, DUSK.glass, mood);
    glass.envMapIntensity = lerp(0.9, 0.25, mood);
    lamp.color.lerpColors(DAY.lamp, DUSK.lamp, mood);
    sky.set(-yaw / (Math.PI * 2) + 0.1, mood);
    uTime.value = o.reduceMotion ? 0 : t;
    uSunC.value.copy(sun.color).multiplyScalar(sun.intensity);
    const near = clamp(stop, 0, 1);
    const c = smooth(near);
    sun.target.position.set(0, 0, lerp(0, FRONT - 1.5, c));
    v.set(-0.62, lerp(0.86, 0.42, mood), lerp(0.42, 0.62, c)).normalize().multiplyScalar(40);
    sun.position.copy(sun.target.position).add(v);
    uSunV.value.copy(v).normalize().transformDirection(camera.matrixWorldInverse);
    const half = lerp(15.6, 10.5, c);
    const sc = sun.shadow.camera;
    if (Math.abs(sc.right - half) > 0.01) {
      sc.left = -half; sc.right = half; sc.top = half; sc.bottom = -half; sc.near = 8; sc.far = 72;
      sc.updateProjectionMatrix();
    }

    // Screens: sharpen what is close, scroll what is in front.
    const cur = Math.round(stop);
    if (stop > 0.15 || t > 5) for (let k = cur - 1; k <= cur; k++) if (k >= 0 && k < 10) sharpen(k);
    for (let k = 0; k < 10; k++) {
      const s = screens[k];
      if (!s.hi || s.tall === 1) continue;
      const want = cur === k + 1 ? clamp((state.local - 0.54) / 0.34, 0, 1) : s.scroll;
      s.scroll = o.reduceMotion ? 0 : damp(s.scroll, want, 4, dt);
      s.hi.offset.y = s.scroll * (1 - 1 / s.tall) * 0.92;
    }

    // Plot eleven
    const p = stop - 11; // 0 pegged, 1 frame, 2 front, 3 till, 4 open
    if (stop > 9) { sharpen(10); sharpen(11); }
    stage("plot_sign", 1 - clamp(p / 0.4, 0, 1), "grow");
    stage("plot_s1", clamp((p - 0.35) / 0.6, 0, 1), "grow");
    stage("plot_s2", clamp((p - 1.3) / 0.6, 0, 1), "grow");
    stage("plot_s3", clamp((p - 2.35) / 0.55, 0, 1), "drop");
    stage("plot_s4", clamp((p - 3.35) / 0.55, 0, 1), "drop");
    const m = plotScreen.userData.mesh as THREE.Mesh | undefined;
    if (m) m.material = p > 2.6 ? screens[11].mat : screens[10].mat;

    // Life
    if (!o.reduceMotion) {
      cube.rotation.y += dt * 0.5;
      cube.position.y = 7.75 + Math.sin(t * 1.1) * 0.06;
    }
    if (!o.reduceMotion) stroll(dt);
    crowd.flush(o.reduceMotion ? 0 : t);
    for (const c of traffic) {
      if (!o.reduceMotion) c.a += c.v * dt;
      c.node.position.set(Math.cos(c.a) * c.r, c.y, -Math.sin(c.a) * c.r);
      c.node.rotation.y = c.a + (c.v > 0 ? Math.PI / 2 : -Math.PI / 2);
    }

    // Name tag over whatever is under the cursor
    if (o.tag) {
      if (hover >= 0 && atHome() && !drag) {
        const q = boxes[hover].geometry.parameters.height + 0.5;
        const ang = hover * STEP + yaw;
        v.set(Math.sin(ang) * 9.2, q, Math.cos(ang) * 9.2).project(camera);
        o.tag.textContent = o.names[hover];
        o.tag.style.transform = `translate(${((v.x + 1) / 2) * W}px, ${((1 - v.y) / 2) * H}px) translate(-50%, -100%)`;
        o.tag.style.opacity = "1";
      } else o.tag.style.opacity = "0";
    }

    renderer.render(scene, camera);

    pace(deltaMs);
  };
  const off = subscribe(frame, 10);

  return {
    set: (s) => { Object.assign(state, s); },
    warm: (i) => { void warm(i).catch(() => {}); },
    pin(points, els) { pins = points.map((p, i) => ({ at: new THREE.Vector3(...p), el: els[i] })); },
    face(p) {
      // The room pivots about a point just behind the visitor; see inside.ts.
      turned.x = clamp(Math.atan2(p[0], 5.65 - p[2]) / 0.95 * 0.8, -0.95, 0.95);
      settled = 0;
    },
    async enter(i) {
      wanted = i;
      const ready = warm(i);
      hover = -1;
      await new Promise<void>((done) => { going = { room: i, t: 0, out: false, done }; });
      try {
        const r = await ready;
        // Compile behind the veil, so the first look round doesn't stutter.
        await renderer.compileAsync(r.scene, camera);
        if (dead) return;
        room = r;
      } catch (e) {
        wanted = -1;
        roomId = i;
        cover = 1;
        throw e;
      }
      roomId = i;
      arrive = reel = reelTo = 0;
      settled = 1;
      gaze.set(0, 0);
      turned.set(0, 0);
      canvas.style.touchAction = "none";
      cover = 1;
    },
    async leave() {
      if (!room) return;
      const i = roomId;
      await new Promise<void>((done) => { going = { room: i, t: 0.3, out: true, done }; });
      const s = screens[roomScreen(i)];
      if (s.hi) s.hi.offset.y = 0;
      room = null;
      wanted = -1;
      pins = [];
      canvas.style.touchAction = "pan-y";
      cover = 1;
    },
    dispose() {
      dead = true;
      off();
      ro.disconnect();
      io.disconnect();
      window.removeEventListener("pointermove", move);
      scene.traverse((n) => (n as THREE.Mesh).geometry?.dispose());
      canvas.removeEventListener("wheel", wheel);
      crowd.dispose();
      rooms.forEach((r) => r.then((x) => x.dispose(), () => {}));
      boxes.forEach((b) => { b.geometry.dispose(); (b.material as THREE.Material).dispose(); });
      screens.forEach((s) => { s.mat.map?.dispose(); s.hi?.dispose(); s.mat.dispose(); });
      sky.dispose(); surf.dispose();
      [matte, free, leaf, lamp, glass].forEach((m) => m.dispose());
      light.dispose(); atlas.dispose(); envRT.dispose();
      renderer.dispose();
      canvas.remove();
    },
  };
}
