"""리포트 #2: 한국은 FDA 510(k) 미국 밖 2위 — 무엇이 바뀌고 있나.

실행: python reports/2026-11-20_510k-by-country/analysis.py

핵심 질문: 한국은 510(k)에서 몇 위이고, 2023년 이후 줄어든 건 어느 분야이며,
          허가까지 걸리는 시간은 미국·중국 신청자와 비교해 어떤가?
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

import pandas as pd
from config import DATA_TABLEAU
from chart_style import new_chart, save_chart, thousands, SERIES, MUTED_BAR, INK_2, INK_MUTED
from fetch_openfda import count_by_year, records, last_updated

AS_OF = "2026-11-20"  # 데이터 받은 날짜 = 데이터 기준일. 같은 날짜면 저장된 원본을 다시 써요.
CHARTS = HERE / "charts"
OUTPUT = HERE / "output"
OUTPUT.mkdir(exist_ok=True)
YEARS = range(2016, 2026)  # 다 끝난 해(2025년)까지만
SOURCE_LABEL = "U.S. FDA via openFDA, 510(k) database"
NOTE = "Country = applicant's address; De Novo excluded"

COUNTRY = {
    "US": "United States", "CN": "China", "KR": "South Korea", "DE": "Germany", "IL": "Israel",
    "JP": "Japan", "CH": "Switzerland", "FR": "France", "GB": "United Kingdom", "TW": "Taiwan",
    "IT": "Italy", "CA": "Canada", "MY": "Malaysia", "SE": "Sweden", "NL": "Netherlands",
    "IE": "Ireland", "DK": "Denmark", "IN": "India", "BE": "Belgium", "AU": "Australia",
}
IMPLANT_CODES = {"DZE": "Dental implant", "NHA": "Implant abutment"}
ENERGY_CODES = {"GEI": "Electrosurgical device", "GEX": "Surgical laser"}

# ── 1. 데이터 ─────────────────────────────────────────
# (1) 국가별 건수: openFDA count 기능 (SQL의 GROUP BY year, country)
#     openFDA 510k 데이터에는 De Novo 허가(decision_code DENG)도 섞여 있어서 빼요.
all_ = count_by_year("510k", "country_code", "decision_date", YEARS, as_of=AS_OF)
denovo = count_by_year("510k", "country_code", "decision_date", YEARS,
                       extra_search="decision_code:DENG", as_of=AS_OF)
cnt = all_.merge(denovo, on=["year", "term"], how="left", suffixes=("", "_dn")).fillna({"count_dn": 0})
cnt["count"] = (cnt["count"] - cnt["count_dn"]).astype(int)
cnt = cnt.rename(columns={"term": "country"})[["year", "country", "count"]].query("count > 0")
pivot = cnt.pivot_table(index="year", columns="country", values="count", fill_value=0).astype(int)

# (2) 개별 기록: 한국·중국·미국 (허가 소요 기간, 분야, 제품코드를 보려고)
FIELDS = ["k_number", "applicant", "country_code", "date_received", "decision_date", "decision_code",
          "product_code", "advisory_committee_description"]
rec = pd.concat([records("510k", f"decision_date:[20160101 TO 20251231] AND country_code:{c}",
                         as_of=AS_OF)[FIELDS] for c in ["KR", "CN", "US"]], ignore_index=True)
rec = rec[rec["decision_code"] != "DENG"].copy()
for col in ["date_received", "decision_date"]:
    rec[col] = pd.to_datetime(rec[col])
rec["year"] = rec["decision_date"].dt.year
rec["days"] = (rec["decision_date"] - rec["date_received"]).dt.days  # 접수일 → 결정일
kr = rec[rec["country_code"] == "KR"]

# ── 2. 숫자 정리 ──────────────────────────────────────
total = pivot.sum(axis=1)
non_us_share = 1 - pivot["US"] / total
y25 = pivot.loc[2025].drop("US").sort_values(ascending=False)
rank_kr = {y: int(pivot.loc[y].drop("US").rank(ascending=False, method="min")["KR"]) for y in YEARS}

# 한국 분야별 (심사 패널)
PANELS = {"Dental": "Dental", "General, Plastic Surgery": "General & plastic surgery",
          "Radiology": "Radiology", "Orthopedic": "Orthopedic"}
kr_panel = pd.crosstab(kr["year"], kr["advisory_committee_description"])
kr_panel = kr_panel[list(PANELS)].rename(columns=PANELS).assign(
    Other=pd.crosstab(kr["year"], kr["advisory_committee_description"]).sum(axis=1)
    - kr_panel[list(PANELS)].sum(axis=1))
kr_codes = pd.crosstab(kr["year"], kr["product_code"])
implants = kr_codes[list(IMPLANT_CODES)].sum(axis=1)
energy = kr_codes[list(ENERGY_CODES)].sum(axis=1)

# 허가 소요 기간 중앙값 (SQL로 치면 PERCENTILE_CONT(0.5) ... GROUP BY year, country)
days = rec.pivot_table(index="year", columns="country_code", values="days", aggfunc="median")
days_2325 = rec[rec["year"].between(2023, 2025)].groupby("country_code")["days"].median()

print("510(k) updated:", last_updated("510k"))
print("\nTotal:", total.to_dict())
print("Non-US share (%):", (non_us_share * 100).round(1).to_dict())
print("Korea rank outside US:", rank_kr)
print("\nTop non-US 2025:\n", y25.head(10).to_string())
print("\nKR total:", pivot["KR"].to_dict())
print("\nKR by panel:\n", kr_panel.to_string())
print("\nKR dental implants + abutments:", implants.to_dict())
print("KR electrosurgical + laser:", energy.to_dict())
print("KR ultrasound (IYN):", kr_codes.get("IYN").to_dict())
print("KR distinct applicants:", kr.groupby("year")["applicant"].nunique().to_dict())
print("\nMedian days to decision:\n", days.to_string())
print("Median days 2023–2025:", days_2325.to_dict())
recent = rec[rec["year"].between(2023, 2025)]
print("Median days 2023–2025 by panel:\n",
      recent.pivot_table(index="advisory_committee_description", columns="country_code",
                         values="days", aggfunc="median").loc[list(PANELS)].to_string())
top5 = kr[kr["year"] == 2025]["applicant"].value_counts()  # 회사 이름은 리포트에 쓰지 않아요
print(f"KR 2025: {len(top5)} companies, top-5 share {top5.head(5).sum() / top5.sum():.1%}")

# ── 3. 차트 ───────────────────────────────────────────
def chart_top_2025(size, path):
    top = y25.head(10)[::-1]
    fig, ax = new_chart("South Korea is the No. 2 source of 510(k)s outside the U.S.",
                        "510(k) clearances in 2025 by applicant country, top 10 outside the U.S.",
                        size, label_width=1.5)
    labels = [COUNTRY.get(c, c) for c in top.index]
    colors = [SERIES[0] if c == "KR" else MUTED_BAR for c in top.index]
    ax.barh(labels, top.values, color=colors, height=0.6)
    for i, v in enumerate(top.values):
        ax.annotate(f"{v:,}", (v, i), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=10, color=INK_2)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.set_xlim(0, top.max() * 1.15)
    thousands(ax, "x")
    save_chart(fig, path, source=SOURCE_LABEL, as_of=AS_OF, note=NOTE)


def chart_kr_panels(size, path):
    fig, ax = new_chart("Korea's 2023 peak, and the drop since, were mostly dental",
                        "510(k) clearances to South Korean applicants by FDA review panel, 2016–2025", size)
    colors = {"Dental": SERIES[0], "General & plastic surgery": SERIES[1]}
    nudge = {"Radiology": 10, "General & plastic surgery": -3, "Orthopedic": 0, "Other": 0}
    for p in kr_panel.columns:
        s = kr_panel[p]
        color = colors.get(p, MUTED_BAR)
        ax.plot(s.index, s.values, color=color, linewidth=2.5 if p in colors else 1.8)
        ax.annotate(f"{p}  {s.loc[2025]}", (2025, s.loc[2025]), xytext=(6, nudge.get(p, 0)),
                    textcoords="offset points", va="center", fontsize=10,
                    color=color if p in colors else INK_MUTED, fontweight="bold" if p in colors else None)
    ax.annotate(f"Dental implants & abutments:\n{implants.loc[2023]} in 2023 → {implants.loc[2025]} in 2025",
                (2023, kr_panel.loc[2023, "Dental"]), xytext=(2017.2, 66), textcoords="data",
                va="center", fontsize=9, color=INK_MUTED,
                arrowprops=dict(arrowstyle="-", color=INK_MUTED, linewidth=0.8))
    ax.set_xticks(list(YEARS))
    ax.set_xlim(2015.6, 2028.2)
    ax.set_ylim(0, None)
    save_chart(fig, path, source=SOURCE_LABEL, as_of=AS_OF, note="Panel = FDA lead review panel")


def chart_days(size, path):
    fig, ax = new_chart("Korean 510(k)s take about a month longer",
                        "Median days from submission to 510(k) decision, by applicant country, 2016–2025", size)
    style = {"KR": (SERIES[0], 2.5), "CN": (SERIES[1], 2.5), "US": (MUTED_BAR, 2.2)}
    nudge = {"CN": 6, "US": -7, "KR": 0}
    for c, (color, lw) in style.items():
        s = days[c]
        ax.plot(s.index, s.values, color=color, linewidth=lw)
        ax.annotate(f"{COUNTRY[c]}  {s.loc[2025]:.0f}", (2025, s.loc[2025]), xytext=(6, nudge[c]),
                    textcoords="offset points", va="center", fontsize=10,
                    color=color if color != MUTED_BAR else INK_MUTED,
                    fontweight="bold" if color != MUTED_BAR else None)
    ax.set_xticks(list(YEARS))
    ax.set_xlim(2015.6, 2027.6)
    ax.set_ylim(0, 220)
    save_chart(fig, path, source=SOURCE_LABEL, as_of=AS_OF,
               note="Includes time applicants spend answering FDA questions")


for old in CHARTS.glob("*.png"):  # 이전 버전 차트 정리
    old.unlink()
for size, suffix in [("wide", ""), ("portrait", "_portrait")]:
    chart_top_2025(size, CHARTS / f"01_top_countries_2025{suffix}.png")
    chart_kr_panels(size, CHARTS / f"02_korea_by_panel{suffix}.png")
    chart_days(size, CHARTS / f"03_days_to_decision{suffix}.png")

# ── 4. 결과 저장 (공통 형식: src/tableau.py) ─────────────
from tableau import save_tidy

rows = [("by_country", COUNTRY.get(c, c), y, "510k_clearances", v, "count")
        for (y, c), v in pivot.stack().items() if v > 0]
rows += [("korea_by_panel", p, y, "510k_clearances", v, "count") for (y, p), v in kr_panel.stack().items()]
rows += [("korea_dental_implants", "Dental implants & abutments (DZE, NHA)", y, "510k_clearances", v, "count")
         for y, v in implants.items()]
rows += [("median_days_to_decision", COUNTRY[c], y, "median_days", v, "days")
         for (y, c), v in days.stack().items()]
save_tidy(rows, topic="510k_by_country", source=SOURCE_LABEL, as_of=AS_OF, output_dir=OUTPUT)
