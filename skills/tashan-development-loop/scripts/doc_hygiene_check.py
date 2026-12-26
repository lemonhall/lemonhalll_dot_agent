#!/usr/bin/env python3
"""
Doc Hygiene Check (PRD / plan / ECN alignment)

What it really checks (matches SKILL.md v3.0「自动检查」):
  1) fuzzy terms in governing docs (docs/prd, docs/ecn, vN plan docs)
  2) every PRD Req ID is referenced by some plan doc
  3) every plan doc has a PRD Trace (a Req ID) or is explicitly marked infra/debt
  4) referenced Req IDs that don't exist in any PRD (dangling)
  5) ECN ids appear in both PRD and plan docs (when ecn dir exists)
  6) relative Markdown links in governing docs point to existing files

Canonical Req ID: REQ-NNNN-NNN (e.g. REQ-0001-003). Legacy REQ-NNN is tolerated.
Fenced code blocks and inline code are ignored by the fuzzy / link scans.

Exit codes:
  0 - no issues (warnings are allowed)
  1 - issues found
  2 - invalid usage / unexpected error
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote


REQ_ID_RE = re.compile(r"\bREQ-(?:\d{4}-\d{3}|\d{3})\b")
ECN_ID_RE = re.compile(r"\bECN-\d{4}\b")
PLAN_FILE_RE = re.compile(r"^v\d+.*\.md$", re.IGNORECASE)
ECN_FILE_RE = re.compile(r"^ECN-(\d{4})", re.IGNORECASE)
EXEMPT_RE = re.compile(r"基础设施|偿债|tech\s*debt|\binfra(?:structure)?\b", re.IGNORECASE)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
MD_LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")


DEFAULT_FUZZY_TERMS = [
    # vague quality / hand-wavy acceptance
    "差不多",
    "尽量",
    "优化一下",
    "提升一下",
    "应该没问题",
    "看起来不错",
    "跑起来不崩",
    # scope escapes
    "后面再说",
    "先写着",
    "先随便",
]


@dataclasses.dataclass(frozen=True)
class Finding:
    kind: str
    path: Path
    line_no: int
    message: str


def _iter_md_files(root: Path) -> list[Path]:
    if not root.exists() or not root.is_dir():
        return []
    files: list[Path] = []
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            if name.lower().endswith(".md"):
                files.append(Path(dirpath) / name)
    return sorted(files)


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _iter_prose_lines(text: str):
    """Yield (line_no, line) outside fenced code blocks."""
    in_fence = False
    fence_mark = ""
    for idx, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            mark = stripped[:3]
            if not in_fence:
                in_fence, fence_mark = True, mark
            elif mark == fence_mark:
                in_fence, fence_mark = False, ""
            continue
        if not in_fence:
            yield idx, line


def _find_fuzzy_terms_in_file(path: Path, terms: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    text = _read_text(path)
    for line_no, line in _iter_prose_lines(text):
        clean = INLINE_CODE_RE.sub("", line)
        for term in terms:
            if term and term in clean:
                findings.append(
                    Finding(
                        kind="fuzzy-term",
                        path=path,
                        line_no=line_no,
                        message=f"Found fuzzy term: {term}",
                    )
                )
    return findings


def _collect_req_ids(text: str) -> set[str]:
    return set(REQ_ID_RE.findall(text))


def _plan_has_prd_trace(text: str) -> bool:
    """A plan needs an actual Req ID or an explicit infra/debt exemption."""
    return bool(REQ_ID_RE.search(text)) or bool(EXEMPT_RE.search(text))


def _find_broken_links(path: Path) -> list[Finding]:
    findings: list[Finding] = []
    for line_no, line in _iter_prose_lines(_read_text(path)):
        clean = INLINE_CODE_RE.sub("", line)
        for match in MD_LINK_RE.finditer(clean):
            target = match.group(1).strip()
            if target.startswith("<") and ">" in target:
                target = target[1 : target.find(">")]
            else:
                target = target.split(' "', 1)[0].strip()
            if not target or target.startswith("#"):
                continue
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                continue  # http:, https:, mailto:, etc.
            if any(ch in target for ch in "<>{}"):
                continue  # placeholder / template
            file_part = unquote(target.split("#", 1)[0]).strip()
            if not file_part:
                continue
            candidate = (path.parent / file_part).resolve()
            if not candidate.exists():
                findings.append(
                    Finding(
                        kind="broken-link",
                        path=path,
                        line_no=line_no,
                        message=f"Relative link target does not exist: {target}",
                    )
                )
    return findings


def main(argv: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="Doc hygiene check for PRD/plan/ECN alignment.")
    parser.add_argument("--root", default=".", help="Repository root (default: .)")
    parser.add_argument("--prd-dir", default="docs/prd", help="PRD directory (default: docs/prd)")
    parser.add_argument("--plan-dir", default="docs/plan", help="Plan directory (default: docs/plan)")
    parser.add_argument("--ecn-dir", default="docs/ecn", help="ECN directory (default: docs/ecn)")
    parser.add_argument(
        "--fuzzy-terms",
        default="",
        help="Comma-separated extra fuzzy terms (optional).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail if PRD or plan dirs are missing (default: warn only).",
    )
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    prd_dir = (root / args.prd_dir).resolve()
    plan_dir = (root / args.plan_dir).resolve()
    ecn_dir = (root / args.ecn_dir).resolve()
    # light 档只要求 vN-index 的 Goal + 验收，不做 PRD/ECN 追溯检查。
    is_light = False
    try:
        state = json.loads((plan_dir / ".tashan-state.json").read_text(encoding="utf-8"))
        is_light = isinstance(state, dict) and state.get("costProfile") == "light"
    except Exception:
        is_light = False

    findings: list[Finding] = []

    terms = list(DEFAULT_FUZZY_TERMS)
    if args.fuzzy_terms.strip():
        terms.extend([t.strip() for t in args.fuzzy_terms.split(",") if t.strip()])

    prd_files = _iter_md_files(prd_dir)
    plan_files_all = _iter_md_files(plan_dir)
    # Only vN*.md are plan docs; tashan-review-log.md / tashan-loop-log.md etc. are not.
    plan_files = [p for p in plan_files_all if PLAN_FILE_RE.match(p.name)]
    ecn_files = _iter_md_files(ecn_dir)

    # 1) Fuzzy terms: governing docs only.
    for path in [*prd_files, *ecn_files, *plan_files]:
        findings.extend(_find_fuzzy_terms_in_file(path, terms))

    # 2) Directory presence
    if not prd_files:
        msg = f"PRD docs missing: {prd_dir}"
        if args.strict:
            findings.append(Finding(kind="missing-prd-dir", path=prd_dir, line_no=1, message=msg))
        else:
            print(f"[warn] {msg}")
    if not plan_files:
        msg = f"No vN*.md plan docs in: {plan_dir}"
        if args.strict:
            findings.append(Finding(kind="missing-plan-dir", path=plan_dir, line_no=1, message=msg))
        else:
            print(f"[warn] {msg}")

    # 3) Req ID set from PRD
    prd_text = "\n".join(_read_text(p) for p in prd_files)
    prd_ids = _collect_req_ids(prd_text)
    if prd_files and not prd_ids and not is_light:
        findings.append(
            Finding(
                kind="no-req-ids",
                path=prd_dir,
                line_no=1,
                message="No REQ-NNNN-NNN IDs found in PRD docs. Add Req IDs for traceability.",
            )
        )

    # 4) Plan -> PRD trace + Req coverage
    plan_text = "\n".join(_read_text(p) for p in plan_files)
    plan_ids = _collect_req_ids(plan_text)
    for path in plan_files:
        if not is_light and not _plan_has_prd_trace(_read_text(path)):
            findings.append(
                Finding(
                    kind="missing-prd-trace",
                    path=path,
                    line_no=1,
                    message="Plan doc lacks a PRD Trace (a REQ-... id or an explicit 基础设施/偿债 note).",
                )
            )

    if prd_ids and not is_light:
        for req_id in sorted(prd_ids - plan_ids):
            findings.append(
                Finding(
                    kind="req-unreferenced",
                    path=plan_dir,
                    line_no=1,
                    message=f"Req ID not referenced by any vN plan doc: {req_id}",
                )
            )
        for req_id in sorted(plan_ids - prd_ids):
            findings.append(
                Finding(
                    kind="req-unknown",
                    path=plan_dir,
                    line_no=1,
                    message=f"Plan references a Req ID not found in PRD docs: {req_id}",
                )
            )

    # 5) ECN sync: id in PRD and in plan docs
    if ecn_dir.exists() and ecn_dir.is_dir() and not is_light:
        for path in ecn_files:
            text = _read_text(path)
            match = ECN_FILE_RE.match(path.name) or ECN_ID_RE.search(text)
            if not match:
                continue
            ecn_id = match.group(0).upper()
            if ecn_id not in prd_text.upper():
                findings.append(
                    Finding(
                        kind="ecn-not-in-prd",
                        path=path,
                        line_no=1,
                        message=f"{ecn_id} is not referenced by any PRD doc (PRD should mark [已由 {ecn_id} 变更]).",
                    )
                )
            if ecn_id not in plan_text.upper():
                findings.append(
                    Finding(
                        kind="ecn-not-in-plan",
                        path=path,
                        line_no=1,
                        message=f"{ecn_id} is not referenced by any vN plan/index doc.",
                    )
                )

    # 6) Broken relative links in governing docs
    for path in [*prd_files, *plan_files, *ecn_files]:
        findings.extend(_find_broken_links(path))

    # Output
    if findings:
        for f in findings:
            try:
                rel = f.path.resolve().relative_to(root).as_posix()
            except ValueError:
                rel = f.path.as_posix()
            print(f"[{f.kind}] {rel}:{f.line_no} {f.message}")
        print(f"\n{len(findings)} issue(s) found.")
        return 1

    print("OK: no doc hygiene issues found.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        raise SystemExit(2)
    except Exception as exc:
        print(f"[error] unexpected failure: {exc}", file=sys.stderr)
        raise SystemExit(2)
