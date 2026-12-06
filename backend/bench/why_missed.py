"""Sort the benchmark's missed rows by cause: did the OCR read the swimmer's name on that page?
Usage: .venv/bin/python bench/why_missed.py [--examples N]"""
import hashlib, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import fitz
import photo_bench as pb
from app.services.program_ocr.photo_pdf import build_pdf

N = int(sys.argv[sys.argv.index("--examples") + 1]) if "--examples" in sys.argv else 3
res = json.loads((pb.RESULTS / "latest.json").read_text())
cause = Counter(); per = defaultdict(Counter); ex = defaultdict(list)
for r in res:
    if not r["missed"]:
        continue
    pdf = next(pb.FIXTURES.glob(f"*/{r['file']}.pdf"))
    src = fitz.open(pdf)
    seed0 = int(hashlib.sha1(f"{pdf.name}:{r['variant']}".encode()).hexdigest()[:8], 16)
    jpegs = [pb.photograph(p, pb.VARIANTS[r["variant"]], seed0 + i) for i, p in enumerate(src)]
    out, _ = build_pdf(jpegs, pb.ocr(jpegs))
    photo = fitz.open(stream=out, filetype="pdf")
    for name, team, page, want, got in r["missed"]:
        orig_t = src[page - 1].get_text()
        text = " ".join(photo[page - 1].get_text().split())
        last, _, first = name.partition(",")
        first = first.strip().split(" ")[0] if first.strip() else ""
        n_orig = len(re.findall(re.escape(last.strip()), orig_t))
        full = re.escape(last.strip()) + r",\s*" + re.escape(first) if first else re.escape(last.strip())
        n_full = len(re.findall(full, text))
        n_last = len(re.findall(re.escape(last.strip()), text))
        if n_full >= want:
            c = "name read correctly, engine still missed the row"
        elif n_last >= min(want, n_orig) and n_last > 0:
            c = "surname read, first name or comma misread"
        else:
            c = "name misread or missing in OCR"
        k = max(0, want - got)
        cause[c] += k; per[r["variant"]][c] += k
        if len(ex[c]) < N * 6:
            ctx = re.search(r".{0,40}" + re.escape(last.strip()[:5]) + r".{0,40}", text)
            ex[c].append((r["file"], r["variant"], page, name, ctx.group(0) if ctx else "(surname not in page text)"))
tot = sum(cause.values())
print(f"missed rows: {tot}")
for c, n in cause.most_common():
    print(f"  {n:4d} ({n / tot:.0%})  {c}   by variant: {dict(per_v[c] for per_v in [{v: per[v] for v in per}] for _ in [0]) if False else {v: per[v][c] for v in per}}")
for c in cause:
    print("\n==", c)
    for e in ex[c][::6][:N] + ex[c][1::6][:N]:
        print("  ", e)
