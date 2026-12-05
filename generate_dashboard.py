"""
Multicenter Hospital Analytics Dashboard Generator
==================================================
Builds a 100% self-contained, offline interactive HTML dashboard (index.html)
covering Parts 1-4 + Daily Operations across All Hospitals and each individual
hospital, using embedded Plotly JS.

Usage:
    python generate_dashboard.py --input data/Master_Six_Hospital_WHO_ICD10_Dataset.csv --output index.html
"""

import argparse
import json
import webbrowser
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import binomtest
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from plotly.offline import get_plotlyjs


PALETTE = ["#2563EB", "#DC2626", "#0D9488", "#7C3AED", "#D97706", "#16A34A"]
LAYOUT = dict(
    template="plotly_white",
    font=dict(family="Inter, Arial, sans-serif", size=12, color="#1E293B"),
    margin=dict(l=30, r=55, t=58, b=45),
    paper_bgcolor="white",
    plot_bgcolor="white",
)
PABON_OFFSETS = {
    "National Specialist & Trauma Hospital": (55, -36),
    "Apex Tertiary Medical Center": (65, 32),
    "Beacon Regional Referral Hospital": (-80, -34),
    "Harborview Teaching Hospital": (-85, 34),
    "Crestwood Medical & Surgical Center": (65, 34),
    "Valley General & Specialty Hospital": (-75, -32),
}


def shorten(txt, width=36):
    s = str(txt).strip()
    return s if len(s) <= width else s[: width - 1].rstrip() + "…"


def compute_km(times, events):
    order = np.argsort(times, kind="mergesort")
    t_s, e_s = times[order], events[order]
    uniq_t = np.unique(t_s)
    n, idx, rem = len(t_s), 0, len(t_s)
    at_risk, d_ev = np.empty(len(uniq_t)), np.empty(len(uniq_t))
    for k, tv in enumerate(uniq_t):
        st_i = idx
        while idx < n and t_s[idx] == tv:
            idx += 1
        d_ev[k], at_risk[k] = e_s[st_i:idx].sum(), rem
        rem -= (idx - st_i)
    return np.r_[0.0, uniq_t], np.r_[1.0, np.cumprod(1.0 - d_ev / at_risk)]


def fit_logistic(frame):
    X_df = pd.DataFrame({
        "Age (+10 yrs)": frame["age"] / 10.0,
        "Male sex": (frame["sex"] == "Male").astype(float),
        "ICU admission": frame["icu_admitted"].astype(float),
        "Comorbidities (+1)": frame["comorbidity_count"].astype(float),
        "Charlson (+1)": frame["charlson_index"].astype(float),
        "GCS (+1)": frame["gcs_score"].astype(float),
        "SBP (+10 mmHg)": frame["systolic_bp"] / 10.0,
        "Heart rate (+10)": frame["heart_rate"] / 10.0,
        "Creatinine (+1)": frame["serum_creatinine_mg_dl"].astype(float),
        "Hemoglobin (+1)": frame["hemoglobin_g_dl"].astype(float),
        "WBC (+1)": frame["wbc_10e9_l"].astype(float),
    }).dropna()
    y = frame.loc[X_df.index, "is_deceased"].to_numpy(dtype=float)
    X = np.column_stack([np.ones(len(y)), X_df.to_numpy(dtype=float)])
    beta = np.zeros(X.shape[1])
    for _ in range(35):
        p = 1.0 / (1.0 + np.exp(-np.clip(X @ beta, -30, 30)))
        w = np.clip(p * (1.0 - p), 1e-12, None)
        step = np.linalg.lstsq((X.T * w) @ X, X.T @ (y - p), rcond=None)[0]
        beta += step
        if np.max(np.abs(step)) < 1e-7:
            break
    p_hat = np.clip(1.0 / (1.0 + np.exp(-np.clip(X @ beta, -30, 30))), 1e-12, 1 - 1e-12)
    se = np.sqrt(np.maximum(np.diag(np.linalg.pinv((X.T * (p_hat * (1 - p_hat))) @ X)), 1e-16))
    return pd.DataFrame({
        "Predictor": list(X_df.columns),
        "aOR": np.exp(beta[1:]),
        "CI_low": np.exp(beta[1:] - 1.959964 * se[1:]),
        "CI_high": np.exp(beta[1:] + 1.959964 * se[1:]),
    })


def daily_census(frame, start_ts, end_ts):
    days = pd.date_range(start_ts, end_ts, freq="D")
    n_days = len(days)
    diff = np.zeros(n_days + 1, dtype=np.int64)
    a_idx = np.clip((frame["admission_date"] - start_ts).dt.days.to_numpy(), 0, n_days - 1)
    d_end = frame["discharge_date"].clip(lower=frame["admission_date"], upper=end_ts)
    e_idx = np.clip((d_end - start_ts).dt.days.to_numpy() + 1, 1, n_days)
    np.add.at(diff, a_idx, 1)
    np.add.at(diff, e_idx, -1)
    occ = np.cumsum(diff[:-1])
    adm = frame.groupby("admission_date").size().reindex(days, fill_value=0).to_numpy()
    dth = frame[frame["is_deceased"] == 1].groupby("admission_date").size().reindex(days, fill_value=0).to_numpy()
    return pd.DataFrame({"Date": days, "Admissions": adm, "Deaths": dth, "Occupied": occ})


def build_dashboard(data_file: Path, out_html: Path, open_browser: bool = True):
    df = pd.read_csv(data_file, low_memory=False)
    df["admission_date"] = pd.to_datetime(df["admission_date"], errors="coerce").dt.normalize()
    df["discharge_date"] = pd.to_datetime(df["discharge_date"], errors="coerce").dt.normalize()
    df["followup_days"] = (df["discharge_date"] - df["admission_date"]).dt.days.astype(float) + 1.0
    df["los_days"] = pd.to_numeric(df["length_of_stay_days"], errors="coerce")

    short_map = {
        "Apex Tertiary Medical Center": "Apex Tertiary (1000)",
        "National Specialist & Trauma Hospital": "National Trauma (1000)",
        "Beacon Regional Referral Hospital": "Beacon Regional (700)",
        "Harborview Teaching Hospital": "Harborview Teach (700)",
        "Crestwood Medical & Surgical Center": "Crestwood Med (500)",
        "Valley General & Specialty Hospital": "Valley General (500)",
    }
    df["hosp_short"] = df["hospital_name"].map(lambda x: short_map.get(x, str(x)[:22]))
    hosp_list = (
        df.groupby(["hospital_name", "bed_capacity"], as_index=False)
        .size().sort_values(["bed_capacity", "hospital_name"], ascending=[False, True])["hospital_name"].tolist()
    )
    hosp_colors = {h: PALETTE[i % len(PALETTE)] for i, h in enumerate(hosp_list)}
    start_ts, end_ts = df["admission_date"].min(), df["admission_date"].max()
    total_days = (end_ts - start_ts).days + 1

    views = ["All Hospitals"] + hosp_list
    payload = {}

    for v in views:
        sub = df if v == "All Hospitals" else df[df["hospital_name"] == v]
        beds = int(sub.groupby("hospital_name")["bed_capacity"].first().sum())
        occ_end = sub["discharge_date"].clip(lower=sub["admission_date"], upper=end_ts)
        occ_bd = int(((occ_end - sub["admission_date"]).dt.days + 1).sum())
        bor = 100.0 * occ_bd / (beds * total_days)

        kpis = {
            "adm": f"{len(sub):,}", "beds": f"{beds:,} active beds",
            "mort": f"{100*sub['is_deceased'].mean():.2f}%", "deaths": f"{int(sub['is_deceased'].sum()):,} deaths",
            "bor": f"{bor:.1f}%", "bdays": f"{occ_bd:,} bed-days",
            "los": f"{sub['los_days'].median():.1f} d", "iqr": f"IQR {sub['los_days'].quantile(0.25):.0f}–{sub['los_days'].quantile(0.75):.0f} d",
            "icu": f"{100*sub['icu_admitted'].mean():.1f}%", "icu_n": f"{int(sub['icu_admitted'].sum()):,} ICU cases",
            "cost": f"${sub['total_cost_usd'].median():,.0f}", "tot_cost": f"Total ${sub['total_cost_usd'].sum()/1e6:.1f}M",
        }

        top_dx = sub["who_icd_label"].value_counts().head(10).iloc[::-1]
        chap = sub["who_chapter_label"].value_counts().iloc[::-1]
        f1 = make_subplots(rows=1, cols=2, subplot_titles=("Top 10 WHO ICD-10 Primary Diagnoses", "Admissions by WHO ICD-10 Chapter"), horizontal_spacing=0.32)
        f1.add_trace(go.Bar(x=top_dx.values, y=[shorten(s, 34) for s in top_dx.index], orientation="h", marker_color="#2563EB",
                            text=[f" {c:,} ({100*c/len(sub):.1f}%)" for c in top_dx.values], textposition="outside", cliponaxis=False), row=1, col=1)
        f1.add_trace(go.Bar(x=chap.values, y=[shorten(s, 34) for s in chap.index], orientation="h", marker_color="#0D9488",
                            text=[f" {c:,} ({100*c/len(sub):.1f}%)" for c in chap.values], textposition="outside", cliponaxis=False), row=1, col=2)
        f1.update_xaxes(title_text="Admissions", range=[0, top_dx.values.max() * 1.42], row=1, col=1)
        f1.update_xaxes(title_text="Admissions", range=[0, chap.values.max() * 1.42], row=1, col=2)
        f1.update_yaxes(automargin=True)
        f1.update_layout(**LAYOUT, height=480, showlegend=False)

        m_rows = []
        for h, g in sub.groupby("hospital_name"):
            a, d = len(g), int(g["is_deceased"].sum())
            ci = binomtest(d, a).proportion_ci(confidence_level=0.95, method="exact")
            m_rows.append({"H": g["hosp_short"].iloc[0], "Full": h, "R": 100*d/a, "Lo": 100*ci.low, "Hi": 100*ci.high, "D": d, "A": a})
        mdf = pd.DataFrame(m_rows).sort_values("R").reset_index(drop=True)
        cfr = sub.groupby("who_icd_label", as_index=False).agg(A=("is_deceased", "size"), D=("is_deceased", "sum"))
        cfr["CFR"] = 100 * cfr["D"] / cfr["A"]
        cfr = cfr.sort_values("CFR", ascending=False).head(10).iloc[::-1]

        f2 = make_subplots(rows=1, cols=2, subplot_titles=("In-Hospital Mortality % (95% Exact Binomial CI)", "Top 10 Case-Fatality Rate (%) Diagnoses"), horizontal_spacing=0.34)
        f2.add_trace(go.Scatter(x=mdf["R"], y=mdf["H"], mode="markers",
                                error_x=dict(type="data", array=mdf["Hi"]-mdf["R"], arrayminus=mdf["R"]-mdf["Lo"], color="#334155", thickness=2.2, width=6),
                                marker=dict(size=12, color=[hosp_colors[h] for h in mdf["Full"]], line=dict(width=1.5, color="white"))), row=1, col=1)
        f2.add_trace(go.Scatter(x=mdf["Hi"]+0.18, y=mdf["H"], mode="text",
                                text=[f"{r['R']:.2f}% ({r['D']:,}/{r['A']:,})" for _, r in mdf.iterrows()],
                                textposition="middle right", textfont=dict(size=11, color="#1E293B"), hoverinfo="skip"), row=1, col=1)
        f2.add_trace(go.Bar(x=cfr["CFR"], y=[shorten(s, 34) for s in cfr["who_icd_label"]], orientation="h", marker_color="#B44A4A",
                            text=[f" {r['CFR']:.1f}% (n={int(r['D'])})" for _, r in cfr.iterrows()], textposition="outside", cliponaxis=False), row=1, col=2)
        f2.update_xaxes(title_text="Mortality Rate (%)", range=[0, max(9.5, mdf["Hi"].max() * 1.48)], row=1, col=1)
        f2.update_xaxes(title_text="Case-Fatality Rate (%)", range=[0, cfr["CFR"].max() * 1.38], row=1, col=2)
        f2.update_yaxes(automargin=True)
        f2.update_layout(**LAYOUT, height=490, showlegend=False)

        erows = []
        for h, g in sub.groupby("hospital_name"):
            hb = int(g["bed_capacity"].iloc[0])
            eo = float(((g["discharge_date"].clip(lower=g["admission_date"], upper=end_ts) - g["admission_date"]).dt.days + 1).sum())
            comp = g[g["discharge_date"] <= end_ts]
            erows.append({"H": h, "S": g["hosp_short"].iloc[0], "BOR": 100*eo/(hb*total_days), "BTR": len(comp)/hb, "ALOS": float(comp["los_days"].mean())})
        edf = pd.DataFrame(erows)
        mean_bor, mean_btr = edf["BOR"].mean(), edf["BTR"].mean()
        dc = sub.groupby("department", as_index=False).agg(C=("total_cost_usd", "sum"), L=("los_days", "sum"), ICU=("icu_admitted", lambda s: 100*s.mean()))
        dc["CPD"] = dc["C"] / dc["L"]
        dc = dc.sort_values("CPD")

        f3 = make_subplots(rows=1, cols=2, subplot_titles=(f"Pabón Lasso (Mean BOR={mean_bor:.1f}%, Mean BTR={mean_btr:.2f})", "Cost per Occupied Bed-Day by Department (USD)"), horizontal_spacing=0.22)
        bx0, bx1, by0, by1 = 48, 82, 5.5, 11.2
        f3.add_shape(type="rect", x0=mean_bor, x1=bx1, y0=mean_btr, y1=by1, fillcolor="rgba(16,185,129,0.08)", line_width=0, layer="below", row=1, col=1)
        f3.add_shape(type="rect", x0=bx0, x1=mean_bor, y0=by0, y1=mean_btr, fillcolor="rgba(239,68,68,0.06)", line_width=0, layer="below", row=1, col=1)
        f3.add_vline(x=mean_bor, line_dash="dash", line_color="#EA580C", line_width=1.6, row=1, col=1)
        f3.add_hline(y=mean_btr, line_dash="dash", line_color="#EA580C", line_width=1.6, row=1, col=1)
        f3.add_trace(go.Scatter(x=edf["BOR"], y=edf["BTR"], mode="markers",
                                marker=dict(size=15, color=[hosp_colors[h] for h in edf["H"]], line=dict(width=2, color="white")),
                                customdata=edf[["S", "ALOS"]],
                                hovertemplate="<b>%{customdata[0]}</b><br>BOR: %{x:.1f}%<br>BTR: %{y:.2f}<br>ALOS: %{customdata[1]:.1f}d<extra></extra>"), row=1, col=1)
        for _, r in edf.iterrows():
            ax_off, ay_off = PABON_OFFSETS.get(r["H"], (40, -25))
            f3.add_annotation(x=r["BOR"], y=r["BTR"], xref="x1", yref="y1",
                              text=f"<b>{r['S']}</b><br>BOR {r['BOR']:.1f}% | BTR {r['BTR']:.2f}",
                              showarrow=True, arrowhead=0, arrowcolor="#64748B", arrowwidth=1.2,
                              ax=ax_off, ay=ay_off, font=dict(size=10, color="#0F172A"),
                              bgcolor="rgba(255,255,255,0.92)", bordercolor=hosp_colors[r["H"]], borderwidth=1.2, borderpad=3)
        f3.add_trace(go.Bar(x=dc["CPD"], y=dc["department"], orientation="h", marker_color="#0D9488",
                            text=[f" ${r['CPD']:,.0f}/d (ICU {r['ICU']:.0f}%)" for _, r in dc.iterrows()], textposition="outside", cliponaxis=False), row=1, col=2)
        f3.update_xaxes(title_text="Bed Occupancy Rate (BOR, %)", range=[bx0, bx1], row=1, col=1)
        f3.update_yaxes(title_text="Bed Turnover Rate (disch/bed/yr)", range=[by0, by1], row=1, col=1)
        f3.update_xaxes(title_text="USD per Occupied Bed-Day", range=[0, dc["CPD"].max() * 1.42], row=1, col=2)
        f3.update_yaxes(automargin=True)
        f3.update_layout(**LAYOUT, height=500, showlegend=False)

        f4 = make_subplots(rows=1, cols=2, subplot_titles=("Kaplan–Meier Survival Curves (Days 0–120)", "Adjusted Odds Ratios (95% CI)"), horizontal_spacing=0.22)
        for h, g in sub.groupby("hospital_name"):
            tx, sy = compute_km(g["followup_days"].to_numpy(), g["is_deceased"].to_numpy())
            m = tx <= 120
            f4.add_trace(go.Scatter(x=tx[m], y=sy[m], mode="lines", line_shape="hv", name=g["hosp_short"].iloc[0],
                                    line=dict(width=2.2, color=hosp_colors[h])), row=1, col=1)
        lr = fit_logistic(sub).iloc[::-1]
        lr_cols = ["#DC2626" if r["CI_low"] > 1 else ("#0D9488" if r["CI_high"] < 1 else "#64748B") for _, r in lr.iterrows()]
        f4.add_vline(x=1.0, line_dash="dash", line_color="#94A3B8", row=1, col=2)
        f4.add_trace(go.Scatter(x=lr["aOR"], y=lr["Predictor"], mode="markers", showlegend=False,
                                error_x=dict(type="data", array=lr["CI_high"]-lr["aOR"], arrayminus=lr["aOR"]-lr["CI_low"], color="#334155", thickness=1.8),
                                marker=dict(size=9, color=lr_cols)), row=1, col=2)
        f4.update_yaxes(range=[0.5, 1.02], title_text="Survival Probability", row=1, col=1)
        f4.update_xaxes(title_text="Days Since Admission", row=1, col=1)
        f4.update_xaxes(title_text="Adjusted OR (95% CI)", row=1, col=2)
        f4.update_layout(**LAYOUT, height=500, legend=dict(orientation="h", y=-0.18))

        ddf = daily_census(sub, start_ts, end_ts)
        ddf["BOR"] = 100.0 * ddf["Occupied"] / beds
        ddf["MA7"] = ddf["Admissions"].rolling(7, min_periods=1).mean()
        f5 = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.12,
                           subplot_titles=("Daily Admissions & In-Hospital Deaths", "Daily Active Bed Occupancy Rate (BOR %)"))
        f5.add_trace(go.Bar(x=ddf["Date"], y=ddf["Admissions"], name="Daily Admissions", marker_color="rgba(37,99,235,0.35)"), row=1, col=1)
        f5.add_trace(go.Scatter(x=ddf["Date"], y=ddf["MA7"], name="7-Day Moving Avg", line=dict(color="#17365D", width=2.2)), row=1, col=1)
        f5.add_trace(go.Scatter(x=ddf["Date"], y=ddf["Deaths"], name="Daily Deaths", line=dict(color="#DC2626", width=1.8)), row=1, col=1)
        f5.add_trace(go.Scatter(x=ddf["Date"], y=ddf["BOR"], name="Daily BOR (%)", fill="tozeroy",
                                line=dict(color="#0D9488", width=2.2), fillcolor="rgba(13,148,136,0.14)"), row=2, col=1)
        f5.add_hline(y=85, line_dash="dot", line_color="#DC2626", row=2, col=1)
        f5.update_yaxes(title_text="Count", row=1, col=1)
        f5.update_yaxes(title_text="BOR (%)", row=2, col=1)
        f5.update_layout(**LAYOUT, height=560, legend=dict(orientation="h", y=1.08))

        payload[v] = {
            "kpis": kpis, "p1": json.loads(f1.to_json()), "p2": json.loads(f2.to_json()),
            "p3": json.loads(f3.to_json()), "p4": json.loads(f4.to_json()), "p5": json.loads(f5.to_json()),
        }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Multicenter Hospital Analytics Dashboard</title>
<script>{get_plotlyjs()}</script>
<style>
  body {{ margin:0; font-family:Inter,Arial,sans-serif; background:#F4F7FB; color:#0F172A; }}
  .wrap {{ max-width:1460px; margin:0 auto; padding:20px; }}
  .hero {{ background:linear-gradient(135deg,#17365D,#24528A); color:#fff; padding:20px 26px; border-radius:14px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; }}
  .hero h1 {{ margin:0; font-size:22px; }}
  .hero p {{ margin:4px 0 0; font-size:13px; opacity:0.88; }}
  select {{ padding:9px 14px; border-radius:8px; border:none; font-size:14px; font-weight:600; color:#17365D; cursor:pointer; }}
  .kpis {{ display:grid; grid-template-columns:repeat(6,1fr); gap:12px; margin:16px 0; }}
  .card {{ background:#fff; border-radius:12px; padding:14px 16px; border-left:4px solid #17365D; box-shadow:0 2px 8px rgba(15,23,42,0.06); }}
  .lbl {{ font-size:11px; font-weight:700; color:#64748B; text-transform:uppercase; }}
  .val {{ font-size:22px; font-weight:700; margin:4px 0 2px; }}
  .sub {{ font-size:12px; color:#475569; }}
  .tabs {{ display:flex; gap:8px; flex-wrap:wrap; margin-bottom:14px; }}
  .tab {{ background:#fff; border:1px solid #CBD5E1; border-radius:10px; padding:9px 16px; font-weight:600; color:#334155; cursor:pointer; }}
  .tab.active {{ background:#17365D; color:#fff; border-color:#17365D; }}
  .chart-box {{ background:#fff; border-radius:14px; padding:16px; box-shadow:0 2px 10px rgba(15,23,42,0.06); }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div>
      <h1>🏥 Multicenter Hospital Analytics Command Center</h1>
      <p>WHO ICD-10 (2019) Harmonized Cohort | {start_ts:%d %b %Y} – {end_ts:%d %b %Y} ({total_days} days)</p>
    </div>
    <select id="hospSelect" onchange="render()">
      {''.join(f'<option value="{v}">{v}</option>' for v in views)}
    </select>
  </div>
  <div class="kpis" id="kpiStrip"></div>
  <div class="tabs">
    <button class="tab active" onclick="setTab('p1',this)">📊 Part 1: Descriptive</button>
    <button class="tab" onclick="setTab('p2',this)">🩺 Part 2: Morbidity & Mortality</button>
    <button class="tab" onclick="setTab('p3',this)">⚙️ Part 3: Efficiency & Pabón Lasso</button>
    <button class="tab" onclick="setTab('p4',this)">📈 Part 4: Logistic & Survival</button>
    <button class="tab" onclick="setTab('p5',this)">📅 Daily Operations</button>
  </div>
  <div class="chart-box"><div id="chart"></div></div>
</div>
<script>
const DATA = {json.dumps(payload)};
let currentTab = 'p1';
function setTab(t, btn) {{
  currentTab = t;
  document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  render();
}}
function render() {{
  const v = document.getElementById('hospSelect').value;
  const k = DATA[v].kpis;
  const items = [
    ['Admissions', k.adm, k.beds, '#2563EB'],
    ['Mortality', k.mort, k.deaths, '#DC2626'],
    ['Occupancy (BOR)', k.bor, k.bdays, '#0D9488'],
    ['Median LOS', k.los, k.iqr, '#7C3AED'],
    ['ICU Rate', k.icu, k.icu_n, '#D97706'],
    ['Median Cost', k.cost, k.tot_cost, '#16A34A']
  ];
  document.getElementById('kpiStrip').innerHTML = items.map(i =>
    `<div class="card" style="border-left-color:${{i[3]}}"><div class="lbl">${{i[0]}}</div><div class="val">${{i[1]}}</div><div class="sub">${{i[2]}}</div></div>`
  ).join('');
  const fig = DATA[v][currentTab];
  Plotly.newPlot('chart', fig.data, fig.layout, {{responsive: true}});
}}
render();
</script>
</body>
</html>"""
    out_html.write_text(html, encoding="utf-8")
    print(f"Dashboard saved to: {out_html}")
    if open_browser:
        webbrowser.open(out_html.resolve().as_uri())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build offline Multicenter Hospital Analytics Dashboard")
    parser.add_argument("--input", type=Path, default=Path("Master_Six_Hospital_WHO_ICD10_Dataset.csv"))
    parser.add_argument("--output", type=Path, default=Path("index.html"))
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    build_dashboard(args.input, args.output, open_browser=not args.no_open)
