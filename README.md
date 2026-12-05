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
![Dashboard Part 1 Descriptive] <img width="4800" height="2940" alt="dashboard_part1_descriptive" src="https://github.com/user-attachments/assets/10abd0fa-8d55-4a86-8135-df1fff142669" />


### Part 2: Morbidity & Mortality Surveillance
![Dashboard Part 2 Morbidity & Mortality] <img width="4800" height="2940" alt="dashboard_part2_morbidity_mortality" src="https://github.com/user-attachments/assets/6a6d5e3e-b658-431a-9952-f2e6e554661c" />


### Part 3: Hospital Operational Efficiency & Pabón Lasso
![Dashboard Part 3 Efficiency & Pabón Lasso] <img width="4800" height="2940" alt="dashboard_part3_efficiency_pabon_lasso" src="https://github.com/user-attachments/assets/b2c873c3-c16c-45e6-8b5e-9b3b8c47a3cd" />


### Part 4: Multivariable Logistic Regression & In-Hospital Survival
![Dashboard Part 4 Logistic & Survival] <img width="4800" height="2940" alt="dashboard_part4_logistic_survival" src="https://github.com/user-attachments/assets/f23523f9-5966-4541-bee4-7351ff669f10" />


### Part 5: Daily Operations & Active Bed Census Monitor
![Dashboard Part 5 Daily Operations] <img width="4800" height="2940" alt="dashboard_part5_daily_operations" src="https://github.com/user-attachments/assets/2e225b18-9490-4353-8e2a-7db3ff1190cc" />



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
