from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "rate_scan.py"
EVALS = ROOT / "evals"


def load_module():
    spec = importlib.util.spec_from_file_location("aigc_dual_rate_scan", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


rs = load_module()


class ProxyScoreTests(unittest.TestCase):
    def test_chinese_proxy_drops_and_guards_pass(self):
        before = (EVALS / "sample_zh_before.txt").read_text(encoding="utf-8")
        after = (EVALS / "sample_zh_after.txt").read_text(encoding="utf-8")
        b = rs.score_text(before)
        a = rs.score_text(after)
        g = rs.guard_texts(before, after)
        self.assertEqual(b["lang"], "zh")
        self.assertGreater(b["score"], a["score"] + 15, msg=f"{b['score']} vs {a['score']}")
        self.assertLess(a["score"], 35)
        self.assertTrue(g["ok"], msg=g["failures"])
        # Deterministic: same input, same score.
        self.assertEqual(b["score"], rs.score_text(before)["score"])

    def test_english_proxy_drops_and_guards_pass(self):
        before = (EVALS / "sample_en_before.txt").read_text(encoding="utf-8")
        after = (EVALS / "sample_en_after.txt").read_text(encoding="utf-8")
        b = rs.score_text(before)
        a = rs.score_text(after)
        g = rs.guard_texts(before, after)
        self.assertEqual(b["lang"], "en")
        self.assertGreater(b["score"], a["score"] + 25, msg=f"{b['score']} vs {a['score']}")
        self.assertLess(a["score"], 30)
        self.assertTrue(g["ok"], msg=g["failures"])

    def test_lower_is_better_with_negative_example(self):
        # A terse, varied, non-template passage should not be punished for short sentences.
        sample = "The pump failed after 14 hours. We replaced the seal, restarted it, and waited. Nothing leaked overnight."
        res = rs.score_text(sample, "en")
        self.assertLess(res["score"], 25)

    def test_short_text_marked_low_confidence(self):
        res = rs.score_text("这是一个很短的测试段落。", "zh")
        self.assertEqual(res["confidence"], "低")

    def test_defensive_hedging_and_scatter_are_flagged_and_reduced(self):
        before = (
            "该结果可能在一定程度上提示二者存在关联，但仍需进一步研究，且不排除其他因素的影响。"
            "此外，样本量较少，可能影响结果的稳定性。同时，未来研究还应扩大样本。以上分析仅供参考。"
        )
        after = "在本样本中，二者存在关联；这一关联可能受样本量影响，需在更大样本中检验。"
        b = rs.score_text(before, "zh")
        a = rs.score_text(after, "zh")
        self.assertGreaterEqual(b["focus"]["defensive_stack_sentences"], 1, b["focus"])
        self.assertGreaterEqual(b["focus"]["boilerplate_total"], 2, b["focus"])
        self.assertGreater(b["focus"]["additive_density_per_1000"], 8.0, b["focus"])
        self.assertGreaterEqual(len(b["focus"]["advisories"]), 2, b["focus"])
        self.assertEqual(a["focus"]["defensive_stack_sentences"], 0, a["focus"])
        self.assertEqual(a["focus"]["boilerplate_total"], 0, a["focus"])
        self.assertLess(a["focus"]["additive_density_per_1000"], 8.0, a["focus"])

    def test_english_stacked_hedges_are_flagged(self):
        before = "The findings may potentially suggest that the intervention could possibly improve outcomes."
        after = "The intervention improved outcomes in this sample; the design cannot establish causality."
        b = rs.score_text(before, "en")
        a = rs.score_text(after, "en")
        self.assertGreaterEqual(b["focus"]["defensive_stack_sentences"], 1, b["focus"])
        self.assertEqual(a["focus"]["defensive_stack_sentences"], 0, a["focus"])


class GuardTests(unittest.TestCase):
    def test_docx_text_is_extracted_without_third_party_packages(self):
        xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body>"
            "<w:p><w:r><w:t>第一段：样本量 128 例。</w:t></w:r></w:p>"
            "<w:p><w:r><w:t>第二段：结果见 Table 2。</w:t></w:r></w:p>"
            "</w:body></w:document>"
        )
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "demo.docx"
            with zipfile.ZipFile(path, "w") as zf:
                zf.writestr("word/document.xml", xml)
            self.assertEqual(
                rs.read_text_file(path),
                "第一段：样本量 128 例。\n第二段：结果见 Table 2。",
            )

    def test_missing_numbers_citations_and_protected_term_fail(self):
        before = (EVALS / "guard_demo_before.txt").read_text(encoding="utf-8")
        bad = (EVALS / "guard_demo_bad.txt").read_text(encoding="utf-8")
        g = rs.guard_texts(before, bad, ["NF-κB"])
        self.assertFalse(g["ok"])
        text = "\n".join(g["failures"])
        self.assertIn("丢失数字", text)
        self.assertIn("128", text)
        self.assertIn("丢失引文", text)
        self.assertIn("[1]", text)

    def test_added_number_fails(self):
        before = "共纳入 12 例患者，平均年龄 45 岁。"
        after = "共纳入 12 例患者，平均年龄 45 岁，有效率为 98%。"
        g = rs.guard_texts(before, after)
        self.assertFalse(g["ok"])
        self.assertTrue(any("新增数字" in f and "98%" in f for f in g["failures"]), g["failures"])

    def test_missing_quote_fails_but_added_quote_only_warns(self):
        before = '作者写道：“持续观察是必要的。”'
        after = "作者指出持续观察很有必要。"
        g = rs.guard_texts(before, after, ["持续观察"])
        self.assertFalse(g["ok"])
        self.assertTrue(any("丢失引语" in f for f in g["failures"]), g["failures"])
        g2 = rs.guard_texts("采用持续观察的设计。", '采用“持续观察”的设计。')
        self.assertTrue(g2["ok"], g2["failures"])
        self.assertTrue(any("新增引语" in w for w in g2["warnings"]), g2["warnings"])

    def test_protected_term_missing_fails(self):
        before = "NF-κB 通路参与炎症反应，TNF-α 水平升高。"
        after = "NF-kB 通路参与炎症反应，TNF-α 水平升高。"
        g = rs.guard_texts(before, after, ["NF-κB"])
        self.assertFalse(g["ok"])
        self.assertTrue(any("受保护术语" in f and "NF-κB" in f for f in g["failures"]), g["failures"])

    def test_language_switch_fails(self):
        before = "本研究采用回顾性队列设计，纳入接受手术治疗的成年患者，并比较两组的术后恢复情况。"
        after = "This retrospective cohort study enrolled adult patients who underwent surgery and compared postoperative recovery between two groups."
        g = rs.guard_texts(before, after)
        self.assertFalse(g["ok"])
        self.assertTrue(any("语言发生变化" in f for f in g["failures"]), g["failures"])

    def test_acronym_count_drop_is_warning_not_hard_fail(self):
        before = "AI was used. AI was evaluated. The AI system was compared."
        after = "We evaluated the system and compared it with the baseline."
        g = rs.guard_texts(before, after)
        self.assertTrue(g["ok"], g["failures"])
        self.assertTrue(any("缩写/术语出现次数减少" in w for w in g["warnings"]), g["warnings"])


class CliTests(unittest.TestCase):
    def _run(self, *args: str) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )

    def test_cli_outputs_markdown_json_and_html(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            p = self._run(
                str(EVALS / "sample_en_before.txt"),
                "--after",
                str(EVALS / "sample_en_after.txt"),
                "--out-json",
                str(d / "metrics.json"),
                "--out-md",
                str(d / "report.md"),
                "--out-html",
                str(d / "report.html"),
            )
            self.assertEqual(p.returncode, 0, msg=p.stderr)
            self.assertIn("AI 率看板", p.stdout)
            self.assertIn("本地代理", p.stdout)
            self.assertIn("↓", p.stdout)
            self.assertIn("聚焦 / 反防御自检", p.stdout)
            data = json.loads((d / "metrics.json").read_text(encoding="utf-8"))
            self.assertIn("comparison", data)
            self.assertGreater(data["comparison"]["drop_points"], 25)
            self.assertTrue(data["guard"]["ok"])
            self.assertIn("focus", data["before"])
            self.assertIn("focus", data["after"])
            self.assertIn("<table", (d / "report.html").read_text(encoding="utf-8"))
            self.assertIn("AI 率下降看板", (d / "report.html").read_text(encoding="utf-8"))
            self.assertIn("聚焦 / 反防御自检", (d / "report.html").read_text(encoding="utf-8"))
            self.assertIn("AI 率看板", (d / "report.md").read_text(encoding="utf-8"))

    def test_cli_returns_two_when_guard_fails(self):
        p = self._run(
            str(EVALS / "guard_demo_before.txt"),
            "--after",
            str(EVALS / "guard_demo_bad.txt"),
            "--protect",
            "NF-κB",
        )
        self.assertEqual(p.returncode, 2, msg=p.stderr)
        self.assertIn("未通过", p.stdout)

    def test_cli_records_user_supplied_official_metrics(self):
        p = self._run(
            str(EVALS / "sample_zh_before.txt"),
            "--after",
            str(EVALS / "sample_zh_after.txt"),
            "--official-before",
            "31",
            "--official-after",
            "8",
            "--detector",
            "知网",
        )
        self.assertEqual(p.returncode, 0, msg=p.stderr)
        self.assertIn("平台复测（知网，用户提供）：31.0% → 8.0%", p.stdout)

    def test_cli_baseline_only_has_no_after(self):
        p = self._run(str(EVALS / "sample_zh_before.txt"))
        self.assertEqual(p.returncode, 0, msg=p.stderr)
        self.assertIn("基线", p.stdout)
        self.assertNotIn("平台复测", p.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
