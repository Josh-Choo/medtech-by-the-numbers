"""관세청 품목별 국가별 수출입실적 받기 (공공데이터포털).

출처: https://www.data.go.kr/data/15100475/openapi.do (이용허락범위 제한 없음)
- 한 번에 1년(12개월)까지만 조회돼요 → 긴 기간은 자동으로 나눠서 받아요.
- 국가코드는 필수예요 (예: US, DE, JP, CN).
- 금액 단위: 미국 달러. 수출 FOB, 수입 CIF 기준.
- HS코드는 의료기기 전체와 정확히 일치하지 않아요 → 리포트에 "HS 기준 근사치"라고 적어요.

실행 예시: python src/fetch_customs.py
"""
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import get_service_key, raw_dir

URL = "https://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList"
SOURCE = "customs_trade"
SOURCE_LABEL = "Korea Customs Service, Trade Statistics by Item & Country (data.go.kr)"

# 의료기기 관련 주요 HS 4자리 (근사치)
MEDTECH_HS = {
    "9018": "Medical, surgical & dental instruments",
    "9019": "Therapeutic & respiratory apparatus",
    "9021": "Orthopedic appliances & implants",
    "9022": "X-ray & radiation apparatus",
}


def _months(start: str, end: str) -> list[tuple[str, str]]:
    """YYYYMM 기간을 12개월 이하 조각으로 나눠요."""
    s, e = pd.Period(start, "M"), pd.Period(end, "M")
    chunks = []
    while s <= e:
        c_end = min(s + 11, e)
        chunks.append((s.strftime("%Y%m"), c_end.strftime("%Y%m")))
        s = c_end + 1
    return chunks


def _call(country: str, hs: str, start: str, end: str, folder: Path) -> str:
    path = folder / f"{country}_{hs}_{start}_{end}.xml"
    if path.exists():
        return path.read_text(encoding="utf-8")
    params = {"serviceKey": get_service_key(), "strtYymm": start, "endYymm": end, "cntyCd": country, "hsSgn": hs}
    for attempt in range(4):
        try:
            r = requests.get(URL, params=params, timeout=60)
            if r.status_code == 200 and "<resultCode>00</resultCode>" in r.text:
                path.write_text(r.text, encoding="utf-8")
                return r.text
        except requests.RequestException:
            pass
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"관세청 API 실패: {country} {hs} {start}-{end}")


def fetch(country: str, hs: str, start: str, end: str, as_of: str | None = None) -> pd.DataFrame:
    """월별·HS 6자리별 수출입. 결과 열: month, country, hs6, item, export_usd, import_usd, balance_usd ..."""
    folder = raw_dir(SOURCE, as_of)
    rows = []
    for s, e in _months(start, end):
        root = ET.fromstring(_call(country, hs, s, e, folder))
        for it in root.iter("item"):
            r = {c.tag: (c.text or "").strip() for c in it}
            if r.get("hsCd") in ("", "-"):  # '총계' 행은 빼요 (직접 합계를 내요)
                continue
            rows.append(r)
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.rename(columns={"year": "month", "statCd": "country", "hsCd": "hs6", "statKor": "item_kr",
                            "expDlr": "export_usd", "impDlr": "import_usd", "balPayments": "balance_usd",
                            "expWgt": "export_kg", "impWgt": "import_kg"})
    for c in ["export_usd", "import_usd", "balance_usd", "export_kg", "import_kg"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["month"] = pd.to_datetime(df["month"].str.replace(".", "-"), format="%Y-%m")
    return df.drop(columns=["statCdCntnKor1"], errors="ignore")


if __name__ == "__main__":
    df = fetch("US", "9018", "202501", "202512")
    s = df.groupby("hs6")[["export_usd", "import_usd"]].sum() / 1e6
    print("2025 한국↔미국 HS 9018 (백만 달러)")
    print(s.round(1).to_string())
