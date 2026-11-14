"""공통 차트 스타일. 모든 차트에 출처와 데이터 기준일 각주가 자동으로 들어가요.

사용 예시:
    from chart_style import new_chart, save_chart, SERIES
    fig, ax = new_chart("FDA AI-enabled device authorizations by year")
    ax.bar(years, counts, color=SERIES[0])
    save_chart(fig, "charts/01_by_year.png", source="U.S. FDA, AI-Enabled Medical Devices List", as_of="2026-11-07")
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 창을 띄우지 않고 파일로만 저장
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import AUTHOR

# 색: 검증된 기본 팔레트 (색약 구분 검증됨). 순서대로 쓰고, 8개를 넘기면 'Other'로 묶어요.
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
SEQUENTIAL = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]  # 크기(연한→진한)
MUTED_BAR = "#c3c2b7"  # 강조하지 않는 막대

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
INK_MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"

# 기본 크기 1600x1000px (16:10). 플랫폼이 정해지면 SIZES만 바꾸면 돼요.
SIZES = {"wide": (10, 6.25), "square": (8, 8), "portrait": (8, 10)}
DPI = 160

plt.rcParams.update({
    "font.family": ["Segoe UI", "Arial", "sans-serif"],
    "font.size": 11,
    "axes.facecolor": SURFACE,
    "figure.facecolor": SURFACE,
    "axes.edgecolor": AXIS,
    "axes.labelcolor": INK_2,
    "xtick.color": INK_MUTED,
    "ytick.color": INK_MUTED,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.grid": True,
    "axes.grid.axis": "y",
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "lines.linewidth": 2,
    "legend.frameon": False,
})


MARGIN_IN = 0.8  # 왼쪽 여백 (인치). 제목·각주가 이 위치에서 시작해요.


def new_chart(title: str, subtitle: str | None = None, size: str = "wide", label_width: float = 0):
    """제목(굵게)과 부제(회색)가 있는 빈 차트를 만들어요.
    label_width: 가로 막대 차트처럼 왼쪽 라벨이 길 때 필요한 폭 (인치). 예) 2.6
    """
    w, h = SIZES[size]
    fig, ax = plt.subplots(figsize=SIZES[size], dpi=DPI)
    # 위치를 인치로 계산해서 크기(가로형/세로형)가 달라도 간격이 같게 보여요
    top_in = 1.35 if subtitle else 1.0
    fig.subplots_adjust(left=(MARGIN_IN + label_width) / w, right=1 - 0.4 / w,
                        top=1 - top_in / h, bottom=0.95 / h)
    fig.text(MARGIN_IN / w, 1 - 0.5 / h, title, fontsize=17, fontweight="bold", color=INK, ha="left")
    if subtitle:
        fig.text(MARGIN_IN / w, 1 - 0.85 / h, subtitle, fontsize=12, color=INK_2, ha="left")
    fig._label_width = label_width
    return fig, ax


def thousands(ax, axis: str = "y"):
    """축 숫자에 천 단위 쉼표 (1,000)."""
    fmt = FuncFormatter(lambda v, _: f"{v:,.0f}")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def save_chart(fig, path, source: str, as_of: str, note: str | None = None):
    """각주(출처 · 기준일 · 메모 · 작성자)를 넣고 PNG로 저장해요. source와 as_of는 필수예요."""
    if not source or not as_of:
        raise ValueError("차트에는 출처(source)와 데이터 기준일(as_of)이 꼭 있어야 해요.")
    parts = [f"Source: {source}", f"Data as of {as_of}"]
    if note:
        parts.append(note)
    w, h = fig.get_size_inches()
    # 각주가 길면 여러 줄로 나눠요 (9pt 글자 기준, 인치당 약 15자)
    max_chars = int((w - MARGIN_IN - 0.4) * 15)
    lines, line = [], ""
    for p in parts:
        nxt = f"{line}  ·  {p}" if line else p
        if len(nxt) > max_chars and line:
            lines.append(line)
            nxt = p
        line = nxt
    lines.append(line)
    fig.text(MARGIN_IN / w, 0.3 / h, "\n".join(lines), fontsize=9, color=INK_MUTED, ha="left", va="bottom",
             linespacing=1.5)
    if AUTHOR:
        fig.text(1 - 0.4 / w, 0.3 / h, AUTHOR, fontsize=9, color=INK_MUTED, ha="right", va="bottom")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor=SURFACE)
    plt.close(fig)
    return path
