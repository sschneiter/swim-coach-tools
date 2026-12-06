"""Debug helper: rows the engine reads from a fixture page vs its simulated photo.
Usage: .venv/bin/python bench/dump.py FILE_STEM VARIANT PAGE [GREP]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import fitz, hashlib
import photo_bench as pb
from app.services.layout import analyze_page
from app.services.program_ocr.photo_pdf import build_pdf
stem, variant, pn = sys.argv[1], sys.argv[2], int(sys.argv[3]) - 1
grep = sys.argv[4] if len(sys.argv) > 4 else None
pdf = next(pb.FIXTURES.glob(f"*/{stem}.pdf"))
src = fitz.open(pdf)
seed0 = int(hashlib.sha1(f"{pdf.name}:{variant}".encode()).hexdigest()[:8], 16)
jpegs = [pb.photograph(p, pb.VARIANTS[variant], seed0 + i) for i, p in enumerate(src)]
res = pb.ocr(jpegs)
out, rep = build_pdf(jpegs, res)
ph = fitz.open(stream=out, filetype="pdf")
a, b = analyze_page(src[pn], pn), analyze_page(ph[pn], pn)
print("orig columns", [(round(x), round(y)) for x, y in a.columns], "| photo columns", [(round(x), round(y)) for x, y in b.columns])
for tag, pl in (("ORIG", a), ("PHOTO", b)):
    print("=====", tag)
    for l in pl.lines:
        if not grep or grep in l.text: print(l.column, repr(l.text))
open(f"/private/tmp/claude-501/s/137605026320/scratchpad/dump-{stem}-{variant}-{pn+1}.jpg", "wb").write(jpegs[pn])
