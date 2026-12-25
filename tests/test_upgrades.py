"""Unit tests for the P1 script upgrades; standard library only."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "logo-design" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import svg_audit  # noqa: E402

SYM_A = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
    '<title>A</title><circle cx="128" cy="128" r="96" fill="#0F7C80"/></svg>'
)
SYM_RING = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
    '<title>Ring</title>'
    '<path fill="#161616" fill-rule="evenodd" '
    'd="M128 32 A96 96 0 1 1 127.9 32 Z M128 80 A48 48 0 1 0 128.1 80 Z"/></svg>'
)
SYM_DISTORT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" preserveAspectRatio="none">'
    '<title>Bad</title>'
    '<g transform="scale(1.2, 0.9)"><rect x="40" y="40" width="100" height="100" fill="#111"/></g>'
    '<rect x="60" y="60" width="40" height="40" transform="skewX(15)" fill="#111"/>'
    '<text><textPath href="#p">Hi</textPath></text></svg>'
)


def run_script(name, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / name), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )


class ScriptUpgradesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="logo-upg-")
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, name, content):
        p = self.dir / name
        p.write_text(content, encoding="utf-8")
        return p

    def test_svg_audit_distortions_and_ink_ratio(self):
        bad = self._write("bad.svg", SYM_DISTORT)
        info = svg_audit.audit(str(bad))
        codes = {f["code"] for f in info["findings"]}
        self.assertIn("aspect-none", codes)
        self.assertIn("non-uniform-scale", codes)
        self.assertIn("skew-transform", codes)
        self.assertIn("warped-text-path", codes)

        ring = self._write("ring.svg", SYM_RING)
        rinfo = svg_audit.audit(str(ring))
        self.assertIn("ink_fill_ratio", rinfo)
        # Solid ring bbox fills ~pi/4 * (1 - 0.25) ~= 0.589 of its bounding square.
        self.assertGreater(rinfo["ink_fill_ratio"], 0.45)
        self.assertLess(rinfo["ink_fill_ratio"], 0.72)

        solid = self._write(
            "solid.svg",
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
            '<rect x="32" y="32" width="192" height="192" fill="#111"/></svg>',
        )
        sinfo = svg_audit.audit(str(solid))
        self.assertAlmostEqual(sinfo["ink_fill_ratio"], 1.0, places=2)

    def test_svg_audit_noun_spec_checks(self):
        a = self._write("a.svg", SYM_A)
        b = self._write("b.svg", SYM_RING)
        c = self._write("c.svg", SYM_A)
        spec = self._write(
            "nouns.json",
            json.dumps({
                "approved": ["tree", "shield", "arch"],
                "banned": ["star"],
                "concepts": {
                    "a.svg": ["tree", "shield"],
                    "b.svg": ["shield", "tree"],  # duplicate unordered pair
                    "c.svg": ["star"],            # banned + single-noun + unlisted
                },
            }),
        )
        out = run_script("svg_audit.py", str(a), str(b), str(c), "--noun-spec", str(spec), "--json")
        data = {item["file"]: item for item in json.loads(out.stdout)}
        b_codes = {f["code"] for f in data["b.svg"]["findings"]}
        c_codes = {f["code"] for f in data["c.svg"]["findings"]}
        self.assertIn("duplicate-noun-pair", b_codes)
        self.assertIn("banned-noun", c_codes)
        self.assertIn("single-noun", c_codes)
        self.assertIn("unlisted-noun", c_codes)

    def test_concept_sheet_round1_flags(self):
        files = [self._write(f"c{i}.svg", SYM_A if i % 2 == 0 else SYM_RING) for i in range(6)]
        out_png = self.dir / "round1.png"
        run_script(
            "concept_sheet.py",
            *[str(p) for p in files],
            "--names", *[f"Mark {i}" for i in range(1, 7)],
            "--noun-tags", *[f"noun{i} + arch" for i in range(1, 7)],
            "--notes", *[f"Short idea {i}" for i in range(1, 7)],
            "--recommend", "2",
            "--strict-bw",
            "--reversed-grid",
            "--grid-mode",
            "--blind",
            "--numeric",
            "-o", str(out_png),
        )
        svg_path = self.dir / "round1.svg"
        self.assertTrue(svg_path.exists())
        text = svg_path.read_text(encoding="utf-8")
        # Must parse as valid XML with no duplicate errors, hide recommendation when --blind, and show reversed grid.
        ET.fromstring(text)
        self.assertNotIn("RECOMMENDED", text)
        self.assertIn("WHITE ON BLACK (REVERSED)", text)
        self.assertIn("BLACK ON WHITE", text)
        self.assertIn("noun1 + arch", text)
        self.assertIn("#000000", text)
        self.assertIn("#ffffff", text)

    def test_preview_sheet_72px_and_sponsor_wall(self):
        sym = self._write("sym.svg", SYM_RING)
        out_html = self.dir / "preview.html"
        run_script("preview_sheet.py", str(sym), "--sponsor-wall", "-o", str(out_html))
        doc = out_html.read_text(encoding="utf-8")
        self.assertIn("72 px avatar crop (mobile/social)", doc)
        self.assertIn("16-logo 1-colour sponsor wall", doc)
        self.assertEqual(doc.count("class='sw-cell"), 16)

    def test_presentation_board_hat_test_noun_tags_blind(self):
        sym = self._write("sym.svg", SYM_RING)
        spec = self._write(
            "spec.json",
            json.dumps({
                "brand": "Northpine",
                "tagline": "Built to last",
                "brief": "Test brief.",
                "adjectives": ["calm", "sturdy"],
                "industry": "services",
                "mockups": ["hat", "business-card", "website", "social", "signage", "app-icon"],
                "brand_color": "#0F7C80",
                "greyscale": False,
                "blind": True,
                "hat_test": True,
                "concepts": [
                    {
                        "name": "Arch Ring",
                        "symbol": str(sym),
                        "noun_tags": ["ring", "arch"],
                        "idea": "A balanced ring arch.",
                        "rationale": ["Works at 16 px"],
                    },
                    {
                        "name": "Twin Ring",
                        "symbol": str(sym),
                        "noun_tags": ["ring", "join"],
                        "idea": "Two balanced rings.",
                        "rationale": ["Strong silhouette"],
                    },
                ],
                "recommendation": "Hidden in blind mode.",
            }),
        )
        out_html = self.dir / "board.html"
        run_script("presentation_board.py", str(spec), "-o", str(out_html))
        doc = out_html.read_text(encoding="utf-8")
        self.assertIn("Embroidered hat", doc)
        self.assertIn("The hat test", doc)
        self.assertIn("<span>ring</span><span>arch</span>", doc)
        self.assertNotIn("Our recommendation", doc)
        # Ensure cap gradient IDs are unique across multiple rendered caps.
        import re
        ids = re.findall(r'id="(hat-shade-\d+)"', doc)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 3)

    def test_extract_dna_circle_and_angular(self):
        ring = self._write("ring.svg", SYM_RING)
        out = run_script("extract_dna.py", str(ring), "--json")
        dna = json.loads(out.stdout)
        self.assertEqual(dna["shape_family"], "circular")
        self.assertAlmostEqual(dna["bitmap"]["symmetry_mirror_x"], 1.0, places=2)
        self.assertEqual(dna["system_rules"]["pattern"]["grid"], "concentric / radial")

        # Circle encoded with cubic Beziers should also classify as circular.
        bz = self._write(
            "bz.svg",
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
            '<path fill="#111" d="M128 32 C181 32 224 75 224 128 C224 181 181 224 128 224 '
            'C75 224 32 181 32 128 C32 75 75 32 128 32 Z"/></svg>',
        )
        bzd = json.loads(run_script("extract_dna.py", str(bz), "--json").stdout)
        self.assertEqual(bzd["shape_family"], "circular")
        self.assertTrue(bzd["circular_bezier_inferred"])

    def test_similarity_check_self_and_mirror(self):
        a = self._write(
            "tri_l.svg",
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
            '<polygon points="32,32 224,128 32,224" fill="#111"/></svg>',
        )
        b = self._write(
            "tri_r.svg",
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
            '<polygon points="224,32 32,128 224,224" fill="#111"/></svg>',
        )
        c = self._write("circle.svg", SYM_A)
        out = run_script("similarity_check.py", str(a), str(b), str(c), "--self-only", "--include-mirror", "--json")
        pairs = json.loads(out.stdout)["pairs"]
        top = pairs[0]
        self.assertEqual({top["a"], top["b"]}, {"tri_l.svg", "tri_r.svg"})
        self.assertEqual(top["orientation"], "mirror")
        self.assertGreater(top["score"], 0.90)

    def test_noun_matrix_cross_category_and_emit_spec(self):
        spec_in = self._write(
            "brief_nouns.json",
            json.dumps({
                "brand": "Harbor",
                "categories": {"Sea": ["anchor", "wave", "buoy"], "Shelter": ["arch", "roof", "nest"]},
                "banned": ["shield"],
            }),
        )
        emitted = self.dir / "round1_nouns.json"
        out = run_script("noun_matrix.py", "--spec", str(spec_in), "--count", "6", "--emit-noun-spec", str(emitted), "--json")
        data = json.loads(out.stdout)
        self.assertEqual(len(data["concepts"]), 6)
        self.assertTrue(all(c["cross_category"] for c in data["concepts"]))
        self.assertTrue(emitted.exists())
        # Confirm emitted JSON plugs directly into svg_audit.py --noun-spec
        files = [self._write(c["file"], SYM_A) for c in data["concepts"]]
        audit_out = run_script("svg_audit.py", *[str(f) for f in files], "--noun-spec", str(emitted), "--json")
        audited = json.loads(audit_out.stdout)
        self.assertEqual(len(audited), 6)
        dup_hits = [f for item in audited for f in item["findings"] if f["code"] == "duplicate-noun-pair"]
        self.assertEqual(dup_hits, [])


if __name__ == "__main__":
    unittest.main()
