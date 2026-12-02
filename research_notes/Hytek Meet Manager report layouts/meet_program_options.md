# HY-TEK Swim Meet Manager (7.0 / 8.0) "Meet Program" report: configuration options and their effect on printed text

Method note: the official swim MM7 user guide (PDF, copyright 2002-2017 Active Network) was the main primary source. I extracted its text and read the Meet Program, Report Preferences, Sessions and Event Setup sections. Several of its option panels exist only as screenshots, so their full checkbox lists were not in the text. Real MM 7.0 and 8.0 heat-sheet PDFs, downloaded and text-extracted with pypdf in layout mode, supplied the concrete example lines. Example lines are reproduced with column spacing reduced. Two-column and three-column PDFs extract with the columns interleaved on the same text line, which is itself a parser concern.

Primary sources used repeatedly:
- MM7 Swim user guide: https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf (cited as [MM7 Guide])
- HY-TEK online help for the Track MM6 Meet Program report, which has the same dialog structure: https://hytek.active.com/User_Guides_HTML/TFMM6/printmeetprogram.htm
- Sample heat sheets:
  - B1G Women's 2026, MM 8.0, college: https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf
  - Move United / COHO 2026, MM 8.0, single column with ID# column: https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf
  - IU Speedo Sectionals 2022, MM 8.0, finals: https://natatorium.indianapolis.iu.edu/speedo-sectionals-2022-files/thursday-finals-meet-program.pdf
  - IU Summer Invitational 2022, MM 8.0: https://natatorium.indianapolis.iu.edu/22-summer-invitational/sat-pm-meet-program.pdf
  - T.E.S.T. meet 2020, MM 7.0, relay names and lines for results: https://www.gomotionapp.com/gutest/UserFiles/Image/QuickUpload/meet-program-heat-sheet-_062994.pdf
  - Swimming Canada tri-meet 2024, MM 8.0, empty lanes and lines for results: https://www.gomotionapp.com/cangoksc/UserFiles/Image/QuickUpload/tri-meet-heat-sheet---as-of-october-16-2024-1-1-_002581.pdf
  - YMCA Central WI 2026, MM 8.0, three column with heat start times: https://www.gomotionapp.com/wswaygd/UserFiles/File/sat-am-heat-sheet_071797.pdf

---

## 1. What options are on the Meet Program dialog, and how does each change the printed text?

### Takeaway
Reports > Meet Program has an event/session selector with filters and at least three option tabs: "Columns/Format", "Include in Meet Program", and a sort or psych-list tab. The settings that change the text layout most are the column count (Single, Double or Triple, plus Flat HTML and RTF Export), the Referee format, Double Space, Use Team Abbreviation, Athlete ID, Time Stamp, and the Include checkboxes: Entry Times, Empty Lanes, Line for Results, Heat Start Times, Records, Time Standards, Relay Athlete Names (0, 4 or 8), Round 1 Alternates, Qualifying Alternates, Round 1 Results, Separate A/B finals and Logos in Footer. The column count also silently changes which team-name form is printed. No "compact" or "condensed" option and no font-size control were found in any source.

### Cited Findings

**Dialog structure and event selection**
- The Meet Program is opened from Reports / Meet Program. It "is a heat sheet that generally is printed by session in the order of the session schedule independent of the event number." — [MM7 Guide p.308-309](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- The event list can be filtered by gender, event age range, one team or all teams, round, and individual versus relay events. The filters can be hidden via View / Show/Hide Filters. — [MM7 Guide](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- The workflow is: pick a session in the Session List, tick events or Select All, then Create Report. — [PVS MM6 Handbook 2017](https://www.gomotionapp.com/szstxlsc/UserFiles/Image/QuickUpload/2017meetmanager6training_030056.pdf); [SC High School League MM8 instructions 2025](https://schsl.org/wp-content/uploads/2025/09/Meet-Manager-Instructions.pdf)
- A quick-reference guide says the dialog has three tabs: "Include in Meet Program", "Columns / Format", and a third tab it does not name. — [Hy-Tek Swim MM 8.0 Quick Reference Guide](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html)
- The swim MM7 guide describes a "Psych List - Sort Order" area (Fast to Slow, Slow to Fast, Alphabetical) and a "Flighting meet" control on the dialog. That is likely the third tab. — [MM7 Guide p.311](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- Settings can be saved with Memorize into the Memorized Reports menu. — [MM7 Guide](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)

**Columns/Format tab**
- **Columns: Single, Double, Triple.** These are the main layout choices. — [MM7 Guide](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf). Double is described as "the standard" in UK practice — [SASA North CPD 2017](https://www.sasanorth.org.uk/STO/Meet%20Manager%20CPD%20Module%20for%20Recorders%202017.pdf). Triple column is common for coaches' copies and reviews, and single column (one event per page) for officials. — [MM 8.0 lesson outline (NKSL)](https://www.gomotionapp.com/reclnkslky/UserFiles/File/Weekly%20Meet%20Files/2023%20Season/Preseason/meet-manager-8-0---lesson-outline-summary_074799.pdf). Single column is meant for announcers. — [Quick Reference Guide](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html)
- **The column count changes the team-name form.** "On 3 column reports, the Team Abbreviation is usually used. If you select the 2 column Report format and no Time STDs, MM will use the Short Team Name instead of the Team Abbreviation. If no Short Team Name was entered when your Team was set up, MM will use the Team Abbreviation." — [MM7 Guide p.309](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- **Use Team Abbreviation** forces abbreviations on single and double column reports. **Double Space** is also an option. Both are documented in the Track MM6 help for the same dialog. — [HY-TEK TFMM6 help](https://hytek.active.com/User_Guides_HTML/TFMM6/printmeetprogram.htm)
- **Flat HTML** creates a "very clean and simple" HTML file instead of a report. Default file names match the Real-Time Results names. — [MM7 Guide](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- **RTF Export** renders two- and three-column reports as a single column, with the width set by the Report Preferences paper size, so they can be exported to Word. — [MM7 Guide p.309](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- **Referee format** is "a special heat sheet format where the heats are NOT listed by lane, but rather by time fastest to slowest." — [MM7 Guide p.309](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf). Many referees dislike it because it changes the printed lane order. — [SASA North workbook 2013](http://www.sasanorth.org.uk/STO/HytekMeetManagementCPD2013.pdf)
- **Ignore Psych** ignores the Session-level "P" (psych sheet) designation, so heats print instead of a psych list. With it unchecked, events marked P print as a psych list, and **Psych Multi-Age Split** lists age ranges separately. — [MM7 Guide](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
  - Implication: a single Meet Program document can mix heat-sheet events with psych-list events, which have no heat or lane.
- **Athlete ID and Time Stamp.** A state-association MM procedure sets "Column: Double, Athletic ID: None, Time Stamp: Date and Time" on Column format. — [IHSAA Hy-Tek MM instructions](https://myihsaa-prod-ams.azurewebsites.net/api/resource-library/categories/93572b98-67cd-48c9-4206-08d644c3ff44/documents/7b25a302-5b40-4f48-094d-08d677db75f8/file). Another handbook recommends checking "Date and Time" on the Columns/Format tab. — [PVS MM6 Handbook](https://www.gomotionapp.com/szstxlsc/UserFiles/Image/QuickUpload/2017meetmanager6training_030056.pdf)
  - Observed: with an ID column on, MM 8.0 single-column rows carry an "ID#" column. In the Move United program that column holds para exception codes:
    ```
    Event  31   Girls 200 Yard Freestyle Multi-Class
    Lane   ID#            Name                     Age   Team               Seed Time
    Heat   1 of 1   Timed Finals
       1   A 12           Arlen, Taylor M S7       16    S7-Dasa Dynamites    4:44.83
       2   A 1 3 5 12+    Kelly, Violet O S6       19    S6-NAVI              4:26.53
    ```
    — [COHO/Move United MM 8.0 heat sheet](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf)
- **Flighting meet / "Fastest heats for A flight".** If checked, "for each session, the fastest heats of each event are placed together, followed by the remaining heats of each event." This changes heat order across events. — [MM7 Guide p.311](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)

**Include in Meet Program tab**
- The same Include choices apply to the 1, 2 and 3 column layouts and to Flat HTML. — [MM7 Guide p.310](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- **Entry Times** prints seed times. For finals events it prints prelim times instead. — [Quick Reference Guide](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html). The UK guide calls it "Meet Entry Time". — [SASA 2017](https://www.sasanorth.org.uk/STO/Meet%20Manager%20CPD%20Module%20for%20Recorders%202017.pdf)
  - Observed: on a finals program the column header changes from "Seed Time" to "Prelims" (e.g. `Lane  Name  PrelimsAge  Team`). — [IU Sectionals finals MM 8.0](https://natatorium.indianapolis.iu.edu/speedo-sectionals-2022-files/thursday-finals-meet-program.pdf)
- **Empty Lanes** prints lane rows with no swimmer. When unchecked, empty lanes are hidden. — [Quick Reference Guide](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html); [PVS MM6 Handbook](https://www.gomotionapp.com/szstxlsc/UserFiles/Image/QuickUpload/2017meetmanager6training_030056.pdf); [NKSL MM 8.0 lesson](https://www.gomotionapp.com/reclnkslky/UserFiles/File/Weekly%20Meet%20Files/2023%20Season/Preseason/meet-manager-8-0---lesson-outline-summary_074799.pdf)
  - Observed: with empty lanes off, heats start at lane 3, e.g. `Heat 1 of 3 Timed Finals` followed by lanes 3, 4, 5 only. — [COHO MM 8.0](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf)
  - With empty lanes on, the row is a bare lane number, followed only by the results line if that is on (e.g. `1   _____`). — [Swimming Canada MM 8.0](https://www.gomotionapp.com/cangoksc/UserFiles/Image/QuickUpload/tri-meet-heat-sheet---as-of-october-16-2024-1-1-_002581.pdf)
- **Line for Results** prints a write-in line next to the seed time. — [Quick Reference Guide](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html)
  - Interaction rule: "If you choose the double column format and then pick time STDs and a Line for Results after the Seed time, MM will display the Time STDs above each event but will print the line after the Seed time, and will not print the Time STD designator." — [MM7 Guide p.310](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
  - Observed: the line prints as underscores `_____`. In the extracted text it often lands before the team, relay letter and seed time, e.g. `_____TEST-GUW0D3:35.31`. — [T.E.S.T. MM 7.0](https://www.gomotionapp.com/gutest/UserFiles/Image/QuickUpload/meet-program-heat-sheet-_062994.pdf)
- **Heat Start Times** adds an estimated start time to each heat line. It only appears when a specific session is selected, not "All Events". Times are computed from the session Start Time and heat Interval. — [ACTIVE support: Heat Start Times not Included in Meet Program](https://activenetwork.my.salesforce-sites.com/hytekswimming/articles/en_US/Article/Heat-Start-Times-not-Included-in-Meet-Program)
  - Observed MM 8.0 text: `Heat   1 of 2   Finals   Starts at 08:54 AM`. — [YMCA MM 8.0](https://www.gomotionapp.com/wswaygd/UserFiles/File/sat-am-heat-sheet_071797.pdf)
- **Records** prints the records configured for the event under the event header. — [Quick Reference Guide](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html)
  - Observed format: `<record tag>: <time> <date> <holder>`, e.g.
    ```
    B1G Meet:   1:51.66   2/20/2020   Elizabeth D Nelson
    POOL:       1:52.50   3/20/2014   Maya DiRado
    Meet Record:   8:43.82   3/18/2004   Alyssa Kiel
    ```
    — [B1G MM 8.0](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf); [IU Sectionals MM 8.0](https://natatorium.indianapolis.iu.edu/speedo-sectionals-2022-files/thursday-finals-meet-program.pdf)
  - Records also appear "as part of the Event Header for the Meet Program and Results Reports", in an "Order" set in record setup. — [MM7 Guide p.~240](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
  - The Track MM6 help gives limits of 7 records, 3 mark standards and 2 entry qualifying marks per event. That is the track edition; the swim limits were not confirmed. — [TFMM6 help](https://hytek.active.com/User_Guides_HTML/TFMM6/printmeetprogram.htm)
- **Time Standards** prints the standards above each event and a designator beside the seed time.
  - Observed header line: `1:57.88   A   NCAA Qualifying`.
  - Observed row with the designator: `3   Chapman, Stella   A   SO   WISC   1:57.41`. In the PDF text the "A" designator extracts adjacent to the Yr/School fields.
  - — [B1G MM 8.0](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf)
- **Relay Athlete Names** is a count (0, 4 or 8 are used in practice). 0 suppresses names, 4 lists the four legs, and 8 is used on lane/timer sheets to include alternates. — [IHSAA instructions](https://myihsaa-prod-ams.azurewebsites.net/api/resource-library/categories/93572b98-67cd-48c9-4206-08d644c3ff44/documents/7b25a302-5b40-4f48-094d-08d677db75f8/file); [SASA 2013 workbook](http://www.sasanorth.org.uk/STO/HytekMeetManagementCPD2013.pdf); [Quick Reference Guide](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html). See Q3 for the layouts.
- **Round 1 Alternates** are "designated as an alternate for the event, but are not seeded in the first round". **Qualifying Alternates** are "alternates for the second or third round, usually the next two fastest entries advancing to semis or finals." — [MM7 Guide p.310](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
  - Observed MM 8.0 finals text: a `C Final Alternates` block of numbered rows (`1   Bernardo, Lauren J   16   SwimMAC Carolina-NC   2:23.31`) after the C-final heat. — [IU Sectionals MM 8.0](https://natatorium.indianapolis.iu.edu/speedo-sectionals-2022-files/thursday-finals-meet-program.pdf)
- **Round 1 Results** is an option ticked for finals heat sheets. Its exact printed form was not observed. — [IHSAA instructions](https://myihsaa-prod-ams.azurewebsites.net/api/resource-library/categories/93572b98-67cd-48c9-4206-08d644c3ff44/documents/7b25a302-5b40-4f48-094d-08d677db75f8/file)
- **Separate A/B finals** groups all A finals together, then all B finals. It is used at Canadian championships. — [MM7 Guide p.311](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- **Logos in Footer** prints up to five footer logos set up in Report Preferences / Footer Logos. — [MM7 Guide p.311, p.119](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- **Comp #** (competitor number) is listed on the Include tab in the track edition. — [Montana coaches HY-TEK doc](https://montanacoaches.com/wp-content/uploads/2019/08/Hytek-Help-Doc_MCA-2019_LLD.pdf)
- **Check-in information** "can be included in the Psych Sheets and the Meet Program." — [MM7 Guide](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)

### Inferences
- A parser must not rely on fixed column positions or on the presence of these columns: seed time, line for results, heat start time, ID#, time-standard designator, and empty-lane rows.
- The "Seed Time" header may read "Prelims" (or presumably "Semis") in later rounds.
- The column count changes the team-name form, from full name to short name to abbreviation, and an "-LSC" suffix may be appended. Team strings must be matched fuzzily against roster data.
- Multi-column PDFs interleave columns in plain text extraction. A layout-aware approach (word x-coordinates, splitting the page into column bands) is needed before row parsing.

### Gaps
- The full checkbox list of the swim "Include in Meet Program" panel. The MM7 guide shows it only as an image. Unconfirmed candidates seen elsewhere: "Event Comments/Notes", "Sponsors", "Swim-ups", and a checkbox to include 2nd club.
- No "compact" or "condensed" option, and no font-size control, was found in any source. Paper size (Letter, A4, Legal) only affects page-break planning.
- The exact label and choices of the "Athletic ID" option (e.g. USA Swimming ID vs. competitor number vs. None) were not documented in text.
- No source documents a session-header toggle beyond the session selection itself. The page subtitle "Meet Program - <Session name>" appears in all samples.

---

## 2. What name formats exist and where are they set?

### Takeaway
Athlete name format is global. It is set under Set-up > Report Preferences > Report Formats > "Athletes / Relays" and applies to the Meet Program and other reports. The choices are last-name-first vs. first-last, middle initial on or off, legal first name vs. preferred name, first initial + last name, first name + last initial, status prefix symbols, and birth year instead of age. Separate Punctuation settings control letter case.

### Cited Findings
All from Report Formats > Athletes / Relays — [MM7 Guide p.115-116](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf):
- "List athletes with last name first": checked gives `Smith, Jessica R`; unchecked gives `Jessica R Smith`.
- "Show athlete middle initial": checked gives `Smith, Jessica R`; unchecked gives `Jessica Smith`.
- "Use first name instead of preferred name": e.g. `Kate Smith` instead of `Katie Smith`.
- "First name initial with full last name": `Smith, J` or `J Smith`.
- "Full first name with last name initial": `S, Jessica` or `Jessica S`.
- "Show athlete status with name": `*` for foreigner, `x` for exhibition, `#` for rookie, `%` for disabled, each prefixed to the name.
- "Show birth year in place of age": a swimmer born in 1992 shows `92` instead of the age.
- "Show both age and birth year (1 col only)", under Meet Program / Results: e.g. `14-92` on one-column heat sheets. Two- and three-column reports show age or year depending on the setting above.

Punctuation — [MM7 Guide p.118](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf):
- Punctuation can be Upper/Lower Case or All Upper Case, applied on reports regardless of how the name was typed.
- Names whose 2nd letter is lowercase are not re-punctuated, and MAC- names are not auto-punctuated.
- Open events can be labelled "Open", "Senior" or blank.

Event-name formatting — [MM7 Guide p.117](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf):
- Event labels under Miscellaneous: "12 and Under as Under 13", "13, 15, or 17 and Over as Senior/Open", and "Relays as 4x100 and 4x200 style".
- "Display military time" affects heat start times.

Observed name and age formats in samples:
- Last name first with middle initial: `Madara, Teegan M   16   Fishers Area Swi-IN`. — [IU Sectionals](https://natatorium.indianapolis.iu.edu/speedo-sectionals-2022-files/thursday-finals-meet-program.pdf)
- Para class appended to the name: `Kelly, Violet O S6`. — [COHO](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf)
- College edition shows class year instead of age (FR, SO, JR, SR, 5Y) with a `Yr School` header: `2   Hodges, Mackenzie   JR   IU   1:59.24`. — [B1G MM 8.0](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf)
- Some samples show an `X` prefixed to a seed time, e.g. `XNT`, `X2:08.89`, `X53.77`. — [B1G MM 8.0](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf)

Team settings — [MM7 Guide p.116](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf):
- "Use home town in place of team": prints the city and state instead of the team.
- "Show 2nd Club with primary team":
  - Single column uses the full team name plus 2nd club, or the short name if the combination exceeds 18 characters.
  - Two column without time standards uses the short name plus 2nd club. With time standards it uses the short name only.
- "Show country code with team name", e.g. `Hurricane Swim Club - USA`. On 2- and 3-column reports it also requires "Suppress LSC team designator".
- "Suppress LSC team designator", which removes the `-IN` style suffix.
- "Use Alternate Team Abbreviation".

Observed team forms:
- Short name + LSC: `Carmel Swim Club-IN`, `Fishers Area Swi-IN` (short names truncated to 16 characters). — [IU Sectionals](https://natatorium.indianapolis.iu.edu/speedo-sectionals-2022-files/thursday-finals-meet-program.pdf)
- Abbreviation + LSC: `GCAT-IN`, `SPDY-WI`. — [IU Summer Inv.](https://natatorium.indianapolis.iu.edu/22-summer-invitational/sat-pm-meet-program.pdf); [YMCA](https://www.gomotionapp.com/wswaygd/UserFiles/File/sat-am-heat-sheet_071797.pdf)
- Full name with no LSC: `Uottawa Gee-Gees`, `Pennsylvania Center for Adapti` (truncated). — [Swimming Canada](https://www.gomotionapp.com/cangoksc/UserFiles/Image/QuickUpload/tri-meet-heat-sheet---as-of-october-16-2024-1-1-_002581.pdf); [COHO](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf)
- Meet Program / Results setting "Always display actual entry time" shows the actual seed time rather than the course-converted time. "Suppress the Time Standard designator" removes designators beside times. — [MM7 Guide p.116](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)

### Inferences
- Names may come in any of: "Last, First M", "First M Last", "Last, F", "F Last", "First L", or "L, First". A special prefix (`*`, `x`, `#`, `%`) may precede the name, and a para class (S6, SB9, SM7) may follow it.
- The age field may be an age, a 2-digit birth year, "age-yy", or a college year code. It may also carry a gender prefix in mixed relays (W9, M13; see Q3).
- A leading lowercase `x` on the name means exhibition. The capital `X` before seed times in the B1G sample is probably also an exhibition or non-scoring flag, but this is unconfirmed.

### Gaps
- The meaning of the capital "X" before seed times in college programs is not documented in sources found.
- I found no documentation of a "preferred name only" vs. "preferred (legal)" dual display in MM 8.0.

---

## 3. How are relays shown, and what toggles control it?

### Takeaway
A relay row is Lane, Team (in the format chosen by column count and team settings), the relay letter (A, B, C...), and the seed time. If "Relay Athlete Names" is greater than 0, the legs print on lines under the team row, 2 per line. The leg number format differs by layout: `1) Name W10` vs. plain names. "Suppress 'A' Relay Designator" removes the letter.

### Cited Findings
- "Relay Athlete Names" is set to 0 when legs aren't final (this also prevents stale names entered via Team Manager from printing) and to 4 for the announcer, officials and clerk copies. — [SASA 2013 workbook](http://www.sasanorth.org.uk/STO/HytekMeetManagementCPD2013.pdf); [IHSAA instructions](https://myihsaa-prod-ams.azurewebsites.net/api/resource-library/categories/93572b98-67cd-48c9-4206-08d644c3ff44/documents/7b25a302-5b40-4f48-094d-08d677db75f8/file). A value of 8 is used on lane/timer sheets. — [IHSAA](https://myihsaa-prod-ams.azurewebsites.net/api/resource-library/categories/93572b98-67cd-48c9-4206-08d644c3ff44/documents/7b25a302-5b40-4f48-094d-08d677db75f8/file); [NKSL lesson](https://www.gomotionapp.com/reclnkslky/UserFiles/File/Weekly%20Meet%20Files/2023%20Season/Preseason/meet-manager-8-0---lesson-outline-summary_074799.pdf)
- "Suppress 'A' Relay Designator" is used when there is only one relay per team. — [MM7 Guide p.115](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- "Relays as 4x100 and 4x200 style" changes the event title. "Relays alternate with the 2 fastest heat first" changes the heat order of alternating relays. — [MM7 Guide p.117](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- Observed, MM 7.0, two column, 4 names, line for results on. The legs carry the `n)` prefix and the gender+age suffix because the event is mixed:
  ```
  Event  1   Mixed 10 & Under 200 Yard Medley Relay
  Lane   Team        Relay      Seed Time
  Heat   1 of 1   Finals
     2   _____ TEST-GU   W0D   3:35.31
         1) Timm, Claire E W9        2) Perry, Anna C W10
         3) Block, Naomi J W10       4) Huff, Bailey J W9
  ```
  The relay letter extracted as "W0D". This appears to be a mixed-relay code ("W0"/"M0") followed by the letter D, but that reading is unconfirmed. — [T.E.S.T. MM 7.0](https://www.gomotionapp.com/gutest/UserFiles/Image/QuickUpload/meet-program-heat-sheet-_062994.pdf)
- Observed, MM 8.0, three column, single-gender relays. There are no `n)` prefixes, the age has no gender letter, legs are 2 per line, and the team uses abbreviation + LSC:
  ```
  #11 Girls 9-10 200 Yard Medley Relay
  Lane   Team      Relay   Seed Time
  Heat   1 of 1   Finals   Starts at 08:41 AM
     1   SPDY-WI    B       3:24.19
            Disher, Blakely A 10        Lamb, Lucy L 9
            St. Pierre, Jackie G 10     Knutson, Jacqueline R 9
  ```
  — [YMCA MM 8.0](https://www.gomotionapp.com/wswaygd/UserFiles/File/sat-am-heat-sheet_071797.pdf)
- Observed, MM 8.0, single column, relay names 0. The full team name is truncated to about 30 characters and the relay letter sits in its own column; some long names run into the letter:
  ```
     1   Bennett Blazers                   B    NT
     3   Great Lakes Adaptive Sports AsA        NT
  ```
  — [COHO MM 8.0](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf)
- Relay legs should be in swim order in MM. They are reordered by dragging in the Relays menu. — [IHSAA instructions](https://myihsaa-prod-ams.azurewebsites.net/api/resource-library/categories/93572b98-67cd-48c9-4206-08d644c3ff44/documents/7b25a302-5b40-4f48-094d-08d677db75f8/file)

### Inferences
- Legs printed 2 per line in leg order: line 1 has legs 1 and 2, line 2 has legs 3 and 4. With 8 names there are presumably 4 lines, with legs 5-8 as alternates.
- The parser must attach indented leg lines to the preceding relay team row.
- Leg names may or may not carry an `n)` prefix, and age may or may not carry a W/M gender prefix.

### Gaps
- I found no sample with Relay Athlete Names set to 8 on a Meet Program, and no documentation of whether more than 4 names prints differently (e.g. labelled alternates).
- Whether `n)` numbering depends on the column count, on mixed events, or on the version (7.0 vs 8.0) cannot be told from two samples.

---

## 4. How are diving events shown in a meet program?

### Takeaway
In MM, diving events (1 Meter, 3 Meter, Platform, with 6 or 11 dives) are seeded into a random dive order, not heats and lanes. Entries default to NT, and the event is printed on the same Meet Program report, often as a separate "Heat Sheet - Diving" run. I found no sample of the printed text of a diving event.

### Cited Findings
- Diving events are 1 Meter, 3 Meter or Platform, with 1, 2 or 3 rounds. "Since there are no 'entry times' in Diving, MM will default to an Entry time of NT." "The result of Seeding a Diving Event is not a Heat and Lane assignment as in Swimming events, but a Rank Order to actually make the dives." — [MM7 Guide p.288-289](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- A diving event can be set to 6 or 11 dives, and a "Diving Time per Dive" setting drives time estimates. Diving standards are point scores such as 578.75. — [MM7 Guide](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- A high school procedure prints "Heat Sheet - Diving" through Report > Meet Program with Double column, Records, Entry times, Line for Results, and Relay Athlete Names 0. — [IHSAA instructions](https://myihsaa-prod-ams.azurewebsites.net/api/resource-library/categories/93572b98-67cd-48c9-4206-08d644c3ff44/documents/7b25a302-5b40-4f48-094d-08d677db75f8/file)
- Diving can be run in external software (eDive, DiveMeets) with entries exported and results merged back. In that case the dive sheet may come from the other software. — [MM7 Guide](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)

### Inferences
- In a diving event, the "Lane" column likely holds the dive order number (1..N), possibly within a single "heat", and the seed column is NT or a point score. This needs confirming with a real sample.

### Gaps
- No real MM diving heat-sheet text was found. A college or high school "swim & dive" meet program PDF with a diving event should be collected to confirm the row format.

---

## 5. How do rounds (prelims, finals, semis, swim-offs, timed finals) and seeding affect what is printed?

### Takeaway
The heat line reads "Heat N of M <Round>", where Round is Timed Finals, Prelims, Finals, Semis, etc. Finals set up as "A - Final, B - Final" style print named heats ("C - Final", "Consolation Final", "Championship Final") with no "of M". An optional "Starts at hh:mm AM" can follow. Heat order depends on the seeding direction, alternating events, custom finals order, flighting, and Separate A/B finals. A heat continued at the top of a new page or column gets a repeated header.

### Cited Findings
- Observed heat lines:
  - `Heat   1 of 1   Timed Finals` — [COHO MM 8.0](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf)
  - `Heat   7 of 8   Prelims` — [B1G MM 8.0](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf)
  - `Heat   1 of 3   Finals` (an 800 swum as timed finals within a finals session) — [IU Sectionals](https://natatorium.indianapolis.iu.edu/speedo-sectionals-2022-files/thursday-finals-meet-program.pdf)
  - `Heat   1 of 2   Finals   Starts at 08:54 AM` — [YMCA](https://www.gomotionapp.com/wswaygd/UserFiles/File/sat-am-heat-sheet_071797.pdf)
- Observed A/B/C finals (MM 8.0), in the order printed: `Heat 1 C - Final`, `Heat 2 Consolation Final`, `C Final Alternates`, `Heat 3 Championship Final`. — [IU Sectionals](https://natatorium.indianapolis.iu.edu/speedo-sectionals-2022-files/thursday-finals-meet-program.pdf). The timeline in the same file lists "C Finals", "B Finals", "D Finals" and "P2 Finals".
- Continuation headers when a heat spans a page or column break:
  - B1G (MM 8.0): `Heat   5 Prelims (#17 Women 100 Yard Freestyle)` — [B1G](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf)
  - COHO (MM 8.0): `Heat   3   Timed Finals...   (Event  33   Girls 25 Yard Freestyle Multi-Class)` — [COHO](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf)
- Custom Finals Heat Order (e.g. "BCA") makes "the meet program ... have B-Final heat first, then the C-Final heat, then the A-Final heat." — [MM7 Guide p.160](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- Per-heat lane counts (e.g. 8-8-4 with a super final) are possible. A Multi-Age Super Final is also possible. — [MM7 Guide p.159-160](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- Alternating heats is set in the Sessions "Alt" column. "When you print the meet program, the two events will be combined with the heats alternating." With 6 heats vs. 4, fast-to-slow seeding alternates the first 8 heats then prints the remaining 2 from the larger event. Slow-to-fast seeding puts the extra heats first. — [MM7 Guide p.174-175](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- Combined events print a note under the event header (MM 8.0, three column): `#9 Girls 8 & Under 100 Yard Medley Relay` / `**Combined Event**` / `E10 swims with E9`. — [YMCA](https://www.gomotionapp.com/wswaygd/UserFiles/File/sat-am-heat-sheet_071797.pdf)
- Session Rpt column "P" makes an event print as a psych list within the Meet Program, unless Ignore Psych is checked. — [MM7 Guide FAQ J.4](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- Swim-offs are set up as separate "Swim-Off" event types. — [MM7 Guide](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- Event header forms observed:
  - `Event  15   Women 200 Yard IM` (college) and `Event  2   Women 800 LC Meter Freestyle` (LCM, with the "LC Meter" course label) — [B1G](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf); [IU Sectionals](https://natatorium.indianapolis.iu.edu/speedo-sectionals-2022-files/thursday-finals-meet-program.pdf)
  - `Event  1   Women 400 SC Meter Freestyle Relay` (SCM) — [Swimming Canada](https://www.gomotionapp.com/cangoksc/UserFiles/Image/QuickUpload/tri-meet-heat-sheet---as-of-october-16-2024-1-1-_002581.pdf)
  - `#13 Girls 8 & Under 25 Yard Breaststroke` (three column, "#n" form) — [YMCA](https://www.gomotionapp.com/wswaygd/UserFiles/File/sat-am-heat-sheet_071797.pdf)
  - Custom suffixes such as `Multi-Class` or `25 POINT` — [COHO](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf)

### Inferences
- A heat-line regex should accept these forms:
  - `Heat\s+\d+(\s+of\s+\d+)?\s+<round words>(\.\.\.)?`, optionally followed by `Starts at \d\d:\d\d [AP]M`
  - The parenthesized continuation form
- Round words include at least: Timed Finals, Prelims, Finals, Semis, X - Final, Consolation Final, Championship Final, and probably Bonus Final and Swim-off.
- The event header may be "Event N" or "#N".
- Within one session, heat order can interleave two events (alternating heats, combined events). Each heat must therefore carry its own event reference, which the continuation header supplies.

### Gaps
- No source showed circle-seeded prelims text. Circle seeding is presumably unmarked in print, apart from the heat order. No sample showed "Semis" or "Swim-off" heat lines either.

---

## 6. Page header and footer content, and how they can be customized

### Takeaway
The first header line is the licensee name (often "<Facility> - Site License") on the left and "HY-TEK's MEET MANAGER 8.0 - <time> <date> Page N" on the right. Next come the meet name and date range, optional header lines (Header 1, Header 2, sanction #), and "Meet Program - <Session name>". The date format follows regional settings. The time stamp can be date-only or date and time. Optional footer logos can be added.

### Cited Findings
- Report Preferences > Report Headers allows one or two header lines of up to 75 characters each, shown at the top of each page "along with the Meet Name and Date entered in Meet Set-up". The Meet Name and Date can be excluded. A Sanction # can be displayed with header line 1. A USMS Meet ID can also be entered. — [MM7 Guide p.117-118](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- Footer Logos takes up to 5 images (bmp, png, jpg) for the Meet Program, Psych Sheet and Results, with a footer height setting from 0 to 9. They require "Include Logos" on the report's Include tab. — [MM7 Guide p.119](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- Observed headers:
  ```
  Univ. of Minnesota Aq. Center - Site License      HY-TEK's MEET MANAGER 8.0 - 6:02 PM  2/20/2026  Page 1
            2026 B1G Women's Swim & Dive Championships - 2/18/2026 to 2/21/2026
                         Meet Program - Saturday Trials
  ```
  — [B1G](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf). The session report in the same file has only the date: `HY-TEK's MEET MANAGER 8.0 - 2/20/2026    Page 1`.
  ```
  IUPUI Natatorium - Site License      HY-TEK's MEET MANAGER 8.0 - 1:45 PM  3/31/2022  Page 1
        Spring 2022 Speedo Sectionals - 3/31/2022 to 4/3/2022
        Spring 2022 Speedo Sectionals, Sanction #: IN22113
                       Meet Program - Thursday Finals
  ```
  — [IU Sectionals](https://natatorium.indianapolis.iu.edu/speedo-sectionals-2022-files/thursday-finals-meet-program.pdf)
- Other observed header forms:
  - A club license with no "Site License" suffix and an ISO date: `Swimming Canada   HY-TEK's MEET MANAGER 8.0 - 12:45 PM  2024-10-16  Page 1` — [Swimming Canada](https://www.gomotionapp.com/cangoksc/UserFiles/Image/QuickUpload/tri-meet-heat-sheet---as-of-october-16-2024-1-1-_002581.pdf)
  - MM 7.0: `Texas Elite Swim Team   HY-TEK's MEET MANAGER 7.0 - 9:09 PM  1/23/2020  Page 1` — [T.E.S.T.](https://www.gomotionapp.com/gutest/UserFiles/Image/QuickUpload/meet-program-heat-sheet-_062994.pdf)
  - A custom header in place of the meet name/date line: `2022 IU NATATORIUM SUMMER INVITATIONAL` / `June 24-26, 2022` — [IU Summer Inv.](https://natatorium.indianapolis.iu.edu/22-summer-invitational/sat-pm-meet-program.pdf)
- The "Time Stamp" option (e.g. "Date and Time") on Columns/Format controls the time stamp. — [IHSAA](https://myihsaa-prod-ams.azurewebsites.net/api/resource-library/categories/93572b98-67cd-48c9-4206-08d644c3ff44/documents/7b25a302-5b40-4f48-094d-08d677db75f8/file); [PVS MM6 Handbook](https://www.gomotionapp.com/szstxlsc/UserFiles/Image/QuickUpload/2017meetmanager6training_030056.pdf)
- Page numbering restarts at "Page 1" in each separately created report, so concatenated PDFs show repeated Page 1. — [B1G file](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf)

### Inferences
- Header lines are best detected by the regex `HY-TEK's MEET MANAGER \d\.\d` and by "Meet Program - ". Everything above the first "Event"/"#n" line or column header on each page should be treated as page chrome.
- The column-header line (`Lane  Name  Age  Team  Seed Time`, or `Lane Team Relay Seed Time`, or with `Yr School`, `ID#`, or `Prelims`) repeats under each event header. It is a useful anchor for column positions.

### Gaps
- The exact choices of the Time Stamp option, beyond "Date and Time", are undocumented. The observed variants are date-only and time+date.
- Whether the site-license text can be changed: it comes from the license registration and no source shows a toggle.

---

## 7. Differences between MM 7.0 and 8.0, and between the swim, high school and college editions

### Takeaway
The available evidence shows the same Meet Program dialog and text conventions in 7.0 and 8.0. The version shows up mainly in the header string. Edition and meet-type differences show up as a "Yr School" column with class codes (college and high school) instead of "Age Team", and as the record and standard labels. No changelog of Meet Program layout changes between 7.0 and 8.0 was found.

### Cited Findings
- Recent MM 8.0 guides use the same Reports > Meet Program and Columns/Format and Include tab names as the MM6 and MM7 documentation. — [SCHSL MM 8.0 2025](https://schsl.org/wp-content/uploads/2025/09/Meet-Manager-Instructions.pdf); [Quick Reference Guide MM 8.0](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html); [MM7 Guide](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- MM 7.0 and MM 8.0 samples share the same `Event N`, `Lane Name Age Team Seed Time` and `Heat N of M Finals` structure. — [T.E.S.T. MM 7.0](https://www.gomotionapp.com/gutest/UserFiles/Image/QuickUpload/meet-program-heat-sheet-_062994.pdf); [IU MM 8.0](https://natatorium.indianapolis.iu.edu/22-summer-invitational/sat-pm-meet-program.pdf)
- College (NCAA) output prints `Seed Time Yr School` with FR, SO, JR, SR and 5Y. — [B1G MM 8.0](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf)
- A Canadian university meet prints the header `Age School` (the age values themselves were blank in the extracted text). — [Swimming Canada](https://www.gomotionapp.com/cangoksc/UserFiles/Image/QuickUpload/tri-meet-heat-sheet---as-of-october-16-2024-1-1-_002581.pdf)
- MM handles the standard High School and College diving events. — [MM7 Guide](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)
- The Track & Field MM edition has a similar Meet Program dialog with track-specific options: Comp #, Performance List instead of Psych, "Ignore PerfList", and Publication Order sorting. It is not relevant to swim, but shows the shared code base. — [TFMM6 help](https://hytek.active.com/User_Guides_HTML/TFMM6/printmeetprogram.htm)

### Inferences
- A parser keyed on the structural tokens below should work for both versions:
  - The header regex
  - `Event N` or `#N`
  - The column-header line
  - `Heat N [of M] <round>`
  - Lane rows
- Header detection should not hard-code the "8.0" string.

### Gaps
- No MM 8.0 release notes about Meet Program changes were found. The official ACTIVE help (support.activenetwork.com/hytekswimming) online pages for the swim Meet Program dialog were not reachable: the SWMM6 and SWMM8 HTML guide paths returned 404.
- No screenshot-derived list of the MM 8.0 Include tab was available in text form. Collecting a screenshot of the actual dialog from the user's own MM installation would close this gap.
- I could not find what triggers the "#9 Girls..." event-header form vs. "Event 9 Girls...". It appears in a 3-column MM 8.0 program while other 3-column programs were not sampled. It is possibly tied to three-column layout or a "Combined Event" setting, but this is unverified.
