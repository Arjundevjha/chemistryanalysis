#!/usr/bin/env python3
"""Comprehensive automated verification & regression test suite for H2 Chemistry (9729 / 9476) Archive."""
import json
import math
import re
import statistics
import sys
import unittest
from pathlib import Path

BASE = Path("/Users/abc/Desktop/Study & School/H2_Chemistry")
PAPERS_DIR = BASE / "papers"
ANALYTICS_PATH = BASE / "web" / "src" / "data" / "analytics.json"
STRATEGIES_PATH = BASE / "web" / "src" / "data" / "strategies.json"
MANIFEST_PATH = PAPERS_DIR / "manifest.json"
HTML_PATH = BASE / "web" / ".next" / "server" / "app" / "index.html"

sys.path.insert(0, str(BASE / "scripts"))
import analyze_strategies as astg  # noqa: E402

EXPECTED_JCS = {
    "ACJC", "ASRJC", "CJC", "DHS", "EJC", "HCI", "JPJC", "MI", "NJC",
    "NYJC", "RI", "RVHS", "SAJC", "TJC", "TMJC", "VJC", "YIJC",
}


class TestH2ChemistryArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(ANALYTICS_PATH.read_text(encoding="utf-8"))
        cls.strats = json.loads(STRATEGIES_PATH.read_text(encoding="utf-8"))
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    def test_manifest_zero_errors(self):
        errs = [m for m in self.manifest if m.get("status") != "ok"]
        self.assertEqual(len(errs), 0, f"Download errors found: {errs[:5]}")
        self.assertGreaterEqual(len(self.manifest), 450)

    def test_official_syllabuses_present_and_parsed(self):
        syl_dir = BASE / "syllabus"
        self.assertTrue((syl_dir / "9476_y26_sy.pdf").is_file())
        self.assertTrue((syl_dir / "9729_y26_sy.pdf").is_file())
        ref = json.loads((syl_dir / "syllabus_reference.json").read_text(encoding="utf-8"))
        self.assertIn("9476", ref)
        self.assertIn("9729", ref)

    def test_all_18_institutions_present_and_populated(self):
        self.assertEqual(len(self.data["school_order"]), 18)
        self.assertEqual(self.data["school_order"][0], "A-Level")
        self.assertEqual(set(self.data["schools"].keys()), EXPECTED_JCS | {"A-Level"})
        for sc in self.data["school_order"]:
            sobj = self.data["schools"][sc]
            self.assertGreater(sobj["total_questions"], 0, f"{sc} has 0 questions")
            for pcode in ("P1", "P2", "P3"):
                pobj = sobj["papers"][pcode]
                self.assertGreater(pobj["question_count"], 0, f"{sc} {pcode} has 0 questions")
                self.assertAlmostEqual(sum(pobj["topic_pcts"].values()), 100.0, delta=0.6)
                self.assertAlmostEqual(sum(pobj["theme_pcts"].values()), 100.0, delta=0.6)

    def test_three_paper_structure(self):
        self.assertEqual(sorted(self.data["closeness_by_paper"].keys()), ["P1", "P2", "P3"])
        for sc, sobj in self.data["schools"].items():
            self.assertEqual(sorted(sobj["papers"].keys()), ["P1", "P2", "P3"])

    def test_topics_and_themes_valid(self):
        self.assertEqual(len(self.data["topics"]), 20)
        self.assertEqual(len(self.data["themes"]), 5)
        theme_ids = {th["id"] for th in self.data["themes"]}
        for t in self.data["topics"]:
            self.assertIn(t["theme"], theme_ids)

    def test_alevel_difficulty_anchored_and_jc_calibrated(self):
        for pcode in ("P1", "P2", "P3"):
            al = self.data["schools"]["A-Level"]["papers"][pcode]
            self.assertEqual(al["years_covered"], [2021, 2022, 2023, 2024, 2025])
            diff = al["difficulty"]["mean"]
            self.assertIsNotNone(diff)
            self.assertAlmostEqual(diff, 50.0, delta=0.5, msg=f"A-Level {pcode} diff={diff}")
            jc_diffs = [
                self.data["schools"][sc]["papers"][pcode]["difficulty"]["mean"]
                for sc in EXPECTED_JCS
            ]
            jc_mean = statistics.mean(jc_diffs)
            self.assertTrue(
                48.0 <= jc_mean <= 65.0,
                f"{pcode} JC mean difficulty out of calibrated band [48, 65]: {jc_mean:.1f}",
            )

    def test_closeness_matrices_symmetric_and_bounded(self):
        for pcode in ("P1", "P2", "P3"):
            bundle = self.data["closeness_by_paper"][pcode]
            mat = bundle["matrix"]
            n = len(bundle["schools"])
            self.assertEqual(n, 18)
            self.assertEqual(len(mat), n)
            for i in range(n):
                self.assertEqual(mat[i][i], 100.0)
                for j in range(n):
                    self.assertEqual(mat[i][j], mat[j][i])
                    self.assertGreaterEqual(mat[i][j], 0.0)
                    self.assertLessEqual(mat[i][j], 100.0)
            for pt in bundle["mds_points"]:
                self.assertFalse(math.isnan(pt["x"]))
                self.assertFalse(math.isnan(pt["y"]))
                self.assertEqual(len(pt["nearest_peers"]), 3)

    def test_no_single_or_two_theme_p1_collapse_any_year(self):
        for sc, sobj in self.data["schools"].items():
            p1 = sobj["papers"]["P1"]
            for yr, yd in p1["by_year"].items():
                nonzero_themes = sum(1 for v in yd["themes"].values() if v > 0)
                self.assertGreaterEqual(
                    nonzero_themes,
                    3,
                    f"{sc} P1 {yr} collapsed to {nonzero_themes} themes: {yd['themes']}",
                )

    def test_question_count_exact_sync_with_strategies(self):
        self.assertEqual(
            self.strats["meta"]["total_questions_scanned"],
            self.data["meta"]["total_questions"],
            "strategies.json total_questions_scanned must exactly match analytics.json total_questions",
        )

    def test_no_boilerplate_leakage_in_samples(self):
        banned = [
            "this document consists of",
            "do not write in this",
            "periodic table of elements",
            "important values, constants and standards",
            "characteristic infra-red absorption",
        ]
        for sc, sobj in self.data["schools"].items():
            for pcode in ("P1", "P2", "P3"):
                for s in sobj["papers"][pcode]["samples"]:
                    low = s["snippet"].lower()
                    for b in banned:
                        self.assertNotIn(b, low, f"Boilerplate '{b}' leaked into {sc} {pcode} {s['year']}")

    def test_strategies_playbook_deep_integrity(self):
        self.assertEqual(self.strats["meta"]["total_strategies"], 16)
        self.assertEqual(self.strats["meta"]["total_examples"], 32)
        self.assertEqual(len(self.strats["pillars"]), 4)
        self.assertGreaterEqual(self.strats["meta"]["direct_match_pct"], 85.0)

        ui_tag_re = re.compile(r"\[[BMAC]\d(?:[\s,/]+[BMAC]\d)*\]")
        seen_ex = set()
        seen_diag = set()
        for st in self.strats["strategies"]:
            sid = st["id"]
            self.assertEqual(len(st["examples"]), 2, f"{sid} should have 2 examples")
            stats = st["stats"]
            self.assertGreater(stats["appearance_count"], 0, f"{sid} has 0 empirical appearances")
            bp = stats["by_paper"]
            self.assertEqual(bp["P1"] + bp["P2"] + bp["P3"], stats["appearance_count"])
            for pc in ("P1", "P2", "P3"):
                if pc not in st["papers"]:
                    self.assertEqual(bp[pc], 0, f"{sid} leaked {bp[pc]} matches into undeclared paper {pc}")
            bs = stats["by_source"]
            self.assertEqual(bs["alevel"] + bs["jc"], stats["appearance_count"])
            if sid != "S16":  # S16 Polymers is a new 2026 Syllabus 9476 topic
                self.assertGreater(bs["alevel"], 0, f"{sid} has 0 A-Level appearances")
            for ex in st["examples"]:
                key = (ex["school"], ex["year"], ex["paper"], ex["question_num"])
                self.assertNotIn(key, seen_ex, f"Duplicate example {key}")
                seen_ex.add(key)
                if ex.get("diagram_id"):
                    self.assertNotIn(ex["diagram_id"], seen_diag)
                    seen_diag.add(ex["diagram_id"])
                self.assertTrue((PAPERS_DIR / ex["qp_file"]).is_file(), f"{ex['id']} missing qp_file={ex['qp_file']}")
                self.assertTrue((PAPERS_DIR / ex["ans_file"]).is_file(), f"{ex['id']} missing ans_file={ex['ans_file']}")
                self.assertGreater(len(ex["question"]), 20)
                self.assertGreater(len(ex["solution_steps"]), 0)
                self.assertIn(ex["paper"], ("P1", "P2", "P3"))
                if ex["paper"] != "P1":
                    tags = ui_tag_re.findall(" ".join(ex["solution_steps"]))
                    tag_sum = sum(int(d) for t in tags for d in re.findall(r"[BMAC](\d)", t))
                    self.assertEqual(tag_sum, ex["marks"], f"{ex['id']} tag sum {tag_sum} != {ex['marks']}")
                _, actives, is_fb = astg.classify_question_strategies(
                    ex["question"] + "\n" + " ".join(ex["solution_steps"]),
                    paper=ex["paper"],
                )
                self.assertFalse(is_fb, f"{ex['id']} fell back to default")
                self.assertIn(sid, actives, f"{ex['id']} failed self-classification (got {actives})")

    def test_prerendered_nextjs_html_complete_and_clean(self):
        self.assertTrue(HTML_PATH.is_file(), "Missing prerendered Next.js index.html")
        html = HTML_PATH.read_text(encoding="utf-8")
        self.assertNotIn("NaN", html)
        for pcode in ("Paper 1", "Paper 2", "Paper 3"):
            self.assertIn(f"{pcode} Closeness Analytics", html)
        for sc in sorted(EXPECTED_JCS | {"A-Level"}):
            self.assertIn(f'id="school-{sc}"', html)
        meth_pos = html.find('id="methodology"')
        strat_pos = html.find('id="strategies"')
        footer_pos = html.find("<footer")
        self.assertTrue(0 < meth_pos < strat_pos < footer_pos)
        for st in self.strats["strategies"]:
            self.assertIn(f'id="strategy-{st["id"]}"', html)
            for ex in st["examples"]:
                if ex.get("diagram_id"):
                    self.assertIn(f'data-diagram-id="{ex["diagram_id"]}"', html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
