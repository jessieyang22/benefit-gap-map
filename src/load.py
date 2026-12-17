"""Load the public source files in data/raw into tidy state-level tables.

Every function reads a file that ships in data/raw (see Sources in README.md),
so the whole pipeline runs offline.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

STATE_ABBR = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA",
    "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL",
    "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA",
    "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN",
    "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV",
    "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR",
    "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD",
    "Tennessee": "TN", "Texas": "TX", "Utah": "UT", "Vermont": "VT", "Virginia": "VA",
    "Washington": "WA", "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}

# FNS SNAP Data Tables, national annual summary (data as of 2026-12-11), FY2025 row:
# average monthly benefit per person, dollars.
SNAP_AVG_MONTHLY_BENEFIT_FY2025 = 189.28


def _num(s: str) -> float:
    """Parse '430.6 K', '1 M', '$2,743', '423K', '$1.334B' into a float."""
    s = str(s).replace("$", "").replace(",", "").strip()
    m = re.fullmatch(r"([\d.]+)\s*([KMB]?)", s)
    if not m:
        raise ValueError(f"cannot parse number: {s!r}")
    mult = {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[m.group(2)]
    return float(m.group(1)) * mult


def eitc_participation(tax_year: int = 2023) -> pd.DataFrame:
    """IRS/Census EITC participation rate by state (share of eligible who got EITC)."""
    t = pd.read_html(RAW / "eitc_rate.html")[0]
    col = [c for c in t.columns if c.startswith(f"Tax year {tax_year}")][0]
    t = t.rename(columns={t.columns[0]: "state_name", col: "eitc_rate"})[["state_name", "eitc_rate"]]
    t["state_name"] = t["state_name"].str.replace(r"\d+$", "", regex=True).str.strip()
    t = t[t["state_name"].isin(STATE_ABBR)].copy()
    t["eitc_rate"] = t["eitc_rate"].str.rstrip("%").astype(float) / 100
    t["state"] = t["state_name"].map(STATE_ABBR)
    return t[["state", "eitc_rate"]].reset_index(drop=True)


def eitc_claims_ty2023() -> pd.DataFrame:
    """IRS EITC returns by state, TY2023 (processed in 2024): claims and average amount.

    The IRS page holds one table per tax year, newest first. Table index 1 is TY2023
    (national row: 23M claims, $64B, $2,743 average).
    """
    t = pd.read_html(RAW / "eitc_stats.html")[1]
    t.columns = ["abbr", "state_name", "claims", "amount", "avg"]
    t = t[t["abbr"] != "NATL"].copy()
    t["claims"] = t["claims"].map(_num)
    t["avg"] = t["avg"].map(_num)
    t["state"] = t["abbr"].str.strip()
    return t[["state", "claims", "avg"]].reset_index(drop=True)


def snap_participation_2022() -> pd.DataFrame:
    """FNS 'Reaching Those in Need' FY2022: eligible people (thousands) and rate by state."""
    import pypdf

    reader = pypdf.PdfReader(RAW / "snap_rtin_2022.pdf")
    p2 = [l.strip() for l in reader.pages[1].extract_text().split("\n")]
    start_names = p2.index("Illinois*")
    names = [n.rstrip("*").strip() for n in p2[start_names:start_names + 59]]
    start_nums = p2.index("1,540")  # first eligible-count entry (Illinois)
    elig = [float(x.replace(",", "")) for x in p2[start_nums:start_nums + 59]]
    elig_map = dict(zip(names, elig))
    if elig_map.get("United States") != 38279:
        raise ValueError("SNAP eligible table did not parse as expected")

    p3 = reader.pages[3].extract_text().split("\n")
    rates = {}
    for line in p3:
        m = re.fullmatch(r"([A-Za-z .]+?) (\d{2,3}) (\d{2,3})", line.strip())
        if m and m.group(1) in STATE_ABBR:
            rates[m.group(1)] = int(m.group(3)) / 100  # 2022 column
    rows = [
        {"state": STATE_ABBR[n], "snap_eligible": elig_map[n] * 1000, "snap_rate": rates[n]}
        for n in STATE_ABBR
    ]
    return pd.DataFrame(rows)


def credit_union_members() -> pd.DataFrame:
    """NCUA 5300 call report, Q3 2026: members by HQ state, all CUs and low-income-designated CUs."""
    foicu = pd.read_csv(RAW / "ncua" / "FOICU.txt", usecols=["CU_NUMBER", "STATE", "LIMITED_INC"])
    fs = pd.read_csv(RAW / "ncua" / "FS220.txt", usecols=["CU_NUMBER", "ACCT_083"], low_memory=False)
    d = foicu.merge(fs, on="CU_NUMBER", how="inner")
    d["licu_members"] = d["ACCT_083"].where(d["LIMITED_INC"] == 1, 0)
    g = d.groupby("STATE").agg(
        cu_count=("CU_NUMBER", "size"),
        cu_members=("ACCT_083", "sum"),
        licu_count=("LIMITED_INC", "sum"),
        licu_members=("licu_members", "sum"),
    ).reset_index().rename(columns={"STATE": "state"})
    return g[g["state"].isin(STATE_ABBR.values())].reset_index(drop=True)


def credit_union_list() -> pd.DataFrame:
    """One row per credit union with HQ state, members, and low-income flag."""
    foicu = pd.read_csv(RAW / "ncua" / "FOICU.txt", usecols=["CU_NUMBER", "CU_NAME", "CITY", "STATE", "LIMITED_INC"])
    fs = pd.read_csv(RAW / "ncua" / "FS220.txt", usecols=["CU_NUMBER", "ACCT_083"], low_memory=False)
    d = foicu.merge(fs, on="CU_NUMBER", how="inner").rename(columns={"ACCT_083": "members"})
    return d
