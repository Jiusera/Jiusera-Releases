# Third-party notices and runtime dependencies

- Phosphor Icons: embedded interface icon SVG paths; MIT license text included at assets/third-party/Phosphor-Icons-LICENSE.txt.
- Management fonts: modified, renamed Resource Han Rounded and Nunito UI subsets, distributed under SIL Open Font License 1.1. License texts and exact source and payload digests are included in assets/management/fonts/.
- WeChat Official Account, X, and Xiaohongshu marks: third-party platform identifiers. Exact asset provenance/hashes are in assets/platforms/SOURCES.json; no affiliation or endorsement is claimed. These marks are not relicensed as OpenAhoy software.
- Douyin showcase iPhone Duo frames: [opened](https://commons.wikimedia.org/wiki/File:IPhone_Duo_opened.jpg) and [folded front](https://commons.wikimedia.org/wiki/File:IPhone_Duo_front.jpg) photographs by 茅野ふたば, under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The `assets/studio-showcase/iphone-duo-{open,folded}.png` derivatives correct perspective, isolate the photographed bodies, and make the displays transparent. The derivatives are under the same license.
- The two Douyin product showcase films and poster assets are Jiusera demonstration materials. The folded video retains its original 4:5 aspect ratio.
- The editorial-notebook demo text/HTML/images are generic distributable template examples, not user articles; each version includes LICENSE.md and manifest.json. The demo images are AI generated, with no claim of exclusive copyright.
- Xiaohongshu workflow research: xpzouying/xiaohongshu-mcp (Apache-2.0), commit bb6fa2e. Independently implemented normal-browser adapter; no upstream source code or upstream binary is bundled.
- Python 3.11+, Node.js, Playwright and Google Chrome are target-local runtime dependencies, not bundled or silently installed. Their own licenses apply. The XHS adapter locates the Codex-managed Node/Playwright runtime when available.
- The included macOS-arm64 inline-binding-crypto helper is built from OpenAhoy-owned Swift source against Apple's system CryptoKit; no private user certificate, signing identity or standalone Apple library is bundled. Native hash and source hash are recorded in native/manifest.json.

OpenAhoy-owned Python/JavaScript/HTML/CSS and runtime helper are distributed for use with this plugin under LICENSE.md. Public availability is not an open-source license grant.
