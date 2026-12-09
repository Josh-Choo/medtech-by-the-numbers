"""리포트 #4: 한국–미국 의료기기 무역 — 어떤 품목에서 흑자인가.

실행: python reports/2026-11-28_korea-us-trade/analysis.py

핵심 질문: 한국은 미국과의 의료기기 무역에서 적자인가 흑자인가, 품목별로는 어디서 흑자인가?
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

import pandas as pd
from config import DATA_TABLEAU
from chart_style import new_chart, save_chart, thousands, SERIES, MUTED_BAR, INK_2, INK_MUTED
from fetch_customs import fetch, MEDTECH_HS, SOURCE_LABEL

AS_OF = "2026-11-28"  # 데이터 받은 날짜 = 데이터 기준일
CHARTS = HERE / "charts"
OUTPUT = HERE / "output"
OUTPUT.mkdir(exist_ok=True)
YEARS = range(2016, 2026)  # 다 끝난 해(2025년)까지만
NOTE = "HS 9018, 9019, 9021, 9022 (approximation of medical devices); exports FOB, imports CIF"

# 의료용이 아닌 HS 6자리 (산업용 X선 등) → 빼요
NON_MEDICAL = {"902219": "X-ray apparatus for other uses", "902229": "Radiation apparatus for other uses"}
# HS 6자리 영어 이름 (관세 품목표 기준, 짧게)
HS6 = {
    "901811": "ECG machines", "901812": "Ultrasound scanners", "901813": "MRI scanners",
    "901814": "Scintigraphic apparatus", "901819": "Other electro-diagnostic apparatus",
    "901820": "UV / infrared apparatus", "901831": "Syringes", "901832": "Needles (tubular metal, suture)",
    "901839": "Catheters, cannulae & similar", "901841": "Dental drill engines", "901849": "Other dental instruments",
    "901850": "Ophthalmic instruments", "901890": "Other medical instruments (catch-all)",
    "901910": "Mechano-therapy & massage apparatus", "901920": "Respiratory therapy apparatus",
    "902110": "Orthopedic & fracture appliances", "902121": "Artificial teeth",
    "902129": "Dental fittings (incl. implants)", "902131": "Artificial joints",
    "902139": "Other artificial body parts", "902140": "Hearing aids", "902150": "Pacemakers",
    "902190": "Other implanted / worn appliances", "902212": "CT scanners", "902213": "Dental X-ray apparatus",
    "902214": "Other medical X-ray apparatus", "902221": "Medical radiation apparatus (non-X-ray)",
    "902230": "X-ray tubes", "902290": "X-ray parts & accessories",
}

# ── 1. 데이터 ─────────────────────────────────────────
df = pd.concat([fetch("US", h, "201601", "202610", as_of=AS_OF) for h in MEDTECH_HS], ignore_index=True)
df = df[~df["hs6"].isin(NON_MEDICAL)].copy()
df["year"] = df["month"].dt.year
df["item"] = df["hs6"].map(HS6).fillna(df["hs6"])
full = df[df["year"].isin(YEARS)]

# ── 2. 숫자 정리 (SQL로 치면 SUM(...) GROUP BY year / hs6) ──
M = 1e6
yearly = full.groupby("year")[["export_usd", "import_usd"]].sum() / M
yearly["balance"] = yearly["export_usd"] - yearly["import_usd"]
items25 = full[full["year"] == 2025].groupby(["hs6", "item"])[["export_usd", "import_usd"]].sum() / M
items25["balance"] = items25["export_usd"] - items25["import_usd"]
items25 = items25.reset_index().set_index("hs6")
us_scan = full[full["hs6"] == "901812"].groupby("year")[["export_usd", "import_usd"]].sum() / M
jan_oct = {y: df[(df["year"] == y) & (df["month"].dt.month <= 10) & (df["hs6"] == "901812")]["export_usd"].sum() / M
           for y in (2025, 2026)}
catch_all = full[full["hs6"] == "901890"].groupby("year")["import_usd"].sum() / M
surplus = items25[items25["balance"] > 0]

print("Yearly (USD m):\n", yearly.round(1).to_string())
print("\nExport growth 2016→2025: %.0f%%, import growth: %.0f%%" % (
    (yearly.loc[2025, "export_usd"] / yearly.loc[2016, "export_usd"] - 1) * 100,
    (yearly.loc[2025, "import_usd"] / yearly.loc[2016, "import_usd"] - 1) * 100))
print("\n2025 by item (USD m):\n", items25.sort_values("balance").round(1).to_string())
print("\nSurplus items 2025: n=%d, total surplus %.1f, ultrasound share %.0f%%" % (
    len(surplus), surplus["balance"].sum(), items25.loc["901812", "balance"] / surplus["balance"].sum() * 100))
print("\nUltrasound (901812):\n", us_scan.round(1).to_string())
print("Ultrasound exports Jan–Oct:", {k: round(v, 1) for k, v in jan_oct.items()})
print("\n901890 imports:", catch_all.round(1).to_dict())
print("2025 deficit excl. 901890: %.1f" % (yearly.loc[2025, "balance"] - items25.loc["901890", "balance"]))

# ── 3. 차트 ───────────────────────────────────────────
def chart_totals(size, path):
    fig, ax = new_chart("Korea buys more medtech from the U.S. than it sells",
                        "Korea's medical device trade with the U.S., USD millions, 2016–2025", size)
    ax.plot(yearly.index, yearly["import_usd"], color=MUTED_BAR, linewidth=2.5)
    ax.plot(yearly.index, yearly["export_usd"], color=SERIES[0], linewidth=2.8)
    ax.fill_between(yearly.index, yearly["export_usd"], yearly["import_usd"], color=MUTED_BAR, alpha=0.18)
    for col, label, color in [("import_usd", "Imports from U.S.", INK_MUTED), ("export_usd", "Exports to U.S.", SERIES[0])]:
        v = yearly.loc[2025, col]
        ax.annotate(f"{label}\n${v:,.0f}M", (2025, v), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=10, color=color, fontweight="bold" if col == "export_usd" else None)
        ax.annotate(f"${yearly.loc[2016, col]:,.0f}M", (2016, yearly.loc[2016, col]), xytext=(0, 8),
                    textcoords="offset points", ha="center", fontsize=9, color=color)
    ax.annotate(f"Gap in 2025: ${-yearly.loc[2025, 'balance']:,.0f}M", (2023.2, 990), fontsize=9,
                color=INK_MUTED, ha="center")
    ax.set_xticks(list(YEARS))
    ax.set_xlim(2015.6, 2027.6)
    ax.set_ylim(0, yearly["import_usd"].max() * 1.15)
    thousands(ax)
    save_chart(fig, path, source=SOURCE_LABEL, as_of=AS_OF, note=NOTE)


def chart_items(size, path):
    top = pd.concat([items25.nlargest(6, "balance"), items25.nsmallest(6, "balance")]).sort_values("balance")
    fig, ax = new_chart("Ultrasound is Korea's biggest medtech surplus with the U.S.",
                        "Trade balance by product, Korea vs. U.S., 2025, USD millions (6 largest surpluses and deficits)",
                        size, label_width=2.9)
    colors = [SERIES[0] if h == "901812" else (MUTED_BAR if b < 0 else SERIES[2]) for h, b in top["balance"].items()]
    ax.barh(top["item"], top["balance"], color=colors, height=0.6)
    for i, b in enumerate(top["balance"]):
        ax.annotate(f"{b:+,.0f}", (b, i), xytext=(4 if b > 0 else -4, 0), textcoords="offset points",
                    ha="left" if b > 0 else "right", va="center", fontsize=10, color=INK_2)
    ax.axvline(0, color=INK_MUTED, linewidth=1)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    lo, hi = top["balance"].min(), top["balance"].max()
    ax.set_xlim(lo * 1.2, hi * 1.35)
    thousands(ax, "x")
    save_chart(fig, path, source=SOURCE_LABEL, as_of=AS_OF,
               note="Balance = exports − imports; HS 6-digit products")


def chart_ultrasound(size, path):
    fig, ax = new_chart("Korea's ultrasound exports to the U.S. doubled in ten years",
                        "Korea's exports of ultrasound scanners (HS 9018.12) to the U.S., USD millions, 2016–2025",
                        size)
    colors = [SERIES[0] if y == 2025 else MUTED_BAR for y in us_scan.index]
    ax.bar(us_scan.index, us_scan["export_usd"], color=colors, width=0.65)
    for y in (2016, 2025):
        v = us_scan.loc[y, "export_usd"]
        ax.annotate(f"${v:,.0f}M", (y, v), xytext=(0, 4), textcoords="offset points", ha="center",
                    fontsize=11, color=INK_2, fontweight="bold" if y == 2025 else None)
    ax.set_xticks(list(YEARS))
    ax.set_ylim(0, us_scan["export_usd"].max() * 1.18)
    thousands(ax)
    save_chart(fig, path, source=SOURCE_LABEL, as_of=AS_OF,
               note=f"Jan–Oct 2026: USD {jan_oct[2026]:,.0f}M vs. USD {jan_oct[2025]:,.0f}M in Jan–Oct 2025")


for old in CHARTS.glob("*.png"):
    old.unlink()
for size, suffix in [("wide", ""), ("portrait", "_portrait")]:
    chart_totals(size, CHARTS / f"01_trade_totals{suffix}.png")
    chart_items(size, CHARTS / f"02_balance_by_product_2025{suffix}.png")
    chart_ultrasound(size, CHARTS / f"03_ultrasound_exports{suffix}.png")

# ── 4. 결과 저장 (공통 형식: src/tableau.py, 다 끝난 해만, 단위 USD) ──
from tableau import save_tidy

totals = full.groupby("year")[["export_usd", "import_usd"]].sum()
rows = [("totals", "All medical HS codes", y, m, v, "USD") for (y, m), v in totals.stack().items()]
by_item = full.groupby(["year", "item"])[["export_usd", "import_usd"]].sum()
rows += [("by_product", item, y, m, v, "USD") for (y, item, m), v in by_item.stack().items()]
save_tidy(rows, topic="korea_us_trade", source=SOURCE_LABEL, as_of=AS_OF, output_dir=OUTPUT)
