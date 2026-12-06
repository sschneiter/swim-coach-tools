# Photo benchmark

Measures how well photos of a meet program work compared with the PDF itself, so changes to the
photo path (`app/services/program_ocr/photo_pdf.py`) can be checked against every fixture program.

**How it scores.** For each fixture PDF (`tests/fixtures/user`, `tests/fixtures/public`), the
smart-find engine's hits on the real PDF are the answer key. Each page is turned into simulated
phone photos (`clean`, `tilt`, `keystone`), read by Cloud Vision, rebuilt into a searchable PDF,
and searched by the same engine. A row counts as found when the same swimmer is found on the same
page; a hit the answer key doesn't have is a false hit.

**Running it** (from `backend/`):

    GOOGLE_APPLICATION_CREDENTIALS=secrets/vision-sa.json .venv/bin/python bench/photo_bench.py

Cloud Vision results are cached in `bench/cache/` (gitignored: they contain kids' names), so only
the first run calls Google. It exits 1 if any file/variant is worse than `results/baseline.json`.

**The improvement loop.**
1. Run the benchmark; rank file/variants by missed rows (`results/latest.json`).
2. Fix clean-page failures first (pipeline bugs), then tilt and keystone (photo damage).
3. Inspect a page with `bench/dump.py FILE VARIANT PAGE [TEXT]`, which prints the rows the engine
   reads from the original page and from its photo.
4. Make one change. Run `pytest tests/` (includes the real-photo tests in `test_photo_pdf.py`,
   which must stay at 100%) and the benchmark. Keep the change only if nothing is worse.
5. `--save-baseline` once a change is kept.

Options: `--only FILE ...`, `--variants clean tilt keystone`, `--detail` (every missed row).
