"""리포트 #1: FDA AI-enabled medical devices — 어디서 늘고 있나.

실행: python reports/2026-10-14_fda-ai-devices/analysis.py

핵심 질문: FDA AI 의료기기 허가는 얼마나 늘었고, 여전히 영상의학(Radiology) 이야기인가?
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

import pandas as pd
from config import DATA_TABLEAU
from chart_style import new_chart, save_chart, thousands, SERIES, MUTED_BAR, INK_2
from fetch_fda_ai import load, SOURCE_LABEL
from fetch_openfda import records

AS_OF = "2026-10-14"  # 데이터 받은 날짜 = 데이터 기준일
CHARTS = HERE / "charts"
OUTPUT = HERE / "output"
OUTPUT.mkdir(exist_ok=True)
YEARS = range(2016, 2026)  # 연간 비교는 다 끝난 해(2025년)까지만

# ── 1. 데이터 ─────────────────────────────────────────
df = load(AS_OF)
df["panel"] = df["Panel (Lead)"].str.replace("Toxcicology", "Toxicology")  # 원본 오타 정리
df["is_radiology"] = df["panel"].eq("Radiology")
# 심사 경로: 신청 번호 앞글자 K=510(k), DEN=De Novo, P=PMA
df["pathway"] = df["Submission Number"].str.extract(r"^(DEN|K|P)")[0].map(
    {"K": "510(k)", "DEN": "De Novo", "P": "PMA"})
full = df[df["year"].isin(YEARS)]

# ── 2. 숫자 정리 (SQL로 치면 GROUP BY year) ────────────
by_year = full.groupby("year").agg(total=("is_radiology", "size"), radiology=("is_radiology", "sum"))
by_year["non_radiology"] = by_year["total"] - by_year["radiology"]
by_year["radiology_share"] = by_year["radiology"] / by_year["total"]

h1 = df[df["decision_date"].dt.month <= 6].groupby("year").size()  # 상반기(1–6월) 비교용

panel_2025 = df[df["year"] == 2025]["panel"].value_counts()

# 2023–2025 상위 제품코드 + 이름 (openFDA classification에서 가져오기)
recent = df[df["year"].between(2023, 2025)]
top_codes = recent["Primary Product Code"].value_counts().head(10)
names = records("classification", " OR ".join(f"product_code:{c}" for c in top_codes.index),
                ["product_code", "device_name"], as_of=AS_OF).drop_duplicates("product_code")
codes = top_codes.rename("count").to_frame().join(names.set_index("product_code"))
# 스캐너(영상 장비) 자체에 AI가 들어간 코드 vs 독립 소프트웨어
SCANNER_CODES = {"IYN": "Ultrasound system", "LNH": "MRI system", "JAK": "CT system"}
codes["kind"] = ["AI built into the scanner" if c in SCANNER_CODES else "Standalone AI software"
                 for c in codes.index]

# 짧은 영어 라벨 (원래 이름은 너무 길어요)
SHORT = {
    "QIH": "Automated image processing software",
    "IYN": "Ultrasound imaging system",
    "LNH": "MRI system",
    "LLZ": "Radiological image processing",
    "JAK": "CT system",
    "QAS": "Triage & notification software",
    "MYN": "Medical image analyzer",
    "QKB": "Radiation therapy image software",
    "QFM": "Lesion prioritization software",
    "QNP": "GI lesion detection software",
}
codes["label"] = pd.Series(codes.index.map(SHORT), index=codes.index).fillna(codes["device_name"])

# 콘솔 요약 (글쓰기용 숫자)
print(by_year.assign(radiology_share=lambda d: (d.radiology_share * 100).round(1)).to_string())
print("\nH1 (Jan–Jun):", h1.loc[2023:2026].to_dict())
print("\n2025 by panel:\n", panel_2025.head(6).to_string())
print("\nPathway (all years):\n", df["pathway"].value_counts(normalize=True).round(3).to_string())
print("\nTop codes 2023–25 (n=%d):\n" % len(recent), codes[["count", "kind", "label"]].to_string())
print("Scanner-embedded share of 2023–25:",
      round(recent["Primary Product Code"].isin(SCANNER_CODES).mean() * 100, 1), "%")

# ── 3. 차트 ───────────────────────────────────────────
def chart_by_year(size, path):
    fig, ax = new_chart("FDA-authorized AI-enabled devices hit a record in 2025",
                        "Number of AI-enabled medical devices authorized per year, 2016–2025", size)
    colors = [SERIES[0] if y == 2025 else MUTED_BAR for y in by_year.index]
    ax.bar(by_year.index, by_year["total"], color=colors, width=0.65)
    for y in (2020, 2024, 2025):
        v = by_year.loc[y, "total"]
        ax.annotate(f"{v:,}", (y, v), xytext=(0, 4), textcoords="offset points",
                    ha="center", fontsize=11, color=INK_2, fontweight="bold" if y == 2025 else None)
    ax.set_xticks(list(by_year.index))
    ax.tick_params(axis="x", labelsize=10)
    thousands(ax)
    save_chart(fig, path, source=SOURCE_LABEL, as_of=AS_OF)


def chart_panels(size, path):
    top = panel_2025.head(5)
    other = panel_2025.iloc[5:].sum()
    data = pd.concat([top, pd.Series({"All other specialties": other})])[::-1]
    fig, ax = new_chart("Radiology still accounts for three in four AI authorizations",
                        f"AI-enabled device authorizations in 2025 by lead review panel (n={panel_2025.sum():,})",
                        size, label_width=2.1)
    colors = [SERIES[0] if p == "Radiology" else MUTED_BAR for p in data.index]
    ax.barh(data.index, data.values, color=colors, height=0.6)
    for i, v in enumerate(data.values):
        ax.annotate(f"{v:,}  ({v / panel_2025.sum():.0%})", (v, i), xytext=(4, 0),
                    textcoords="offset points", va="center", fontsize=10, color=INK_2)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.set_xlim(0, data.max() * 1.25)
    thousands(ax, "x")
    save_chart(fig, path, source=SOURCE_LABEL, as_of=AS_OF)


def chart_codes(size, path):
    d = codes[::-1]
    fig, ax = new_chart("One in five AI authorizations is a scanner, not just software",
                        "Top 10 device types among AI-enabled authorizations, 2023–2025", size, label_width=2.6)
    color_map = {"Standalone AI software": SERIES[0], "AI built into the scanner": SERIES[1]}
    ax.barh(d["label"], d["count"], color=d["kind"].map(color_map), height=0.6)
    for i, v in enumerate(d["count"]):
        ax.annotate(f"{v}", (v, i), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=10, color=INK_2)
    handles = [plt_patch(c, k) for k, c in color_map.items()]
    ax.legend(handles=handles, loc="lower right", fontsize=10)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    save_chart(fig, path, source=f"{SOURCE_LABEL}; openFDA device classification", as_of=AS_OF,
               note="Product code = FDA device type")


def plt_patch(color, label):
    from matplotlib.patches import Patch
    return Patch(color=color, label=label)


for size, suffix in [("wide", ""), ("portrait", "_portrait")]:
    chart_by_year(size, CHARTS / f"01_by_year{suffix}.png")
    chart_panels(size, CHARTS / f"02_by_panel_2025{suffix}.png")
    chart_codes(size, CHARTS / f"03_top_product_codes{suffix}.png")

# ── 4. 결과 저장 (long format: 한 행 = 값 하나) ────────
rows = []
for y, r in by_year.iterrows():
    rows += [("by_year", "all", y, "authorizations", r.total),
             ("by_year", "Radiology", y, "authorizations", r.radiology),
             ("by_year", "Non-radiology", y, "authorizations", r.non_radiology)]
for p, n in panel_2025.items():
    rows.append(("by_panel", p, 2025, "authorizations", n))
for c, r in codes.iterrows():
    rows.append(("by_product_code_2023_2025", f"{c} — {r.label}", 2025, "authorizations", r["count"]))
tidy = pd.DataFrame(rows, columns=["view", "category", "year", "metric", "value"])
tidy.insert(0, "topic", "fda_ai_devices")
tidy["source"] = SOURCE_LABEL
tidy["as_of"] = AS_OF
tidy.to_csv(OUTPUT / "summary.csv", index=False, encoding="utf-8-sig")
DATA_TABLEAU.mkdir(parents=True, exist_ok=True)
tidy.to_csv(DATA_TABLEAU / "fda_ai_devices.csv", index=False, encoding="utf-8-sig")
print("\n저장 완료:", OUTPUT / "summary.csv")
