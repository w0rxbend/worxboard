# SPDX-License-Identifier: GPL-3.0-or-later
"""Release assembly (tests/integration/release.py) and the release workflow (spec §14 WS5).

The assembly runs on a synthetic build tree, so it is tested without `just all`; when the real
outputs exist (after `just all`), it also runs on them and the assets are opened and checked.
"""
from __future__ import annotations

import csv
import io
import posixpath
import re
import shutil
import zipfile
from pathlib import Path

import pytest

import release

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/release.yml"
VERSION = "v9.9.9-revB"
UF2_MAGIC = b"UF2\n"                    # first word of every UF2 block (0x0A324655)
STEP_MAGIC = b"ISO-10303-21;"
JLC_POS_HEADER = ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]
COPIED = ("build.yaml", "CHANGELOG.md", "LICENSE-HARDWARE", release.GUIDE)
PCB_ORDER = ("gerbers.zip", "bom.csv", "cpl.csv", "README.md", "bare-board/bom.csv", "bare-board/gerbers.zip",
             "pcbway/bom.csv", "pcbway/centroid-panel.csv", "pcbway/centroid-bare-board.csv", "pcbway/README.md")
CASE_ORDER = ("README.md", "hardware.csv", "jlccnc/worxboard_leg.step", "pcbway/ORDER_NOTES.md")
# what the PCBWay zip holds per side: the PCBWay uploads only, never the JLC bom.csv / cpl.csv
KIT_SIDE = ("gerbers.zip", "bare-board/gerbers.zip", "pcbway/bom.csv", "pcbway/centroid-panel.csv",
            "pcbway/centroid-bare-board.csv", "pcbway/README.md")
ORDER_FILES = {"pcb/production/left": PCB_ORDER, "pcb/production/right": PCB_ORDER, "case/production": CASE_ORDER}


def fake_tree(root: Path) -> None:
    """The output layout of `just all`, with placeholder contents."""
    for name in COPIED:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, root / name)
    for side in release.SIDES:
        jlc = root / "build" / side / "jlc"
        jlc.mkdir(parents=True)
        board = (jlc.parent / f"worxboard-{side}.step", jlc.parent / "edge.dxf")
        for f in (*(jlc / n for n in release.JLC_FILES), *board):
            f.write_text(f"{side} {f.name}\n")
    uf2 = root / "build/fw/artifacts"
    uf2.mkdir(parents=True)
    for name in release.artifacts(root):
        (uf2 / f"{name}.uf2").write_bytes(UF2_MAGIC + name.encode())
    exports, plates = root / "case/exports", root / "plates"
    exports.mkdir(parents=True)
    plates.mkdir()
    for f in ("worxboard_left_top.step", "worxboard_left_top.stl", "worxboard_left_fitcheck.dxf",
              "worxboard_leg.step", "worxboard_leg.stl"):
        (exports / f).write_text(f)
    (plates / "worxboard-plate-left.dxf").write_text("plate")
    for folder, names in ORDER_FILES.items():
        for name in names:
            f = root / folder / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(f"{folder} {name}\n")


def members(path: Path) -> set[str]:
    with zipfile.ZipFile(path) as z:
        return set(z.namelist())


def test_assets_from_a_fake_tree(tmp_path):
    fake_tree(tmp_path)
    out = tmp_path / "dist"
    written = {p.name for p in release.assemble(tmp_path, out, VERSION)}
    uf2s = {f"{a}.uf2" for a in release.artifacts(tmp_path)}
    assert len(uf2s) == 6 and {"worxboard_left_central.uf2", "worxboard_right_peripheral.uf2"} <= uf2s
    assert written == {f"worxboard-{VERSION}-pcb-left.zip", f"worxboard-{VERSION}-pcb-right.zip",
                       f"worxboard-{VERSION}-order-left.zip", f"worxboard-{VERSION}-order-right.zip",
                       f"worxboard-{VERSION}-pcbway-pcba.zip", f"worxboard-{VERSION}-case-order.zip",
                       f"worxboard-{VERSION}-case-step.zip", f"worxboard-{VERSION}-case-stl.zip",
                       release.SUMS, *uf2s}
    for asset, names in ((f"worxboard-{VERSION}-order-left", PCB_ORDER), (f"worxboard-{VERSION}-case-order", CASE_ORDER)):
        assert members(out / f"{asset}.zip") == {f"{asset}/{n}" for n in (*names, "LICENSE-HARDWARE")}
    kit = f"worxboard-{VERSION}-pcbway-pcba"
    assert members(out / f"{kit}.zip") == {f"{kit}/{n}" for n in (
        "GUIDE.md", "LICENSE-HARDWARE", *(f"{side}/{f}" for side in release.SIDES for f in KIT_SIDE))}
    top = f"worxboard-{VERSION}-pcb-left/"
    assert members(out / f"worxboard-{VERSION}-pcb-left.zip") == {
        top + f for f in (*release.JLC_FILES, "worxboard-left.step", "edge.dxf", "LICENSE-HARDWARE")}
    top = f"worxboard-{VERSION}-case-step/"
    assert members(out / f"worxboard-{VERSION}-case-step.zip") == {
        top + f for f in ("worxboard_left_top.step", "worxboard_leg.step", "worxboard_left_fitcheck.dxf",
                          "worxboard-plate-left.dxf", "LICENSE-HARDWARE")}
    lines = (out / release.SUMS).read_text().splitlines()
    sums = {name: digest for digest, name in (line.split("  ") for line in lines)}
    assert set(sums) == written - {release.SUMS}
    notes = (out / release.NOTES).read_text()
    assert "pre-release" in notes and all(f"`{a}`" in notes for a in written)
    assert "Rev B has not been built" in notes and "Rev A" not in notes
    assert f"`worxboard-{VERSION}-pcbway-pcba.zip`" in notes.split("Assets:")[0], "notes name the PCBWay zip"


def test_assembly_is_reproducible(tmp_path):
    fake_tree(tmp_path)
    a, b = tmp_path / "a", tmp_path / "b"
    release.assemble(tmp_path, a, VERSION)
    release.assemble(tmp_path, b, VERSION)
    assert (a / release.SUMS).read_text() == (b / release.SUMS).read_text()


@pytest.mark.parametrize("gone", ["build/fw/artifacts/worxboard_right_peripheral.uf2",
                                  "build/left/jlc/pos.csv", "build/right/worxboard-right.step"])
def test_missing_input_fails(tmp_path, gone):
    fake_tree(tmp_path)
    (tmp_path / gone).unlink()
    with pytest.raises(SystemExit, match=re.escape(gone)):
        release.assemble(tmp_path, tmp_path / "dist", VERSION)


def test_order_package_without_pcbway_fails(tmp_path):
    fake_tree(tmp_path)
    shutil.rmtree(tmp_path / "pcb/production/right/pcbway")
    with pytest.raises(SystemExit, match=re.escape("order-right.zip: no pcbway/ files")):
        release.assemble(tmp_path, tmp_path / "dist", VERSION)


def test_pcbway_kit_without_a_centroid_fails(tmp_path):
    fake_tree(tmp_path)
    gone = "pcb/production/left/pcbway/centroid-panel.csv"
    (tmp_path / gone).unlink()
    with pytest.raises(SystemExit, match=re.escape(gone)):
        release.assemble(tmp_path, tmp_path / "dist", VERSION)


def test_kit_guide_points_into_the_zip_and_at_the_tag():
    text = ("[a](../pcb/production/left/gerbers.zip) [b](../pcb/production/) [c](deviations.md#revc) "
            "[d](../LICENSE-HARDWARE) [e](https://www.pcbway.com) [f](#step-by-step)")
    tag = f"{release.REPO_URL}/blob/{VERSION}"
    assert release.kit_guide(text, VERSION) == (
        f"[a](left/gerbers.zip) [b](./) [c]({tag}/docs/deviations.md#revc) "
        f"[d]({tag}/LICENSE-HARDWARE) [e](https://www.pcbway.com) [f](#step-by-step)")


def test_every_file_link_in_the_kit_leads_inside_it():
    kit = release.pcbway_kit(ROOT, VERSION)
    pages = {name: release.content(member).decode() for name, member in kit.items() if name.endswith(".md")}
    assert set(pages) == {"GUIDE.md", "left/pcbway/README.md", "right/pcbway/README.md"}
    for name, text in pages.items():
        links = release.LINK.findall(text)
        files = [t.split("#")[0] for t in links if not t.startswith(("https://", "http://", "#"))]
        targets = {posixpath.normpath(posixpath.join(posixpath.dirname(name), f)) for f in files}
        assert targets, f"{name} links no file of the zip"
        assert targets <= set(kit) | {"."}, f"{name} links files the zip does not have: {targets - set(kit)}"


def test_no_case_exports_fails(tmp_path):
    fake_tree(tmp_path)
    shutil.rmtree(tmp_path / "case/exports")
    with pytest.raises(SystemExit, match="case-stl.zip: no inputs"):
        release.assemble(tmp_path, tmp_path / "dist", VERSION)


def test_notes_take_the_changelog_section(tmp_path):
    fake_tree(tmp_path)
    (tmp_path / "CHANGELOG.md").write_text(
        "# Changelog\n\n## [Unreleased]\n\nnext\n\n## [9.9.9-revB] - 2030-01-01\n\nthis one\n")
    assert release.changelog_section(tmp_path, VERSION) == "this one"
    assert release.changelog_section(tmp_path, "v1.0.0") == "next"


REAL = release.plan(ROOT, VERSION)


@pytest.mark.skipif(bool(release.missing(REAL)), reason="build outputs missing (just all)")
def test_assets_from_the_real_build(tmp_path):
    out = tmp_path / "dist"
    release.assemble(ROOT, out, VERSION)
    for side in release.SIDES:
        with zipfile.ZipFile(out / f"worxboard-{VERSION}-pcb-{side}.zip") as z:
            top = f"worxboard-{VERSION}-pcb-{side}/"
            gerbers = zipfile.ZipFile(io.BytesIO(z.read(top + "gerbers.zip"))).namelist()
            assert any(n.endswith(".gtl") for n in gerbers) and any(n.endswith(".drl") for n in gerbers)
            assert any(n.endswith("EdgeCuts.gm1") for n in gerbers)
            pos = list(csv.reader(io.StringIO(z.read(top + "pos.csv").decode())))
            assert pos[0] == JLC_POS_HEADER and len(pos) > 1
            bom = list(csv.DictReader(io.StringIO(z.read(top + "bom.csv").decode())))
            assert bom and all(r["LCSC"].startswith("C") for r in bom)
            assert z.read(top + f"worxboard-{side}.step").startswith(STEP_MAGIC)
    for a in release.artifacts(ROOT):
        assert (out / f"{a}.uf2").read_bytes()[:4] == UF2_MAGIC
    with zipfile.ZipFile(out / f"worxboard-{VERSION}-case-step.zip") as z:
        steps = [n for n in z.namelist() if n.endswith(".step")]
        assert {"worxboard_left_top.step", "worxboard_right_bottom.step", "worxboard_leg.step"} <= \
            {Path(n).name for n in steps}
        assert all(z.read(n).startswith(STEP_MAGIC) for n in steps)
    with zipfile.ZipFile(out / f"worxboard-{VERSION}-case-stl.zip") as z:
        assert {"worxboard_left_top.stl", "worxboard_right_top.stl"} <= {Path(n).name for n in z.namelist()}


# ---- .github/workflows/release.yml ---------------------------------------------------------------

def test_release_workflow_runs_only_on_version_tags():
    text = WORKFLOW.read_text()
    on = re.search(r"^on:\n((?:[ \t]+.*\n)+)", text, re.M).group(1)
    assert re.fullmatch(r"\s*push:\n\s*tags:\s*\[\s*\"v\*\"\s*\]\s*", on), \
        f"release.yml must trigger on v* tags only:\n{on}"


def test_release_workflow_publishes_the_assembled_assets_as_a_prerelease():
    text = WORKFLOW.read_text()
    assert "tests/integration/release.py" in text and "pytest tests/integration" in text
    assert "gh release create" in text and "--prerelease" in text and "--verify-tag" in text
