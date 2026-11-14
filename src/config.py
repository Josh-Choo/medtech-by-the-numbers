"""프로젝트 공통 설정: 폴더 경로, API 키, 오늘 날짜."""
import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

# 프로젝트 최상위 폴더 (src의 한 단계 위)
ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data" / "raw"          # 받은 원본 그대로 (수정 금지)
DATA_TABLEAU = ROOT / "data" / "tableau"  # Tableau용 정리 CSV (누적)
REPORTS = ROOT / "reports"
TEMPLATES = ROOT / "templates"

load_dotenv(ROOT / ".env")

# 차트 각주에 들어갈 작성자 표시 (.env에 REPORT_AUTHOR=이름 으로 넣으면 표시돼요)
AUTHOR = os.getenv("REPORT_AUTHOR", "").strip()


def get_service_key() -> str:
    """공공데이터포털 인증키를 .env에서 읽어요."""
    key = os.getenv("DATA_GO_KR_SERVICE_KEY", "").strip()
    if not key:
        raise RuntimeError(".env 파일에 DATA_GO_KR_SERVICE_KEY가 비어 있어요.")
    return key


def today() -> str:
    """오늘 날짜 (YYYY-MM-DD). 원본 폴더 이름과 '데이터 기준일'로 써요."""
    return date.today().isoformat()


def raw_dir(source: str, as_of: str | None = None) -> Path:
    """원본 저장 폴더: data/raw/<출처>/<받은 날짜>/ (없으면 만들어요)."""
    path = DATA_RAW / source / (as_of or today())
    path.mkdir(parents=True, exist_ok=True)
    return path
