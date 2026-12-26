import * as THREE from "three";
import { gunzipSync } from "three/examples/jsm/libs/fflate.module.js";
import type { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

// Every file under public/town is as small as it gets: models are gzipped by
// us, because hosts don't compress .glb, and pictures come as AVIF wherever
// the browser reads it, with WebP for the rest (see blender/squeeze.mjs).

const TINY = "data:image/avif;base64,AAAAHGZ0eXBhdmlmAAAAAG1pZjFhdmlmbWlhZgAAANRtZXRhAAAAAAAAACFoZGxyAAAAAAAAAABwaWN0AAAAAAAAAAAAAAAAAAAAACJpbG9jAAAAAERAAAEAAQAAAAAA+AABAAAAAAAAAB0AAAAjaWluZgAAAAAAAQAAABVpbmZlAgAAAAABAABhdjAxAAAAAA5waXRtAAAAAAABAAAAVGlwcnAAAAA2aXBjbwAAAAxhdjFDgSACAAAAABRpc3BlAAAAAAAAAAIAAAACAAAADnBpeGkAAAAAAQgAAAAWaXBtYQAAAAAAAAABAAEDgQIDAAAAJW1kYXQSAAoHOAA2kBDQaTIQGUJjBMAANAAAkEDJHGCKag==";
let modern: Promise<boolean> | null = null;

/** The best file this browser can open for a .webp in public/town. */
export async function picture(url: string) {
  modern ??= new Promise((done) => {
    const img = new Image();
    img.onload = () => done(img.width === 2);
    img.onerror = () => done(false);
    img.src = TINY;
  });
  return (await modern) ? url.replace(/webp$/, "avif") : url;
}

export const loadPicture = async (loader: THREE.TextureLoader, url: string) => loader.loadAsync(await picture(url));

export async function loadModel(loader: GLTFLoader, url: string) {
  const res = await fetch(`${url}.gz`);
  if (!res.ok) throw new Error(`${res.status} ${url}`);
  let bytes = new Uint8Array(await res.arrayBuffer());
  // Some servers unpack .gz on the way out.
  if (bytes[0] === 0x1f && bytes[1] === 0x8b) bytes = gunzipSync(bytes) as Uint8Array<ArrayBuffer>;
  return loader.parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer, "");
}
