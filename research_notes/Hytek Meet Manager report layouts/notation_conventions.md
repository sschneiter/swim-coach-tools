# HY-TEK Swim Meet Manager (7.0/8.0): Notation Conventions in Printed Heat Sheets, Psych Sheets and Results

Source note: three kinds of evidence are used. (a) Official HY-TEK help pages (hytek.active.com user guides, support.activenetwork.com KB). (b) Real public MM 7.0/8.0 PDFs that I downloaded and ran through pdfplumber, cited by URL. (c) Six more real MM 8.0/7.0 PDFs that were already in the shared session scratchpad (`.../scratchpad/pdfs/`: `psych1.pdf`, `res_dual.pdf`, `res_ncsa.pdf`, `res_pf.pdf`, `entries.pdf`, `session_hsl.pdf`). Another agent downloaded those and did not record their source URLs, so I cite them as "[local sample: file, printed header]". Their text is real MM output, but the original URL could not be cited.

Text-extraction warning (seen in every sample): pdfplumber/pypdf output of HY-TEK Crystal Reports PDFs often (1) glues fields together (`10SWAT`, `14MH-SS`, `1:57.58Y_____`, `1:52.09NAT8`), (2) interleaves the 2-column and 3-column layouts line by line, (3) breaks ligatures (`Butter(cid:976)ly` = "Butterfly", `Of(cid:976)ice` = "Office"), (4) splits column headers (`Ag e`, `Y r`, `Re lay`), and (5) scrambles long names into digits (`McEachern, Carolin 1e7` = "Caroline", age 17). The tokenizer has to handle glued tokens. Do not split on whitespace alone.

## 1. Seed/entry time and result-time tokens (formats, markers, positions)

### Takeaway
Times print as `[prefix]m:ss.hh` or `ss.hh` with optional glued suffixes. After the time can come a course letter (Y/S/L), a time-standard tag (glued or space-separated), a record flag character, and in results `q` and/or a standard/points column. Prefix characters (`X` exhibition, `x` non-scoring, `J` judge's decision, `*`/`#`/`!`/`$` special) sit directly before the time. Status words (NT, NS, DQ, DNF, DFS, OTL, SCR) replace the time. `*` before a place number means a tie, and in the athlete-name column, status prefixes (`*` foreign, `x` exhibition, `#` rookie, `%` disabled) can appear when that option is on.

### Cited Findings
**Time value formats**
- Times can be entered as `12345`, `123.45` or `1:23.45`. Diving scores are entered as `74575` or `745.75` — [HY-TEK MM8 Enter Results](https://hytek.active.com/user_guides_html/swmm8/enterresults.htm)
- Entry times are keyed with or without punctuation (`12345` or `1:23.45`). `NT` (No Time) is a valid entry — [HY-TEK MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm)
- Printed examples: `58.43`, `1:04.60`, `2:34.96` (psych sheet, MM 8.0) — [2024 MW Midwestern SC Champs psych sheet](https://www.gomotionapp.com/mwslsc/UserFiles/File/2024%20MW%20Short%20Course/saturday-afternoon-psych-sheets_040546.pdf). Distance times such as `5:37.13` — [2025 Iowa YMCA State psych sheet, MM 7.0](https://www.gomotionapp.com/iysec/UserFiles/Image/QuickUpload/girls-2025-state-meet-psych-sheets_000446.pdf)
- Heat sheets print a results line after the seed time (`2:13.48 _____`). It is controlled by the "Line For Results" option, and in extracted text it can be glued to the time (`1:57.58Y_____`) — [YMCA LC Champs 2024 program, MM 8.0](https://www.ymcaswimminganddiving.org/yusa/UserFiles/Image/QuickUpload/wednesday-prelim_014511.pdf); option described in [Hy-Tek MM 8.0 Quick Reference Guide (unofficial)](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html)

**Course suffix letters (after time)**
- A course designator can be appended to an entry time, for example `1:23.45Y` for a yard time in an LCM meet. In the Athlete Browser you "add an L, S, or Y to the entry time" — [MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm)
- MM converts off-course times. Example: in an LCM meet, `1:13.45Y` is converted to `1:23.16L` — [search summary of course-conversion guides; see HY-TEK MM6 Converting Entry Times](https://hytek.active.com/user_guides_html/swmm6/convertingseedtimes.htm)
- Report option "Always display actual entry time": shows the actual seed time on heat sheets instead of the converted time — [MM8 Report Formats](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm)
- Real example, LCM heat sheet with yard seeds shown with a `Y` suffix: `4 Womble, Peyton 16 YOTA 1:57.58Y_____` — [YMCA LC Champs 2024 program](https://www.ymcaswimminganddiving.org/yusa/UserFiles/Image/QuickUpload/wednesday-prelim_014511.pdf)
- Real example, LCM psych sheet with suffixes `Y` (212 times), `S` (2), `LB` (490), `YB` (35) glued to times, e.g. `2:24.40LB`, `57.04Y`, `1:11.30S`, `2:04.45YB`. Conforming LCM times in the same events have no suffix — [local sample: psych1.pdf, "Metroplex Aquatics Team HY-TEK's MEET MANAGER 8.0", USA-S sanction NT 032-26]
- Seeding option "Seed non-conforming times last" orders by a course sequence such as `YSL` — [HY-TEK MM6 Seed Non-Conforming Times Last](https://hytek.active.com/user_guides_html/swmm6/seednonconformingtimes.htm)
- Only Y/S/L are documented as course letters on these pages. I found no documented "M" or other letter for seed times.

**Bonus**
- To make an entry a Bonus entry, type `b`/`B` in front of the time. There is also a Bonus checkbox ("an extra entry ... that maybe did not meet the qualifying time"). Entries with only EXH or Bonus checked ARE seeded — [MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm)
- With "Seed Non-Conforming Times Last" on, bonus entries are seeded after the regular entries — (claim in search results attributed to HY-TEK docs; page not fetched directly) [MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm)
- Uncertain: the printed `B` in `2:24.40LB` / `2:04.45YB` (local psych1 sample) sits after the course letter, at the bottom of each event. That fits bonus entries printing as `<time><course>B`, but I found no HY-TEK document that states the printed form. Treat it as unconfirmed.

**Special characters `*`, `#`, `!`, `$` (before time)**
- Typed in front of an entry time. "MEET MANAGER will display that character on the Psych Sheet and Team Entry reports." Entries with any of these special characters WILL NOT be seeded. Uses include tracking athletes with no proof of time, or an optional USMS 6th event — [MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm)
- The session report has an "Include * type entries" option so that Special (*) entries are counted — [Hy-Tek MM8 Quick Reference Guide (unofficial)](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html)

**Exhibition `X` / non-scoring `x` / Judge's decision `J` (results, before time)**
- `x` (lowercase): result did not meet the event's qualifying time, or the entry exceeded the team's scoring limit, so it is excluded from scoring (e.g. `x2:35.61`). `X` (uppercase): exhibition time (e.g. `X2:35.61`). `J`: Judge's Decision, place/points changed with the JD button (e.g. `J2:35.61`). `q`: qualified for the next round. `+`/`-` after a standard: over/under-achiever (e.g. `1:23.45 A+`, `1:33.45 B-`) — [HY-TEK KB: Results Report Abbreviations](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Results-Report-Abbreviations)
- Entering `x`/`X` before an entry time makes it Exhibition — [MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm)
- Report options: "Suppress small 'x' for scorer limits", "Suppress the 'J' for JD on results", "Suppress results 'q' for Advancers", "Flag Over-Achievers with a '+'", "Flag Under-Achievers with a '-'" — [MM8 Report Formats](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm)
- Real examples: exhibition results printed with place `---` and `X` prefix: `--- Stewart, Ben P 14LR X30.20`, relay `--- LR C X3:22.83` (dual-meet results) — [local sample: res_dual.pdf, "Marine Hills Rec. Swim Team HY-TEK's MEET MANAGER 7.0", Marine Hills vs Lakeridge 7/17/2025]
- Real `J` examples: `10 Nishikawa, Kendra-Ray SO IOL J25.29 QUAL`, `2 Sung, Jihoon JR IOL J46.60 QUAL` — [HHSAA 2025 complete results, MM 8.0](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf)
- Real `q` examples: `1:13.98 q`; glued with a standard, `1:59.82 qQUAL`; in diving `306.90 q` — [local sample: res_pf.pdf, North Texas "2025 A/BB LC Prelims/Finals"]; [HHSAA 2025 results](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf)

**Status words replacing time**
- Results codes: `NS`/`S` No Show, `DNF`/`D` Did Not Finish, `DQ`/`Q` Disqualified (a time can still be entered with DQ checked), `DFS` Declared False Start (NOT a DQ), `OTL` Over the Time Limit (NOT a DQ). Single-letter forms are data-entry shortcuts. The printed forms are NS/DNF/DQ — [MM8 Enter Results](https://hytek.active.com/user_guides_html/swmm8/enterresults.htm)
- `NT` = No Time (entry with no seed) — [MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm). Printed example: `16 LIFE-NT A NT` (relay with no seed) — [local sample: psych1.pdf]
- "Display NT for result times under 5 seconds" option (times under 5 s are entered only to set finish order) — [MM8 Report Formats](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm)
- `SCR` is a checkbox on entries ("any entry with SCR or Alt checked WILL NOT be seeded") — [MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm). The Psych Sheet "Scratches" option includes scratched athletes, and the Results "No Shows"/"Scratches" options list NS/scratched swimmers at the bottom of results — [Hy-Tek MM8 Quick Reference (unofficial)](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html). I found no HY-TEK document or sample that shows the exact printed token for scratches (e.g. "SCR"). Unconfirmed.
- Real examples: DQ, with place `---` and the DQ reason on the next line when "DQ Codes" is on: `--- LR B DQ` / `Stroke infraction swimmer #2: Alternating movement of legs or feet - fly` — [local sample: res_dual.pdf]. DFS: `--- Miller, Skye SO PUN DFS` — [HHSAA 2025 results](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf)
- Results "DQ Results" option: "will report the swimmer's time, in spite of a DQ". "DQ Codes" shows DQ reasons — [Hy-Tek MM8 Quick Reference (unofficial)](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html)

**Ties**
- Real examples: tied places print with `*` before the place number: `*11 Busse, Franziska JR HPA 2:02.54 QUAL` / `*11 Lopez-Fando Monzon, Lola SO HPA 2:02.54 QUAL` — [HHSAA 2025 results](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf). I found no HY-TEK document that states this convention. It is inferred from the sample.

**Time-standard designators (after time)**
- Option "Suppress the Time Standard designator": shows the standard code only at the top of the report, not beside times — [MM8 Report Formats](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm)
- Real examples. Space-separated: `5:37.13 ST-Q` (Iowa YMCA) — [Iowa YMCA psych](https://www.gomotionapp.com/iysec/UserFiles/Image/QuickUpload/girls-2025-state-meet-psych-sheets_000446.pdf). `22.70 QUAL` (HHSAA) — [HHSAA results](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf). `30.05 PRE` (dual meet). Results with standard + points: `4:51.33 TYR 32`, relay `8:11.73# J 64` (J = "Wtr Jr" standard here, not a judge's decision) — [local sample: res_ncsa.pdf, "2025 NCSA Summer Swimming Championships", MM 8.0]. Psych: `1:54.55 JRSB` — [local sample: psych1.pdf]
- Standard codes are user-defined tags (examples seen: `ST-Q`, `QUAL`, `PRE`, `TYR`, `O`, `J`, `QT`, `NAT`, `NAT8`, `JRS`, `JRSB`). Real event-header lists of standards: `4:54.69 TYR TYR Summer Champs` / `4:56.09 O US Open` / `5:00.29 J Wtr Jr` / `5:05.99 QT Qualifying Time` — [local sample: res_ncsa.pdf]

**Record flags (after time)**
- Real example: the record line `NCSA LC REC: 4:42.25 # 8/12/2021 Zoe Dixon NOVA of Virginia` defines flag `#`. Record-breaking results print the flag glued to the time: `59.86# TYR 32`, `1:59.24# TYR 32` — [local sample: res_ncsa.pdf]
- Records tags have a flag letter/character (e.g. "N" for USMS national records), which MM uses to flag record-breaking times automatically — [USMS National Records page (via search)](https://www.usms.org/comp/recordsmm.php)

**Athlete status prefixes on names**
- "Show athlete status with name" adds `*` foreigner, `x` exhibition, `#` rookie, `%` disabled as a prefix to the name — [MM8 Report Formats](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm)
- Unexplained real example: `Brothers, Calvin * 6MH-SS DQ`, `Lo, Stephen * 14MH-SS 32.34 2.0`. Here `*` comes after the first name, where a middle initial would go — [local sample: res_dual.pdf]. This does not match the documented name-prefix placement. It may be a literal `*` stored as the middle initial. Unresolved.

### Inferences
- Suggested composite regex for a time cell (after de-gluing):
  `^(?P<pre>[xXJ*#!$bB])?(?P<time>(?:\d{1,2}:)?\d{1,2}\.\d{2})(?P<course>[YSL])?(?P<bonus>B)?(?P<flag>[#!$%&@*^]+)?\s*(?P<q>q)?(?P<std>[A-Z][A-Z0-9-]{0,7}[+-]?)?$`
  plus a separate status alternation `^(NT|NS|DQ|DNF|DFS|OTL|SCR)$`.
- `x` vs `X` is case-sensitive and means different things in results. Do not case-fold.
- `J` is ambiguous. As a prefix (`J25.29`) it is a judge's decision. As a separate token after the time (`J 64`) it is a user-defined standard code. Position decides which.
- `#` is ambiguous too. As a prefix to a time it is a special entry character. Glued after a time it is a record flag (defined in the record header line). As a prefix to a name it means rookie. As a prefix to an event number (`#81`) it is the event marker.
- Place-column tokens: integer, `*`+integer (tie), `---` (DQ/NS/exhibition/no place).

### Gaps
- No official HY-TEK page found that shows the printed form of Bonus (whether `B` prints after the time, as the local sample suggests) or of scratches on psych sheets.
- `ADJ` (adjusted time) was not found in any HY-TEK doc or sample. In Team Manager/SWIMS contexts it may mean an adjusted/converted time, but this is unverified.
- No sample showed `!` or `$` special characters in print.
- The meaning of `*` after a first name in dual-meet results (res_dual) is unresolved.

## 2. Athlete identity fields (name formats, age/grade, IDs)

### Takeaway
Name format is controlled by MM8 Report Formats options: "Last, First M", "First M Last", initial forms, preferred vs legal first name. The age column can be replaced by birth year or show both. High-school meets print a `Yr` column (FR/SO/JR/SR, sometimes a grade number such as `8`). No report option for printing USA Swimming/registration IDs was found.

### Cited Findings
- "List athletes with last name first": checked → `Smith, Jessica R`; unchecked → `Jessica R Smith`. "Show athlete middle initial" toggles the initial. "Use first name instead of preferred name" (e.g. Kate vs Katie). "First name initial with full last name" → `Smith, J` / `J Smith`. "Full first name with last name initial" → `S, Jessica` / `Jessica S` — [MM8 Report Formats](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm)
- "Show birth year in place of age" (2-digit birth year, e.g. `92`). "Show both age and birth year (1 col only)" prints `14-92` on single-column heat sheets, psych sheets and results — [MM8 Report Formats](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm)
- Real examples of First Last + age: `1 Elise Knispel 12GOAL 2:34.96` (age glued to team in extraction) — [MW psych 2024](https://www.gomotionapp.com/mwslsc/UserFiles/File/2024%20MW%20Short%20Course/saturday-afternoon-psych-sheets_040546.pdf). Last, First: `4 Womble, Peyton 16 YOTA 1:57.58Y` — [YMCA LC program](https://www.ymcaswimminganddiving.org/yusa/UserFiles/Image/QuickUpload/wednesday-prelim_014511.pdf). Last, First M: `1 Elam, Maddy R 12 COR-NT 2:33.29 20` — [local sample: res_pf.pdf]
- Relay legs: `1) Evelyn Campbell 8 2) Meredith Brokel 8` (name + age) — [Iowa YMCA psych](https://www.gomotionapp.com/iysec/UserFiles/Image/QuickUpload/girls-2025-state-meet-psych-sheets_000446.pdf). With HS class: `1) Webster, Journei JR 2) Kimi, Reia SR` — [HHSAA results](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf). Abbreviated relay list on a record line: `T Janton, A Elder, B Patterson, T Tsakumis` — [DIAA boys psych 2023](https://education.delaware.gov/diaa/wp-content/uploads/sites/2/2023/02/pysch-boys-2023.pdf). "Relay Athlete Names" option sets how many names print (0 or 4) — [Hy-Tek MM8 Quick Reference (unofficial)](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html)
- HS `Yr` column: header `Name Yr School Seed Time`; values `SO`, `SR`, `JR`, `FR`, plus a grade number for a middle-schooler (`3 Bailey Stevenson 8 CSW 158.45`) — [DIAA diving psych 2024](https://education.delaware.gov/diaa/wp-content/uploads/sites/2/2024/02/psych-diving-prelim.pdf). The `Yr` field can be blank: `2 Dao, Anna Sophia PUN 376.05 4` — [HHSAA results](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf)
- Event Age: an entry can be given an event age different from the athlete's age (e.g. a 14-year-old entered as 15 for a 15 & over group) — [MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm)
- Possible preferred-name-in-parentheses example in a Team Entries report: `De Aguirre Sikorski, (Alexandra De A - Female - Age: 11` — [local sample: entries.pdf, "Hamden Hall Country Day School HY-TEK's MEET MANAGER 8.0", 2026 CT Open Water Championship]. It is truncated and its meaning is unclear.

### Inferences
- A name parser needs at least four shapes: `Last, First[ M]`, `First[ M] Last`, `Last, F` / `F Last`, `F, First` / `First L`. Hyphenated and multi-word surnames are common (`Bratincsak-Valla, Noelle`, `Lopez-Fando Monzon, Lola`, `Trevor Ten Napel`).
- The age/year column holds integers 5–99, a 2-digit birth year, `NN-YY`, `FR|SO|JR|SR`, a grade number, or nothing.

### Gaps
- No MM report option was found that prints USA Swimming IDs or athlete registration numbers on heat sheets, psych sheets or results.
- No documentation found for a preferred name printed in parentheses. The docs only say preferred-vs-legal first name is a toggle.
- College-edition class designators (e.g. `FR/SO/JR/SR/GR`, `5Y`) not confirmed from a sample.

## 3. Team fields (abbreviation, LSC suffix, full names, unattached, options)

### Takeaway
By default, club meets print the team abbreviation plus `-LSC` (e.g. `MUS-IA`, `COPS-NT`, `MH-SS`). Options can remove the LSC suffix, switch to the alternate abbreviation, print the home town, add a 2nd club or a country code, or print the full team name. HS meets print short school codes (`NEWC`, `PUN`).

### Cited Findings
- Options: "Suppress LSC team designator", "Use Alternate Team Abbreviation", "Use home town in place of team", "Show 2nd Club with primary team" (full or short name depending on an 18-character limit and the report), "Show country code with team name" (e.g. `- USA`; 2-/3-column reports also need the LSC designator suppressed) — [MM8 Report Formats](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm)
- Team-name punctuation option: Upper/Lower Case, All Upper Case, or Leave as is — [HY-TEK KB: Displaying Team Name as Typed or All Caps (via search)](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Displaying-Team-Name-as-Typed-or-All-Caps)
- USMS guidance on running with workout groups by using "Use Alternate Team Abbreviation and Name" — [USMS: Running a Meet Using Alternate Team Names](https://www.usms.org/admin/lmschb/gto_using_alt_team_names.pdf)
- Real examples. Abbr-LSC: `MUS-IA`, `DSMY-IA` — [Iowa YMCA psych](https://www.gomotionapp.com/iysec/UserFiles/Image/QuickUpload/girls-2025-state-meet-psych-sheets_000446.pdf). `COPS-NT`, `SHRK-GU`, `MAC-AZ` — [local sample: psych1.pdf]. Abbreviation without LSC: `SWAT`, `GOAL` — [MW psych](https://www.gomotionapp.com/mwslsc/UserFiles/File/2024%20MW%20Short%20Course/saturday-afternoon-psych-sheets_040546.pdf). `YOTA`, `PCY` — [YMCA LC program](https://www.ymcaswimminganddiving.org/yusa/UserFiles/Image/QuickUpload/wednesday-prelim_014511.pdf). Full name + LSC: `Lakeside Swim Team-KY`, `Nova of Virginia Aquatics, Inc-VA` — [local sample: res_ncsa.pdf]. The full name also appears truncated in the score summary: `2. Marine Hills Swim and Tennis C 439` — [local sample: res_dual.pdf]
- Relay team cell: `TEAM  A` (relay letter column, header `Team Relay Seed Time`): `1 MACR-IA A 1:22.49 ST-Q` — [Iowa YMCA psych](https://www.gomotionapp.com/iysec/UserFiles/Image/QuickUpload/girls-2025-state-meet-psych-sheets_000446.pdf). Some HS sheets omit the relay letter: `1 SANF 1:41.12` — [DIAA boys psych](https://education.delaware.gov/diaa/wp-content/uploads/sites/2/2023/02/pysch-boys-2023.pdf). "Suppress 'A' Relay Designator" option — [MM8 Report Formats](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm)

### Inferences
- Team regex (club): `[A-Z0-9]{1,6}(?:-[A-Z]{2})?`. Watch out for collisions: an LSC suffix such as `-NT` (North Texas) looks the same as the `NT` no-time token, and `NS-IA` (a team) contains `NS`.
- Unattached is usually `UN-XX` or `UNAT`, but no sample confirmed this (see Gaps).

### Gaps
- No sample or doc confirmed how unattached athletes print (e.g. `UN-PV`, `Unattached-PV`).
- Whether full team names vs abbreviations on psych/heat sheets is a separate report setting (vs. column width) was not documented on the pages fetched.

## 4. Event headers, records lines and standards lines

### Takeaway
Event headers print as `Event N <Gender> <Age group> <Distance> <Course words> <Stroke> [Relay]` or `#N ...` (the `#` form appears in many 8.0 psych/heat sheets). Records and qualifying standards print as lines under the header: `<TAG>: <time> <date/year> <holder>` and `<time> <CODE> <description>`. Then the column header row follows (`Name Age Team Seed Time`, `Lane Name Age Team Seed Time`, `Name Yr School Seed Time`, `Team Relay Seed Time`).

### Cited Findings
- Header forms seen: `Event 1 Girls 11-12 400 Yard IM`, `Event 15 Girls 8 & Under 100 Yard Medley Relay` — [Iowa YMCA psych](https://www.gomotionapp.com/iysec/UserFiles/Image/QuickUpload/girls-2025-state-meet-psych-sheets_000446.pdf). `#83 Girls 10 & Under 100 Yard Freestyle` — [MW psych](https://www.gomotionapp.com/mwslsc/UserFiles/File/2024%20MW%20Short%20Course/saturday-afternoon-psych-sheets_040546.pdf). `Event 201 Women 200 LC Meter Freestyle` — [YMCA LC program](https://www.ymcaswimminganddiving.org/yusa/UserFiles/Image/QuickUpload/wednesday-prelim_014511.pdf). `#9 Girls 1 mtr Diving` — [DIAA diving psych](https://education.delaware.gov/diaa/wp-content/uploads/sites/2/2024/02/psych-diving-prelim.pdf). `#16 Boys 500 Yard Freestyle` (no age group, HS) — [DIAA boys psych](https://education.delaware.gov/diaa/wp-content/uploads/sites/2/2023/02/pysch-boys-2023.pdf). Short forms `#1 Girls 13-14 50 Yard Free`, `#15 Girls 8&U 100 Yard Free Relay` — [local sample: res_dual.pdf]. `#1 Girls 11&O 2500 Free 2.5K` (open water) — [local sample: entries.pdf]. `Finals 1 Mixed 8 & Under 100 Freestyle Relay` (session report, no course word) — [local sample: session_hsl.pdf]
- Continued-event headers on later pages: `#17 ... (Women 50 LC Meter Breaststroke)`, `(#14 Boys 15-18 200 Yard Medley Relay)` — [local samples: psych1.pdf, res_dual.pdf]
- Heat sheet heat lines: `Heat 1 of 10 Prelims Starts at 09:00 AM` — [YMCA LC program](https://www.ymcaswimminganddiving.org/yusa/UserFiles/Image/QuickUpload/wednesday-prelim_014511.pdf). Heat start times are optional ("Heat Start Times" option) — [Hy-Tek MM8 Quick Reference (unofficial)](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html)
- Results sub-headers: `A - Final`, `Finals`, `Semi-Finals`, `Preliminaries`. Columns: `Name Age Team Prelim Time Finals Time Points` — [local sample: res_ncsa.pdf]; [HHSAA results](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf)
- Age-group label options: "12 and Under as Under 13" (relabels "XX & Under" as "Under XX+1"), "13, 15, or 17 and Over as Senior/Open", "Relays as 4x100 and 4x200 style" — [MM8 Report Formats](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm)
- Records lines (shown "if set up" via the Records option on the meet program/psych sheet) — [Hy-Tek MM8 Quick Reference (unofficial)](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html). Real formats: `State Record: 5:00.69 3/3/2024 P. Gevock`, `State Record: 1:13.22 3/1/2005 Dmwc` (relay, team) — [Iowa YMCA psych](https://www.gomotionapp.com/iysec/UserFiles/Image/QuickUpload/girls-2025-state-meet-psych-sheets_000446.pdf). `National: 1:59.59 7/2022 Anna Moesch`, `Championship: 1:59.59 7/2022 Anna Moesch` — [YMCA LC program](https://www.ymcaswimminganddiving.org/yusa/UserFiles/Image/QuickUpload/wednesday-prelim_014511.pdf). `DIAA Champ: 1:33.48 2022 Salesianum School`, `DIAA Champ: 449.75 1994 Tara Rastelli` (diving) — [DIAA psych sheets](https://education.delaware.gov/diaa/wp-content/uploads/sites/2/2023/02/pysch-boys-2023.pdf). `AMER LC: 2:00.31 2024 MTRO-NT` — [local sample: psych1.pdf]. `NCSA LC REC: 4:42.25 # 8/12/2021 Zoe Dixon NOVA of Virginia` (with flag char) — [local sample: res_ncsa.pdf]
- Standards lines (shown "if set up" via the Time Standards option) — [Hy-Tek MM8 Quick Reference (unofficial)](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html). Real formats: `5:48.00 ST-Q` (code only) — [Iowa YMCA](https://www.gomotionapp.com/iysec/UserFiles/Image/QuickUpload/girls-2025-state-meet-psych-sheets_000446.pdf). `2:14.99 QUAL 2024 LC Qual` — [YMCA LC](https://www.ymcaswimminganddiving.org/yusa/UserFiles/Image/QuickUpload/wednesday-prelim_014511.pdf). `2:09.89 QUAL State Qual Standard` — [HHSAA](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf). `31.00 PRE Prelim Qualifier` — [local: res_dual.pdf]. `1:52.09NAT8 Nat 18 Under` (glued in extraction) — [local: psych1.pdf]
- Page header: `<Licensee> HY-TEK's MEET MANAGER 8.0 - <time> <date> Page N`, then the meet name/dates, the facility/course line (`Marshalltown YMCA-YWCA * Marshalltown, IA * 25 Yard Course`; `Dillon Aquatic Center - 25 yd, Sanction #: MWS24014`), and the report title (`Psych Sheet - ...`, `Meet Program - Day 2 Prelims`, `Results - Sunday Finals`) — [Iowa YMCA](https://www.gomotionapp.com/iysec/UserFiles/Image/QuickUpload/girls-2025-state-meet-psych-sheets_000446.pdf); [MW psych](https://www.gomotionapp.com/mwslsc/UserFiles/File/2024%20MW%20Short%20Course/saturday-afternoon-psych-sheets_040546.pdf). Variant `HY-TEK's MM 8.0` — [local: res_pf.pdf]

### Inferences
- Event header regex sketch:
  `^(?:Event\s+|#)(?P<num>\d+[A-Z]?)\s+(?P<gender>Girls|Boys|Women|Men|Mixed|Female|Male)\s+(?P<age>\d+\s*-\s*\d+|\d+\s*&\s*(?:Under|U|Over|O)|\d+&[UO]|Under\s+\d+|Senior|Open)?\s*(?P<dist>\d+)\s*(?P<course>Yard|LC Meter|SC Meter|Meter|yd|m)?\s*(?P<stroke>Freestyle|Free|Backstroke|Back|Breaststroke|Breast|Butterfly|Fly|IM|Medley)\s*(?P<relay>Relay)?`
  plus a diving alternative `(\d+)\s*mtr\s+Diving`. Age groups can be absent (HS events).
- Record line regex: `^(?P<tag>[A-Za-z0-9 .'-]+?):\s+(?P<time>[\d:.]+)\s*(?P<flag>[^\w\s])?\s+(?P<date>\d{1,2}/\d{1,2}/\d{4}|\d{1,2}/\d{4}|\d{4})\s+(?P<holder>.+)$`
- Standard line regex: `^(?P<time>[\d:.]+)\s*(?P<code>[A-Z][A-Z0-9-]*)\s*(?P<desc>.*)$`. The code may be glued to the time.

### Gaps
- Not seen in samples: swim-off headers (MM typically prints "Swim-off" as the round), time-trial headers, `Pool:`/`NAG:` record tag names. Their formatting is assumed to follow the generic `TAG: time date holder` pattern but is unverified.

## 5. Diving

### Takeaway
Diving events print as `N mtr Diving` (1 mtr, 3 mtr, platform). The seed/result column holds a points score (`248.10`) instead of a time. Results print a score and a `Finals Score`/`Prelim Score`/`Semis Score` column.

### Cited Findings
- Diving scores are entered as `74575` or `745.75` — [MM8 Enter Results](https://hytek.active.com/user_guides_html/swmm8/enterresults.htm)
- MM supports HS/college 1 m, 3 m and platform diving — [HY-TEK KB: Setup and Run Diving Events (via search summary)](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Setup-and-Run-Diving-Events)
- Psych example: `#9 Girls 1 mtr Diving` / `Name Yr School` / `1 Maddie Hiller SO NEWC 248.10` (no "Seed" header word) — [DIAA diving psych](https://education.delaware.gov/diaa/wp-content/uploads/sites/2/2024/02/psych-diving-prelim.pdf)
- Results example: `Name Yr School Finals Score` / `1 Barker, Hailey SR KEAL 380.85 6` (points), prelim rounds with `q` — [HHSAA results](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf)

### Inferences
- In diving rows, a score matching `\d{1,3}\.\d{2}` without a colon will collide with sub-minute swim times. Use the event header to decide whether the value is a score or a time.

### Gaps
- Per-dive sheets (dive numbers, DD, judges' awards) were not found in public MM printouts reviewed. Whether MM prints DD on psych/heat sheets is unconfirmed.

## 6. Course/units

### Takeaway
Course appears in event headers as `Yard`, `LC Meter`, or (by analogy, not seen) `SC Meter`, and in the facility line (`25 Yard Course`, `25 yd`). Off-course seed times get a `Y`/`S`/`L` suffix. MM converts them for seeding unless configured otherwise.

### Cited Findings
- `Event 201 Women 200 LC Meter Freestyle` — [YMCA LC program](https://www.ymcaswimminganddiving.org/yusa/UserFiles/Image/QuickUpload/wednesday-prelim_014511.pdf). `200 LC Meter Butter(cid:976)ly` — [local: res_pf.pdf]. (A `200m Medley Relay` form was seen only in a non-HY-TEK "Meet Maestro" sample, local st_heat.pdf, so it should not be counted as HY-TEK evidence.) `25 Yard Course` — [Iowa YMCA](https://www.gomotionapp.com/iysec/UserFiles/Image/QuickUpload/girls-2025-state-meet-psych-sheets_000446.pdf)
- Course letter suffix and conversion behaviour — [MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm); [MM6 Converting Entry Times](https://hytek.active.com/user_guides_html/swmm6/convertingseedtimes.htm); [MM8 Report Formats: "Always display actual entry time"](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm)
- Per a meet-director guide, many high-level meets do not use course conversions for seeding — [Swim NB Hy-tek guide (via search)](https://swimnb.poolq.net/pages/hy-tek-guide-for-meet-managers-en)

### Inferences
- When a suffix letter is present, the printed time is probably the actual (unconverted) time in that course. Without a suffix, the time is in the meet course or is a converted time. A converted time does not appear to carry a special marker in print.

### Gaps
- `SC Meter` header text was not seen in a sample (assumed by analogy with `LC Meter`).

## 7. High school and college edition differences

### Takeaway
HS/college output swaps `Age Team` for `Yr School` (class FR/SO/JR/SR, grade numbers possible), usually omits age groups from event names, uses school codes, and adds dual-meet/championship points columns and team-score summaries.

### Cited Findings
- `Name Yr School Seed Time` headers, `FR/SO/JR/SR` values, school codes (`NEWC`, `SANF`), and events without age groups (`#6 Boys 200 Yard IM`) — [DIAA boys psych 2023](https://education.delaware.gov/diaa/wp-content/uploads/sites/2/2023/02/pysch-boys-2023.pdf)
- Results with points after the time (`380.85 6`) — [HHSAA results](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf). Dual-meet (rec league, MM 7.0) results with points `30.05 PRE` / `34.08 4.0` and `Combined Team Scores - Through Event 72` / `1. Lakeridge Swim Club 495` — [local: res_dual.pdf]
- Exhibition swimmers in dual meets print with place `---` and an `X` time prefix — [local: res_dual.pdf]

### Inferences
- The points column can be an integer (`32`) or a decimal (`4.0`). Parse it as an optional trailing number after the time/standard.

### Gaps
- No college (NCAA) MM sample was reviewed. College-specific class codes and "Bonus" semantics in HS (where "bonus"/exhibition rules vary by state) are unverified. No HY-TEK doc describing HS-edition-specific report options was fetched.
