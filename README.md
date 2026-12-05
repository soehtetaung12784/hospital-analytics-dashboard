# Multicenter Hospital Analytics Command Center

An interactive, 100% offline-capable HTML executive dashboard uniting all four analytical modules—**Descriptive Epidemiology**, **Morbidity & Mortality**, **Hospital Efficiency & Pabón Lasso**, and **Logistic Regression & Survival Analysis**—plus a **Daily Operations Monitor** across six tertiary hospitals ($N = 41,000$ WHO ICD-10 harmonized admissions; Jan–Dec 2026).

---

## Live Interactive Dashboard (GitHub Pages)

👉 **[Open Interactive Dashboard](https://<your-username>.github.io/hospital-analytics-dashboard/)**

*(Replace `<your-username>` with your GitHub username after enabling **Settings → Pages → Branch: `main` / `(root)`**.)*

### Interactive Capabilities
- **Hospital Scope Switcher:** Toggle instantaneously between **All Hospitals** ($N = 41,000$) and each of the **six individual hospitals** with live KPI card updates
- **5 Analytical Tabs:** Descriptive Epidemiology, Morbidity & Mortality, Efficiency & Pabón Lasso, Logistic Regression & Survival, and Daily Operations
- **100% Offline Ready:** Embeds the matching Plotly JS runtime inside `index.html`—no server, Python runtime, or internet connection required to view

---

## Full Dashboard Previews

### Part 1: Descriptive Epidemiology
![Dashboard Part 1 Descriptive](figures/dashboard_part1_descriptive.png)

### Part 2: Morbidity & Mortality Surveillance
![Dashboard Part 2 Morbidity & Mortality](figures/dashboard_part2_morbidity_mortality.png)

### Part 3: Hospital Operational Efficiency & Pabón Lasso
![Dashboard Part 3 Efficiency & Pabón Lasso](figures/dashboard_part3_efficiency_pabon_lasso.png)

### Part 4: Multivariable Logistic Regression & In-Hospital Survival
![Dashboard Part 4 Logistic & Survival](figures/dashboard_part4_logistic_survival.png)

### Part 5: Daily Operations & Active Bed Census Monitor
![Dashboard Part 5 Daily Operations](figures/dashboard_part5_daily_operations.png)

---

## Repository Structure

```text
hospital-analytics-dashboard/
├── index.html                                    # Self-contained offline interactive dashboard (GitHub Pages entry)
├── generate_dashboard.py                         # Portable Python script to regenerate index.html
├── figures/
│   ├── dashboard_part1_descriptive.png           # Full dashboard view (Banner + KPIs + Tabs + Charts)
│   ├── dashboard_part2_morbidity_mortality.png
│   ├── dashboard_part3_efficiency_pabon_lasso.png
│   ├── dashboard_part4_logistic_survival.png
│   └── dashboard_part5_daily_operations.png
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

## Regenerate Locally from Any Compatible Dataset

```bash
pip install -r requirements.txt
python generate_dashboard.py --input path/to/Master_Six_Hospital_WHO_ICD10_Dataset.csv --output index.html
```

## License

MIT License. See `LICENSE` for details.
