# Conflict-event data and food-security prediction

This repository holds the replication code for:

> Bertetti M, Calzadilla A, Lotti L, Capra L, Agnolucci P. *Conflict-event data and food-security prediction: Evidence from historical assessments.* Manuscript submitted to PLOS ONE.

The study asks whether recent conflict events, recorded by ACLED, add predictive information to FEWS NET's historical food-security assessments when predicting the next district-level Current Situation (CS) IPC classification. It combines two parts:
- multi-scale correlation analysis at country, region and district level
- machine-learning comparisons on a rolling evaluation design, with and without conflict features

## Repository layout

```
notebooks/                 analysis notebooks and helper code (run from this folder)
data_2023/
  fews_data/processed/     district x period FEWS NET panel (included)
  fews_data/ALL_HFIC/      raw FEWS NET shapefiles (not included; only needed to rebuild the panel)
  acled_data/all/          your ACLED export goes here (not included, see below)
  acled_data/processed/    created by notebook 4
```

The notebooks use relative paths such as `../data_2023/...`, so keep this layout and run them from `notebooks/`.

## Data

### FEWS NET (included as a derived panel)

`data_2023/fews_data/processed/mapped_full_baseline_v2.parquet` is the district-level panel used in the paper. Each row is one ADMIN2 district from the FEWS NET administrative boundaries. There is one column per FEWS NET reporting date for:
- the Current Situation (`CS_YYYYMM`)
- the near-term projection (`ML1_YYYYMM`)
- the medium-term projection (`ML2_YYYYMM`)

The panel runs from February 2016 to June 2024. Where an IPC phase changes within a district, the district takes the maximum phase.

It was built by notebooks 1 and 2 from public FEWS NET data:
- the IPC classification shapefiles for each reporting date (`ALL_HFIC`)
- the FEWS NET administrative boundaries (`FEWSNET_Admin2`)
- the FEWS NET livelihood zones (`FEWS_NET_LH_World`)

All three are available from FEWS NET at https://fews.net. Source: Famine Early Warning Systems Network (FEWS NET).

### ACLED (not included; download it yourself)

ACLED's terms of use do not allow redistribution of its event data. To reproduce the analysis, register with ACLED (https://acleddata.com) and export event data with these settings:

- **Countries (25):** Burkina Faso, Burundi, Cameroon, Central African Republic, Chad, Democratic Republic of Congo, Ethiopia, Guinea, Kenya, Liberia, Madagascar, Malawi, Mali, Mauritania, Mozambique, Niger, Nigeria, Sierra Leone, Somalia, South Sudan, Sudan, Uganda, Yemen, Zambia, Zimbabwe
- **Event dates:** 1 January 2015 to 31 December 2024
- **Event types:** all six (Battles, Violence against civilians, Explosions/Remote violence, Protests, Riots, Strategic developments)
- **File:** save the CSV export as `data_2023/acled_data/all/ACLED Data_2025-08-02.csv`, or change the path in notebook 4

The paper used an export accessed on 2 August 2025 (297,380 rows). ACLED updates its data weekly, so a new export can differ slightly.

Data attribution: ACLED (Armed Conflict Location & Event Data), accessed on 2 August 2025. www.acleddata.com. Also cite: Raleigh C, Kishi R, Linke A. Political instability patterns are obscured by conflict dataset scope conditions, sources, and coding choices. *Humanities and Social Sciences Communications.* 2023. https://doi.org/10.1057/s41599-023-01559-4

Notebook 4 transforms the ACLED data as follows:
1. drops exact duplicate rows
2. harmonises country names
3. maps ACLED admin names to FEWS NET districts by fuzzy matching (`acled_fewsnet_mapping.csv`)
4. counts events and fatalities by event type, district and month

## Running the analysis

Run the notebooks in this order, from `notebooks/`:

| Step | Notebook / script | What it does | Paper output |
|---|---|---|---|
| 1 | `1_fews_raw_data_processing.ipynb` (+ `data_processing.py`) | Intersects FEWS NET IPC polygons with administrative boundaries for each reporting date | builds the FEWS NET panel (optional; the panel is included) |
| 2 | `2_fews_processed_create_full_mapping.ipynb` | Combines the reporting dates into the district panel | as above |
| 3 | `4_acled_few_merge_cs_and_conflict_count_v2.ipynb` | Cleans ACLED, matches names, aggregates counts, and merges them with the FEWS NET panel at country, region and district level | `data_2023/acled_data/processed/*_v3fixed.parquet` |
| 4 | `5_acled_fews_cs_and_conflict_correlations.ipynb` | Spearman correlations with Benjamini–Hochberg FDR correction, at three spatial scales | Figs 5–7 |
| 4b | `correlation_levels_vs_changes.py` (run from the last cell of notebook 5) | Recomputes the correlations on changes between assessment rounds | correlation section, text |
| 5 | `6_modelling_conflicts_lags.ipynb` | Builds the lagged and rolling conflict features; CatBoost feature importance and SHAP interactions | Figs 9–10 |
| 6 | `6_modelling_conflicts_lags_loop.ipynb` | Rolling evaluation of the rule baselines and the ML models, with and without conflict features; paired tests and Holm correction | Table 1, Fig 8, results text |
| 7 | `6_robustness_lag_horizon_severity_target_dates_fixed.ipynb` | Robustness checks: lag window, forecast horizon, severity slice | Tables 2–3, Fig 11 |

Figures and result tables are written to `notebooks/figures_fixed/` and `notebooks/output_fixed/`.

The maps (Figs 1, 3, 4) and the pipeline diagram (Fig 2) are illustrations. They were drawn from the same FEWS NET shapefiles in exploratory notebooks that are not part of this pipeline.

The last cell of notebook 4 compares the new output with an earlier processed file that is not distributed, so you can skip it.

## Environment

The analysis used Python 3.9.6. Install the pinned packages with:

```
pip install -r requirements.txt
```

The models use fixed hyperparameters and random seeds. CatBoost and Random Forest results can still differ slightly across platforms and library versions.

## Licence

The code is released under the MIT licence (see `LICENSE`). The FEWS NET-derived panel is provided for replication with attribution to FEWS NET. ACLED data are subject to ACLED's terms of use.
