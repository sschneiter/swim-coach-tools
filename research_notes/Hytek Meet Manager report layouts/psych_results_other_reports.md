# HY-TEK Meet Manager 7.0/8.0 reports other than the Meet Program (Psych Sheet, Results, Entry Lists, Lane/Timer, Session Report, Rosters, web/HTML outputs), plus the document types a parent might receive

Method note: the official HY-TEK user guides (hytek.active.com/user_guides_html/swmm7 and swmm8) were read for dialog options. Example lines were taken from real public PDFs, downloaded and run through text extraction (pdfplumber). Quoted rows are the extracted text. Where a PDF uses 2 or 3 columns, plain text extraction **interleaves the left and right columns line by line**. That is a parser hazard in its own right, and it shows in several quotes below. Extraction artifacts are kept as found, for example the age running into the name in "McEachern, Carolin 1e7" and "Ag e" in place of "Age".

## 1. Psych Sheet: options and printed layout

### Takeaway
The Psych Sheet is a per-event list of entries, not heats. It can be sorted Fast to Slow, Slow to Fast, or Alphabetical, and printed in 1, 2 or 3 columns. Optional extras are ranks, a multi-age split, time standards and records. The page header reads "Psych Sheet". Event headers look like "#4 Men 200 LC Meter Freestyle". Individual rows are "Rank Last, First Age TEAM-LSC SeedTime[suffix]". Relay rows are "Rank TEAM-LSC Letter SeedTime". A row has no heat or lane.

### Cited Findings
- The MM7 Psych Sheet dialog has Single, Double or Triple Column, Flat HTML (an HTML file instead of a report), RTF Export (multi-column output goes to a single column in RTF), 1 Event Per Page, Double Space (a blank line under each entry), Show Ranks (actual rank within the event when sorting Slow to Fast or Fast to Slow, with tied entries sharing a rank), and Multi-age Split (separate lists per age group for Multi-Age Group events) — [HY-TEK MM7 Psych Sheets Report](https://hytek.active.com/user_guides_html/swmm7/psychsheetreport.htm)
- The sort-order radio buttons are Fast to Slow, Slow to Fast and Alphabetical. Alphabetical is "useful as a check-in report", and Show Ranks is ignored when it is selected — [MM7](https://hytek.active.com/user_guides_html/swmm7/psychsheetreport.htm); [MM8](https://hytek.active.com/user_guides_html/swmm8/psychsheetreport.htm)
- Filters cover gender, event age range, one team or all teams, round, and individual versus relay. Entry-type filters give counts, such as alternates or bonus entries. The "Include in Psych Sheet" panel is shown only as an image in the guide. Its text mentions Logos in Footer and Message 1..3 In Footer — [MM8 Psych Sheets Report](https://hytek.active.com/user_guides_html/swmm8/psychsheetreport.htm)
- To show time standards in the event header and flag qualifying times: Reports, then Meet Program or Psych Sheets, then the "Include in Report" tab, then check "Time Standards" — [Active support: Display Standard in Header of Meet Program or Psych Sheets and Flag Results](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Display-Standard-in-Header-of-Meet-Program-or-Psyche-Sheets-and-Flag-Results)
- In Session setup, the "Rpt H/P" column marks an event to print as a heat sheet (H) or a psych list (P) inside the Meet Program. The Meet Program's "Ignore Psych" checkbox overrides this. So psych-style lists can appear **inside a document titled "Meet Program"** — [Florida Swimming Meet Manager handbook 2024](https://www.floridaswimming.org/szfllsc/UserFiles/Image/QuickUpload/meet-manager-handbook-2024-0708_082984.pdf) (as summarized in search results; also [HY-TEK MM8 Meet Program Report](https://hytek.active.com/user_guides_html/swmm8/meetprogramreport.htm))
- A real MM 8.0 Psych Sheet, 2 columns, 15 pages, Metroplex Aquatics, July 2026 — [revised 2 psych sheet.pdf](https://irp.cdn-website.com/73d26e17/files/uploaded/revised+2+psych+sheet.pdf). Extracted lines:
  - Page header: `Metroplex Aquatics Team HY-TEK's MEET MANAGER 8.0 - 1:09 PM 7/21/2026 Page 1` / `HELD UNDER THE SANCTION OF USA SWIMMING, Sanction #: NT 032-26` / `Hosted by Metroplex Aquatics` / `Psych Sheet`
  - Event header: `#1 Women 200 LC Meter Medley Relay`, `#4 Men 200 LC Meter Freestyle`, `#43 Women 800 LC Meter Free`
  - Record line: `AMER LC: 2:00.31 2024 MTRO-NT` (relay) and `AMER LC: 1:49.95 2023 Colin Feehery`
  - Time-standard (cut) lines under the event header, with time, tag and standard name: `1:49.89 NAT Nat 19 Over`, `1:52.09 NAT8 Nat 18 Under`, `JRS Jr Nat Summer`, `JRSB Jr Nat Bonus Summer`
  - Column header: `Name Age Team Seed Time` (individual) and `Team Relay Seed Time` (relay). One relay event shows only `Team Seed Time`.
  - Individual rows: `13 Mueller, Trek 13 IRON-NT 17:49.66`, `71 Boring, Sophia 14 SHRK-GU 2:24.40LB`, `15 Mock, Ryan 16 TRAC-NT 16:33.14Y`, `88 Sosropartono, Skyl a1r5 MTRO-NT 2:04.45YB` (an extraction artifact: the age is merged into a truncated name)
  - Relay rows: `1 TFA-NT A 2:01.39`, `16 LIFE-NT A NT`, and one with a standard tag after the time, `MAC-AZ 9:09.72 JRSB`
  - Continuation header on later pages: `#40 ... (Men 200 LC Meter IM)`
- An MM 8.0 Team Entries report from 2026 notes NT for no-time entries (`#1 Girls 11&O 2500 Free 2.5K NT`), which shows NT entries are printed rather than dropped — [CT Open Water team entries](https://www.gomotionapp.com/cthhac/UserFiles/Image/QuickUpload/2026---ow-team-entries_038326.pdf)

### Inferences
- Suffix letters after the seed time are part of the time token. "Y" (and "L", "S") is very likely the course of the seed time, since the yard times on an LC meet are faster. "B" is very likely a bonus entry, because the rows ending in "B" sit at the bottom of the event, below the faster non-bonus times, and the meet has bonus standards ("JRSB"). A parser should accept `\d*:?\d+\.\d\d[YLS]?[B]?` plus a trailing standard tag. HY-TEK does not document these suffix letters on the pages I read, so treat the meanings as inferred.
- Psych sheet rows have no heat or lane. A parser can tell a psych sheet from a heat sheet by the "Psych Sheet" title and by the missing "Heat N of M" lines.
- The team field is `ABBR-LSC` (for example `SHRK-GU`). With 1-column layouts, other meets show a full team name (see Results below).

### Gaps
- The exact checkbox labels in the "Include in Psych Sheet" panel (records, time standards, school year versus age, team name length, exhibition marks) are only in screenshots in the HY-TEK guide. I could not quote them.
- I found no HY-TEK source that documents the suffix letters "Y/L/S/B" or the "*" marker. Their meanings above are inferred.
- I did not find a public psych sheet that uses grade or school year (high school) in place of age, so I have no example row for it.

## 2. Results report: options and printed layout

### Takeaway
Results add a place, a final and/or prelim time, a time-standard tag, points, splits (optionally with reaction time) and DQ descriptions. The page title reads "Results", or "Results - <session name>" or "Results - dual meet". Column headers vary: `Name Age Team Finals Time`, `Name Age Team Prelim Time Finals Time Points`, or `Name Age Team Seed Finals Points` in the web/text format. Prelims-to-finals qualifiers carry a trailing `q`. DQs print `---` in the place column.

### Cited Findings
- MM8 Results report types: Flat HTML; Results by Heat (grouped by heat, then by place within each heat); Dual Meet Format (one team on the left and one on the right, with a running team score); AP News (semicolon-delimited, two formats); British Ranking — [HY-TEK MM8 Results Report](https://hytek.active.com/user_guides_html/swmm8/resultsreport.htm)
- Layout options: 1, 2 or 3 columns. Double column uses the short team name when time standards and team points are not shown, falling back to the abbreviation if blank. No Shows Only, Scratches Only and DQ's Only can be combined in any way — [MM8 Results Report](https://hytek.active.com/user_guides_html/swmm8/resultsreport.htm)
- "Include in Results" options:
  - Time STDs: shown above each event in double column.
  - Line for Results after Seed time.
  - Separate A/B finals.
  - Spec Pts: special points such as HY-TEK Points. Cannot be combined with Time STDs.
  - Prior Results (1 col only): prior-round results for swimmers who did not swim in finals.
  - Entry Times: the seed time for a first round, or the prelim time in a finals round.
  - DQ Results: shows the actual time on a DQ.
  - Athlete / Relay Points: shown next to the time.
  - Button Backups 1 col: proofing only.
  - Splits with Prior Results.
  - Top How Many: excludes DQs and No Shows when set.
  - Logos and Message 1..3 in Footer.
  - Team scores: Combined, Male, Female, Combine Divisions, By Region.

  Source: [MM8 Results Report](https://hytek.active.com/user_guides_html/swmm8/resultsreport.htm)
- Split options are None, Cumulative ("running"), Subtracted, Legal, and Cumulative/Subtracted. With Splits with Prior Results and Prior Results both checked, "reaction times and splits are included for individual events and relays." Sort orders are Event Number, Session and Publication (gender, age group, stroke, distance). There is also a Selected Teams filter — [MM8 Results Report](https://hytek.active.com/user_guides_html/swmm8/resultsreport.htm)
- Results indicators: **J** = Judge's Decision (place or points changed). **X** = Exhibition time. **x** = "the result time did not meet the Qualifying Entry time for the event", or the entry exceeded the maximum number of scoring entries per team — [HY-TEK MM8 Results Indicators](https://hytek.active.com/user_guides_html/swmm8/resultsindicators.htm). Note: the summary I got from the Results Report page attributes these the other way round (x = exhibition, X = not eligible for scoring). The two HY-TEK pages appear to conflict, or my summary of one is wrong. The Results Indicators page is the authoritative one.
- Real MM 8.0 prelims/finals results, 2-column, North Texas 2025 — [A/BB LC Prelims/Finals results](https://www.gomotionapp.com/fastfins/UserFiles/Image/QuickUpload/25-6-9-a-bb-lc-prelims-finals-meet-results-035246_081902.pdf):
  - Header: `... HY-TEK's MM 8.0 - 12:54 PM 6/9/2025 Page 1` / `2025 A/BB LC Prelims/Finals Swim meet - 6/6/2025 to 6/8/2025` / `Results`
  - Event header in this format uses the word "Event": `Event 1 Girls 11-12 200 LC Meter Butterfly`
  - Column headers: `Name Age Team Finals Time` and, for the prelim section, `Name Age Team Prelim Time`
  - Section labels: `A - Final`, `B - Final`, `Preliminaries`
  - Finals row with points: `1 Elam, Maddy R 12 COR-NT 2:33.29 20`. The next line holds the subtracted splits: `33.78 39.13 40.33 40.05`
  - Prelim row with qualifier: `1 Elam, Maddy R 12 COR-NT 2:36.09 q`
- Real MM 8.0 finals results, 1-column with full team names, standards, records and cumulative/subtracted splits, NCSA Summer Championships 2025 — [Sunday finals results](https://www.gomotionapp.com/recndncsa/UserFiles/Image/QuickUpload/sunday-finals-results_090555.pdf):
  - Title: `Results - Sunday Finals`
  - Event header: `Event 19 Women 400 LC Meter IM`
  - Record line: `NCSA LC REC: 4:42.25 # 8/12/2021 Zoe Dixon NOVA of Virginia`
  - Standard lines: `4:54.69 TYR TYR Summer Champs`, `4:56.09 O US Open`, `5:00.29 J Wtr Jr`, `5:05.99 QT Qualifying Time`
  - Column header: `Name Age Team Prelim Time Finals Time Points`
  - Row: `1 McDonald, Haley 18 Lakeside Swim Team-KY 4:54.25 4:51.33 TYR 32`
  - Splits: `29.60 1:05.11 (35.51) 1:42.04 (36.93) 2:18.74 (36.70)`
  - Final row without points: `25 Kees, Jackson 16 Northwest Arkansas Aquatics-AR 2:09.07 2:06.40 QT`
  - Continuation: `C - Final ... (Event 24 Men 200 LC Meter Butterfly)`
- Real MM 7.0 dual meet results, summer league 2025 — [Marine Hills vs Lakeridge results](https://www.gomotionapp.com/reclssslwa/UserFiles/Image/QuickUpload/mh-v-lr-final-results-2025_064429.pdf):
  - Title: `Results - dual meet`
  - Event header uses `#`: `#1 Girls 13-14 50 Yard Free`
  - Standard line: `31.00 PRE Prelim Qualifier`
  - Individual rows: `1 Hister, Masha L 14LR 30.05 PRE` (no space between age and team code), `2 Queen, Brynn E 13MH-SS 34.08 4.0` (decimal points), and an exhibition `--- Stewart, Ben P 14LR X30.20`
  - Relay header: `Team Relay Finals Time`
  - Relay row: `1 LR A 2:42.27 8.0`, followed by swimmer pairs with ages, `Mead, Eliza E 8 Zumeta, Ellie K 7`
  - Relay DQ: `--- LR B DQ`, then the description `Stroke infraction swimmer #2: Alternating movement of legs or feet - fly`
  - Exhibition relay: `--- LR C X3:22.83`
  - A starred name: `4 Lo, Stephen * 14MH-SS 32.34 2.0`
- Old MM 3.0 fixed-width text/HTML results. The format is still produced by "Flat HTML" — [Plantation Swim Team Sunset Race results .htm](https://www.gomotionapp.com/fgcspst/UserFiles/Image/Sunset5-6-10Results.htm):
  - `Licensed to Plantation Swim Team - FL` / `HY-TEK's MEET MANAGER 3.0 5/7/2010 01:30 PM` / `Sunset Race - 5/6/2010` / `Results`
  - `Event 1  Girls 100 Yard Backstroke`, followed by a line of `=====`
  - Column header: `Name  Age Team  Seed  Finals Points`
  - Rows: `  1 Ankney, Jessie E  15 PST-FG  1:05.11  1:08.99`, and `11 Patino, Sara  18 PST-FG  NT  1:25.18`

### Inferences
- Results rows always start with a place integer or `---`. Psych rows start with a rank, and heat-sheet rows start with a lane. All three look like "int name age team time", so the **title line and the column header line are what classify the document**, not the row grammar.
- The event header prefix varies: `#N` in some outputs, `Event N` in others. Both must be accepted.
- Relay swimmer-name lines in results include ages (`Mead, Eliza E 8`) and are printed two per line in pairs. In heat sheets, relay names may be prefixed `1)`, `2)` (SwimTopia).

### Gaps
- No HY-TEK page I read lists the exact DQ code format (for example USA Swimming codes like "4L"). Only descriptive DQ text was seen in real output.
- The meaning of `*` after a name in dual-meet results was not documented in the sources I read.
- I did not capture a reaction-time line example. The option exists per the guide, but the real PDFs did not include it.

## 3. Entry Lists (by team / by athlete), Lane/Timer sheets, Session Report, Rosters

### Takeaway
"Team Entries" reports group by team, then athlete, with each athlete's events listed underneath. Lane/Timer sheets are timer worksheets organized by lane. The Session Report is the event timeline: event, entries, heats and start time, with no swimmers. Team List and Athlete Roster reports are counts and rosters with no events.

### Cited Findings
- The MM8 Entry Lists report types are By Team (full team name), By Abbr, By Athlete (relays after the athlete list) and Split Sheets. Sorts are alphabetical, by age, or by last entered. Include options:
  - Entry times or event numbers only. Exhibition entries are "marked with an X before the time".
  - Scratches.
  - 1st round alternates.
  - Athletes and/or relays.
  - Heat/lane.
  - Birth date.
  - Registration ID.

  Split sheets can print 1, 2 or 3 per page (3x5 cards), with an optional check-in message — [HY-TEK MM8 Entry Lists Report](https://hytek.active.com/user_guides_html/swmm8/entrylistsreport.htm)
- Real MM 8.0 Team Entries, 2026 — [CT Open Water Team Entries](https://www.gomotionapp.com/cthhac/UserFiles/Image/QuickUpload/2026---ow-team-entries_038326.pdf):
  - Header: `Hamden Hall Country Day School HY-TEK's MEET MANAGER 8.0 - 6/24/2026 Page 1` / `2026 CT Open Water Championship - 6/27/2026` / `Team Entries - All Events`
  - Team heading: `Amity Regional Aquatic Club-CT`
  - Athlete line: `1 Beach, Emmy L - Female - Age: 18 - Ind/Rel: 1 / 0`
  - Event line: `#1 Girls 11&O 2500 Free 2.5K NT`
  - Team footer: `Amity Regional Aquatic Club-CT Total Individual Entries: 9 - Total Relays: 0`
- Lane/Timer Sheets options:
  - Formats: Continuous, 2 Events or Lanes per page, 1 Event per page per Lane, and UK Judge's Placing Sheet.
  - Odd or Even heats.
  - Sort: by Lane then Event, by Event then Lane, or by Session Order then Lane.
  - Entry Times.
  - Touch pads checkbox: soft-pad box, or an Official Time column.
  - Include Athlete ID.
  - Include Splits.

  Source: [HY-TEK MM8 Lane/Timer Sheets](https://hytek.active.com/user_guides_html/swmm8/lanetimersheets.htm)
- Session Report options:
  - Separate page each session.
  - Exclude events with no entries.
  - Include Qualifying Times.
  - Flat HTML.
  - Include Team List (athlete and entry counts per team, for warm-up lanes), or Team List Only.
  - Include Event Comments.
  - Include Age Group Count.
  - Include Actual Start Times ("NA" if none).
  - Include event start times (a timeline built from session start time, heat interval and breaks). Unseeded events are marked "u" after the heat count.
  - Each Event Run in two Pools.
  - Apply Scratch Factor to Unseeded Events.

  Source: [HY-TEK MM8 Session Report](https://hytek.active.com/user_guides_html/swmm8/sessionreport.htm)
- Real MM 8.0 Session Report — [Concord Fall Invitational 2025 session report](https://www.gomotionapp.com/incosc/UserFiles/Image/QuickUpload/2025-concord-fall-invite-session-report_048744.pdf):
  - Title: `Session Report`
  - Session line: `Session: 1 11 & Over Timed Finals`
  - Day line: `Day of Meet: 1 Starts at 05:30 PM Heat Interval: 30 Seconds / Back +15 Seconds`
  - Column header: `Round Event Entries Heats Starts at`
  - Event row: `Finals 1 Girls 15 & Over 400 IM 8 1 u 05:30 PM _______`
  - Footers: `Swimmers Counts for Warm-ups: 230`, `Entry / Heat Totals: 262 32`, `Finish Time 08:44 PM`
- A second session report has break rows (`Break: 3 Minutes: Timers`) and a custom header line (`Results can be found Live on Meet Mobile`) — [Harford Swim League 2025 session report](https://www.gomotionapp.com/reclhslmd/UserFiles/Image/QuickUpload/session-report-hsl-final_060322.pdf)
- Athlete Rosters formats are Basic (name, team, LSC, gender, age, optional competitor number), 2 Column, Detailed (birth date, registration ID, entry counts), 4 Column Roster, Address List and Age Group Statistics. Filters are Relays Only, No Relay Athletes Only and No Splash Athletes — [HY-TEK MM8 Athlete Rosters Report](https://hytek.active.com/user_guides_html/swmm8/athleterosterreport.htm)
- A real MM 8.0 "Team List" (from the Teams Report) has the column header `Team Female Male Total Athletes Entries Relay Total` and rows like `3 AGS-GU Aggie Swim Club 6 6 12 44 0 44` — [Texas Age Group LC Champs 2026 team list](https://www.gomotionapp.com/gslsc/UserFiles/Image/QuickUpload/2026-lc-tags-teams_075526.pdf)
- The full MM7 Reports menu: Events, Teams, Athlete Rosters, Session, Records, Time Standards, Entry Lists, Psych Sheets, Meet Program, Check-In, Lane/Timer Sheets, Warm-Up Sheet, Results (with Results Indicators), Scores, Meet Summary, Backup Button Statistics, Exceptions, Record/POP Forms, Point Systems, Results Conversions, Medal Count, and Export/Import Files. The Labels menu has Award Labels, Entry Cards or Labels, and Mailing/Registration Labels. There is no report literally named "Team Roster" — [HY-TEK MM7 Help contents](https://hytek.active.com/user_guides_html/swmm7/hmcontent.htm)

### Inferences
- In Team Entries the swimmer name and the events sit on **different lines**: an athlete line, then indented event lines. A parser must carry the "current athlete" state across lines, unlike psych and heat sheets where one row is one swimmer-event.
- Session Reports and Team Lists contain no swimmer names. A highlighter should detect them and report "no swimmers in this document" rather than fail.

### Gaps
- I did not obtain a real Lane/Timer sheet or Check-In report PDF, so no example rows are quoted for them.
- I did not find an "Entries by Event" PDF. In MM, the by-event entry list is effectively the Psych Sheet report, since the Entry Lists report has no by-event type per the MM8 guide.

## 4. How report headers distinguish the types (exact strings)

### Takeaway
All MM reports share a page header: `<Licensee> HY-TEK's MEET MANAGER <ver> - <time> <date> Page N`, or "HY-TEK's MM 8.0" on some licences. Then come the meet name/date line, optional custom header lines (sanction, host, notes), and a **report title line**. That title line is the classifier.

### Cited Findings
- Title strings observed in real MM 7/8 output:
  - `Psych Sheet` — [Metroplex psych](https://irp.cdn-website.com/73d26e17/files/uploaded/revised+2+psych+sheet.pdf)
  - `Results`, `Results - Sunday Finals`, `Results - dual meet` — [North Texas](https://www.gomotionapp.com/fastfins/UserFiles/Image/QuickUpload/25-6-9-a-bb-lc-prelims-finals-meet-results-035246_081902.pdf), [NCSA](https://www.gomotionapp.com/recndncsa/UserFiles/Image/QuickUpload/sunday-finals-results_090555.pdf), [Marine Hills](https://www.gomotionapp.com/reclssslwa/UserFiles/Image/QuickUpload/mh-v-lr-final-results-2025_064429.pdf)
  - `Session Report` — [Concord](https://www.gomotionapp.com/incosc/UserFiles/Image/QuickUpload/2025-concord-fall-invite-session-report_048744.pdf)
  - `Team Entries - All Events` — [CT OW](https://www.gomotionapp.com/cthhac/UserFiles/Image/QuickUpload/2026---ow-team-entries_038326.pdf)
  - `Team List` — [TAGS](https://www.gomotionapp.com/gslsc/UserFiles/Image/QuickUpload/2026-lc-tags-teams_075526.pdf)
  - `Meet Program - Saturday PM` (Meet Program titles carry the session name). That MM 4.0 example also shows the heat-sheet row shape for contrast: `Lane Name Age Team Seed Time`, `Heat 1 of 5 Finals Starts at 12:00 PM`, `2 Ginsburg, Tobias 13 MDWY-IL NT _____` — [Lockport heat sheet](https://www.gomotionapp.com/illhsc/UserFiles/File/Heat%20Sheet.pdf)
- Software and version strings seen include `HY-TEK's MEET MANAGER 8.0`, `HY-TEK's MEET MANAGER 7.0`, `HY-TEK's MM 8.0` and `HY-TEK's MEET MANAGER 3.0`. The older text format starts with `Licensed to <club>` — sources as above, and [Plantation .htm](https://www.gomotionapp.com/fgcspst/UserFiles/Image/Sunset5-6-10Results.htm)
- Report Preferences (Set-up > Report Preferences) has Report Formats, Report Headers, Punctuation, Footer Logos and Printer Options. The KB article does not list the sub-options — [Active support: Report Preferences Swim](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Report-Preferences-Swim)

### Inferences
- A robust classifier is: find the line right after the meet-name line(s) that matches `^(Psych Sheet|Meet Program.*|Results.*|Session Report|Team Entries.*|Team List|...)$`. Fall back on cues in the rows: "Heat N of M" means a heat sheet, place plus "Finals Time" means results, and no times plus "Starts at" means a session report.

### Gaps
- The Report Preferences sub-options (name format, team name versus abbreviation, school year versus age) are documented only in the in-app User Guide. The KB article does not enumerate them.

## Document types a parent might receive

### Takeaway
What a parent calls "the meet program" can be any of about a dozen things. Only some carry per-swimmer, per-event rows where highlighting makes sense: heat sheets, psych sheets, results, team entries, and the heat-sheet part of a meet book. Others are logistics or schedule documents with no swimmers. At a glance, the title line plus whether rows carry a lane, a rank or a place tells a human (and a parser) which type it is.

### Cited Findings and per-type notes
1. **HY-TEK heat sheet ("Meet Program").**
   - Title: `Meet Program` or `Meet Program - <session>`.
   - Cues: lines like `Heat 1 of 5 Finals Starts at 12:00 PM`, the column header `Lane Name Age Team Seed Time`, and blank `_____` lines for writing the time.
   - Per swimmer: event, heat, lane, seed time.
   - Highlighting: **yes, the primary use case.**

   Source: [Lockport Meet Program](https://www.gomotionapp.com/illhsc/UserFiles/File/Heat%20Sheet.pdf)
2. **HY-TEK psych sheet.**
   - Title: `Psych Sheet`.
   - Cues: one ranked list per event, standard and record lines under the event header, no heats.
   - Per swimmer: event, seed rank, seed time.
   - Highlighting: **yes**, so a parent can find events and seed rank. Heat and lane are not there yet.

   Source: [Metroplex psych](https://irp.cdn-website.com/73d26e17/files/uploaded/revised+2+psych+sheet.pdf)
3. **Results.**
   - Title: `Results...`.
   - Cues: rows start with a place or `---`, columns `Prelim Time`/`Finals Time`/`Points`, split lines, DQ descriptions, A/B/C-Final sections.
   - Per swimmer: place, final time, standard achieved, points.
   - Highlighting: **yes** (finding the swimmer's swims after the meet), but the meaning is different.

   Sources: see Section 2.
4. **Session report / timeline.**
   - Title: `Session Report`, or a team-made "Meet Timeline".
   - Cues: `Round Event Entries Heats Starts at` and clock times.
   - Per swimmer: nothing.
   - Highlighting: **no**, though the start times can be cross-referenced with a swimmer's events.

   Sources: [Concord](https://www.gomotionapp.com/incosc/UserFiles/Image/QuickUpload/2025-concord-fall-invite-session-report_048744.pdf); [Round Rock meet book timeline page](https://d1nmxxg9d5tdo.cloudfront.net/115/swim_meets/706152/files/May31'25_AWAY_RR_Dolphin_Meet_Book___Heat_Sheet-_Updated.pdf)
5. **Team entries / entry lists.**
   - Title: `Team Entries - All Events`.
   - Cues: grouped by team, an athlete line `Name - Female - Age: 18 - Ind/Rel: 1 / 0`, with event lines below it.
   - Per swimmer: their list of events and seed times, optionally heat/lane.
   - Highlighting: **yes**, but it needs the multi-line athlete-block parse.

   Sources: [CT OW](https://www.gomotionapp.com/cthhac/UserFiles/Image/QuickUpload/2026---ow-team-entries_038326.pdf); [MM8 Entry Lists](https://hytek.active.com/user_guides_html/swmm8/entrylistsreport.htm)
6. **Team list / athlete roster.**
   - Title: `Team List`.
   - Cues: count columns only.
   - Per swimmer: none (Team List), or name and age only (Roster).
   - Highlighting: **little value.**

   Sources: [TAGS team list](https://www.gomotionapp.com/gslsc/UserFiles/Image/QuickUpload/2026-lc-tags-teams_075526.pdf); [MM8 Athlete Rosters](https://hytek.active.com/user_guides_html/swmm8/athleterosterreport.htm)
7. **SwimTopia Meet Maestro heat sheet.**
   - Header: `Heat Sheet <meet name> — May 31, 2025 Page 1 of 21`, then `Session: <name>`. The footer or browser-print header says `SwimTopia Meet Maestro™`.
   - Event header: `#21 Boys 13-14 50yd Freestyle` (with "yd" or "m").
   - Record and standard lines: `DIL Roger Henson 2024 22.07` / `INVT NWSC Invitational Meet Qu… 27.73`.
   - Heat line: `Heat 1 of 2 Est Start: 8:20 AM`.
   - Individual row: `3 Bosanquet, Ryan 13 RR 52.15` (lane, name, age, team code, seed). There is no column header.
   - Relay row: `2 RR Dolphins D RR 2:55.39`, then `1) Ramsey, Edison (6) 2) Pintar, Lilly (5)`.
   - Layout: 3 columns per page. Notes like "Combine Events 1 & 2" and "Combined with Heat 1 of Event 39" appear.
   - Highlighting: **yes.**

   Sources: [Round Rock Dolphins meet book + heat sheet (2025)](https://d1nmxxg9d5tdo.cloudfront.net/115/swim_meets/706152/files/May31'25_AWAY_RR_Dolphin_Meet_Book___Heat_Sheet-_Updated.pdf); [CK at HFII heat sheet 5/31/25](https://d1nmxxg9d5tdo.cloudfront.net/179/swim_meets/666313/files/CK_HFII_Heat_Sheet_5-31-25.pdf). Meet Maestro produces heat sheets from Settings > Reports > Pre-Meet > Heat Sheets, saved via print-to-PDF — [GPSA computer operator walkthrough](https://d1nmxxg9d5tdo.cloudfront.net/857/files/2023_Computer_Operator_Pre-Meet_Day_Walk_Through.pdf) (per search summary). Meet Maestro does not show empty lanes — [SwimTopia help community](https://help.swimtopia.com/hc/en-us/community/posts/360043946172-Heat-Sheets-How-to-display-all-lanes). A team-filtered "sanitized" heat sheet can be made for sharing — [GPSA wiki](https://gpsa-wiki.pages.dev/swimtopia-guidelines) (per search summary).
8. **"Meet book" composite packet.**
   - The 32-page Round Rock example has a cover ("Meet Book"), then "Table of Contents", then: Letter From the Board, Meet Location & Map, Meet Timeline, Meet Preparation, Arm Marking, Meet Facilities & Rules, Merchandise Tent & Concessions, Family Folders, Heat Sheet, Sponsors.
   - Only pages 12-32 (the heat sheet) carry swimmers. The "Arm Marking" page itself tells parents to "Use the Heat Sheet or Swimtopia App to find your swimmer(s) name and highlight or circle their events."
   - Highlighting: **yes, but only on the heat-sheet pages.** The parser must skip prose pages.

   Source: [Round Rock meet book](https://d1nmxxg9d5tdo.cloudfront.net/115/swim_meets/706152/files/May31'25_AWAY_RR_Dolphin_Meet_Book___Heat_Sheet-_Updated.pdf)
9. **Printed-then-rescanned, or vector-flattened, PDFs.**
   - In the CK at HFII heat sheet, page 1 has a text layer, but pages 2-13 yield only about 15 extractable characters each and no embedded images. The text appears to be outlined or drawn as vectors, so it needs OCR or rasterization even though it is a "digital" PDF.
   - The first page also has a browser print header (`5/29/25, 11:54 AM ... Meet Maestro™`), which means it was printed from a web page.

   Source: [CK at HFII heat sheet](https://d1nmxxg9d5tdo.cloudfront.net/179/swim_meets/666313/files/CK_HFII_Heat_Sheet_5-31-25.pdf) (my own extraction).
10. **Family folders / per-team extracts.** "Family Folders" is a meet-book section in the Round Rock packet. HY-TEK can filter Meet Program, Psych and Results by one team, and Entry Lists by team — [Round Rock meet book TOC](https://d1nmxxg9d5tdo.cloudfront.net/115/swim_meets/706152/files/May31'25_AWAY_RR_Dolphin_Meet_Book___Heat_Sheet-_Updated.pdf); [MM8 Psych filters](https://hytek.active.com/user_guides_html/swmm8/psychsheetreport.htm); [MM8 Entry Lists](https://hytek.active.com/user_guides_html/swmm8/entrylistsreport.htm)
11. **Old HY-TEK fixed-width text/HTML ("Flat HTML").**
    - Cues: `Licensed to ...`, `=====` rule lines, and a monospaced column header `Name Age Team Seed Finals Points`.
    - Highlighting: **yes** (results or heat sheets as web pages).

    Sources: [Plantation .htm](https://www.gomotionapp.com/fgcspst/UserFiles/Image/Sunset5-6-10Results.htm); the Flat HTML option is listed on the MM8 Psych, Results and Session report pages above.
12. **High-school dual-meet sheets, relay cards, entry cards.**
    - Under the NFHS rule cited, an entry card carries the school name, event name, competitor's first and last name, and lane. Relay cards carry the four swimmers' full names. Cards go to the official at the end of the previous event — [Delaware DIAA coach guideline 2024](https://education.delaware.gov/diaa/wp-content/uploads/sites/2/2024/11/Coach-guideline-and-procedures-10-18-2024.pdf) (per search summary).
    - Only the four swimmers declared on the relay card may swim, and there are no changes once cards are turned in — [TAPPS dual meet info 2025](https://www.gomotionapp.com/txaaaane/UserFiles/Image/QuickUpload/2025-tapps-dual---meet-information-fd-3-_027401.pdf) (per search summary).
    - Kentucky state meet relay cards publish relay-card schedules — [KHSAA relay card schedules 2026](https://khsaa.org/swimming/2026/site2relaycardschedules.pdf) (not opened).
    - Dual meets assign each team odd or even lanes — [search summary of HS parent guides](https://sites.google.com/site/mascoswimdive/hs-swimming-101) (not opened).
    - These are deck documents. Parents rarely receive them, but a HS dual-meet "results - dual meet" PDF (type 3, dual format) is common.
13. **Meet Mobile.** A parent may use the app in place of a PDF. One league warns that a meet's Meet Mobile heat/lane info was wrong and the printed heat sheet was authoritative — [ASA SwimTopia news](https://asa.swimtopia.com/news/222482) (per search summary).

### Inferences
- A classifier should work **per page**, not per document. Meet books mix prose and heat sheets, and HY-TEK Meet Programs can mix heat lists and psych lists ("Rpt H/P").
- The fields that tell the types apart in a row:
  - Heat sheet: lane plus seed time under a "Heat N of M" line.
  - Psych sheet: rank plus seed time, with no heat line.
  - Results: place or `---` plus result time, often with points and splits.
  - Team entries: athlete line plus event lines.
- Highlighting is meaningful for heat sheet, psych sheet, results, team entries and the heat-sheet part of meet books. It is not meaningful for session reports, timelines, team lists, maps or letters.

### Gaps
- I found no public example of TeamUnify/SportsEngine-rendered meet documents, or of a Meet Mobile screenshot or export. TeamUnify/GoMotion-hosted PDFs (gomotionapp.com) were all HY-TEK output in what I saw. I could not confirm whether TeamUnify or SportsEngine produce their own heat-sheet layout.
- Relay card, entry card and deck-entry sheet layouts were described only via search-result summaries of rule documents. No actual card image or text was examined.
- No photographed or phone-camera printout was examined. The only "scanned-like" case found was the vector-flattened SwimTopia PDF.
