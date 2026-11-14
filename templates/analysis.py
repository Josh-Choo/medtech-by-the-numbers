"""{{SLUG}} 분석 코드.

실행: python reports/{{FOLDER}}/analysis.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

import pandas as pd
from config import DATA_TABLEAU, today
from chart_style import new_chart, save_chart, thousands, SERIES, MUTED_BAR

AS_OF = "{{AS_OF}}"  # 데이터 받은 날짜 = 데이터 기준일. 같은 날짜면 저장된 원본을 다시 써요.
CHARTS = HERE / "charts"
OUTPUT = HERE / "output"
OUTPUT.mkdir(exist_ok=True)

# ── 1. 데이터 받기 ─────────────────────────────────────
# 예) from fetch_fda_ai import load, SOURCE_LABEL
#     df = load(AS_OF)


# ── 2. 둘러보기 (핵심 질문 1개 정하기) ─────────────────


# ── 3. 차트 (1~3개) ───────────────────────────────────
# fig, ax = new_chart("Title", "Subtitle")
# ax.bar(..., color=SERIES[0])
# save_chart(fig, CHARTS / "01.png", source=SOURCE_LABEL, as_of=AS_OF)


# ── 4. 결과 저장 (이번 편 + Tableau 누적용) ────────────
# 형식: long format (한 행 = 값 하나). 열 예시: topic, dimension, category, year, metric, value, source, as_of
# tidy.to_csv(OUTPUT / "summary.csv", index=False, encoding="utf-8-sig")
# tidy.to_csv(DATA_TABLEAU / "{{SLUG}}.csv", index=False, encoding="utf-8-sig")
