# Silicon Shock: J&J Semiconductors Supply Chain Control Tower

An SAP-style supply chain control tower for a fictional fabless chip company, J&J Semiconductors, with live news and price signals feeding its risk scores and disruption simulator.

- **Front end (wafer fab):** TSMC, Taiwan (Tainan and Taichung fabs, Hsinchu wafer probe)
- **Back end (assembly and test):** Penang, Malaysia, and Singapore
- **Distribution:** Changi Airport, Singapore, shipping to the Americas, Europe and APAC

**Live site:** https://jajahartman75-blip.github.io/silicon-shock/

## Modules

| Tab | What it shows |
|---|---|
| Control tower | Live signal strip, KPIs, a clickable end-to-end network map, exceptions and live headlines |
| Lot tracking | Lot-level visibility from wafer start to the Changi DC, with search and filters |
| Lead times | Stage-by-stage cycle time per product, order lead times vs. cycle times, sample SAP MRP parameters |
| Risk & scenarios | An animated map and week-by-week simulator with 8 scenarios (PLA exercise, quarantine, blockade, earthquake, LNG shock, U.S. export ban, minerals and helium cut), event costs, and a 15-item risk register adjusted by live signals |
| Live signals | News levels for 7 risk topics, industrial gas and energy prices, and policy deadline countdowns |
| Alternative sources | Foundry market share, alternative foundries filtered by node, a dual-sourcing plan and backup OSATs |

## Live data

A GitHub Actions workflow (`.github/workflows/live-data.yml`) runs `scripts/fetch_live.py` every 6 hours and commits the result to `data/live.json`. The site reads that file when it loads.

| Source | What it provides | Key needed |
|---|---|---|
| [GDELT DOC 2.0](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/) | News volume and headlines for Taiwan Strait activity, sea lanes, Hormuz and LNG, U.S. chip export controls, China minerals curbs, helium, and Taiwan earthquakes and power | No |
| [FRED](https://fred.stlouisfed.org/series/PCU325120325120) | Producer price index for industrial gas makers, the closest public proxy for helium prices | `FRED_API_KEY` |
| [EIA](https://www.eia.gov/opendata/) | Henry Hub natural gas and Brent crude spot prices | `EIA_API_KEY` |

**How levels are scored**
- **News topics:** the last 7 days of matching articles compared with the average week of the 4 weeks before. 1.15× is Watch, 1.6× Elevated, 2.5× High.
- **Prices:** energy is compared with its 90-day average and industrial gas with 12 months earlier.

**How levels are used**
- **Risk register:** Elevated adds 1 to a linked risk's likelihood, High adds 2.
- **Map:** watched routes get live badges in their level color.
- **Simulator:** "Apply live conditions" picks the scenario behind the strongest signal and stacks a second strong signal on top.

Each source fails on its own. If a call fails, the previous value is kept and the error is listed in `data/live.json`.

**Setup**
1. Get free keys at https://fred.stlouisfed.org/docs/api/api_key.html and https://www.eia.gov/opendata/register.php.
2. In the repo, go to **Settings → Secrets and variables → Actions → New repository secret** and add `FRED_API_KEY` and `EIA_API_KEY`.
3. Go to **Settings → Actions → General → Workflow permissions**, select **Read and write permissions**, and save.
4. In the **Actions** tab, open **Update live data** and click **Run workflow**.

## Key findings (December 2026)

- **TSMC concentration:** TSMC held about 72.5% of global foundry revenue in Q2 2026. No single alternative can match its volume. The lowest-risk second source is TSMC's own capacity outside Taiwan.
- **Export rules:** U.S. rules tightened in November and December 2026 and halted licensed AI chip sales to China. In the model, an export ban hurts through lost demand and excess inventory, not supply shortages.
- **Minerals deadlines:** China's suspensions of its rare earth, gallium, germanium and antimony controls end January 10 and 27, 2027. Fabs can run on stockpiles for weeks, but not months.

## Data note

J&J Semiconductors, its products, lots, quantities, revenue, inventory and planning parameters are **illustrative sample data**. Market, policy and live signal data come from the public sources cited on the page and change quickly.

## Tech

A single self-contained HTML page (vanilla JavaScript, canvas map, inline SVG charts, no build step) plus a standard-library Python script for the data job.
