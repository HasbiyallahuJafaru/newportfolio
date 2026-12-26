// The last step before publishing: gzip the models, add AVIF copies of the
// pictures the 3D scene loads. Run from the project root.
//   node blender/squeeze.mjs [folder with lossless light.png and rooms/light_NN.png]
import fs from "fs";
import path from "path";
import zlib from "zlib";
import { createRequire } from "module";
const sharp = createRequire(path.resolve("package.json"))("sharp");
const T = "public/town", raw = process.argv[2];
const kb = (n) => (n / 1024) | 0;
let before = 0, after = 0;
for (const dir of [T, `${T}/rooms`]) for (const f of fs.readdirSync(dir)) {
  const p = `${dir}/${f}`;
  if (f.endsWith(".glb")) {
    const z = zlib.gzipSync(fs.readFileSync(p), { level: 9, memLevel: 9 });
    before += fs.statSync(p).size; after += z.length;
    fs.writeFileSync(`${p}.gz`, z);
    fs.unlinkSync(p);
  }
  // Page pictures go through next/image, which makes its own AVIF.
  if (!f.endsWith(".webp") || /^(service|client|contact|hero)/.test(f)) continue;
  const master = raw && (dir === T ? (f.startsWith("light") ? `${raw}/light.png` : "") : `${raw}/rooms/light_${f.slice(0, 2)}.png`);
  const out = p.replace(/webp$/, "avif");
  if (fs.existsSync(out) && fs.statSync(out).mtimeMs > fs.statSync(p).mtimeMs) continue; // unchanged
  const { width } = await sharp(p, { limitInputPixels: false }).metadata();
  const flat = /^surf-n/.test(f);
  const b = await sharp(master && fs.existsSync(master) ? master : p, { limitInputPixels: false }).resize(width).removeAlpha()
    .avif({ quality: /^screen/.test(f) ? 55 : 52, effort: 4, chromaSubsampling: flat ? "4:4:4" : "4:2:0" }).toBuffer();
  const had = fs.statSync(p).size;
  before += had;
  fs.writeFileSync(out, b);
  after += b.length;
  console.log(f, kb(had), "->", kb(b.length), "KB");
}
console.log("total", kb(before), "->", kb(after), "KB");
