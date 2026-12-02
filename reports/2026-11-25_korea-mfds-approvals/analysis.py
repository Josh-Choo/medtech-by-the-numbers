"""리포트 #3: 한국 의료기기 허가 10년 — 등급별, 국내 제조 vs 수입.

실행: python reports/2026-11-25_korea-mfds-approvals/analysis.py

핵심 질문: 지난 10년 한국 식약처 의료기기 허가는 어떻게 바뀌었나?
          (건수, 위험 등급, 국내 제조 vs 수입)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

import pandas as pd
from config import DATA_TABLEAU
from chart_style import new_chart, save_chart, thousands, SERIES, SEQUENTIAL, MUTED_BAR, INK_2, INK_MUTED
from fetch_mfds import load, SOURCE_LABEL

AS_OF = "2026-11-25"  # 데이터 받은 날짜 = 데이터 기준일
CHARTS = HERE / "charts"
OUTPUT = HERE / "output"
OUTPUT.mkdir(exist_ok=True)
YEARS = range(2016, 2026)  # 다 끝난 해(2025년)까지만
NOTE = "Includes notifications, certifications and approvals; cancelled or withdrawn licenses included"

# ── 1. 데이터 ─────────────────────────────────────────
df = load(AS_OF)
df = df[df["GRADE"].isin(["1", "2", "3", "4"])].copy()
df["grade"] = "Class " + df["GRADE"]
# 허가번호의 '신·인·허' = 신고(1등급) · 인증(주로 2등급) · 허가(3·4등급)
df["license"] = df["PRDUCT_PRMISN_NO"].fillna("").str.replace(" ", "").str.extract(r"(?:제|수)(허|인|신)")[0].map(
    {"신": "Notification", "인": "Certification", "허": "Approval"})
full = df[df["permit_year"].isin(YEARS)]
known = full[full["route"] != "Unknown"]

# ── 2. 숫자 정리 (SQL로 치면 GROUP BY permit_year, grade / route) ──
by_grade = pd.crosstab(full["permit_year"], full["grade"])
by_route = pd.crosstab(known["permit_year"], known["route"])
import_share = by_route["Imported"] / by_route.sum(axis=1)
high = known[known["GRADE"].isin(["3", "4"])]
high_route = pd.crosstab(high["permit_year"], high["route"])
high_domestic_share = high_route["Manufactured"] / high_route.sum(axis=1)
mix_2025 = pd.crosstab(known[known["permit_year"] == 2025]["route"],
                       known[known["permit_year"] == 2025]["grade"], normalize="index")

# 2026년 연초~기준일 비교 (같은 기간끼리)
cutoff = pd.Timestamp(AS_OF).strftime("%m%d")
ytd = {y: int(((df["permit_year"] == y) & (df["PRMISN_DT"].dt.strftime("%m%d") < cutoff)).sum())
       for y in (2024, 2025, 2026)}

print("Total by year:", by_grade.sum(axis=1).to_dict())
print("\nBy grade:\n", by_grade.to_string())
print("\nClass 1 share (%):", (by_grade["Class 1"] / by_grade.sum(axis=1) * 100).round(1).to_dict())
print("\nBy route:\n", by_route.to_string())
print("Imported share (%):", (import_share * 100).round(1).to_dict())
print("Unknown route share 2025 (%):", round((full["route"] == "Unknown")[full["permit_year"] == 2025].mean() * 100, 1))
print("\nClass 3–4 by route:\n", high_route.to_string())
print("Class 3–4 domestic share (%):", (high_domestic_share * 100).round(1).to_dict())
print("\n2025 grade mix by route (%):\n", (mix_2025 * 100).round(1).to_string())
print("\nLicense type by grade (2016–2025):\n", pd.crosstab(full["grade"], full["license"]).to_string())
print("\nYTD (Jan 1 – before", AS_OF, "):", ytd)
print("IVD share 2025 (%):", round(full[full["permit_year"] == 2025]["is_ivd"].mean() * 100, 1))

# ── 3. 차트 ───────────────────────────────────────────
GRADE_COLORS = {"Class 1": SEQUENTIAL[1], "Class 2": SEQUENTIAL[3], "Class 3": SEQUENTIAL[5], "Class 4": SEQUENTIAL[6]}


def chart_by_grade(size, path):
    fig, ax = new_chart("Korea licenses 7,000–8,000 devices a year, mostly low risk",
                        "Korea MFDS medical device licenses per year by risk class, 2016–2025", size)
    bottom = pd.Series(0, index=by_grade.index)
    for g, color in GRADE_COLORS.items():
        ax.bar(by_grade.index, by_grade[g], bottom=bottom, color=color, width=0.65, label=g)
        bottom += by_grade[g]
    for y in (2016, 2025):
        ax.annotate(f"{bottom.loc[y]:,}", (y, bottom.loc[y]), xytext=(0, 4), textcoords="offset points",
                    ha="center", fontsize=10, color=INK_2)
    ax.set_xticks(list(YEARS))
    ax.legend(loc="upper center", ncol=4, fontsize=10)
    ax.set_ylim(0, bottom.max() * 1.22)
    thousands(ax)
    save_chart(fig, path, source=SOURCE_LABEL, as_of=AS_OF, note="Class 1 = lowest risk, Class 4 = highest")


def chart_import_share(size, path):
    fig, ax = new_chart("Korean-made devices have caught up with imports",
                        "Share of Korea MFDS device licenses for imported vs. domestically made devices, 2016–2025",
                        size)
    dom = 1 - import_share
    ax.plot(import_share.index, import_share * 100, color=MUTED_BAR, linewidth=2.2)
    ax.plot(dom.index, dom * 100, color=SERIES[0], linewidth=2.8)
    for s, label, color in [(import_share, "Imported", INK_MUTED), (dom, "Made in Korea", SERIES[0])]:
        ax.annotate(f"{label}  {s.loc[2025]:.0%}", (2025, s.loc[2025] * 100),
                    xytext=(6, -8 if s is dom else 8), textcoords="offset points", va="center",
                    fontsize=10, color=color, fontweight="bold" if s is dom else None)
        ax.annotate(f"{s.loc[2016]:.0%}", (2016, s.loc[2016] * 100), xytext=(-6, 0),
                    textcoords="offset points", ha="right", va="center", fontsize=10, color=color)
    ax.axhline(50, color=INK_MUTED, linewidth=1, linestyle="--")
    ax.set_xticks(list(YEARS))
    ax.set_xlim(2015.3, 2027.6)
    ax.set_ylim(30, 70)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    save_chart(fig, path, source=SOURCE_LABEL, as_of=AS_OF,
               note="Route from license number; licenses with no route marked (up to 3%) excluded")


def chart_high_risk(size, path):
    fig, ax = new_chart("Four in five high-risk licenses go to Korean-made devices",
                        "Share of each risk class licensed to domestically made devices, 2025", size,
                        label_width=1.0)
    k25 = known[known["permit_year"] == 2025]
    share = pd.crosstab(k25["grade"], k25["route"], normalize="index")["Manufactured"][::-1]
    counts = pd.crosstab(k25["grade"], k25["route"])[::-1]
    colors = [SERIES[0] if g in ("Class 3", "Class 4") else MUTED_BAR for g in share.index]
    ax.barh(share.index, share * 100, color=colors, height=0.6)
    for i, g in enumerate(share.index):
        n_dom, n_all = counts.loc[g, "Manufactured"], counts.loc[g].sum()
        ax.annotate(f"{share[g]:.0%}  ({n_dom:,} of {n_all:,})", (share[g] * 100, i), xytext=(4, 0),
                    textcoords="offset points", va="center", fontsize=10, color=INK_2)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    save_chart(fig, path, source=SOURCE_LABEL, as_of=AS_OF, note="Class 1 = lowest risk, Class 4 = highest")


for old in CHARTS.glob("*.png"):
    old.unlink()
for size, suffix in [("wide", ""), ("portrait", "_portrait")]:
    chart_by_grade(size, CHARTS / f"01_licenses_by_class{suffix}.png")
    chart_import_share(size, CHARTS / f"02_domestic_vs_imported{suffix}.png")
    chart_high_risk(size, CHARTS / f"03_high_risk_domestic_share{suffix}.png")

# ── 4. 결과 저장 (공통 형식: src/tableau.py) ─────────────
from tableau import save_tidy

rows = [("by_class", g, y, "licenses", v, "count") for (y, g), v in by_grade.stack().items()]
rows += [("by_route", r, y, "licenses", v, "count") for (y, r), v in by_route.stack().items()]
rows += [("class3_4_by_route", r, y, "licenses", v, "count") for (y, r), v in high_route.stack().items()]
save_tidy(rows, topic="korea_mfds_approvals", source=SOURCE_LABEL, as_of=AS_OF, output_dir=OUTPUT)
