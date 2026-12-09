"""Tableau용 정리 CSV를 모든 리포트에서 같은 형식으로 저장해요.

형식 (long format, 한 행 = 값 하나):
    topic | view | category | year | metric | value | unit | source | as_of

엑셀로 치면 모든 리포트가 같은 머리글을 쓰는 표라서, 12월 대시보드에서는
data/tableau/ 폴더의 CSV를 그대로 아래로 이어 붙이기(UNION ALL)만 하면 돼요.

사용 예시:
    from tableau import save_tidy
    rows = [("by_year", "Radiology", 2025, "authorizations", 254, "count")]
    save_tidy(rows, topic="fda_ai_devices", source=SOURCE_LABEL, as_of=AS_OF, output_dir=OUTPUT)
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DATA_TABLEAU

ROW_COLUMNS = ["view", "category", "year", "metric", "value", "unit"]
COLUMNS = ["topic"] + ROW_COLUMNS + ["source", "as_of"]


def save_tidy(rows, topic: str, source: str, as_of: str, output_dir: Path) -> pd.DataFrame:
    """rows: (view, category, year, metric, value, unit) 튜플 목록 또는 같은 열의 DataFrame.
    output/summary.csv와 data/tableau/<topic>.csv 두 곳에 저장해요."""
    df = rows.copy() if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows, columns=ROW_COLUMNS)
    missing = set(ROW_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"열이 빠졌어요: {sorted(missing)}")
    if not source or not as_of:
        raise ValueError("출처(source)와 데이터 기준일(as_of)이 꼭 있어야 해요.")
    df = df.assign(topic=topic, source=source, as_of=as_of)[COLUMNS]
    df["year"] = df["year"].astype(int)
    df["value"] = pd.to_numeric(df["value"])
    output_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_dir / "summary.csv", index=False, encoding="utf-8-sig")
    DATA_TABLEAU.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATA_TABLEAU / f"{topic}.csv", index=False, encoding="utf-8-sig")
    print(f"저장 완료: {output_dir / 'summary.csv'} ({len(df):,}행)")
    return df


def combine_all() -> Path:
    """data/tableau/의 편별 CSV를 하나로 이어 붙여요 (SQL의 UNION ALL).
    Tableau에서는 이 파일 하나만 연결하면 돼요."""
    files = sorted(f for f in DATA_TABLEAU.glob("*.csv") if f.name != COMBINED)
    df = pd.concat([pd.read_csv(f, encoding="utf-8-sig") for f in files], ignore_index=True)[COLUMNS]
    out = DATA_TABLEAU / COMBINED
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"합쳤어요: {out} ({len(files)}개 파일, {len(df):,}행)")
    return out


COMBINED = "all_reports.csv"

if __name__ == "__main__":
    combine_all()
