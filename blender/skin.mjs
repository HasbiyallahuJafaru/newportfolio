// The skin picture: a man's on the left, a woman's on the right, with an eye
// tucked into the unused corner of each, and eyebrows, which the scans leave out.
//   node blender/skin.mjs <human dir> <out dir>
// Skins and eye: MakeHuman system assets, CC0.
import { createRequire } from "module";
import fs from "fs";
import path from "path";
const sharp = createRequire(path.resolve("package.json"))("sharp");
const [, , src, out] = process.argv;
const N = 1024;
// The face lies on its side in the scan: brows run down the page.
const brow = (h, alpha) => {
  let s = "", r = 5;
  const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647;
  for (const dir of [-1, 1]) for (let i = 0; i < 170; i++) {
    const t = rnd(), y = 524 + dir * (15 + t * 42), x = 837 - Math.sin(Math.min(1, t * 1.05) * Math.PI) * 6 + t * 2 + (rnd() - 0.5) * h * (1 - t * 0.6);
    s += `<path d="M${x} ${y}l${-2.5 - rnd() * 3} ${dir * (2 + rnd() * 5)}" stroke="#120b08" stroke-width="1.1" stroke-opacity="${alpha}" stroke-linecap="round"/>`;
  }
  return Buffer.from(`<svg width="${N}" height="${N}">${s}</svg>`);
};
const eye = await sharp(path.join(src, "a/brown_eye.png")).extract({ left: 418, top: 0, width: 606, height: 606 }).resize(150, 150).modulate({ brightness: 0.86 }).png().toBuffer();
const half = async (f, h, a) => sharp(path.join(src, "a", f)).removeAlpha().resize(N, N, { kernel: "lanczos3" })
  .composite([{ input: brow(h, a) }, { input: eye, left: Math.round(0.8475 * N - 75), top: Math.round((1 - 0.075) * N - 75) }]).png().toBuffer();
const both = await sharp({ create: { width: N * 2, height: N, channels: 3, background: "#654030" } }).composite([
  { input: await half("young_darkskinned_male_diffuse.png", 6, 0.36), left: 0, top: 0 },
  { input: await half("young_darkskinned_female_diffuse.png", 3.5, 0.34), left: N, top: 0 },
]).png().toBuffer();
await sharp(both).toFile(path.join(src, "skin.png"));
// Ship only the skin somebody actually shows: faces, hands, forearms, shins.
// people.py lists those faces; run this once before it and once after.
const list = path.join(src, "seen.json");
if (!fs.existsSync(list)) process.exit();
const polys = JSON.parse(fs.readFileSync(list, "utf8")).map(([f, ...p]) => {
  const q = [];
  for (let i = 0; i < p.length; i += 2) q.push(`${((p[i] + f) * N).toFixed(1)},${((1 - p[i + 1]) * N).toFixed(1)}`);
  return `M${q.join("L")}Z`;
}).join("");
const eyes = [0, N].map((x) => `<rect x="${x + 0.8475 * N - 78}" y="${0.925 * N - 78}" width="156" height="156"/>`).join("");
const mask = Buffer.from(`<svg width="${N * 2}" height="${N}" fill="#fff" stroke="#fff" stroke-width="14">${eyes}<path d="${polys}"/></svg>`);
const kept = await sharp(both).ensureAlpha().composite([{ input: mask, blend: "dest-in" }]).flatten({ background: "#654030" }).png().toBuffer();
for (const [w, n] of [[2048, "skin"], [1024, "skin-1024"]]) {
  const r = await sharp(kept).resize(w).webp({ quality: 80, effort: 6, smartSubsample: true }).toFile(path.join(out, n + ".webp"));
  console.log(n, (r.size / 1024) | 0, "KB");
}
