from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"


class AssetParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.links: list[str] = []
        self.assets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if attributes.get("id"):
            self.ids.append(attributes["id"])
        href = attributes.get("href", "") or ""
        if tag == "a" and href.startswith("#"):
            self.links.append(href[1:])
        if tag == "script":
            src = attributes.get("src", "") or ""
            if src.startswith("/"):
                self.assets.append(src)
        if tag == "link" and (attributes.get("rel") or "").lower() in {"stylesheet", "icon", "preload"}:
            if href.startswith("/"):
                self.assets.append(href)


class WebAssetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.page = (PUBLIC / "index.html").read_text(encoding="utf-8")
        self.parser = AssetParser()
        self.parser.feed(self.page)

    def test_navigation_and_every_referenced_local_asset(self) -> None:
        duplicates = sorted({item for item in self.parser.ids if self.parser.ids.count(item) > 1})
        self.assertEqual(duplicates, [], "HTML IDs must be unique")
        self.assertTrue(self.parser.links, "homepage must expose in-page navigation")
        self.assertTrue(set(self.parser.links).issubset(self.parser.ids), "every in-page link must resolve")
        self.assertIn("/laboratory-suite.js", self.parser.assets)
        self.assertIn("/laboratory-suite.css", self.parser.assets)
        for asset in self.parser.assets:
            with self.subTest(asset=asset):
                self.assertTrue((PUBLIC / asset.lstrip("/")).is_file(), f"missing local asset: {asset}")

        css_assets = [PUBLIC / "styles.css", PUBLIC / "laboratory-suite.css"]
        for stylesheet in css_assets:
            self.assertTrue(stylesheet.is_file(), f"missing stylesheet: {stylesheet.name}")
            css = stylesheet.read_text(encoding="utf-8")
            for url in re.findall(r"url\((?:['\"]?)(.*?)(?:['\"]?)\)", css):
                url = url.strip()
                if not url or url.startswith(("data:", "http:", "https:", "#")):
                    continue
                self.assertTrue((stylesheet.parent / url).resolve().is_file(), f"{stylesheet.name} references missing {url}")

    def test_research_and_subsystem_workspaces_are_preserved(self) -> None:
        app = (PUBLIC / "app.js").read_text(encoding="utf-8")
        self.assertIn('postJson("/api/v1/field"', app)
        self.assertIn('postJson("/api/v1/halbach"', app)
        for section in (
            "field-lab", "halbach-lab", "magnetic-gear-lab", "fluid-lab",
            "mechanical-thermal-lab", "materials-lab", "electrical-control-lab",
            "system-integration-lab", "calculation-trace-lab", "research-workspace",
        ):
            with self.subTest(section=section):
                self.assertIn(f'id="{section}"', self.page)

    def test_formula_workspace_has_real_input_handlers_and_scope_disclosures(self) -> None:
        suite = (PUBLIC / "laboratory-suite.js").read_text(encoding="utf-8")
        for token in (
            'bindEquation("wind-power-form"', 'bindEquation("mechanical-power-form"',
            'bindEquation("electrical-power-form"', 'bindEquation("cmg-kinematics-form"',
            "Number.isFinite(value)", "P_wind", "P_mech", "P_DC", "Ideal kinematic relation only",
        ):
            with self.subTest(token=token):
                self.assertIn(token, suite)
        self.assertIn("not a BEM solution", self.page)
        self.assertIn("not a CFD result", self.page)

    def test_webgl_and_canvas_fallback_contract(self) -> None:
        scene = (PUBLIC / "three-scene.js").read_text(encoding="utf-8")
        self.assertIn('id="wind-scene-webgl"', self.page)
        self.assertIn('id="wind-scene"', self.page)
        self.assertIn('type="module" src="/three-scene.js"', self.page)
        self.assertIn('getContext("webgl2"', scene)
        self.assertIn("new THREE.WebGLRenderer", scene)
        self.assertIn("clippingPlanes", scene)
        for mode in ("assembly", "xray", "magnetic", "exploded"):
            with self.subTest(mode=mode):
                self.assertIn('"' + mode + '"', scene)
        self.assertIn("no computed field vectors", scene.lower())

    def test_responsive_rules_exist_for_laboratory_modules(self) -> None:
        css = (PUBLIC / "laboratory-suite.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"@media\s*\(max-width:\s*980px\)")
        self.assertRegex(css, r"@media\s*\(max-width:\s*760px\)")
        self.assertRegex(css, r"@media\s*\(max-width:\s*420px\)")


if __name__ == "__main__":
    unittest.main()
