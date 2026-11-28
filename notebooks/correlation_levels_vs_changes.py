"""Correlations on levels vs changes between consecutive assessment rounds (paper, Section 4).

NEW (14 Nov 2026). Uses the same inputs and rules as notebook 5: conflict counts summed over the
3 calendar months before each assessment, Spearman rho per spatial unit across assessment rounds,
units need >= 3 non-zero conflict observations, Benjamini-Hochberg FDR within each scale, and the
display thresholds of Figs 6-8 (countries: aggregate significant and positive; regions >= 0.5;
districts >= 0.7). The level correlations reproduce the published heatmaps.

The check recomputes each correlation on round-to-round changes (first differences) to separate
longer-term co-movement (shared trends) from co-movement between consecutive rounds.
Run from notebooks_fixed/:  python correlation_levels_vs_changes.py
Writes output_fixed/correlation_levels_vs_changes.csv
"""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from statsmodels.stats.multitest import multipletests

BASE = "../data_2023/acled_data/processed"
OUT = "output_fixed/correlation_levels_vs_changes.csv"
COLS = ['conflicts', 'Battles', 'Battles_with_fatalities', 'Explosions/Remote violence',
        'Explosions/Remote violence_with_fatalities', 'Protests', 'Protests_with_fatalities',
        'Riots', 'Riots_with_fatalities', 'Strategic developments',
        'Strategic developments_with_fatalities', 'Violence against civilians',
        'Violence against civilians_with_fatalities']
SCALES = {'country': (['ADMIN0'], 'country', None),
          'region': (['ADMIN0', 'ADMIN1'], 'region', 0.5),
          'district': (['ADMIN0', 'ADMIN1', 'ADMIN2'], 'admin2', 0.7)}


def prepare(file_key, dims, fill_zero):
    df = pd.read_parquet(f"{BASE}/fews_with_conflicts_{file_key}_v3fixed.parquet")
    df['period'] = df['period'].astype(str).str.zfill(6)
    df['CS_score'] = df['CS_score'].replace(0.0, np.nan)
    df = df.replace(['99', '88'], None)
    for c in COLS:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    months = pd.period_range('2016-01', '2024-12', freq='M').strftime('%Y%m')
    monthly = df.groupby(dims + ['period'])[COLS].sum(min_count=1).reset_index()
    parts = []
    for key, g in monthly.groupby(dims):
        g = g.set_index('period').reindex(months)
        lag = g[COLS].fillna(0).shift(1).rolling(3, min_periods=1).sum()  # 3 months before each month
        lag = lag.reset_index().rename(columns={'index': 'period'})
        for d, v in zip(dims, key if isinstance(key, tuple) else (key,)):
            lag[d] = v
        parts.append(lag)
    lag = pd.concat(parts)
    cs = df[df['CS_score'].notna()][dims + ['period', 'CS_score']].drop_duplicates(dims + ['period'])
    out = cs.merge(lag, on=dims + ['period'], how='left')
    if fill_zero:
        out = out.fillna(0.0)
    out = out[out['CS_score'].isin([1.0, 2.0, 3.0, 4.0, 5.0])]
    return out.sort_values(dims + ['period'])


def correlations(df, dims, changes):
    rows = []
    for key, g in df.groupby(dims):
        g = g.sort_values('period')
        rec = {'unit': ' - '.join(key) if isinstance(key, tuple) else key}
        for c in COLS:
            x, y = g['CS_score'].astype(float), g[c].astype(float)
            if changes:
                x, y = x.diff(), y.diff()
            t = pd.DataFrame({'x': x, 'y': y}).dropna()
            if t['x'].nunique() >= 2 and t['y'].nunique() >= 2 and (g[c] != 0).sum() >= 3:
                rec[c], rec['p_' + c] = spearmanr(t['x'], t['y'])
            else:
                rec[c], rec['p_' + c] = np.nan, np.nan
        rows.append(rec)
    tab = pd.DataFrame(rows).set_index('unit')
    pv = tab[['p_' + c for c in COLS]].values.astype(float).flatten()
    valid = ~np.isnan(pv)
    reject = np.zeros_like(pv, dtype=bool)
    reject[valid] = multipletests(pv[valid], alpha=0.05, method='fdr_bh')[0]
    sig = pd.DataFrame(reject.reshape(len(tab), len(COLS)), index=tab.index, columns=COLS)
    return tab[COLS], sig


records = []
for scale, (dims, file_key, thresh) in SCALES.items():
    d = prepare(file_key, dims, fill_zero=(scale == 'district'))
    lev, lev_sig = correlations(d, dims, changes=False)
    chg, chg_sig = correlations(d, dims, changes=True)
    lev_shown = lev.where(lev_sig)
    shown = (lev_shown['conflicts'] > 0) if thresh is None else (lev_shown['conflicts'] >= thresh)
    units = lev.index[shown.fillna(False)]
    cells = int(lev_sig.loc[units].sum().sum())
    cells_surv = int((lev_sig.loc[units] & chg_sig.loc[units] & (chg.loc[units] > 0)).sum().sum())
    dx = d.groupby(dims)['CS_score'].diff()
    dy = d.groupby(dims)['conflicts'].diff()
    pooled = pd.DataFrame({'dx': dx, 'dy': dy}).dropna()
    pr, pp = spearmanr(pooled['dx'], pooled['dy'])
    print(f"{scale}: units shown {len(units)}; significant cells shown {cells}; "
          f"still significant in changes {cells_surv}; "
          f"median rho (aggregate) levels {lev.loc[units, 'conflicts'].median():.2f}, "
          f"changes {chg.loc[units, 'conflicts'].median():.2f}; "
          f"pooled change rho, all units {pr:.3f} (p={pp:.1e}, n={len(pooled)})")
    for u in lev.index:
        records.append({'scale': scale, 'unit': u, 'shown_in_figure': u in set(units),
                        'rho_levels': lev.loc[u, 'conflicts'], 'sig_levels': bool(lev_sig.loc[u, 'conflicts']),
                        'rho_changes': chg.loc[u, 'conflicts'], 'sig_changes': bool(chg_sig.loc[u, 'conflicts'])})
pd.DataFrame(records).to_csv(OUT, index=False)
print(f"Saved {OUT}")
