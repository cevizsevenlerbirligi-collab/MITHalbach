from __future__ import annotations
from html.parser import HTMLParser
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(); self.ids=[]; self.links=[]; self.assets=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "id" in a:self.ids.append(a["id"])
        if tag=="a" and a.get("href","").startswith("#"):self.links.append(a["href"][1:])
        if tag=="script" and a.get("src","").startswith("/"):self.assets.append(a["src"])
        if tag=="link" and a.get("href","").startswith("/"):self.assets.append(a["href"])
class WebAssetTests(unittest.TestCase):
    def test_navigation_and_assets(self):
        page=(ROOT/"public/index.html").read_text()
        p=Parser();p.feed(page)
        self.assertEqual(sorted({x for x in p.ids if p.ids.count(x)>1}),[])
        self.assertTrue(p.links);self.assertTrue(set(p.links).issubset(p.ids))
        for asset in p.assets:self.assertTrue((ROOT/"public"/asset.lstrip("/")).is_file(),asset)
    def test_research_workspaces_preserved(self):
        page=(ROOT/"public/index.html").read_text(); app=(ROOT/"public/app.js").read_text()
        self.assertIn('postJson("/api/v1/field"',app);self.assertIn('postJson("/api/v1/halbach"',app)
        self.assertIn('id="field-lab"',page);self.assertIn('id="halbach-lab"',page)
    def test_webgl_and_canvas_fallback(self):
        page=(ROOT/"public/index.html").read_text(); scene=(ROOT/"public/three-scene.js").read_text()
        self.assertIn('id="wind-scene-webgl"',page);self.assertIn('id="wind-scene"',page)
        self.assertIn('type="module" src="/three-scene.js"',page)
        self.assertIn('getContext("webgl2"',scene);self.assertIn("new THREE.WebGLRenderer",scene)
        self.assertIn("clippingPlanes",scene)
    def test_modes(self):
        scene=(ROOT/"public/three-scene.js").read_text()
        for mode in ("assembly","xray","magnetic","exploded"):self.assertIn('"'+mode+'"',scene)
        self.assertIn("no computed field vectors",scene.lower())
if __name__=="__main__":unittest.main()
