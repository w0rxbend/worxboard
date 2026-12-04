// worxboard site data: manifest.json (written by site/build_site.py) and layout.json, fetched once, and the
// case finishes; shared by page.js and viewer.js.
const get = (f) => fetch(f).then((r) => {
  if (!r.ok) throw new Error(`${f}: HTTP ${r.status}`);
  return r.json();
});

export const [manifest, lay] = await Promise.all([get("manifest.json"), get("layout.json")]);

// Anodize colour of the case, with a keycap set that suits it. Render colours, not a fab catalogue. model.js
// paints the 3D model in them; the finish picker of the page shows a studio render of each (site/studio).
export const FINISHES = {
  black: { name: "Black", alu: 0x1a1b1e, cap: 0x2b2d32, mod: 0x1d1e22 },
  silver: { name: "Silver", alu: 0xc9cdd3, cap: 0xf1f0ec, mod: 0xb4b9c1 },
  grey: { name: "Space grey", alu: 0x5c6168, cap: 0xe9e7e1, mod: 0x3b3e44 },
  blue: { name: "Blue", alu: 0x24508f, cap: 0xf1f0ec, mod: 0x1c2f52 },
  red: { name: "Red", alu: 0x9c2530, cap: 0xf1f0ec, mod: 0x2b2d32 },
  orange: { name: "Orange", alu: 0xd0601f, cap: 0x2b2d32, mod: 0xf1f0ec },
};

/** A 0xrrggbb colour as a CSS colour. */
export const cssColour = (rgb) => `#${rgb.toString(16).padStart(6, "0")}`;

/** The keys of one half that take an MX switch and a keycap: every key position but the encoder keys. */
export const switchKeys = (side) => lay.sides[side].keys.filter((k) => !k.encoder);
