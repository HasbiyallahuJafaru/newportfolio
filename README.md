# Hasbiyallahu Jafaru — Portfolio

Production portfolio for [Hasbiyallahu Jafaru](https://hasbiyallahu.xyz), Web Designer & Developer. Single-page Next.js site showcasing services, work, testimonials, and pricing — purpose-built to rank and convert.

## The idea

The work is a town. Ten projects are ten buildings on a round scale model of Kaduna, each with the client's real site on its front and a furnished room to walk into. The eleventh plot is empty, and a shop is built on it as you scroll through the process. One canvas stays pinned; ordinary HTML scrolls over it and decides which plot faces the reader, so all copy stays crawlable and the page still reads without WebGL.

## Stack

| Layer | Choice |
|---|---|
| Framework | Next.js 14 (App Router), TypeScript, Tailwind CSS 3 |
| 3D | three.js, model and renders from Blender 5.3 (Cycles) |
| Motion | Lenis for scrolling, Framer Motion for the nav and counters |
| Type | Archivo variable, self-hosted, one file |
| Deployment | Netlify with `@netlify/plugin-nextjs` |

## Where things are

```
app/                    routes, metadata, global styles
components/Town.tsx     hero, work and process: the HTML over the canvas
components/gl/townScene.ts   the three.js scene: camera, light, traffic, plot 11
components/Inside.tsx   what sits over a room: the way out, markers, notes
components/gl/inside.ts  the rooms, and who stands where in them
components/gl/load.ts    fetches models (.glb.gz) and pictures (AVIF, else WebP)
components/gl/people.ts  the crowd: instanced figures walked by a vertex shader
components/gl/surface.ts scanned plaster, asphalt, oak, linen… projected onto flat colours
components/gl/sky.ts     the photographed sky, and what glass reflects of it
lib/content.ts          all homepage copy
lib/servicePages.ts     service page copy
blender/town.py         the town, modelled in code
blender/people.py       twelve people: real anatomy, posed and dressed in code
blender/skin.mjs        the skin and eye picture they share
blender/trees.py        six leafy trees and a tuft of grass
blender/surfaces.mjs    packs the scanned surfaces; surfaces.json says which colour gets which
blender/rooms.py        the eleven interiors: preview and bake
blender/build.py        export, lightmap bake and still renders
blender/denoise.py      lightmap clean-up
blender/pack.mjs        GLB compression
blender/squeeze.mjs     the last step: gzips the models, adds AVIF copies of the pictures
blender/stills.mjs      publishes the finished renders used down the page
public/town/            everything Blender and the screenshots produce
```

## Changing the town

`blender/source` (kept out of git for its size) has everything the scripts read; the human data is in `blender/source/human`. Copy it somewhere to work in, or use any scratch folder that holds `sign.ttf` and `cond.ttf` (static cuts of Archivo) and `tex/screen_00.jpg` to `screen_10.jpg`.

```bash
B="C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
"$B" -b --factory-startup -P blender/build.py -- preview <work> p3          # quick look at plot 3
"$B" -b --factory-startup -P blender/build.py -- bake    <work> 4096 20     # geometry + sky light
"$B" -b --factory-startup -P blender/denoise.py -- <work>/light_4096.exr <work>/light.png
node blender/pack.mjs <work>/town_raw.glb public/town/town.glb
"$B" -b --factory-startup -P blender/build.py -- still   <work> web         # finished render
```

UV packing differs from run to run, so the bake job writes the GLB and the lightmap together. Always publish both from the same run. `pack.mjs` needs `@gltf-transform/core`, `extensions`, `functions` and `meshoptimizer`, which are not site dependencies.

People and rooms are separate files, so they can change without rebaking the town. People need a `<human>` folder from the [MakeHuman community assets](https://static.makehumancommunity.org/) with `base.obj`, the `african-*`, `universal-*`, face and `smile` targets, `weights.game_engine.json`, and `a/` holding the two young dark-skinned skins and `brown_eye.png`. Set `HUMAN_DIR` to it for the town as well: people ride in the kekes.

```bash
node blender/skin.mjs <human> public/town                               # before, and again after
"$B" -b --factory-startup -P blender/people.py -- <human> hi.glb         # up close, in the rooms
"$B" -b --factory-startup -P blender/people.py -- <human> far.glb far    # out in the street
node blender/pack.mjs hi.glb  public/town/people.glb    0.15
node blender/pack.mjs far.glb public/town/people-lo.glb 0.08
"$B" -b --factory-startup -P blender/rooms.py -- preview <work> 3       # quick look at room 3
"$B" -b --factory-startup -P blender/rooms.py -- bake    <work> 3 1536 40
```

Denoise and pack each room like the town, into `public/town/rooms/NN.glb` and `NN.webp`. The browser fetches a room only when a visitor stops at its door.

**Finish every change with `node blender/squeeze.mjs <work>`.** The site only loads `.glb.gz`, and it prefers the `.avif` copies, so a new `.glb` or `.webp` does nothing until this has run. `<work>` holds the lossless `light.png` and `rooms/light_NN.png`. New stills go through `node blender/stills.mjs <work>`.

Phones get half-size light, sky, surface and skin files (`-2048`, `-256`, `-1024`).

Surfaces and skies are scans from [Poly Haven](https://polyhaven.com); the body, faces and skins are from [MakeHuman](http://www.makehumancommunity.org). Both are CC0, so no credit is required.

To add a project: write a `b_name(g)` function in `town.py`, add it to `BUILDERS`, add an `r_name` room to `rooms.py`, add its entries to `work.items` and `rooms` in `lib/content.ts`, and raise the counts in `townScene.ts`.

## SEO

Every on-page lever is pulled:

| Signal | Implementation |
|---|---|
| Title & meta description | Dynamic via `metadata` export |
| Keywords | 12 targeted terms in metadata |
| Canonical URL | `metadataBase` + `alternates.canonical` |
| Open Graph | `og:title`, `og:description`, `og:image` (portrait), `og:locale` (en_NG) |
| Twitter Card | `summary_large_image` with creator handle |
| Robots directives | `index, follow, max-image-preview:large, max-snippet:-1` |
| Structured data | 5 JSON-LD schemas in `@graph` wrapper |
| Sitemap | Auto-generated at `/sitemap.xml` |
| Robots.txt | Auto-generated at `/robots.txt` |
| Semantic HTML | `nav`, `header`, `footer`, `section`, `article`, `figure`, `figcaption`, `blockquote` |
| Heading hierarchy | `h1` (hero) → `h2` (sections) → `h3` (cards) |
| Alt text | Descriptive, keyword-aware on all images |
| Skip link | First focusable element for keyboard users |
| Self-hosted fonts | Zero third-party font requests |

See the [off-page SEO strategy](#off-page-seo--backlink-strategy) from the audit report for link-building, content marketing, and social proof tactics.

## Getting Started

```bash
# Install
npm install

# Develop
npm run dev        # http://localhost:3000

# Build
npm run build      # production build
npm start          # serve production build

# Lint
npm run lint
```

## Environment

| Variable | Default | Notes |
|---|---|---|
| Node.js | >= 18.17 | Pinned via `.nvmrc` |
| Next.js | 14.2.x | App Router |

No `.env` required — all content is static and lives in `lib/content.ts`.

## Deployment

Push to `main`. Netlify auto-deploys via `@netlify/plugin-nextjs`. Build command: `npm run build`, publish directory: `.next`.

```toml
# netlify.toml
[build]
  command = "npm run build"
  publish = ".next"

[[plugins]]
  package = "@netlify/plugin-nextjs"
```

## License

All rights reserved. This is a personal portfolio — design and code are proprietary.
