# HY-TEK Meet Manager export paths and empirical layout of local sample PDFs

Method note: I analyzed the local files read-only with PyMuPDF 1.x (`get_text()`, `get_text("words")`, `get_fonts()`, `get_images()`, metadata). The scripts are in `/private/tmp/claude-501/-Users-stephenschneiter-swim-meet-program-reader/500b3a9d-eb5a-4835-92de-d4dbbab36adf/scratchpad/` (analyze.py, dump.py, pages.py, patterns.py, ctx.py, rows.py). Local citations take the form `file.pdf p.N`. All fixtures live in `/Users/stephenschneiter/swim-meet-program-reader/backend/tests/fixtures/public/`. "x=" values are PDF points measured from the left edge of a 612x792 US Letter page.

## Which export paths produce text-based vs image-based PDFs?

### Takeaway
Every HY-TEK path I could document or observe produces a real text layer: the native Crystal Reports PDF export, "Microsoft Print to PDF", macOS Quartz save-as-PDF, and HTML printed to PDF. None of the 9 local samples is a scanned image. The quirks are about **reading order and glyph mapping, not missing text**. The text layer is extractable on every page, but PyMuPDF's default reading order is field-scrambled within rows. Fonts differ by path: Cambria for the native Crystal export, anonymised `CIDFont+F1/F2` for Microsoft Print to PDF, and Courier for HTML-derived files. The Microsoft Print to PDF path also corrupts the "fl" ligature.

### Cited Findings
**Official and third-party documentation on export paths**
- Meet Manager reports have an "Export File" option on the report's Columns/Format tab. One documented choice is **Flat HTML**: "On Columns/Format (SWMM) … tab - under Export File select Flat HTML. Click on Create Report", then choose a save location — [HY-TEK support: Export Meet Results Report in flat html](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Export-Meet-Results-Report-in-flat-html)
- Meet hosts commonly make a Flat HTML Psych Sheet per team for entry verification: "The meet host then creates a Flat HTML report for each team using Reports / Psych Sheets" — [LHSAA Hytek Instructions (search snippet)](https://www.lhsaa.org/siteuploads/editorimg/file/Swimming/Hytek_Instructions_revised2.pdf)
- In HY-TEK Team Manager, the report preview has an Export icon "to export the report in various formats like PDF, Excel, Word, HTML, CSV, etc." I am inferring that the Meet Manager preview behaves the same way because both use the Crystal Reports viewer. I did not confirm this for MM. — [TM Lite guide (search snippet)](https://hytek-vip.u1.active.com/Updates/TM_Lite.pdf)
- A USMS forum user says the HTML from the Crystal viewer's export is poor and recommends Meet Manager's own HTML export: "use the HTML export from inside Hy-Tek MM/TM directly. The HTML that you get from the Crystal export is really not very good." — [USMS forum "HYTEC Help" (search snippet)](https://community.usms.org/swimming/f/general/4095/hytec-help/42729)
- A reseller listing says Meet Manager can "export reports in CSV and PDF formats" and print heat and psych sheets in one, two or three columns. This is a secondary source. — [SoftwareOne marketplace listing (search snippet)](https://marketplace.platform.softwareone.com/product/hy-tek/PCP-9548-4985)
- A community meet-procedure doc describes saving the Meet Program report through a save-as-PDF icon on the report screen. It names no version and I could not verify it against an official HY-TEK guide. — [gomotionapp cheat sheet (search snippet)](https://www.gomotionapp.com/mapvac/UserFiles/Image/QuickUpload/meet-manager-cheat-sheet_066728.pdf)
- The official "Create Psych Sheets and Heat Sheets" article does not list PDF, HTML or column options. For sharing it only points to a separate "Exporting Reports for Email" article, which returned 404 when I fetched it. — [HY-TEK support: Create Psych Sheets and Heat Sheets](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Create-Psych-Sheets-and-Heat-Sheets-Meet-Program-in-Swim-Meet-Manager)

**Local evidence: producer and creator metadata shows the path for each file**
| File | Pages | Creator / Title | Producer | Inferred path | Fonts |
|---|---|---|---|---|---|
| club_heats_greenville.pdf | 4 | Creator "Crystal Reports" | "macOS Version 15.6 (Build 24G84) Quartz PDFContext, AppendMode 1.1" | MM 7.0 native Crystal PDF export, later re-saved or annotated in macOS Preview | Cambria, Cambria-Bold (TrueType subset) |
| club_psych_pvcsc.pdf | 44 | "Crystal Reports" | "Powered By Crystal" | MM 7.0 native Crystal PDF export | Cambria, Cambria-Bold |
| hs_state_ihsaa_sat.pdf | 12 | "Crystal Reports" | "Powered By Crystal" | MM 8.0 native Crystal PDF export | Cambria, Cambria-Bold |
| hs_state_lhsaa_d4_finals.pdf | 3 | Title "Crystal Reports ActiveX Designer - mm8heatsheet3col.rpt", Author "Swim Meet" | "Microsoft: Print To PDF" | MM 8.0 printed through the Windows virtual printer | CIDFont+F1, CIDFont+F2 (Type0, names stripped) |
| ymca_prelim_heats.pdf | 4 | Title "Crystal Reports ActiveX Designer - mm8heatsheet2colNoTstd.rpt", Author "aquatics" | "Microsoft: Print To PDF" | MM 8.0 printed through the Windows virtual printer | CIDFont+F1, CIDFont+F2 |
| ncaa_d1_trials_program.pdf | 7 | Title "Microsoft Word - Cover page…", Creator "PScript5.dll Version 5.2.2" | "Adobe Acrobat Pro 2020" | Acrobat merge: Word cover plus HY-TEK pages from mixed paths (p.2 uses Cambria, so native Crystal; pp.3–6 use CIDFont F1/F2, so Microsoft Print to PDF) | mixed |
| summer_divisional_d4.pdf | 40 | — | "iLovePDF" | Club meet book (Word pages plus SwimTopia Meet Maestro heat sheet), merged | Calibri for book pages; SegoeUI for heat-sheet pages |
| summer_dual_bcc.pdf | 27 | Title "Georgetown at BCC (Home) 05/17/2025 \| Meet Maestro™", Creator Edge/Chrome 136 | "Skia/PDF m136" | Browser print of SwimTopia Meet Maestro, merged into a meet book | SegoeUI on heat pages |
| swimtopia_dual_calhoun.pdf | 7 | Title "2025 Calhoun at Dalton 06/02/2025 \| Meet Maestro™", Creator Chrome 136 | "Skia/PDF m136" | Chrome print of SwimTopia Meet Maestro | SegoeUI, SegoeUI-Bold, ArialMT |

The table comes from analyze.py output for all 9 files.
- **The Crystal report template name is embedded in the PDF Title when the file is printed through Microsoft Print to PDF.** For example, `mm8heatsheet3col.rpt` means a 3-column heat sheet, and `mm8heatsheet2colNoTstd.rpt` means 2 columns with no time-standard column. This is a free, reliable layout hint. — hs_state_lhsaa_d4_finals.pdf and ymca_prelim_heats.pdf metadata
- **Every page of every sample has a text layer.** analyze.py reported "pages w/o text 0" for all 9 files. All text lines are horizontal: the line direction is (1,0) everywhere, so there is no rotated text. — all files
- Images appear only on cover, map and sponsor pages, plus a small SwimTopia/team logo covering about 10% of each Meet Maestro heat page in summer_divisional_d4.pdf (pp.11–40). The HY-TEK pages contain no images. — pages.py output
- **Glyph-mapping bug on the Microsoft Print to PDF path:** "Butterfly" extracts as **"Butterϐly"**, with the fl ligature mapped to U+03D0, Greek beta symbol. Examples: `Event  37   Girls 13 & Over 100 LC Meter Butterϐly` (ymca_prelim_heats.pdf) and `Event  19   Men 200 Yard Butterϐly` (ncaa_d1_trials_program.pdf p.4). The native Crystal page in the same NCAA file extracts "200 Butterfly" correctly (p.2). — patterns.py and ctx.py output
- No sample showed characters split into separate glyphs. Words come out whole, but see the merged-token problems below.

### Inferences
- For a parent-facing app, OCR is almost never needed for HY-TEK or SwimTopia PDFs. A text-layer-first pipeline is right. Keep an OCR fallback only for phone photos or scans of printed sheets, which I found in neither the docs nor the samples.
- Normalize `ϐ`→`fl` (and probably other ligature code points) before matching event names.
- The Producer and Title metadata can route parsing: "Powered By Crystal" or "Crystal Reports" means HY-TEK native; "Microsoft: Print To PDF" plus a `mm8*.rpt` title means HY-TEK with a known template; "Meet Maestro™" in the Title or Skia means SwimTopia.

### Gaps
- I found no official HY-TEK documentation for the PDF button in the Meet Manager report preview, or for which Crystal Reports version and font embedding it uses. The Cambria font is an observation, not documented.
- I did not test an Adobe PDF printer (Acrobat Distiller) path or a CutePDF-style path. No sample used them directly; the NCAA file only used Acrobat for the merge and the Word cover.
- I found no sample or source of a scanned or photographed HY-TEK heat sheet, so I cannot say how common image-only PDFs are.

## What do HY-TEK HTML web reports look like (monospace `<pre>` text), and how do they differ from the PDF layout?

### Takeaway
HY-TEK's HTML and Flat HTML output is a **single-column, fixed-width, Courier-rendered text report** with `===` rule lines and padded columns. When it is printed to PDF it stays monospace and line-ordered, so it is the easiest layout to parse. Crystal PDFs instead use proportional fonts (Cambria), place 1–3 newspaper columns per page, and position each field as a separate text object. Real-time results publish HTML index and event pages, or XML in newer versions. Meet Mobile publishes structured data, not a PDF.

### Cited Findings
- A results file published as "FOR_UMResults_htm.pdf" (a HY-TEK HTM results page saved to PDF from Mac OS X Quartz) uses only **Courier and Courier-Bold**. It is laid out as fixed-width text. These are verbatim lines from p.1 as extracted (downloaded to scratchpad/dl2, read-only):
  ```
  Licensed to Fordham University     HY-TEK's MEET MANAGER 3.0 1/28/2017 03:50 PM
                       Fordham vs. Massachusetts - 1/28/2017
                                      Results
  Event 1  Women 200 Yard Medley Relay
  ===============================================================================
      School                                               Seed     Finals Points
  ===============================================================================
    1 Massachusetts, University of-NE  'A'                   NT    1:47.73   11
       1) Biron, Maddie B 19              2) Meiring, Chelsea J 18
       3) Grant, Rachel A 19              4) Baker, Ansley L 19
    4 Fordham University-MR  'D'                             NT   x1:51.02
  ```
  Features: relay letters appear in quotes ('A'), relay legs are numbered "1) … 2) …" two per line, a lowercase `x` prefix marks an exhibition time ("x1:51.02"), and the license banner sits at the top — [UMass Athletics: FOR_UMResults_htm.pdf](https://umassathletics.com/documents/download/2017/1/28/FOR_UMResults_htm.pdf)
- Meet Manager has a "Flat HTML" export target for reports, including results and psych sheets (see the citations in the first section) — [HY-TEK support: flat html](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Export-Meet-Results-Report-in-flat-html)
- Real-time results (Run > Preferences > Web Real-Time) send "an index page, initial default meet program pages (psych sheet) for each event" plus result pages to the host website. The page fetch did not name file formats. — [HY-TEK MM7 guide: Real-Time Results Setup](https://hytek.active.com/user_guides_html/swmm7/realtimepreferences.htm)
- The real-time index file is `evtindex.htm`. Newer versions may create `MeetResult.xml` instead, unless the operator unchecks "Generate with XML files" under Run > Preferences > Web Real-Time. — [HY-TEK support: Realtime Results Not Creating evtindex htm File (search summary)](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Realtime-Results-Meet-Manager-Not-Creating-evtindex-htm-File)
- Real-time results require the Pro option. F12 uploads the active event and F11 uploads the active heat. Without F12 enabled, files stay in `c:\realtime`. — [HY-TEK MM6 guide: How To Export Real-Time Results](https://hytek.active.com/user_guides_html/swmm6/howtoexportreal-timeresult.htm); [HY-TEK support: Using Real Time Results (search summary)](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Using-Real-Time-Results-in-Meet-Manager)
- TimerHub, a third-party realtime host, says it takes the scores report "in flat HTML format" from HY-TEK's Run menu and that "PDF or other formats are not supported" — [TimerHub help (search snippet)](https://timerhub.com/helpStatus.html)
- **Meet Mobile** publishing (Set-up > Meet Mobile Publishing) requires "Full Meet Data" or "no heat sheets will be published". The host can charge for heat sheets and is prompted to upload changes after each reseed. The data is rendered in the Meet Mobile app, not delivered as a PDF. — [HY-TEK support: Publishing Heat Sheets to Meet Mobile](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Publishing-Heat-Sheets-to-Meet-Mobile)
- **SDIF** (USA Swimming Standard Data Interchange Format v3.0, 1998) is a fixed-record format. "Each record is one-hundred sixty-two (162) bytes in length", including CR/LF. In the D0 Individual Event record, swimmer name is at position 12, length 28; birth date at 56, length 8 (MMDDYYYY); seed time at 89, length 8; prelim heat/lane at 125/127; finals heat/lane at 129/131. The spec names the extension `.SD3`. — [USMS-hosted SDIF v3 spec](https://www.usms.org/admin/sdifv3f.txt)
- HY-TEK also publishes the SDIF v3 spec on its support site, and Team Manager has a "Convert HY-TEK Export File to SDIF" function, which confirms that HY-TEK's own export files (.hy3, .cl2 and similar) are distinct from SDIF — [HY-TEK support: Specs for SDIF v3](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Specs-for-SDIF-Version-3-0-Format); [HY-TEK TM8 guide: Convert HY-TEK Export File to SDIF](https://hytek.active.com/User_Guides_HTML/SwTM8/HTML/converthy-tekexportfileto.htm)
- The proprietary `.hyv` (event file) format has been discussed in the SDIF developer forum; I did not read the thread's content — [sdif-forum: Hy-tek .hyv File Format](https://groups.google.com/g/sdif-forum/c/NmQtGVVIsNE)
- A sample club HTML results page from 2009, hosted on TeamUnify/GoMotion, mixes HTML `<TABLE>` scoring and indexes with `<PRE>` blocks of space-padded rows such as `     1   SWIMARIN A                   SM                     1:22.28`. It carries no HY-TEK generator string, so it may come from different software. I cite it only to show that `<PRE>` blocks are a pattern in swim HTML exports. — [gomotionapp SMLVResults.htm](https://www.gomotionapp.com/recmrsrs/UserFiles/Image/Archives/SMLVResults.htm)
- SwimTopia Meet Maestro heat sheets are made under Settings > Reports > Heat Sheet and saved as PDF through the browser print dialog. Options include a team filter ("sanitized" copy) and benchmark times. Meet Maestro "doesn't show empty lanes in the Heat Sheet" — [SwimTopia help center (search snippet)](https://help.swimtopia.com/hc/en-us/articles/360008451932); [SwimTopia community post (search snippet)](https://help.swimtopia.com/hc/en-us/community/posts/360043946172-Heat-Sheets-How-to-display-all-lanes); [GPSA wiki SwimTopia guidelines (search snippet)](https://gpsa-wiki.pages.dev/swimtopia-guidelines)
- Locally, SwimTopia PDFs confirm that empty lanes are omitted. In swimtopia_dual_calhoun.pdf p.1, Event #1 Heat 1 lists lanes 3, 4 and 5 only. HY-TEK PDFs print empty lane numbers: in ymca_prelim_heats.pdf p.1, Heat 1 shows lanes 1, 2, 6, 7 and 8 with no swimmer.

### Inferences
- HTML and flat-HTML output can be parsed with fixed character columns. Crystal PDFs need x-coordinate clustering: the columns are geometric, not character-based.
- If a parent receives a HY-TEK HTML link (real-time results or a psych sheet email), the `<pre>` text is the easiest input of all. Treat it as a first-class input alongside PDF.
- SDIF (.sd3/.cl2) and HY-TEK (.hy3/.hyv/.ev3) files are machine formats that coaches and hosts exchange. Parents rarely receive them, but they would give exact data where available.

### Gaps
- I did not retrieve a live, modern MM 7/8 real-time `evtindex.htm` or event page to quote its exact `<pre>` markup. The only HY-TEK HTML sample I verified is the MM 3.0 results page printed to PDF. Assume MM 7/8 HTML is similar, but this is unverified.
- I found no official documentation of the .hy3/.cl2/.hyv/.ev3 layouts or of a semicolon/CSV export from Meet Manager. The CSV mention comes only from TM docs and a reseller listing.
- I did not research TeamUnify/SportsEngine (OnDeck) heat-sheet re-rendering or the Meet Mobile app's own screen layout. There were no samples, and the tool-call budget was used on primary HY-TEK sources.

## Across the 9 local samples, what layout features are shared and what varies?

### Takeaway
The six HY-TEK files share a recognisable skeleton:
- A 4–5 line page header: licensee left, `HY-TEK's MEET MANAGER 7.0/8.0 - [time] date  Page N` right, then meet name, date line and report title.
- **No footer**: the last line on a page is a data row.
- `Event  N   …` or `#N …` event headers.
- `Heat X of Y [Prelims|Finals] [Starts at hh:mm PM]` heat headers.
- `Last, First [MI]` names, followed by age or school year, team and seed time.

They vary in four ways:
- **Column count**: 1 for IHSAA, 2 for psych/YMCA/NCAA, 3 for Greenville/LHSAA.
- **Event header style**: "Event  N" vs "#N".
- **Relay rendering**: 4 legs in two rows, a numbered "1) … 8)" grid including alternates, or the team only with no legs.
- **Extras**: record and time-standard lines, Yr vs Age, and truncation of long names in the 3-column template.

The three SwimTopia files are not HY-TEK at all, even though they look similar. They are 3-column Meet Maestro output with a browser header and footer, an "EXH" marker on a separate line, and names that wrap. Across all files, the raw `get_text()` order puts fields within a row out of order, so parsing must be coordinate-based.

### Cited Findings (all local; verbatim text, x positions in points)

**Shared HY-TEK header (no footer anywhere)**
- `Greenville Swim Club` / `HY-TEK's MEET MANAGER 7.0 - 12/5/2025  Page 1` / `December Invitational - 12/6/2025` / `Meet Program - Session 1` — club_heats_greenville.pdf p.1
- `MAKO Swimming` / `HY-TEK's MEET MANAGER 7.0 - 11:14 AM  9/22/2025  Page 1` / `MAKO FALL INVITATIONAL 2025 - 9/27/2025 to 9/28/2025` / `Psych Sheet` — club_psych_pvcsc.pdf p.1
- `IUPUI Natatorium - Site License` / `HY-TEK's MEET MANAGER 8.0 - 8:49 PM  2/28/2025  Page 1` / `2025 IHSAA Boys Swimming/Diving Championship` / `IU Natatorium Feb 28 - Mar 1, 2025` / `Meet Program - Indiana Boys High School State Swimming and Diving Finals` — hs_state_ihsaa_sat.pdf p.1
- `SPAR Aquatic Center - Site License` / `HY-TEK's MEET MANAGER 8.0 - 7:03 PM  11/19/2025  Page 1` / `LHSAA Division IV Swimming Championship` / `November 19-20, 2025 @ SPAR Aquatic Center` / `Meet Program - Finals` — hs_state_lhsaa_d4_finals.pdf p.1
- `Wellmark YMCA` / `HY-TEK's MEET MANAGER 8.0 - 7:41 PM  5/9/2025  Page 1` / `2025 IA DSMY May LCM Invitational - 5/9/2025 to 5/11/2025` / `Sanction #:  IA-25-81` / `Meet Program - Saturday Morning - 13&Over Prelims` — ymca_prelim_heats.pdf p.1
- `NCAA Division I Championship Meet` / `HY-TEK's MEET MANAGER 8.0 - 5:01 PM  3/28/2025  Page 2` / `2025 NCAA Division I Men's` / `Swimming & Diving Championships` / `Meet Program - Saturday - Trials` — ncaa_d1_trials_program.pdf p.4. Page numbering restarts at 1 for each merged HY-TEK report (pp.2, 3 and 6 each say "Page 1").
- Greenville omits the time from the banner (`7.0 - 12/5/2025`); the others include it. In a Crystal export the banner occupies the top-right at x≈294–372. The bottom-most line on every HY-TEK page is a data row, e.g. `8 Ham, Jayden 16 SCHS-NC 38.88` (Greenville) or `7 LaLande, Tedd 8 ESAHS 3:01.84` (LHSAA). There is no footer. — patterns.py "bottom lines"

**Columns per page (x of the "Heat"/"Event" header words)**
- Greenville: **3 columns** at x≈18 / 212 / 407 — club_heats_greenville.pdf p.1 (Heat words at x=18, 212, 407)
- LHSAA: **3 columns** at x≈18 / 212 / 407 (template `mm8heatsheet3col.rpt`) — hs_state_lhsaa_d4_finals.pdf p.1
- PVCSC psych: **2 columns** at x≈18 / 310 — club_psych_pvcsc.pdf p.1
- YMCA: **2 columns** at x≈18 / 310 (template `mm8heatsheet2colNoTstd.rpt`) — ymca_prelim_heats.pdf p.1
- NCAA heats: **2 columns** at x≈18 / 310 — ncaa_d1_trials_program.pdf p.4
- IHSAA: **1 column**, full width (Lane x=18, Name x=54, Year x≈205, School x=228, Prelims x≈396) — hs_state_ihsaa_sat.pdf pp.1, 7
- SwimTopia: **3 columns** at x≈82 / 235 / 388 (Calhoun p.1), x≈29 / 218 / 407 (BCC p.14) and x≈43 / 222 / 402 (Divisional p.11)
- Events and heats flow down column 1, then column 2, then column 3, newspaper style. A heat continued from the previous page gets a continuation header, e.g. `Heat 2 (#19 Girls 100 Yard Breaststroke)` (Greenville p.4), `Heat   6 Prelims (#17 Men 100 Yard Freestyle)` (NCAA p.4), or for psych sheets `Event  2 ...(Mixed 11-12 50 Yard Freestyle)` (club_psych_pvcsc.pdf pp.2–3).

**Event and heat header lines**
- `#1 Girls 200 Yard Medley Relay`, `#5 Girls 200 Yard IM` — Greenville p.1. `#N` style also appears in LHSAA.
- `Event  1   Mixed 11-12 100 Yard Butterfly` (triple-spaced) — PVCSC p.1. `Event  33   Girls 13 & Over 100 LC Meter Freestyle` — YMCA p.1. `Event  1   Boys 200 Yard Medley Relay` — IHSAA p.1.
- Heat headers:
  - `Heat   1 of 2   Finals   Starts at 01:15 PM` — Greenville p.1
  - `Heat   1 of 6   Prelims` — YMCA p.1
  - `Heat   1   B - Final` and `Heat   2   A - Final` — IHSAA and LHSAA
  - `Heat 1 of 5 Finals Starts at 04:00 PM` — NCAA p.6
- SwimTopia: `#1 Girls 6 & Under 25yd Freestyle` / `Heat 1 of 1` (Calhoun p.1) and `Heat 1 of 1` + `Est Start: 7:00 AM` (BCC p.14)
- Column header rows:
  - Individual: `Lane  Name  Age  School  Seed Time` (Greenville), `Lane Name Age Team Seed Time` (YMCA), `Lane Name Yr School Seed Time` (NCAA), `Lane Name Year School Prelims` (IHSAA), `Lane Name Yr School Prelims` (LHSAA)
  - Relay: `Lane Team Relay Seed Time`
  - Psych sheet: `Name Age Team Seed Time` with a rank number, not a lane

**Example individual rows (reconstructed left to right by y)**
- Greenville p.1 (3-col): `1 Morgan, Rex R 15 SWANS 2:52.53`, `4 Johnson, Sam WCHS-NC 1:49.93` (age blank), `2 Peckous, Olivia ECHSN-NC NT`
- PVCSC psych p.1: `1 Hartman, Charlie M12 NCAP 1:02.83`, `4 Ruiz de Gamboa, Ana W12 SDS 27.43`, `30 Le, GabriellA W11 AAC 1:31.49`. Gender and age are fused as M12/W12, and the rank number appears instead of a lane. `56 Christian, Gabe M12 PM NT`.
- YMCA p.1: `3 Weis, Anabelle L 13 BLAZ-IA NT`, `4 Alvegaard-Struble, Kaya 18 KCB-MV 1:00.93`, `3 Cline, Haven A 16 North Side Swim-IA 1:06.07` (team name with spaces)
- NCAA p.4: `1 Taylor, Lamar 5Y Tennessee 41.97`, `7 Dupont Cabrera, Andres JR Stanford 41.72`. Year codes are FR/SO/JR/SR/5Y.
- IHSAA p.7 (first-name-first, full school names): `4 Rocco Tajc 10 Harrison (West Lafayette) 45.90`, `6 Sam Wolfe 12 North Central (Indpls.) 46.24`, then an `Alternates` section listing `1 Jack Collins 12 Culver Academies 47.34`.
- LHSAA p.1 (3-col, truncated names): `4 Napper, Camd JR CEDAR 1:56.08`, `8 Snider, Maddo 8 GHS 2:35.01`, `4 Fowlkes, Hend 8 HSM 2:17.17`. First names are cut to about 4–5 characters, and the grade appears as FR/SO/JR/SR or as "8"/"7" for middle schoolers.
- SwimTopia Calhoun p.1: `3 Tate, Ava 6 DALT 38.25`, with a name wrapping onto a second line: `5 Rhinehart, Emerson 5 CBB 53.78` / `Mae`. Exhibition swims have `EXH` on its own line under the swimmer: `2 Reséndiz Cervantes, 11 DALT NT` / `Danya` / `EXH`.

**Example relay rows**
- Greenville p.1: `2 WOHS-NC A 2:40.18`, then the legs in two rows: `Mueller, Hannah  Carkhuff, Alyssa` / `Barnes, Carlyn  Bryan, Savannah`. Ages appear for some teams only: `Ayers, Taylor 17  Moore, Gracie 17`.
- IHSAA p.1: `1 Northridge 1:36.11`, then a 4x2 numbered grid of eight swimmers (four legs plus four alternates): `1) Evan Haney 12  2) Sawyer Lehman 12  3) Christopher Dibley 9  4) Liam Hallberg 10` / `5) Aiden Neff 12  6) Madox Hembree 12  7) Caleb Kreuter 9  8) Jeremiah Bekhterev 11`
- LHSAA p.1: team only, no legs: `1 DUNH 2:25.89`, `4 ESAHS 2:01.48`
- SwimTopia BCC p.14: `1 BCC Sharks B BCC 2:13.99`, then `1) Braud, James (6)  2) Kastelic, Wilbur (6)` / `3) Hsueh, Elisa (6)  4) Casey, June (5)`. The age appears in parentheses.

**Markers, records and time standards**
- `NT` (no time) appears in all files. PVCSC alone has 995 occurrences.
- Standalone single letters `X`, `L`, `S`, `Y` in HY-TEK samples are **middle initials, not markers**: `Stanke, X R 16` (Greenville p.1), `Liu, Kaylee Y 14` (YMCA p.1). I found no exhibition `x`-prefixed times and no course-suffix seeds like `1:05.12Y` in any local PDF. The patterns.py "time+suffix" and "xtime" counts were 0.
- Records and standards under the event header:
  - IHSAA: `State Record: 1:26.88 2022 Carmel  S. Sullivan, R. Malicki, A. Shackell, C. Holmes`, then `1:36.93 SCUT` (p.1)
  - LHSAA: `LHSAA: 1:45.68 2024 Dominican`, `Division IV: 1:53.01 2024 Pope John Paul II Hig` (truncated), `1:44.15 AAA`, `1:46.22 AAC`, `2:35.99 DIV Qualifying` (p.1)
  - NCAA p.6: `NCAA:14:12.08 2/22/2020 Bobby Finke`, `Meet:14:12.52`, `American:14:12.08`, `U. S. Open:14:12.08`. The label and time are merged into one token.
  - SwimTopia: a team record block `DIL Georgetown Aquadillos  2016 1:19.19  Roger Henson, Connor Minear, Hayden Gembol, Paisley Rine` (BCC p.14)
- The relay letter (A/B) is its own token in a "Relay" column in HY-TEK. In SwimTopia it is joined with the team code (`B BCC`, `A GT`).

**Extraction problems observed**
- **Raw `get_text()` order is not left to right.** Greenville relay: `'A', '2:40.18', 'WOHS-NC', '2', 'Mueller, Hannah'…`, so the lane number "2" comes after the team. PVCSC psych: `'NCAP', '1:02.83', 'M12', 'Hartman, Charlie', '1'`, with the team and time before the name. YMCA and NCAA show the same pattern: `'Tennessee', '41.97', ' 5Y', 'Taylor, Lamar', '1'`. Each field is a separate Crystal text object, and PyMuPDF emits them in content-stream order. — dump.py output for those files
- **Columns interleave when grouping by y.** Rows from columns 1–3 share y bands but are offset by a few points: Greenville relay legs sit at y=134 while column-3 rows sit at y=129/140. A naive line join merges unrelated swimmers. You need to split by column first, using x ranges from the header positions, then group by y with about 3pt tolerance. — club_heats_greenville.pdf p.1
- **Merged tokens:**
  - `Barents-Froman 128) Landon` — the age "12" fused with the next leg number "8)" (hs_state_ihsaa_sat.pdf p.2)
  - `NCAA:14:12.08` (ncaa p.6)
  - YMCA ages extract with a leading space (`' 13'`), and NCAA year codes do too (`' 5Y'`)
- **Truncation in the 3-column template:** first names like `Camd`, `Maddo`, `Hend`, `Sawy` and the school `Pope John Paul II Hig` are cut. Matching a parent's swimmer name against these needs prefix or fuzzy matching. — hs_state_lhsaa_d4_finals.pdf p.1
- **Name-order variation:** IHSAA uses "First Last". Every other file uses "Last, First [MI]".
- **Ligature corruption:** `Butterϐly` (see the first section).
- **Mixed documents:** summer_divisional_d4.pdf (pp.1–10 meet-book prose, pp.11–40 heat sheet), summer_dual_bcc.pdf (pp.1–13 book, pp.14–27 heat sheet) and ncaa (cover, session report, heats, timeline script on p.7) need page classification first. SwimTopia pages carry a browser header (`6/2/25, 2:41 PM  2025 Calhoun at Dalton 06/02/2025 | Meet Maestro™`) and a footer, either the URL `https://maestro.swimtopia.com/a/reports/meet/89689/heat-sheets 1/7` (Calhoun) or `SwimTopia Meet Maestro™ Download the SwimTopia Mobile App for Live Results & More Printed …` (BCC/Divisional). The meet-book prose also contains decoy text like `Event 45 Aging out Swimmer Exhibition Swim*` (summer_divisional_d4.pdf p.5).

### Inferences
- A deterministic pre-pass could sharply cut LLM input noise and cost. It would detect HY-TEK pages from the banner regex `HY-TEK's MEET MANAGER \d\.\d`, find column x-ranges from `Heat`/`Event`/`#N` header positions, rebuild rows per column, normalize ligatures, and strip banners. Opus would still handle the final extraction.
- Name matching for highlighting must tolerate several things: "First Last" vs "Last, First", trailing middle initials, gender-age fusion (W12), truncated first names, and wrapped second-line names in SwimTopia.
- The PDF Title's `mm8heatsheet{2,3}col[NoTstd].rpt` (only present on the Print to PDF path) and the x positions 18/212/407 or 18/310 are strong signals of the template.

### Gaps
- I did not check whether HY-TEK Crystal PDFs have highlightable word bounding boxes that line up with visual glyphs for every font, which matters for drawing highlights. Bounding boxes looked consistent in the dumps, but I ran no rendering check.
- I had no 1-column standard heat sheet from a club meet, no diving-only pages, and no "Timeline"/"Session Report" parsing needs beyond NCAA p.2. Coverage of those layouts is thin.
