import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import gap  # noqa: E402
import load  # noqa: E402


def test_num_parser():
    assert load._num("430.6 K") == 430600
    assert load._num("1 M") == 1_000_000
    assert load._num("$2,743") == 2743
    assert load._num("$1.334B") == pytest.approx(1.334e9)
    with pytest.raises(ValueError):
        load._num("n/a")


def test_eitc_gap_math():
    r = pd.DataFrame({"state": ["X"], "eitc_rate": [0.8]})
    c = pd.DataFrame({"state": ["X"], "claims": [800.0], "avg": [1000.0]})
    d = gap.eitc_gap(r, c)
    assert d["eitc_nonclaimers"].iloc[0] == pytest.approx(200)
    assert d["eitc_gap_usd"].iloc[0] == pytest.approx(200_000)


def test_snap_gap_math_and_full_participation():
    s = pd.DataFrame({"state": ["X", "Y"], "snap_eligible": [1000.0, 500.0], "snap_rate": [0.9, 1.0]})
    d = gap.snap_gap(s, monthly_benefit=100)
    assert d["snap_nonparticipants"].tolist() == pytest.approx([100, 0])
    assert d["snap_gap_usd"].tolist() == pytest.approx([120_000, 0])


def test_members_needed():
    m = pd.Series([50, 30, 10, 10])
    assert gap.members_needed(m, 0.5) == 1
    assert gap.members_needed(m, 0.8) == 2
    assert gap.members_needed(m, 0.81) == 3


def test_sources_parse_to_known_totals():
    rates = load.eitc_participation(2023)
    assert len(rates) == 51
    assert rates.set_index("state").loc["NY", "eitc_rate"] == pytest.approx(0.848)
    claims = load.eitc_claims_ty2023()
    states = claims[claims.state.isin(load.STATE_ABBR.values())]
    assert len(states) == 51
    # IRS national row for TY2023 says 23M claims and $64B.
    assert claims["claims"].sum() == pytest.approx(23e6, rel=0.02)
    assert (claims["claims"] * claims["avg"]).sum() == pytest.approx(64e9, rel=0.02)
    snap = load.snap_participation_2022()
    assert len(snap) == 51
    assert snap["snap_eligible"].sum() == pytest.approx(38_279_000, rel=0.001)
    assert snap.set_index("state").loc["NY", "snap_rate"] == 0.91
    assert snap.set_index("state").loc["MA", "snap_rate"] == 1.0
    cu = load.credit_union_members()
    assert len(cu) == 51
    assert cu["cu_count"].sum() > 4000


def test_state_table_consistent():
    d = gap.state_table()
    assert len(d) == 51
    assert (d["total_gap_usd"] >= 0).all()
    assert d["total_gap_usd"].is_monotonic_decreasing
    assert (d.loc[d.snap_rate >= 1, "snap_gap_usd"] == 0).all()
