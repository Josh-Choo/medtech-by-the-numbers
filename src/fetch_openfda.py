"""openFDA 의료기기 데이터 받기 (510k, PMA, recall, enforcement, classification 등).

라이선스: CC0 (https://open.fda.gov/license/). GMDN 용어 필드는 쓰지 않아요.
이상사례(event, MAUDE)는 프로젝트 규칙상 쓰지 않아요.

핵심은 count 기능이에요. SQL의 GROUP BY + COUNT(*)를 API가 대신 해 줘요.
  예) 2025년 510(k)를 국가별로 세기
      count("510k", "country_code", search="decision_date:[20250101 TO 20251231]")

실행 예시: python src/fetch_openfda.py
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import raw_dir

BASE = "https://api.fda.gov/device/{endpoint}.json"
BLOCKED_ENDPOINTS = {"event"}  # MAUDE: 프로젝트 규칙상 제외


def _get(endpoint: str, params: dict) -> dict:
    if endpoint in BLOCKED_ENDPOINTS:
        raise ValueError(f"'{endpoint}'는 프로젝트 규칙상 쓰지 않는 데이터예요 (docs/data-sources.md).")
    for attempt in range(3):
        r = requests.get(BASE.format(endpoint=endpoint), params=params, timeout=60)
        if r.status_code == 404:  # 검색 결과 0건이면 openFDA는 404를 돌려줘요
            return {"meta": {}, "results": []}
        if r.status_code == 200:
            return r.json()
        time.sleep(2 * (attempt + 1))
    r.raise_for_status()


def _cached(endpoint: str, params: dict, as_of: str | None) -> dict:
    """같은 날 같은 요청은 저장해 둔 원본을 다시 써요."""
    key = hashlib.md5(json.dumps(params, sort_keys=True).encode()).hexdigest()[:10]
    path = raw_dir(f"openfda_{endpoint}", as_of) / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    data = _get(endpoint, params)
    data["_request"] = params  # 나중에 어떤 요청이었는지 알 수 있게 같이 저장
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def last_updated(endpoint: str) -> str:
    """openFDA 쪽 데이터 갱신일 (리포트의 '데이터 기준일' 참고용)."""
    return _get(endpoint, {"limit": 1})["meta"].get("last_updated", "")


def count(endpoint: str, field: str, search: str | None = None, as_of: str | None = None) -> pd.DataFrame:
    """field 값별 건수. 결과: term, count 두 열. (최대 1000개 값까지)"""
    params = {"count": field, "limit": 1000}
    if search:
        params["search"] = search
    data = _cached(endpoint, params, as_of)
    return pd.DataFrame(data.get("results", []), columns=["term", "count"])


def count_by_year(endpoint: str, field: str, date_field: str, years: range,
                  extra_search: str | None = None, as_of: str | None = None) -> pd.DataFrame:
    """연도별로 count를 반복해서 long format으로 합쳐요. 결과: year, term, count."""
    frames = []
    for y in years:
        search = f"{date_field}:[{y}0101 TO {y}1231]"
        if extra_search:
            search += f" AND {extra_search}"
        df = count(endpoint, field, search, as_of)
        df.insert(0, "year", y)
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def records(endpoint: str, search: str, fields: list[str] | None = None,
            max_records: int = 25000, as_of: str | None = None) -> pd.DataFrame:
    """조건에 맞는 개별 기록을 받아요 (openFDA 제한상 최대 25,000건)."""
    rows, skip = [], 0
    while skip < max_records:
        data = _cached(endpoint, {"search": search, "limit": 1000, "skip": skip}, as_of)
        batch = data.get("results", [])
        rows.extend(batch)
        if len(batch) < 1000:
            break
        skip += 1000
    df = pd.json_normalize(rows)
    return df[fields] if fields else df


if __name__ == "__main__":
    print("510(k) 갱신일:", last_updated("510k"))
    df = count_by_year("510k", "country_code", "decision_date", range(2024, 2026))
    print(df.sort_values(["year", "count"], ascending=[True, False]).groupby("year").head(5).to_string(index=False))
