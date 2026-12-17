"""Run the pipeline and write results/."""
import json
from pathlib import Path

import gap
import load

OUT = Path(__file__).resolve().parent.parent / "results"


def main():
    OUT.mkdir(exist_ok=True)
    d = gap.state_table()
    cus = load.credit_union_list()
    s = gap.summary(d, cus)
    cols = ["rank", "state", "eitc_rate", "eitc_claims", "eitc_avg_credit", "eitc_nonclaimers", "eitc_gap_usd",
            "snap_rate", "snap_eligible", "snap_nonparticipants", "snap_gap_usd", "total_gap_usd",
            "snap_share_of_gap", "cu_count", "cu_members", "licu_count", "licu_members"]
    d[cols].round(4).to_csv(OUT / "state_gap.csv", index=False)
    top = cus[(cus["STATE"].isin(s["top_states"])) & (cus["LIMITED_INC"] == 1)]
    top.sort_values("members", ascending=False).head(50)[["CU_NAME", "CITY", "STATE", "members"]] \
        .to_csv(OUT / "licu_targets_top_states.csv", index=False)
    (OUT / "summary.json").write_text(json.dumps(s, indent=2) + "\n")
    print(json.dumps(s, indent=2))
    print(d[["rank", "state", "eitc_gap_usd", "snap_gap_usd", "total_gap_usd", "snap_share_of_gap"]].head(12).to_string())


if __name__ == "__main__":
    main()
