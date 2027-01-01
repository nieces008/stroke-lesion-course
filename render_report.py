import fitz
from pathlib import Path
pdf=Path(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course\deliverables\实验报告.pdf")
doc=fitz.open(str(pdf)); print("pages", doc.page_count)
out=Path(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course\reports\report_pages"); out.mkdir(exist_ok=True)
for i in range(min(doc.page_count, 12)):
    pix=doc[i].get_pixmap(dpi=100)
    pix.save(str(out/f"page{i+1}.png"))
print("saved")
