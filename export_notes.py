from pathlib import Path
from pptx import Presentation

p = Path(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course\deliverables\脑卒中病灶分割_期末汇报.pptx")
out = Path(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course\deliverables\汇报讲稿.md")
prs = Presentation(str(p))
lines = ["# 汇报讲稿 · 脑卒中病灶自动分割与测量", "", "> 按 PPT 页序整理，每页对应一段讲稿；可结合 PPT 的讲者备注使用。", ""]
for i, slide in enumerate(prs.slides, 1):
    title = ""
    for sh in slide.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip():
            t = sh.text_frame.text.strip().split("\n")[0]
            if len(t) > 2 and not t.startswith("人工智能与计算科学"):
                title = t
                break
    note = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
    lines.append(f"## 第 {i} 页 · {title}")
    lines.append("")
    lines.append(note if note else "（本页无备注）")
    lines.append("")
out.write_text("\n".join(lines), encoding="utf-8")
print("wrote", out, "slides", len(prs.slides))
