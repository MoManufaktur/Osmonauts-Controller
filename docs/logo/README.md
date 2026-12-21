# Osmonauts logo

Line drawing in the corporate design of **MoManufaktur Wasserveredelung**: an astronaut helmet ("-nauts")
with a water drop in the visor, an orbit ring and a wave line – drop and wave are the two picture motifs of the
Wasserveredelung brand. Wordmark in Cormorant Garamond 600, subline in Lato Bold, separated by a fine line
(same structure as the Wasserveredelung logo: title – line – subline). All text is converted to paths.

| File | Use |
| --- | --- |
| `osmonauts_logo_flach_hell.svg` | standard logo, tiefblau `#0B6FA8` on white or gletscherweiß `#F3F8FA` |
| `osmonauts_logo_flach_dunkel.svg` | aqua-hell `#2CCFEF` on nachtblau `#0B1C2A` (with background) |
| `osmonauts_logo_verlauf.svg` | gradient wasserblau `#0095E3` → aqua `#00D8F1`, for large digital areas only |
| `osmonauts_zeichen_*.svg` | mark alone (square): avatar, stickers, enclosure label |
| `favicon.svg` | simplified mark for 16–32 px |
| `osmonauts_social.png` | link preview 1280×640 (page `og:image`, GitHub Settings → Social preview) |
| `osmonauts_zeichen_512.png` | mark as PNG, e.g. profile picture or app icon |

Rules from the Wasserveredelung corporate design: in print, at small sizes and wherever only one colour is
possible use the flat version. Do not distort, recolour, or add shadows or glow.

Rebuild: `python3 tools/logo/build_logo.py <fonts> docs/logo` (fonts: `@fontsource/cormorant-garamond`,
`@fontsource/lato`, SIL Open Font License).
