# benefit-gap-map

A state-by-state map of unclaimed EITC and SNAP dollars, joined to the credit unions that could reach those households. It's built entirely from free public government data.

## The startup

[Starlight](https://get-starlight.com) is a New York fintech that sits inside bank and credit union apps. It finds government benefits and financial assistance a customer likely qualifies for and walks them through applying. On December 16, 2026, it announced a $5.3M seed round led by Castle Creek Launchpad, with Capital One Ventures, Commerce Ventures, TruStage Ventures, and others ([AlleyWatch](https://www.alleywatch.com/2026/12/the-new-york-tech-daily-funding-report-12-16-2026/), [GlobalFinTechSeries reprint of the Business Wire release](https://globalfintechseries.com/banking/starlight-raises-5-3-million-to-expand-financial-assistance-access-through-banks-and-credit-unions/)). The release says Starlight works with 20+ financial institutions and has connected members with $30M+ in assistance. It also cites the estimate that about $100B in federal benefits goes unclaimed each year.

## The question

If you sell benefits navigation through credit unions, where is the unclaimed money, and which institutions sit on top of it? The $100B headline is national. A sales team needs it by state, by program, and by institution.

## What I built

A small offline pipeline (`src/`) that

1. reads the IRS/Census EITC participation rate by state for tax year 2023 and IRS EITC claim counts and average credits by state for the same year,
2. reads the USDA FNS "Reaching Those in Need" SNAP participation rates and eligible counts by state for FY2022 and the FY2025 average SNAP benefit per person,
3. reads the NCUA Q3 2026 call report (every federally insured credit union, its HQ state, member count, and low-income designation),
4. estimates unclaimed dollars per state and program, then ranks states and lists the largest low-income-designated credit unions in the top states.

Method, per state
- EITC nonclaimers = claims x (1 / participation rate - 1). Unclaimed EITC = nonclaimers x the state's average credit.
- SNAP nonparticipants = eligible people x (1 - participation rate). Unclaimed SNAP = nonparticipants x $189.28 a month x 12.

## Results

All dollar figures are yearly upper bounds (see Limits).

- Unclaimed EITC is about $<!--eitc_gap_usd_bn-->13.8<!--/eitc_gap_usd_bn-->B across <!--eitc_nonclaimers_m-->5.04<!--/eitc_nonclaimers_m-->M eligible filers who didn't claim.
- Unclaimed SNAP is about $<!--snap_gap_usd_bn-->10.7<!--/snap_gap_usd_bn-->B across <!--snap_nonparticipants_m-->4.7<!--/snap_nonparticipants_m-->M eligible people who didn't enroll.
- Together that's $<!--total_gap_usd_bn-->24.5<!--/total_gap_usd_bn-->B a year from these two programs alone, about a quarter of the $100B figure.
- The money is concentrated. The top 3 states (<!--top3_states-->TX, CA, FL<!--/top3_states-->) hold <!--top3_share_pct-->41.5<!--/top3_share_pct-->% of the combined gap. The top <!--top_n-->10<!--/top_n--> (<!--top_states-->TX, CA, FL, NY, GA, AZ, NC, TN, SC, VA<!--/top_states-->) hold <!--top_n_share_pct-->63.9<!--/top_n_share_pct-->%.
- The right program to lead with changes by state. <!--states_snap_rate_100-->11<!--/states_snap_rate_100--> states already enroll essentially every eligible person in SNAP, so there the gap is all EITC. Massachusetts, where the RAFT rental help example on Starlight's site comes from, is one of them (SNAP share of gap <!--ma_snap_share_pct-->0.0<!--/ma_snap_share_pct-->%). In Texas, SNAP is <!--tx_snap_share_pct-->55.7<!--/tx_snap_share_pct-->% of the gap. SNAP is the bigger piece in <!--states_snap_majority_of_gap-->18<!--/states_snap_majority_of_gap--> states.
- The credit union channel is reachable with a short list. Of <!--cu_total_us-->4271<!--/cu_total_us--> federally insured credit unions, <!--licu_total_us-->2390<!--/licu_total_us--> carry NCUA's low-income designation. <!--licu_in_top_states-->827<!--/licu_in_top_states--> of those are headquartered in the top 10 gap states, with <!--licu_members_top_states_m-->36.5<!--/licu_members_top_states_m-->M members. The largest <!--licu_needed_for_half_top_states-->46<!--/licu_needed_for_half_top_states--> cover half of those members.

Files
- `results/state_gap.csv` has every state with rates, counts, dollars, and credit union totals.
- `results/licu_targets_top_states.csv` lists the 50 largest low-income-designated credit unions in the top 10 states.
- `results/summary.json` holds the headline numbers above.

## How to run

```
pip install pandas lxml pypdf pytest
python3 src/run.py          # writes results/
python3 -m pytest -q tests  # unit tests plus a README-vs-results check
```

`tests/test_readme_numbers.py` fails if any tagged number in this README differs from `results/summary.json`, or if a fresh run differs from the saved results.

## Limits

- Both dollar estimates are upper bounds. They value each nonclaimer at the average benefit of people who did claim. People who skip the EITC or SNAP often qualify for smaller amounts, so the true gap is likely lower.
- Years differ. EITC rates and claims are tax year 2023. SNAP rates are FY2022, the latest FNS state estimates, priced at the FY2025 average benefit. FY2022 SNAP rates were the highest on record, so today's SNAP gap may be larger.
- SNAP state rates have wide confidence intervals (often plus or minus 5 to 10 points), and FNS caps them at 100%. A capped state shows a zero SNAP gap even if a few eligible people aren't enrolled.
- The EITC participation rate is model based (ACS linked to IRS records), and the IRS flags tax year 2023 as using experimental weighting.
- Credit unions are counted by HQ state. Big multistate credit unions put all their members in one state.
- This covers only EITC and SNAP. Medicaid, WIC, LIHEAP, rental help, and state programs are out of scope, so this is a floor on the total opportunity.
- Nothing here uses Starlight's product or data. It's a public-data view of the market it sells into.

## Sources

All are US government works in the public domain.

- IRS, EITC participation rate by state, tax years 2014 to 2023. https://www.eitc.irs.gov/eitc-central/participation-rate-by-state/eitc-participation-rate-by-states (saved as `data/raw/eitc_rate.html`)
- IRS, Statistics for tax returns with the EITC, by state, tax year 2023 table. https://www.eitc.irs.gov/eitc-central/statistics-for-tax-returns-with-eitc/statistics-for-tax-returns-with-the-earned-income (`data/raw/eitc_stats.html`)
- USDA FNS, Reaching Those in Need, Estimates of State SNAP Participation Rates in 2022 (Cunnyngham, Mathematica, February 2025). https://fns-prod.azureedge.us/sites/default/files/resource-files/ear-snap-Reaching-Those-in-Need-2022.pdf (`data/raw/snap_rtin_2022.pdf`)
- USDA FNS, SNAP Data Tables, national annual summary, data as of December 11, 2026. https://fns-prod.azureedge.us/sites/default/files/resource-files/snap-annualsummary-12.pdf (`data/raw/snap_annual_summary.pdf`)
- NCUA, 5300 Call Report quarterly data, September 2026 cycle. https://ncua.gov/files/publications/analysis/call-report-data-2026-09.zip (`data/raw/ncua/FOICU.txt`, `FS220.txt`, `FOICUDES.txt`)
