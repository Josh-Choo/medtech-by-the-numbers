"""식약처 의료기기 품목허가 정보 받기 (공공데이터포털).

출처: https://www.data.go.kr/data/15057456/openapi.do (이용허락범위 제한 없음)
- 전체 약 21만 건, 한 번에 최대 500건 → 약 430번 호출 (하루 한도 10,000번)
- 중간에 끊겨도 이어서 받을 수 있게 페이지마다 저장해요.
- 사업자등록번호(BRNO)는 필요 없어서 저장하지 않아요.

실행: python src/fetch_mfds.py        (전체 받기, 몇 분 걸려요)
"""
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import get_service_key, raw_dir

URL = "https://apis.data.go.kr/1471000/MdlpPrdlstPrmisnInfoService06/getMdlpPrdlstPrmisnItem05"
SOURCE = "mfds_permits"
SOURCE_LABEL = "Korea MFDS, Medical Device Product Approvals (data.go.kr)"
PAGE_SIZE = 500
DROP_FIELDS = {"BRNO"}


def _page(page_no: int) -> dict:
    params = {"serviceKey": get_service_key(), "pageNo": page_no, "numOfRows": PAGE_SIZE, "type": "json"}
    for attempt in range(4):
        try:
            r = requests.get(URL, params=params, timeout=120)
            j = r.json()
            if j["header"]["resultCode"] == "00":
                return j["body"]
        except (requests.RequestException, ValueError, KeyError):
            pass
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"{page_no}페이지를 받지 못했어요. 잠시 뒤 다시 실행하면 이어서 받아요.")


def download(as_of: str | None = None) -> Path:
    """전체를 받아 permits.csv 하나로 합쳐요. 이미 있으면 다시 받지 않아요."""
    folder = raw_dir(SOURCE, as_of)
    out = folder / "permits.csv"
    if out.exists():
        return out

    parts = folder / "pages"
    parts.mkdir(exist_ok=True)
    total = _page(1)["totalCount"]
    pages = -(-total // PAGE_SIZE)  # 올림 나눗셈
    print(f"전체 {total:,}건, {pages}페이지")

    for p in range(1, pages + 1):
        f = parts / f"{p:04d}.json"
        if f.exists():
            continue
        items = _page(p).get("items") or []
        rows = [{k: v for k, v in i.get("item", i).items() if k not in DROP_FIELDS} for i in items]
        f.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        if p % 20 == 0:
            print(f"  {p}/{pages}페이지")

    rows = [r for f in sorted(parts.glob("*.json")) for r in json.loads(f.read_text(encoding="utf-8"))]
    pd.DataFrame(rows).to_csv(out, index=False, encoding="utf-8-sig")
    return out


def load(as_of: str | None = None) -> pd.DataFrame:
    """CSV를 읽고 분석용 열을 추가해요.
    - permit_year: 허가 연도
    - route: 제조(국내 생산) / 수입 (허가번호의 '제허·제인·제신' / '수허·수인·수신'으로 구분)
      ('인 26-29 호'처럼 제조/수입 표시가 없는 번호 약 0.5%는 Unknown)
    - is_ivd: 체외진단의료기기 여부 (허가번호가 '체외'로 시작)
    참고: GRADE '0'이 약 400건 있어요 (의미 확인 필요). 등급 분석에서는 1~4만 써요.
    """
    df = pd.read_csv(download(as_of), dtype=str, encoding="utf-8-sig")
    df["PRMISN_DT"] = pd.to_datetime(df["PRMISN_DT"], format="%Y%m%d", errors="coerce")
    df["permit_year"] = df["PRMISN_DT"].dt.year
    no = df["PRDUCT_PRMISN_NO"].fillna("").str.replace(" ", "")
    df["route"] = no.str.extract(r"(제|수)(?:허|인|신)")[0].map({"제": "Manufactured", "수": "Imported"}).fillna("Unknown")
    df["is_ivd"] = no.str.startswith("체외")
    df["cancelled"] = df["RTRCN_DSCTN_DIVS_CD"].notna()
    return df


if __name__ == "__main__":
    df = load()
    print(f"{len(df):,}건, 허가일 {df['PRMISN_DT'].min():%Y-%m-%d} ~ {df['PRMISN_DT'].max():%Y-%m-%d}")
    print(df["GRADE"].value_counts().sort_index().to_string())
