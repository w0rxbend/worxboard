# SPDX-License-Identifier: GPL-3.0-or-later
"""The pictures of the product page (site/web/index.html) and the files behind them. site/studio/render.py
writes the studio renders and the Grok assets once and they are committed; no CI job makes them. So a
picture the page names but nobody committed would only show up as a broken image on the live site, and a
committed one the page dropped would ship as dead weight. Both fail here instead."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "site/web"
PICTURE_DIRS = ("renders", "assets")
# a path in src, srcset or a meta tag's URL: renders/hero-wide-1280.avif, assets/swarf-800.webp, ...
PICTURE = re.compile(r"\b(?:renders|assets)/[\w.-]+\.(?:avif|webp|jpg)\b")


def page_pictures() -> set[str]:
    return set(PICTURE.findall((WEB / "index.html").read_text()))


def committed_pictures() -> set[str]:
    return {f"{d}/{p.name}" for d in PICTURE_DIRS for p in (WEB / d).iterdir() if p.is_file()}


def test_the_page_names_pictures():
    assert len(page_pictures()) > 40   # the regex still finds them after an edit of the markup


def test_every_picture_on_the_page_is_committed():
    missing = sorted(page_pictures() - committed_pictures())
    assert not missing, f"named by index.html but not in site/web: {missing}; run `just site-renders`"


def test_every_committed_picture_is_on_the_page():
    unused = sorted(committed_pictures() - page_pictures())
    assert not unused, f"in site/web but not named by index.html: {unused}"
