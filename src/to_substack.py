"""draft.md를 Substack에 붙여 넣기 좋은 HTML(substack.html)로 바꿔요.

실행: python src/to_substack.py reports/<폴더>
결과: 같은 폴더의 substack.html을 브라우저로 열고, 제목·부제·본문을 복사해서 Substack에 붙여 넣어요.
(엑셀로 치면 '서식 유지하며 붙여넣기'용 사본을 만드는 거예요.)
"""
import html
import re
import sys
from pathlib import Path

STYLE = """
  body { max-width: 720px; margin: 32px auto; padding: 0 16px; font: 17px/1.6 Georgia, serif; color: #222; background: #fff; }
  .note { font: 14px/1.5 sans-serif; background: #fff4d6; border: 1px solid #e0c060; padding: 12px 16px; border-radius: 6px; }
  .field { font: 13px sans-serif; color: #888; margin: 24px 0 4px; }
  img { max-width: 100%; }
  hr.cut { border: 0; border-top: 2px dashed #e0c060; margin: 32px 0; }
"""
NOTE = """<div class="note"><b>사용법</b><br>
1. 아래 <b>Title</b>과 <b>Subtitle</b>은 Substack의 제목·부제 칸에 따로 붙여 넣어요.<br>
2. 노란 점선 아래 본문을 드래그해서 전부 복사(Ctrl+C) → Substack 본문에 붙여 넣기(Ctrl+V).<br>
3. 차트 이미지가 같이 안 붙으면, 그 자리에 Substack 이미지 버튼으로 <code>charts/</code> 폴더의 파일을 넣어요.</div>"""


def inline(text: str) -> str:
    """굵게·기울임·링크·URL을 HTML로 바꿔요."""
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r'(?<!href=")(https?://[^\s<*]+)', r'<a href="\1">\1</a>', t)
    return t


def convert(md: str) -> str:
    lines = md.splitlines()
    title = lines[0].lstrip("# ").strip()
    rest = lines[1:]
    # 첫 번째 기울임 한 줄 = 부제
    subtitle = ""
    for i, line in enumerate(rest):
        if line.strip():
            if line.startswith("*") and not line.startswith("**"):
                subtitle = line.strip().strip("*")
                rest = rest[i + 1:]
            break

    out, para, depth = [], [], 0  # depth = 열려 있는 <ul> 개수

    def flush():
        if para:
            out.append("<p>" + "<br>\n".join(inline(p) for p in para) + "</p>")
            para.clear()

    def close_lists(to=0):
        nonlocal depth
        while depth > to:
            out.append("</ul>")
            depth -= 1

    for line in rest:
        s = line.rstrip()
        if s.strip().startswith("<!--"):  # 작성 안내용 주석은 발행하지 않아요
            continue
        m_img = re.match(r"!\[(.*?)\]\((.*?)\)", s.strip())
        m_li = re.match(r"^(\s*)- (.*)", s)
        if not s.strip():
            flush()
            close_lists()
        elif s.startswith("## "):
            flush(); close_lists()
            out.append(f"<h2>{inline(s[3:])}</h2>")
        elif s.strip() == "---":
            flush(); close_lists()
            out.append("<hr>")
        elif m_img:
            flush(); close_lists()
            out.append(f'<p><img src="{m_img.group(2)}" alt="{html.escape(m_img.group(1))}"></p>')
        elif m_li:
            flush()
            level = len(m_li.group(1)) // 2 + 1
            while depth < level:
                out.append("<ul>")
                depth += 1
            close_lists(level)
            out.append(f"<li>{inline(m_li.group(2))}</li>")
        else:
            close_lists()
            para.append(s)
    flush()
    close_lists()

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Substack copy</title><style>{STYLE}</style></head>
<body>
{NOTE}
<p class="field">Title</p>
<p><b>{inline(title)}</b></p>
<p class="field">Subtitle</p>
<p>{inline(subtitle)}</p>
<hr class="cut">
{chr(10).join(out)}
</body></html>
"""


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    md = (folder / "draft.md").read_text(encoding="utf-8")
    left = sorted(set(re.findall(r"\{\{[A-Z0-9_: ]+[^}]*\}\}", md)))
    if left:  # 빈칸이 남은 채로 발행하지 않게 막아요
        sys.exit(f"아직 채우지 않은 칸이 있어요: {', '.join(left)}")
    out = folder / "substack.html"
    out.write_text(convert(md), encoding="utf-8")
    print("만들었어요:", out)
