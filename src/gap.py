"""Estimate unclaimed EITC and SNAP dollars by state and size the credit union channel."""
from __future__ import annotations

import pandas as pd

import load


def eitc_gap(rates: pd.DataFrame, claims: pd.DataFrame) -> pd.DataFrame:
    """Nonclaimers = claims * (1/rate - 1). Dollars = nonclaimers * state average credit.

    Uses the average credit of people who DID claim, so it is an upper bound. People who
    skip the EITC tend to qualify for smaller credits.
    """
    d = rates.merge(claims, on="state", how="inner")
    d["eitc_nonclaimers"] = d["claims"] * (1 / d["eitc_rate"] - 1)
    d["eitc_gap_usd"] = d["eitc_nonclaimers"] * d["avg"]
    return d.rename(columns={"claims": "eitc_claims", "avg": "eitc_avg_credit"})


def snap_gap(snap: pd.DataFrame, monthly_benefit: float = load.SNAP_AVG_MONTHLY_BENEFIT_FY2025) -> pd.DataFrame:
    """Eligible nonparticipants = eligible * (1 - rate). Dollars = that * FY2025 avg benefit * 12.

    Also an upper bound. Eligible nonparticipants often qualify for smaller benefits
    than participants.
    """
    d = snap.copy()
    d["snap_nonparticipants"] = d["snap_eligible"] * (1 - d["snap_rate"])
    d["snap_gap_usd"] = d["snap_nonparticipants"] * monthly_benefit * 12
    return d


def state_table() -> pd.DataFrame:
    e = eitc_gap(load.eitc_participation(2023), load.eitc_claims_ty2023())
    s = snap_gap(load.snap_participation_2022())
    cu = load.credit_union_members()
    d = e.merge(s, on="state").merge(cu, on="state", how="left")
    d["total_gap_usd"] = d["eitc_gap_usd"] + d["snap_gap_usd"]
    d["snap_share_of_gap"] = d["snap_gap_usd"] / d["total_gap_usd"]
    d = d.sort_values("total_gap_usd", ascending=False).reset_index(drop=True)
    d["rank"] = d.index + 1
    return d


def members_needed(members: pd.Series, share: float) -> int:
    """Smallest number of institutions (largest first) that covers `share` of members."""
    m = members.sort_values(ascending=False).reset_index(drop=True)
    cum = m.cumsum() / m.sum()
    return int((cum < share).sum() + 1)


def summary(d: pd.DataFrame, cus: pd.DataFrame, top_n: int = 10) -> dict:
    total = d["total_gap_usd"].sum()
    top = d.head(top_n)
    top_states = list(top["state"])
    licu_top = cus[(cus["STATE"].isin(top_states)) & (cus["LIMITED_INC"] == 1)]
    snap_zero = d[d["snap_rate"] >= 1.0]
    return {
        "eitc_gap_usd_bn": round(d["eitc_gap_usd"].sum() / 1e9, 1),
        "eitc_nonclaimers_m": round(d["eitc_nonclaimers"].sum() / 1e6, 2),
        "snap_gap_usd_bn": round(d["snap_gap_usd"].sum() / 1e9, 1),
        "snap_nonparticipants_m": round(d["snap_nonparticipants"].sum() / 1e6, 2),
        "total_gap_usd_bn": round(total / 1e9, 1),
        "top_n": top_n,
        "top_states": top_states,
        "top_n_share_pct": round(100 * top["total_gap_usd"].sum() / total, 1),
        "top3_states": top_states[:3],
        "top3_share_pct": round(100 * d.head(3)["total_gap_usd"].sum() / total, 1),
        "states_snap_rate_100": len(snap_zero),
        "states_snap_majority_of_gap": int((d["snap_share_of_gap"] > 0.5).sum()),
        "tx_snap_share_pct": round(100 * float(d.loc[d.state == "TX", "snap_share_of_gap"].iloc[0]), 1),
        "ma_snap_share_pct": round(100 * float(d.loc[d.state == "MA", "snap_share_of_gap"].iloc[0]), 1),
        "licu_in_top_states": int(len(licu_top)),
        "licu_members_top_states_m": round(licu_top["members"].sum() / 1e6, 1),
        "licu_needed_for_half_top_states": members_needed(licu_top["members"], 0.5),
        "licu_total_us": int((cus["LIMITED_INC"] == 1).sum()),
        "cu_total_us": int(len(cus)),
    }
