"""Make the Grok Imagine images of site/studio/grok/ from its prompts.json, with the grok CLI (logged in).

The images are made once and committed: Grok does not give the same image twice. With no argument this
fills in only the prompts that have no image yet; name prompts to make them again. The prompts describe
rooms, light and materials, never the keyboard: every keyboard on the site is rendered from the design
files (render.py).

    uv run python site/studio/imagine.py [name ...]
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

GROK_DIR = Path(__file__).resolve().parent / "grok"
SESSIONS = (Path.home() / ".grok" / "sessions").resolve()   # where the grok CLI saves what image_gen makes
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
IMAGE_PATH = re.compile(r"/\S+?\.(?:jpe?g|png|webp)\b", re.IGNORECASE)
TIMEOUT_S = 600
INSTRUCTION = (
    'Use the image_gen tool exactly once, with aspect_ratio "{aspect}" and this prompt: "{prompt}" '
    "After the tool returns, reply with only the absolute path of the saved image file."
)


def made_image(prompt):
    """Ask a fresh, tool-limited grok session for one image; returns the path grok saved it to."""
    with tempfile.TemporaryDirectory(prefix="imagine-") as cwd:
        run = subprocess.run(
            ["grok", "--cwd", cwd, "--no-memory", "--no-subagents", "--tools", "image_gen", "--always-approve",
             "--max-turns", "4", "--output-format", "json", "-p", INSTRUCTION.format(**prompt)],
            capture_output=True, text=True, timeout=TIMEOUT_S,
        )
    if run.returncode:
        raise SystemExit(f"imagine: {prompt['name']}: grok exited with {run.returncode}: {(run.stderr or run.stdout)[-600:]}")
    return saved_image(json.loads(run.stdout)["text"], prompt["name"])


def saved_image(reply, name):
    """The last image path in grok's reply. The reply is model text, so only a file in grok's own session
    store counts."""
    found = IMAGE_PATH.findall(reply)
    path = Path(found[-1]).resolve() if found else None
    if not (path and path.is_relative_to(SESSIONS) and path.is_file()):
        raise SystemExit(f"imagine: {name}: grok did not reply with a saved image: {reply[:300]}")
    return path


def main(names):
    prompts = json.loads((GROK_DIR / "prompts.json").read_text())
    unknown = set(names) - {p["name"] for p in prompts}
    if unknown:
        raise SystemExit(f"imagine: no prompt named {', '.join(sorted(unknown))}")
    for prompt in prompts:
        have = [f for f in GROK_DIR.glob(f"{prompt['name']}.*") if f.suffix.lower() in IMAGE_SUFFIXES]
        wanted = prompt["name"] in names if names else not have
        if not wanted:
            continue
        image = made_image(prompt)
        for old in have:
            old.unlink()
        target = GROK_DIR / f"{prompt['name']}{image.suffix.lower()}"
        shutil.copyfile(image, target)
        print(f"imagine: {prompt['name']}: {target.name}")


if __name__ == "__main__":
    main(sys.argv[1:])
