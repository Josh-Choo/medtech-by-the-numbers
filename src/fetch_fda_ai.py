"""FDA AI-Enabled Medical Devices List (CSV) 받기.

출처: https://www.fda.gov/medical-devices/artificial-intelligence-enabled-medical-devices/list-artificial-intelligence-enabled-medical-devices
라이선스: 미국 정부 저작물. FDA는 이 목록이 완전하지 않다고 밝혀요.

실행: python src/fetch_fda_ai.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import raw_dir

CSV_URL = "https://www.fda.gov/media/178541/download"
SOURCE = "fda_ai"
SOURCE_LABEL = "U.S. FDA, AI-Enabled Medical Devices List"


def download(as_of: str | None = None) -> Path:
    """CSV를 받아 data/raw/fda_ai/<날짜>/ai_devices.csv 로 저장해요. 이미 있으면 다시 받지 않아요."""
    out = raw_dir(SOURCE, as_of) / "ai_devices.csv"
    if out.exists() and out.stat().st_size > 1000:
        return out

    # fda.gov는 Python 기본 접속을 막아서 Windows 내장 curl.exe로 받아요.
    curl = shutil.which("curl.exe") or r"C:\Windows\System32\curl.exe"
    subprocess.run([curl, "-s", "-L", "--max-time", "120", "-o", str(out), CSV_URL], check=True)

    if out.stat().st_size < 1000:  # 차단되면 "Not found" 같은 짧은 응답이 와요
        out.unlink()
        raise RuntimeError("FDA CSV를 받지 못했어요. 브라우저로 직접 받아서 같은 폴더에 넣어 주세요.")
    return out


def load(as_of: str | None = None) -> pd.DataFrame:
    """받은 CSV를 읽고 날짜와 연도 열을 정리해요."""
    df = pd.read_csv(download(as_of), encoding="utf-8-sig")
    df["decision_date"] = pd.to_datetime(df["Date of Final Decision"], format="%m/%d/%Y")
    df["year"] = df["decision_date"].dt.year
    return df


if __name__ == "__main__":
    df = load()
    print(f"{len(df):,}건, 결정일 범위 {df['decision_date'].min():%Y-%m-%d} ~ {df['decision_date'].max():%Y-%m-%d}")
