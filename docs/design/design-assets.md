# Design assets

All the art listed here was made with **Claude (an AI assistant by Anthropic)**, following the team's ideas and feedback, in October–November 2026. The team picked the concepts and asked for revisions; Claude wrote the code that draws them.

Nothing was traced or copied from an existing image, template, icon set or clip art. Every shape was written by hand as SVG code (circles, rectangles and paths). No photos or outside images were used.

## Art

| Asset | Where it came from | License / notes |
|---|---|---|
| Language badges | Drawn from scratch as SVG code by Claude. A small Node.js script wrote the SVG files. 5 badges per language: First Hunt, Basic, Advanced, Expert, Master. | Original, AI-generated art. The text on each badge is the **Fredoka** font, turned into plain shapes (see Fonts), so the SVGs don't need the font to be installed. The pictures are simple drawings of foods, objects and landmarks (see "Real places and things" below). |
| Locked badges | Same code as the badges, re-coloured grey, with a padlock added. | Same as above. |
| Polyglot Legend super-badge | Drawn from scratch as SVG code by Claude: a globe, a crown and a starburst. | Same as above. |
| Badge preview sheets: `docs/design/Frontend Mockups/all-badges.png`, `all-badges-locked.png`, `super-badge.png` | Screenshots of the badge SVGs laid out on a cream background, taken in a headless Chromium browser. | Same as the badges. Nothing new was added. |
| Transparent badge sheets: `src/frontend/src/assets/badges.png`, `polyglot.png` | The same screenshots with a see-through background. | Same as the badges. |
| Profile icons and their locked versions | Drawn from scratch as SVG code by Claude. 3 cute characters, foods or objects per language. | Original, AI-generated art. No text, so no fonts. |
| Profile icon preview: `docs/design/Frontend Mockups/profile icons.png` | Screenshot of the icon SVGs in headless Chromium, with each name written underneath. | The names use the headless browser's default system font. This is a preview only, not used in the app. |
| `src/frontend/src/assets/profile-icons.png` | Grid of the profile icon art, designed by Gamu and committed by Ashish (commit 91625fd). | Same art as the profile icons. |
| `src/frontend/src/assets/default-profile-icon.svg` | Designed and committed by Ashish (commit bae6485). A plain person silhouette in 5 lines of SVG code (two circles and a path). | Original. |
| Mockups: `docs/design/Frontend Mockups/Lost In Translation Mockups*.pdf` (Sunny, V2 darker colours / "Night Arcade", V3 passport style) | Screens designed by Claude in Claude's Design tool as HTML with inline SVG icons, then exported to PDF. | Original. Every icon in them (house, map pin, award, chart, person, lock, play, star, landmarks) is a hand-written SVG path, not from an icon library. Fonts: see below. Names like "Gamu", "[CLASS NAME]" and "[Student A]" are placeholders. |
| Photo-submit screen screenshots (camera mockup) | Screenshots of our own `PhotoSubmitPage` component in headless Chromium. | The "live camera" picture is Chromium's built-in fake test camera (a green test pattern with a timer). The "214" room sign was drawn in code as a test image. No real photos. |

## Fonts

| Font | Used in | Where it came from | License |
|---|---|---|---|
| Fredoka (weights 600 and 700) | Badge text (turned into shapes), Sunny mockups | Google Fonts. The badge script used the `@fontsource/fredoka` npm package, a self-hosting copy of the Google Fonts files. | SIL Open Font License 1.1. © 2011 Milena Brandão, Reserved Font Name "Fredoka" (later expanded by Hafontia). |
| Nunito | Sunny and Night Arcade mockups | Google Fonts | SIL Open Font License 1.1. © The Nunito Project Authors (Vernon Adams and others). |
| Lilita One | Night Arcade mockups | Google Fonts | SIL Open Font License 1.1. © 2011 Juan Montoreano, Reserved Font Name "Lilita One". |
| Bricolage Grotesque | Passport (V3) mockups | Google Fonts | SIL Open Font License 1.1. © The Bricolage Grotesque Project Authors (Mathieu Triay). |
| Courier Prime | Passport (V3) mockups | Google Fonts | SIL Open Font License 1.1. © 2013 Quote-Unquote Apps (designed by Alan Dague-Greene). |

The OFL says its rules for the font files "do not apply to any document created using the fonts". So images and SVGs that show the fonts' letter shapes are fine to share. If the app ever ships the font files themselves, include the OFL text with them.

## Icon libraries

None. No Lucide, Heroicons, Font Awesome, Material Icons or similar were used anywhere. All icons were drawn by hand as SVG paths.

## Tools (used to make the files, not included in the app)

| Tool | What it did | License |
|---|---|---|
| opentype.js | Turned the Fredoka letters into SVG shapes for the badge text | MIT |
| Playwright + Chromium | Took the preview screenshots | Apache 2.0 (Playwright), BSD-style (Chromium) |

## Real places and things in the designs

None of the art copies a real logo, brand, mascot or character. Some designs show real places or well-known things, drawn as simple cartoon icons, not copied from photos:

- **Landmarks:** Eiffel Tower, Arc de Triomphe, Louvre Pyramid, Sagrada Família, Chichén Itzá, Brandenburg Gate, Neuschwanstein Castle, Temple of Heaven, Great Wall, Gyeongbokgung palace gate, N Seoul Tower, Mount Fuji, and a torii gate.
  - Note: the Louvre Pyramid is a modern building (I. M. Pei, 1989). Some countries, including France, give architects rights over pictures of recent buildings. For a simple icon in a non-commercial student project the risk is low, but swap it if the app is ever published commercially.
- **Traditional things, not brands:** a samurai helmet (kabuto, no person), the lucky cat (maneki-neko, a folk figure, not Hello Kitty or any brand), dalgona candy, bibimbap, kimchi, a cuckoo clock and a Black Forest cake.
- **Names worth knowing about:**
  - "Gummibär" is just German for gummy bear. It is also the name of a commercial cartoon character. Our bear is a plain gummy bear with no branding and isn't based on that character or on Haribo. Rename it (e.g. "Gummy Buddy") if you want to avoid any mix-up.
  - Dalgona candy with a star shape is a traditional Korean treat. It also became famous from the show *Squid Game*, but the icon isn't based on the show.
  - Horangi just means "tiger" in Korean. The tiger isn't based on the Olympic tiger mascots Hodori (1988) or Soohorang (2018).
  - "Taco Tuesday" is a common phrase. Its old trademark was given up in 2023.
- **People:** no real or made-up people are drawn anywhere. All the characters are animals, foods or objects.
