from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PublicPageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.fragment_links = []
        self.local_assets = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if "id" in attributes:
            self.ids.append(attributes["id"])
        if tag == "a" and attributes.get("href", "").startswith("#"):
            self.fragment_links.append(attributes["href"][1:])
        if tag == "script" and attributes.get("src", "").startswith("/"):
            self.local_assets.append(attributes["src"])
        if tag == "link" and attributes.get("href", "").startswith("/"):
            self.local_assets.append(attributes["href"])


class PublicWebAssetTests(unittest.TestCase):
    def test_navigation_targets_and_local_assets_exist(self):
        page = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
        parser = PublicPageParser()
        parser.feed(page)

        duplicates = sorted({item for item in parser.ids if parser.ids.count(item) > 1})
        self.assertEqual(duplicates, [])
        self.assertTrue(parser.fragment_links)
        self.assertTrue(set(parser.fragment_links).issubset(parser.ids))
        for asset in parser.local_assets:
            self.assertTrue((ROOT / "public" / asset.lstrip("/")).is_file(), asset)

    def test_local_dashboard_exposes_cmg_3d_geometry_and_ideal_kinematics_contracts(self):
        page = (ROOT / "src" / "mithalbach" / "dashboard.html").read_text(encoding="utf-8")
        parser = PublicPageParser()
        parser.feed(page)
        duplicates = sorted({item for item in parser.ids if parser.ids.count(item) > 1})
        self.assertEqual(duplicates, [])
        for element_id in (
            "cmgScene", "cmgComponentInfo", "cmgAssemblyFacts",
            "cmgInnerSpeedRpm", "cmgModSpeedRpm", "cmgDuration",
            "generateCmgTrajectory", "playCmgTrajectory", "cmgTimeScrub", "cmgSection", "cmgTransparent",
        ):
            self.assertIn(element_id, parser.ids)
        self.assertIn('data-view="cmg3d"', page)
        self.assertIn("/api/v1/cmg/assembly?", page)
        self.assertIn("/api/v1/cmg/operating-state?", page)
        self.assertIn("IDEAL_KINEMATIC_TRAJECTORY_NOT_FIELD_COUPLED_DYNAMIC", page)
        self.assertIn("demonstration defaults only", page)

    def test_page_exposes_only_implemented_calculation_routes(self):
        script = (ROOT / "public" / "app.js").read_text(encoding="utf-8")
        self.assertIn('postJson("/api/v1/field"', script)
        self.assertIn('postJson("/api/v1/halbach"', script)
        self.assertIn("No demonstration values are preloaded", (ROOT / "public" / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
