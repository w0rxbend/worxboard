"""Render the still images of the microsite: its own 3D model in a studio, over Grok backdrops.

Serves a built site (`just site`) with site/studio/studio.html at its root, drives headless Chromium through
Playwright, and asks studio.js for each shot below in three passes: the model on black, how much of each
pixel it covers, and its shadow on the floor. Composites the passes over a backdrop from site/studio/grok/
and writes AVIF files at the widths the page uses, plus one WebP for browsers without AVIF, to
site/web/renders/. The Grok images the page shows on their own go to site/web/assets/ the same way.

    uv run --group renders python site/studio/render.py _site [name ...]
"""

import base64
import contextlib
import functools
import http.server
import io
import sys
import threading
import urllib.parse
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor
from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

STUDIO = Path(__file__).resolve().parent
GROK = STUDIO / "grok"
WEB = STUDIO.parent / "web"
RENDERS, ASSETS = WEB / "renders", WEB / "assets"
STUDIO_FILES = ("studio.html", "studio.js")
# Chromium's GPU path where there is one (Vulkan through ANGLE), SwiftShader on the CPU where there is not
BROWSER_ARGS = ["--use-angle=vulkan", "--enable-gpu", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"]
START_TIMEOUT_MS = 180_000
AVIF_QUALITY, AVIF_SPEED, WEBP_QUALITY = 64, 4, 82
GRAIN = 1.0 / 255    # sigma of a monochrome grain over the whole picture: dithers the gradients against banding
OG_SIZE = (1200, 630)
GL_RENDERER = """() => { const gl = document.createElement("canvas").getContext("webgl2");
  const info = gl.getExtension("WEBGL_debug_renderer_info");
  return gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER); }"""

# Soft boxes of the studio.js room (100 across, z up, +y away from the typist, the subject at the origin):
# where, how big, HDR power. The big one behind and above is what the top faces reflect.
STUDIO_BOXES = [
    {"at": [0, 42, 30], "size": [90, 36], "power": 1.8},     # behind and above: the sheen on the top faces
    {"at": [0, 0, 48], "size": [60, 40], "power": 1.3},      # overhead
    {"at": [-47, -10, 12], "size": [8, 70], "power": 1.6},   # long strip on the left
    {"at": [47, 10, 14], "size": [8, 70], "power": 1.2},     # long strip on the right
    {"at": [0, -47, 3], "size": [70, 5], "power": 0.25},     # low strip in front: a line along the front edges
]
DEFAULTS = {
    "samples": 64, "finish": "black", "scene": "pair", "explode": 0, "legs": 0, "swing": 90,
    "glow": {"effect": "swirl", "hue": 18, "level": 0, "time": 0},
    "camera": {"at": "model", "offset": [0, 0, 0], "dir": [0, -1, 1], "dist": 1000, "fov": 18, "shift": [0, 0], "aperture": 0},
    "key": {"dir": [-0.45, -0.55, 1], "intensity": 2.2, "soft": 0.35},
    "rim": {"dir": [0.35, 1, 0.45], "intensity": 0.9},
    "fill": 0.12,
    "env": {"intensity": 1.0, "boxes": STUDIO_BOXES},
    "exposure": 1.15,
    "bloom": {"strength": 0.7, "radius": 0.55, "threshold": 0.95},
}
DARK_ROOM = {"env": {"intensity": 0.35}, "key": {"intensity": 0.6}, "fill": 0.04}   # the LEDs do the lighting
NO_BLOOM = {"bloom": {"strength": 0}}   # unlit: bloom would only blur the white keycaps


def spec(**overrides):
    """DEFAULTS with the given fields replaced; a dict field is merged one level deep."""
    out = {k: dict(v) if isinstance(v, dict) else v for k, v in DEFAULTS.items()}
    for k, v in overrides.items():
        out[k] = {**out[k], **v} if isinstance(v, dict) else v
    return out


# A shot: what studio.js renders (`spec`), the backdrop it goes over (a Grok image or a "#rrggbb" colour),
# which part of the backdrop to keep when it is cropped (`focus`), how dark the floor shadow is, the picture's
# aspect ratio and the widths the page loads it at (the last one is the render size).
CARD = {"aspect": 16 / 10, "widths": (960, 1920)}    # the highlight cards
FINISH = {"aspect": 16 / 10, "widths": (1000, 2000)}  # the finish picker
SHOTS = {
    "hero-wide": {
        "spec": spec(glow={"level": 0.85, "time": 2.2}, rim={"intensity": 1.4},
                     camera={"dir": [0, -1, 0.92], "dist": 1000, "shift": [0, 0.13]}),
        "plate": "backdrop-graphite", "focus": (0.5, 0.6), "shadow": 0.85, "aspect": 16 / 9, "widths": (1280, 2560),
    },
    "hero-tall": {
        "spec": spec(scene="right", glow={"level": 0.85, "time": 2.2},
                     camera={"dir": [-0.55, -1, 0.95], "dist": 700, "fov": 22, "shift": [0, 0.12]}),
        "plate": "backdrop-graphite-tall", "focus": (0.5, 0.7), "shadow": 0.85, "aspect": 4 / 5, "widths": (800, 1290),
    },
    "hl-aluminium": {
        "spec": spec(scene="right", finish="silver", env={"intensity": 1.4}, **NO_BLOOM,
                     camera={"offset": [85, -70, 5], "dir": [1, -0.55, 0.35], "dist": 200, "fov": 22, "aperture": 6}),
        "plate": "backdrop-graphite", "focus": (0.5, 0.5), "shadow": 0.8, **CARD,
    },
    "hl-light": {
        "spec": spec(scene="right", glow={"level": 1, "time": 1.4}, **DARK_ROOM,
                     camera={"dir": [-0.35, -1, 0.32], "dist": 560, "fov": 20}),
        "plate": "backdrop-graphite", "focus": (0.5, 0.6), "shadow": 0.5, **CARD,
    },
    "hl-display": {
        "spec": spec(scene="right", glow={"level": 0.5, "time": 0.8},
                     camera={"at": "right display", "dir": [-0.2, -0.8, 1], "dist": 230, "fov": 20, "aperture": 5}),
        "plate": "backdrop-graphite", "focus": (0.5, 0.5), "shadow": 0.8, **CARD,
    },
    "hl-knob": {
        "spec": spec(scene="right", glow={"effect": "solid", "hue": 28, "level": 0.7},
                     camera={"at": "right T3  knob", "dir": [-0.6, -0.9, 0.7], "dist": 240, "fov": 20, "aperture": 6}),
        "plate": "backdrop-graphite", "focus": (0.5, 0.5), "shadow": 0.8, **CARD,
    },
    "hl-tent": {
        "spec": spec(scene="right", finish="grey", legs=1, **NO_BLOOM,
                     camera={"dir": [1, -0.6, 0.18], "dist": 640, "fov": 20}),
        "plate": "backdrop-stone", "focus": (0.5, 0.55), "shadow": 0.6, **CARD,
    },
    **{f"finish-{finish}": {
        "spec": spec(scene="right", finish=finish, **NO_BLOOM, camera={"dir": [0.75, -1, 0.85], "dist": 640, "fov": 20}),
        "plate": "backdrop-stone", "focus": (0.5, 0.5), "shadow": 0.6, **FINISH,
    } for finish in ("black", "silver", "grey", "blue", "red", "orange")},
    "desk-top": {
        "spec": spec(glow={"level": 0.6, "time": 2.2}, key={"dir": [-1, 0.1, 0.8], "intensity": 2.6, "soft": 0.4},
                     camera={"dir": [0, -0.12, 1], "dist": 880, "fov": 20}),
        "plate": "desk-walnut", "focus": (0.5, 0.5), "shadow": 0.8, "aspect": 16 / 9, "widths": (1280, 2560),
    },
}
# Grok images the page shows as they are: the aspect ratio to crop them to and the widths to write
GROK_ASSETS = {
    "texture-anodized": {"aspect": 1, "widths": (640, 1024)},
    "texture-milled": {"aspect": 1, "widths": (640, 1024)},
    "light-spill": {"aspect": 16 / 9, "widths": (800, 1280)},
    "swarf": {"aspect": 16 / 9, "widths": (800, 1280)},
}
OG_SOURCE = "hero-wide"


def plate_image(plate, size, focus):
    """The backdrop at `size`: a flat colour, or a Grok image scaled to cover it and cropped around `focus`."""
    if plate.startswith("#"):
        return np.broadcast_to(np.array(ImageColor.getrgb(plate), np.float32) / 255, (size[1], size[0], 3))
    return np.asarray(covering(grok_image(plate), size, focus), np.float32) / 255


def grok_image(name):
    found = sorted(GROK.glob(f"{name}.*"))
    if not found:
        raise SystemExit(f"render: no Grok image {name} in {GROK}: run site/studio/imagine.py {name}")
    return Image.open(found[0]).convert("RGB")


def covering(image, size, focus):
    """Scale `image` to cover `size` (w, h) and crop it there, keeping the point `focus` (0..1, 0..1) in view."""
    scale = max(size[0] / image.width, size[1] / image.height)
    scaled = image.resize((max(size[0], round(image.width * scale)), max(size[1], round(image.height * scale))), Image.LANCZOS)
    left, top = round((scaled.width - size[0]) * focus[0]), round((scaled.height - size[1]) * focus[1])
    return scaled.crop((left, top, left + size[0], top + size[1]))


def decoded(data_url):
    raw = base64.b64decode(data_url.split(",", 1)[1])
    return np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"), np.float32) / 255


def composite(passes, plate, shadow):
    """Backdrop, darkened by the floor shadow where the model does not cover it, plus the model on black."""
    beauty, matte, floor = (decoded(passes[k]) for k in ("beauty", "matte", "shadow"))
    alpha = matte[..., :1]
    shade = 1 - shadow * (1 - floor[..., :1])
    return plate * (1 - alpha) * shade + beauty


def finished(rgb, name):
    """8-bit picture with a fixed grain per name, so the same render gives the same file."""
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    grained = rgb + rng.normal(0, GRAIN, rgb.shape[:2] + (1,))
    return Image.fromarray(np.clip(grained * 255 + 0.5, 0, 255).astype(np.uint8))


def save(image, stem, widths, folder):
    """AVIF at every width, WebP at the smallest; any earlier file of the same stem goes first."""
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(f"{stem}-*"):
        old.unlink()
    for i, w in enumerate(widths):
        sized = image if w == image.width else image.resize((w, round(image.height * w / image.width)), Image.LANCZOS)
        sized.save(folder / f"{stem}-{w}.avif", quality=AVIF_QUALITY, speed=AVIF_SPEED)
        if i == 0:
            sized.save(folder / f"{stem}-{w}.webp", quality=WEBP_QUALITY, method=6)
    print(f"render: {stem}: {', '.join(str(w) for w in widths)} px")


@contextlib.contextmanager
def serving(site):
    """The built site over HTTP on a free local port, with the studio page at its root."""

    class Handler(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):
            name = urllib.parse.urlsplit(path).path.lstrip("/")
            return str(STUDIO / name) if name in STUDIO_FILES else super().translate_path(path)

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(site)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()


def render_shots(site, names):
    with serving(site) as url, sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium", args=BROWSER_ARGS)
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"{url}/studio.html")
        try:
            page.wait_for_function("document.documentElement.dataset.studio === 'ready'", timeout=START_TIMEOUT_MS)
        except PlaywrightTimeout:
            raise SystemExit(f"render: the studio page did not start: {errors or 'no error reported'}") from None
        print(f"render: WebGL on {page.evaluate(GL_RENDERER)}")
        for name in names:
            shot = SHOTS[name]
            width = shot["widths"][-1]
            size = [width, round(width / shot["aspect"])]
            passes = page.evaluate("spec => studio.shot(spec)", {**shot["spec"], "size": size})
            image = finished(composite(passes, plate_image(shot["plate"], size, shot["focus"]), shot["shadow"]), name)
            save(image, name, shot["widths"], RENDERS)
            if name == OG_SOURCE:
                covering(image, OG_SIZE, (0.5, 0.55)).save(RENDERS / "og.jpg", quality=86, optimize=True, progressive=True)
        browser.close()


def write_assets(names):
    for name in names:
        asset = GROK_ASSETS[name]
        width = asset["widths"][-1]
        image = covering(grok_image(name), (width, round(width / asset["aspect"])), (0.5, 0.5))
        save(image, name, asset["widths"], ASSETS)


def main(site, names):
    if not (site / "manifest.json").is_file():
        raise SystemExit(f"render: {site} is not a built site: run `just site` first")
    unknown = set(names) - SHOTS.keys() - GROK_ASSETS.keys()
    if unknown:
        raise SystemExit(f"render: nothing is called {', '.join(sorted(unknown))}")
    shots = [n for n in SHOTS if not names or n in names]
    if shots:
        render_shots(site, shots)
    write_assets([n for n in GROK_ASSETS if not names or n in names])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2:])
