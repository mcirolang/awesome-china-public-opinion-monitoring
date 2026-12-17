#!/usr/bin/env python3
"""
Public-opinion monitoring Boolean rule tester (zero external dependencies).

Supports standard Chinese舆情监测 Boolean expression syntax:
  - Group OR: `|`
  - In-group AND: `&` or `+`
  - Exclusion terms: trailing `- (term1 | term2)` or `-term`
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from typing import List, Sequence, Tuple


@dataclass
class RuleResult:
    matched: bool
    matched_group: str
    excluded_by: str


def _strip_parens(text: str) -> str:
    s = text.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        balanced = True
        for idx, ch in enumerate(s):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and idx < len(s) - 1:
                    balanced = False
                    break
        if balanced and depth == 0:
            s = s[1:-1].strip()
        else:
            break
    return s


def parse_rule(rule: str) -> Tuple[List[List[str]], List[str]]:
    """Parse `(A & B) | (C + D) - (E | F)` into positive OR-of-AND groups and exclusions."""
    raw = rule.strip()
    positive_part = raw
    exclude_part = ""

    # Split at the top-level `-` exclusion separator if present.
    depth = 0
    for idx, ch in enumerate(raw):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "-" and depth == 0 and idx > 0:
            positive_part = raw[:idx].strip()
            exclude_part = raw[idx + 1 :].strip()
            break

    groups: List[List[str]] = []
    for grp in _strip_parens(positive_part).split("|"):
        grp_clean = _strip_parens(grp)
        if not grp_clean:
            continue
        terms = [t.strip() for t in grp_clean.replace("+", "&").split("&") if t.strip()]
        if terms:
            groups.append(terms)

    excludes: List[str] = []
    if exclude_part:
        for ex in _strip_parens(exclude_part).split("|"):
            ex_clean = _strip_parens(ex)
            if ex_clean:
                excludes.append(ex_clean)

    return groups, excludes


def evaluate_text(rule: str, text: str) -> RuleResult:
    """Evaluate a text sample against a parsed public-opinion Boolean rule."""
    groups, excludes = parse_rule(rule)
    lowered = text.lower()

    for ex in excludes:
        if ex.lower() in lowered:
            return RuleResult(matched=False, matched_group="", excluded_by=ex)

    for grp in groups:
        if all(term.lower() in lowered for term in grp):
            return RuleResult(matched=True, matched_group=" & ".join(grp), excluded_by="")

    return RuleResult(matched=False, matched_group="", excluded_by="")


def batch_evaluate(rule: str, samples: Sequence[str]) -> Tuple[int, int]:
    """Evaluate multiple text samples and return (matched_count, excluded_count)."""
    matched_count = 0
    excluded_count = 0
    for sample in samples:
        res = evaluate_text(rule, sample)
        if res.excluded_by:
            excluded_count += 1
        elif res.matched:
            matched_count += 1
    return matched_count, excluded_count


def run_self_test() -> int:
    """Run deterministic assertions covering AND/OR/exclusion noise filtering."""
    rule = "(星河科技 & 投诉) | (星河科技 & 维权) - (星河游戏 | 星座运势 | 小说)"
    cases = [
        ("黑猫投诉：星河科技智能门锁售后推诿维权", True, ""),
        ("星河科技新品维权群讨论售后服务", True, ""),
        ("星河游戏玩家投诉官方服务器卡顿", False, "星河游戏"),
        ("星河科技今日品牌动态与星座运势无关", False, "星座运势"),
        ("星河科技发布年度财报", False, ""),
    ]
    for text, expected_match, expected_ex in cases:
        res = evaluate_text(rule, text)
        assert res.matched == expected_match, f"Mismatch for {text!r}: got {res}"
        assert res.excluded_by == expected_ex, f"Exclude mismatch for {text!r}: got {res}"

    matched, excluded = batch_evaluate(rule, [c[0] for c in cases])
    assert matched == 2 and excluded == 2, f"Unexpected batch counts: {matched}, {excluded}"
    print("SELF_TEST_OK: 5/5 Boolean noise-filtering assertions passed.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="舆情监测布尔逻辑（与/或/排除词）测试工具")
    parser.add_argument("--rule", help="布尔规则表达式，例如: '(品牌 & 投诉) | (品牌 & 维权) - (同名干扰词)'")
    parser.add_argument("--text", help="待检测文本内容")
    parser.add_argument("--self-test", action="store_true", help="运行内置自检测试")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if not args.rule or not args.text:
        parser.print_help()
        return 1

    res = evaluate_text(args.rule, args.text)
    print(f"matched={res.matched} matched_group={res.matched_group!r} excluded_by={res.excluded_by!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
