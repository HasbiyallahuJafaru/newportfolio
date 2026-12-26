// Publish finished renders: node blender/stills.mjs <work>
// The two wide ones sit straight on the page, so their studio backdrop is
// swapped for the page's own blue; the rest are framed pictures.
import fs from "fs";
import path from "path";
import { createRequire } from "module";
const sharp = createRequire(path.resolve("package.json"))("sharp");
const work = process.argv[2], PAGE = [0xdc, 0xeb, 0xf4];
const names = { web: "service-web", booking: "service-booking", bot: "service-bot", contact: "contact", client0: "client-0", client1: "client-1", client2: "client-2", hero: "hero" };
for (const [k, n] of Object.entries(names)) {
  const f = `${work}/still_${k}.png`;
  if (!fs.existsSync(f)) continue;
  let img = sharp(f).removeAlpha();
  if (k === "contact" || k === "hero") {
    const { data: d, info: { width: w, height: h } } = await img.raw().toBuffer({ resolveWithObject: true });
    const bg = [d[0], d[1], d[2]], seen = new Uint8Array(w * h), todo = [];
    const off = (i) => Math.abs(d[i * 3] - bg[0]) + Math.abs(d[i * 3 + 1] - bg[1]) + Math.abs(d[i * 3 + 2] - bg[2]);
    const visit = (i) => { if (!seen[i] && off(i) < 20) { seen[i] = 1; todo.push(i); } };
    for (let x = 0; x < w; x++) { visit(x); if (k === "hero") visit((h - 1) * w + x); }
    for (let y = 0; y < h; y++) if (k === "hero" || y < h / 2) { visit(y * w); visit(y * w + w - 1); }
    while (todo.length) {
      const i = todo.pop(), x = i % w;
      if (x) visit(i - 1);
      if (x < w - 1) visit(i + 1);
      if (i >= w) visit(i - w);
      if (i < w * (h - 1)) visit(i + w);
    }
    // Edge pixels are part backdrop: shift them by the share they hold.
    const share = await sharp(Buffer.from(seen.map((v) => v * 255)), { raw: { width: w, height: h, channels: 1 } }).blur(0.8).extractChannel(0).raw().toBuffer();
    for (let i = 0; i < w * h; i++) {
      const a = share[i] / 255;
      for (let c = 0; c < 3; c++) d[i * 3 + c] = seen[i] ? PAGE[c] : Math.max(0, Math.min(255, d[i * 3 + c] + (PAGE[c] - bg[c]) * a));
    }
    img = sharp(d, { raw: { width: w, height: h, channels: 3 } });
  }
  const o = await img.webp({ quality: 82, effort: 6 }).toFile(`public/town/${n}.webp`);
  console.log(n, o.size >> 10, "KB");
}
