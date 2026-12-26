// Pack scanned materials into the one set every scene shares.
//   node blender/surfaces.mjs <folder of Poly Haven 1k jpgs> <out dir>
// Each scan becomes a square in two vertical strips:
//   surf-c  colour divided by its own average, so the model's colour stays exact
//   surf-n  normal x, normal y, roughness
// Scans: polyhaven.com, CC0.
import { createRequire } from "module";
import path from "path";
const sharp = createRequire(path.resolve("package.json"))("sharp");
const [, , src, out] = process.argv;
// The order here is the layer number used in surfaces.json and surface.ts.
export const LAYERS = [
  null, "painted_plaster_wall", "white_plaster_02", "asphalt_02", "concrete_pavers", "leafy_grass", "oak_veneer_01",
  "rough_linen", "red_laterite_soil_stones", "palm_tree_bark", "brushed_concrete", "corrugated_iron_02", "terrazzo_tiles",
];
const N = 512;
const raw = (f) => sharp(path.join(src, f)).resize(N, N, { kernel: "lanczos3" }).removeAlpha().toColourspace("srgb").raw().toBuffer();
const col = Buffer.alloc(N * N * 3 * LAYERS.length, 128), nor = Buffer.alloc(N * N * 3 * LAYERS.length, 128);
const lin = (v) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
for (const [k, name] of LAYERS.entries()) {
  if (!name) continue;
  const [d, n, a] = await Promise.all([raw(`${name}_d.jpg`), raw(`${name}_n.jpg`), raw(`${name}_arm.jpg`)]);
  const mean = [0, 0, 0];
  for (let i = 0; i < d.length; i++) mean[i % 3] += lin(d[i]) / (N * N);
  const o = k * N * N * 3;
  for (let i = 0; i < d.length; i += 3) {
    for (let c = 0; c < 3; c++) col[o + i + c] = Math.min(255, Math.sqrt(lin(d[i + c]) / mean[c] / 4) * 255);
    nor[o + i] = n[i]; nor[o + i + 1] = n[i + 1]; nor[o + i + 2] = a[i + 1];
  }
}
for (const [size, tag, qc, qn] of [[512, "", 72, 80], [256, "-256", 68, 78]])
  for (const [b, name, quality] of [[col, "surf-c", qc], [nor, "surf-n", qn]]) {
    // Shrink square by square, so neighbours don't bleed into each other.
    const parts = await Promise.all(LAYERS.map(async (_, k) => ({
      input: await sharp(b.subarray(k * N * N * 3, (k + 1) * N * N * 3), { raw: { width: N, height: N, channels: 3 } }).resize(size, size).png().toBuffer(), left: 0, top: k * size,
    })));
    const r = await sharp({ create: { width: size, height: size * LAYERS.length, channels: 3, background: "#808080" } }).composite(parts)
      .webp({ quality, smartSubsample: true, effort: 6 }).toFile(path.join(out, `${name}${tag}.webp`));
    console.log(name + tag, (r.size / 1024) | 0, "KB");
  }
