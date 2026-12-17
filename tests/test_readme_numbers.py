"""Fails if any headline number in README.md differs from results/summary.json.

README headline numbers are written as <!--key-->value<!--/key--> so this check
can find them. Run `python3 src/run.py` first.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _fmt(v):
    if isinstance(v, list):
        return ", ".join(v)
    return str(v)


def test_readme_numbers_match_results():
    summary = json.loads((ROOT / "results" / "summary.json").read_text())
    readme = (ROOT / "README.md").read_text()
    found = re.findall(r"<!--(\w+)-->(.*?)<!--/\1-->", readme)
    assert len(found) >= 8, "expected tagged headline numbers in README"
    for key, shown in found:
        assert key in summary, f"README tags unknown key {key}"
        assert shown == _fmt(summary[key]), f"{key}: README says {shown}, results say {summary[key]}"


def test_results_rerun_matches_saved():
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    import gap, load
    fresh = gap.summary(gap.state_table(), load.credit_union_list())
    saved = json.loads((ROOT / "results" / "summary.json").read_text())
    assert fresh == saved
