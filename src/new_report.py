"""새 리포트 폴더를 템플릿으로 만들어요.

실행: python src/new_report.py fda-ai-devices
  → reports/2026-11-07_fda-ai-devices/ 아래에
     analysis.py, draft.md, sources.md, charts/, output/ 가 생겨요.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DATA_TABLEAU, REPORTS, TEMPLATES, today


def main(slug: str):
    as_of = today()
    folder = REPORTS / f"{as_of}_{slug}"
    if folder.exists():
        print(f"이미 있어요: {folder}")
        return
    (folder / "charts").mkdir(parents=True)
    (folder / "output").mkdir()
    DATA_TABLEAU.mkdir(parents=True, exist_ok=True)

    values = {"{{SLUG}}": slug, "{{FOLDER}}": folder.name, "{{AS_OF}}": as_of}
    for src, dst in [("analysis.py", "analysis.py"), ("report.md", "draft.md"), ("sources.md", "sources.md")]:
        text = (TEMPLATES / src).read_text(encoding="utf-8")
        for k, v in values.items():
            text = text.replace(k, v)
        (folder / dst).write_text(text, encoding="utf-8")

    print(f"만들었어요: {folder}")
    print(f"다음: python reports/{folder.name}/analysis.py")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("사용법: python src/new_report.py <주제-이름>   예) python src/new_report.py fda-ai-devices")
        sys.exit(1)
    main(sys.argv[1])
