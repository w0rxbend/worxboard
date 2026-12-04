// worxboard page content: version, stats, close-ups, finishes, downloads, gallery, docs and navigation, from
// manifest.json and layout.json. Kept apart from viewer.js (three.js, WebGL) so the page still fills in
// without them.
import { FINISHES, cssColour, manifest, lay, switchKeys } from "./data.js";

// The 3D view is an enhancement: when it cannot start (no WebGL, CDN unreachable) the stylesheet shows
// the still image and the page stays complete.
import("./viewer.js").catch((e) => {
  console.error("worxboard viewer:", e);
  document.documentElement.dataset.viewer = "failed";
});

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const blob = (p) => `${manifest.repo}/blob/main/${p}`;
const SIDES = ["left", "right"];
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");

// ---------- version and stats ----------
$("version").textContent = manifest.version;
const ob = lay.sides.right.outline.vertices;
const ext = (i) => Math.max(...ob.map((v) => v[i])) - Math.min(...ob.map((v) => v[i]));
$("sizeStat").textContent = `${ext(0).toFixed(1)} × ${ext(1).toFixed(1)}`;
$("keyStat").textContent = SIDES.reduce((a, s) => a + switchKeys(s).length, 0);
const alu = ["right_top", "right_bottom"].map((n) => manifest.parts[n]?.mass_g);
if (alu.every((g) => typeof g === "number")) $("massStat").textContent = Math.round(alu[0] + alu[1]);

// ---------- close-ups: the buttons step the reel by one card ----------
const reel = $("reel");
const reelStep = () => reel.firstElementChild.offsetWidth + parseFloat(getComputedStyle(reel).columnGap);
const scrollReel = (cards) => reel.scrollBy({ left: cards * reelStep(), behavior: reducedMotion.matches ? "auto" : "smooth" });
function markReelEnds() {
  $("reelPrev").disabled = reel.scrollLeft < 8;
  $("reelNext").disabled = reel.scrollLeft > reel.scrollWidth - reel.clientWidth - 8;
}
$("reelPrev").addEventListener("click", () => scrollReel(-1));
$("reelNext").addEventListener("click", () => scrollReel(1));
reel.addEventListener("scroll", markReelEnds, { passive: true });
addEventListener("resize", markReelEnds);
markReelEnds();

// ---------- finishes: one studio render per finish; viewer.js hears the pick and colours the model ----------
const finishShots = new Map([...document.querySelectorAll("[data-finish-shot]")].map((p) => [p.dataset.finishShot, p]));
function showFinish(id) {
  for (const [finish, picture] of finishShots) {
    picture.classList.toggle("on", finish === id);
    if (finish === id) picture.removeAttribute("aria-hidden");
    else picture.setAttribute("aria-hidden", "true");
  }
  for (const b of $("finishPick").children) {
    b.classList.toggle("on", b.dataset.pick === id);
    b.setAttribute("aria-pressed", String(b.dataset.pick === id));
  }
  $("finishName").textContent = FINISHES[id].name;
}
for (const id of finishShots.keys()) {
  const b = document.createElement("button");
  b.type = "button";
  b.dataset.pick = id;
  b.style.setProperty("--swatch", cssColour(FINISHES[id].alu));
  b.title = FINISHES[id].name;
  b.setAttribute("aria-label", `${FINISHES[id].name} finish`);
  b.addEventListener("click", () => {
    showFinish(id);
    document.dispatchEvent(new CustomEvent("finishpick", { detail: id }));
  });
  $("finishPick").append(b);
}
showFinish(document.querySelector("[data-finish-shot].on").dataset.finishShot);

// ---------- downloads under the viewer ----------
const downloads = Object.entries(manifest.parts).map(([n, p]) =>
  `<a class="part" href="${esc(p.file)}" download title="Download ${esc(n)}.stl"><b>${esc(p.label)}</b>` +
  `<span>${p.size.join(" × ")} mm</span><span>${p.mass_g ? `${p.mass_g} g of 6061` : p.material === "tpu" ? "TPU, 3D-printed" : `${p.volume_cm3} cm³, 3D-printed`}, STL</span></a>`);
downloads.push(`<a class="part" href="layout.json" download><b>layout.json</b><span>every key, hole and zone</span><span>schema ${esc(lay.schema)}, JSON</span></a>`);
$("partlist").innerHTML = downloads.join("");

// ---------- the copper layers ----------
// The figures are read from the committed board on every build. The drawings are optional in a build
// (`just pcb-layers`): without them the stage says so, and the notes still read.
const copper = manifest.copper;
for (const el of document.querySelectorAll("[data-figure]")) {
  const [layer, figure] = el.dataset.figure.split(".");
  el.textContent = copper.layers[layer][figure].toLocaleString("en");
}
$("viaStat").textContent = copper.vias.toLocaleString("en");
if (copper.drawn) {
  for (const img of document.querySelectorAll("[data-plate]")) img.src = copper.layers[img.dataset.plate].file;
} else {
  $("copper").dataset.drawn = "no";
}

// ---------- gallery: filters and a lightbox ----------
const GROUPS = { pcb: "PCB", case: "Case", layout: "Layout", proof: "Placement proofs", other: "Other" };
const shots = manifest.gallery.map((s, i) => ({ ...s, i, group: s.group in GROUPS ? s.group : "other" }));
$("shots").innerHTML = shots.map((s) =>
  `<figure data-group="${s.group}"${s.wide ? ' class="wide"' : ""}>` +
  `<button type="button" data-i="${s.i}" aria-label="Enlarge: ${esc(s.caption)}"><img loading="lazy" src="${esc(s.file)}" alt="${esc(s.caption)}"></button>` +
  `<figcaption><span class="tag">${GROUPS[s.group]}</span>${esc(s.caption)}</figcaption></figure>`).join("");

const counts = shots.reduce((c, s) => ({ ...c, [s.group]: (c[s.group] || 0) + 1 }), {});
const filters = [["all", "All", shots.length], ...Object.keys(GROUPS).filter((g) => counts[g]).map((g) => [g, GROUPS[g], counts[g]])];
$("filters").innerHTML = filters.map(([g, label, n]) =>
  `<button type="button" data-filter="${g}" aria-pressed="${g === "all"}">${label}<span>${n}</span></button>`).join("");
let filter = "all";
$("filters").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-filter]");
  if (!b) return;
  filter = b.dataset.filter;
  for (const x of $("filters").children) x.setAttribute("aria-pressed", String(x === b));
  for (const f of $("shots").children) f.hidden = filter !== "all" && f.dataset.group !== filter;
});

const lb = $("lightbox");
let current = 0;
const visible = () => shots.filter((s) => filter === "all" || s.group === filter);
function show(i) {
  current = i;
  const s = shots[i];
  $("lbImg").src = s.file;
  $("lbImg").alt = s.caption;
  $("lbCap").textContent = s.caption;
}
function step(d) {
  const v = visible();
  const k = v.findIndex((s) => s.i === current);
  show(v[(k + d + v.length) % v.length].i);
}
$("shots").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-i]");
  if (!b) return;
  show(Number(b.dataset.i));
  if (typeof lb.showModal === "function") lb.showModal();
  else window.open(shots[current].file, "_blank", "noopener");
});
$("lbClose").addEventListener("click", () => lb.close());
$("lbPrev").addEventListener("click", () => step(-1));
$("lbNext").addEventListener("click", () => step(1));
lb.addEventListener("click", (e) => { if (e.target === lb || e.target.tagName === "FIGURE") lb.close(); });
lb.addEventListener("keydown", (e) => {
  if (e.key === "ArrowLeft") step(-1);
  if (e.key === "ArrowRight") step(1);
});

// ---------- documentation links ----------
const DOCS = [
  ["docs/buildguide_en.md", "Build guide", "Check, flash, plug in the displays, assemble"],
  ["docs/ordering-jlcpcb.md", "Ordering at JLCPCB", "The JLCPCB turnkey order, step by step"],
  ["docs/ordering-pcbway.md", "Ordering at PCBWay", "The same order at PCBWay, with its own BOM and centroids"],
  ["docs/soldering-at-home.md", "Soldering at home", "Bare boards and loose parts instead of factory assembly"],
  ["docs/shopping-list.md", "Shopping list", "The four orders and every off-board part"],
  ["docs/bom.md", "Bill of materials", "JLC parts, fees, gates (generated)"],
  ["docs/electrical.md", "Electrical design", "Power path, TRRS, USB-C, MCU, display, per-key RGB"],
  ["docs/pinout.md", "Pinout", "GPIO map, TRRS, J3, part positions (generated)"],
  ["docs/matrix.md", "Key matrix", "6×7 per half, sockets, ZMK 6×14 transform (generated)"],
  ["docs/firmware.md", "Firmware", "ZMK builds, flashing, keymap, displays, RGB"],
  ["docs/case.md", "Case and plates", "build123d case, Z stack, files"],
  ["docs/legs.md", "Tent legs", "Mounts, positions, the custom leg"],
  ["docs/design.md", "Design spec", "The frozen rev A specification"],
  ["docs/deviations.md", "Deviations", "What changed from the spec, and why"],
  ["docs/verification.md", "Verification", "Integration results, CI, gates G1–G3, what only a board can confirm"],
  ["docs/sources.md", "Sources", "Prior art and attribution"],
];
// a document the build guide renders opens as its site page; the others open in the repository
const docHref = (p) => (manifest.guides[p] ? `${manifest.guides[p]}.html` : blob(p));
$("doclinks").innerHTML = DOCS.map(([p, t, d]) => `<a href="${docHref(p)}">${t}<span>${d}</span></a>`).join("");

// ---------- copy the build commands ----------
$("copyCode").addEventListener("click", async (e) => {
  const text = $("codeBlock").textContent.split("\n").map((l) => l.replace(/^\$ /, "").replace(/\s+#.*$/, "")).join("\n");
  try {
    await navigator.clipboard.writeText(text);
    e.target.textContent = "Copied";
  } catch {
    e.target.textContent = "Copy failed: select the text instead";
  }
  setTimeout(() => { e.target.textContent = "Copy"; }, 1600);
});

// ---------- highlight the section in view ----------
// "Overview" stays lit from the hero down to the open-source section, not only on the hero
const sectionOf = (a) => { const id = a.getAttribute("href").slice(1); return document.getElementById(id === "top" ? "overview" : id); };
const links = new Map([...$("navlinks").querySelectorAll('a[href^="#"]')].map((a) => [sectionOf(a), a]));
const spy = new IntersectionObserver((entries) => {
  for (const e of entries) {
    if (!e.isIntersecting) continue;
    for (const a of links.values()) a.classList.remove("on");
    links.get(e.target).classList.add("on");
  }
}, { rootMargin: "-40% 0px -55% 0px" });
for (const section of links.keys()) spy.observe(section);
