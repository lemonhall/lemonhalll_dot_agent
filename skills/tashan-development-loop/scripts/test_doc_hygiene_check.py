#!/usr/bin/env python3
"""Tests for doc_hygiene_check.py — run: python scripts/test_doc_hygiene_check.py"""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import doc_hygiene_check as check


def make_repo(root: Path, *, prd: str, plan: str, ecn: str | None = None) -> None:
    (root / "docs" / "prd").mkdir(parents=True)
    (root / "docs" / "plan").mkdir(parents=True)
    (root / "docs" / "prd" / "PRD-0001-demo.md").write_text(prd, encoding="utf-8")
    (root / "docs" / "plan" / "v1-demo.md").write_text(plan, encoding="utf-8")
    if ecn is not None:
        (root / "docs" / "ecn").mkdir(parents=True)
        (root / "docs" / "ecn" / "ECN-0001-demo.md").write_text(ecn, encoding="utf-8")


def run(root: Path, *extra: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = check.main(["--root", str(root), *extra])
    return code, out.getvalue()


class DocHygieneCheckTest(unittest.TestCase):
    def test_clean_project_with_canonical_req_and_ecn(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(
                root,
                prd="# PRD\n\nREQ-0001-001 登录\n\n[已由 ECN-0001 变更]\n\n[plan](../plan/v1-demo.md)\n",
                plan="# Plan\n\nPRD Trace: REQ-0001-001\n\nECN-0001 记录\n",
                ecn="# ECN-0001\n\n变更原因：示例\n",
            )
            code, out = run(root)
            self.assertEqual(code, 0, out)
            self.assertIn("OK: no doc hygiene issues found.", out)

    def test_canonical_req_id_is_recognized(self) -> None:
        """REQ-0001-001 must be extracted (the old short regex missed it)."""
        self.assertEqual(check._collect_req_ids("REQ-0001-001 REQ-001"), {"REQ-0001-001", "REQ-001"})

    def test_unreferenced_req_and_missing_trace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(
                root,
                prd="# PRD\n\nREQ-0001-001 登录\n",
                plan="# Plan\n\n这一版没有写追溯信息。\n",
            )
            code, out = run(root)
            self.assertEqual(code, 1)
            self.assertIn("req-unreferenced", out)
            self.assertIn("missing-prd-trace", out)
            self.assertIn("REQ-0001-001", out)

    def test_infra_exemption_and_unknown_req(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(
                root,
                prd="# PRD\n\nREQ-0001-001 登录\n",
                plan="# Plan\n\nPRD Trace: REQ-0001-001\n\nREQ-0001-999 不存在\n\n基础设施：doc check\n",
            )
            code, out = run(root)
            self.assertEqual(code, 1)
            self.assertIn("req-unknown", out)
            self.assertNotIn("missing-prd-trace", out)

    def test_fuzzy_terms_ignore_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(
                root,
                prd="# PRD\n\n验收：差不多就行\n\n`应该没问题` 是反例\n\n```text\n尽量\n```\n",
                plan="# Plan\n\nPRD Trace: REQ-0001-001\n",
            )
            code, out = run(root)
            self.assertEqual(code, 1)
            self.assertEqual(out.count("fuzzy-term"), 1)
            self.assertIn("差不多", out)

    def test_ecn_not_synced(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(
                root,
                prd="# PRD\n\nREQ-0001-001 登录\n",
                plan="# Plan\n\nPRD Trace: REQ-0001-001\n",
                ecn="# ECN-0001\n\n示例\n",
            )
            code, out = run(root)
            self.assertEqual(code, 1)
            self.assertIn("ecn-not-in-prd", out)
            self.assertIn("ecn-not-in-plan", out)

    def test_broken_relative_link(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(
                root,
                prd="# PRD\n\nREQ-0001-001 登录\n\n[plan](../plan/v1-demo.md) [gone](../plan/nope.md) [x](https://example.com)\n",
                plan="# Plan\n\nPRD Trace: REQ-0001-001\n",
            )
            code, out = run(root)
            self.assertEqual(code, 1)
            self.assertIn("broken-link", out)
            self.assertIn("nope.md", out)
            self.assertNotIn("example.com", out)

    def test_review_log_is_not_treated_as_plan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(
                root,
                prd="# PRD\n\nREQ-0001-001 登录\n",
                plan="# Plan\n\nPRD Trace: REQ-0001-001\n",
            )
            (root / "docs" / "plan" / "tashan-review-log.md").write_text(
                "## Tashan Review - v1 / M1\n\n没有 Req 的日志\n", encoding="utf-8"
            )
            code, out = run(root)
            self.assertEqual(code, 0, out)

    def test_light_project_without_prd_warns_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "plan").mkdir(parents=True)
            (root / "docs" / "plan" / "v1-light.md").write_text(
                "# Plan\n\nGoal：修一个局部 bug\n验收：测试绿\n", encoding="utf-8"
            )
            (root / "docs" / "plan" / ".tashan-state.json").write_text(
                '{"costProfile": "light"}', encoding="utf-8"
            )
            code, out = run(root)
            self.assertEqual(code, 0, out)
            self.assertIn("[warn]", out)


if __name__ == "__main__":
    unittest.main()
