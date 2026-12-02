# Parse HY-TEK programs by option, not by meet

A swim parent's "meet program" can be about a dozen different documents: a HY-TEK heat sheet, a psych sheet, a results file, a team-entries list, a session timeline, a SwimTopia Meet Maestro heat sheet, a club "meet book" that wraps a heat sheet in letters and maps, or a flat-HTML web page. Only the first four, plus the heat-sheet pages inside meet books, carry swimmer-per-event rows worth highlighting. For HY-TEK Swim Meet Manager 7.0 and 8.0, the layout variation is large but finite. Almost all of it traces to a handful of documented switches:

- the column count (single, double or triple), which also silently changes the team-name form, the event-header style, relay-leg numbering and name truncation;
- the "Include in Meet Program" checkboxes (entry times, empty lanes, line for results, heat start times, records, time standards, relay names 0/4/8, alternates);
- the global Report Preferences for names, ages and teams;
- the meet type: age-group (Age/Team), high school or college (Yr/School), diving (Flight, scores), and prelims/finals (Prelims column, A/B/C finals).

Every row in every swimmer-bearing report has the same shape. A leading integer (lane, rank or place) is followed by a name, an age/year, a team and a time cell with optional prefix and suffix marks. So the parser needs one row grammar plus a page classifier keyed on the report title line, not a per-meet format catalog. The real difficulty is geometric, not grammatical. Crystal Reports PDFs emit each field as a separate text object, so plain extraction scrambles field order and interleaves the 2- and 3-column layouts. Column splitting by x-coordinate must therefore come before any row parsing. Version 7.0 and 8.0 output is structurally identical. The version string in the banner is the main difference.

## A dozen documents answer to "the meet program"

What a parent calls "the program" depends on who sent it and when. Pre-meet, the host's HY-TEK operator produces a **Meet Program**: a heat sheet "generally printed by session in the order of the session schedule independent of the event number" ([MM7 Guide p.308-309](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)). Before seeding, the host may produce a **Psych Sheet**: per-event ranked entries with no heat or lane ([HY-TEK MM7 Psych Sheets Report](https://hytek.active.com/user_guides_html/swmm7/psychsheetreport.htm)). After the meet the parent receives **Results**. Summer leagues and high schools often circulate **Team Entries**, which group events under each athlete ([HY-TEK MM8 Entry Lists Report](https://hytek.active.com/user_guides_html/swmm8/entrylistsreport.htm)). They also circulate a **Session Report**: the event timeline with entries, heats and start times but no swimmer names ([HY-TEK MM8 Session Report](https://hytek.active.com/user_guides_html/swmm8/sessionreport.htm)).

Non-HY-TEK and composite documents look similar at a glance but are structurally different. SwimTopia Meet Maestro heat sheets are browser-printed, 3-column pages. Their event headers read `#21 Boys 13-14 50yd Freestyle`, their heat lines read `Heat 1 of 2 Est Start: 8:20 AM`, and they have no column header row. Relay legs print as `1) Ramsey, Edison (6)`, with the age in parentheses ([Round Rock Dolphins meet book](https://d1nmxxg9d5tdo.cloudfront.net/115/swim_meets/706152/files/May31'25_AWAY_RR_Dolphin_Meet_Book___Heat_Sheet-_Updated.pdf)). That same 32-page Round Rock "meet book" bundles a cover, table of contents, board letter, map, timeline, arm-marking instructions, concessions and sponsors around the heat sheet. **Only pages 12-32 carry swimmers**, and the arm-marking page itself tells parents to "highlight or circle their events" ([Round Rock meet book](https://d1nmxxg9d5tdo.cloudfront.net/115/swim_meets/706152/files/May31'25_AWAY_RR_Dolphin_Meet_Book___Heat_Sheet-_Updated.pdf)). Two local public fixtures repeat this pattern: `summer_divisional_d4.pdf` (pp.1-10 book, pp.11-40 heat sheet) and `summer_dual_bcc.pdf` (pp.1-13 book, pp.14-27 heat sheet). Their prose pages contain decoys such as `Event 45 Aging out Swimmer Exhibition Swim*` ([public fixture summer_divisional_d4.pdf p.5](../backend/tests/fixtures/public/summer_divisional_d4.pdf)).

| Document a parent receives | Title / identifying cue | Leading row token | Per-swimmer content | Highlight? |
|---|---|---|---|---|
| HY-TEK Meet Program (heat sheet) | `Meet Program` or `Meet Program - <session>`; `Heat N of M` lines | lane | event, heat, lane, seed | **Yes, the primary case** |
| Meet Program containing psych-style events | Same title, but some events have no heat lines (Session "Rpt H/P" = P) | rank | event, rank, seed | Yes |
| HY-TEK Psych Sheet | `Psych Sheet`; standards and records lines under event headers | rank | event, rank, seed | Yes |
| HY-TEK Results | `Results`, `Results - Sunday Finals`, `Results - dual meet` | place or `---` | place, time, points, splits | Yes (post-meet) |
| Team Entries | `Team Entries - All Events`; athlete line, then event lines | athlete index | events per athlete | Yes, with a multi-line parse |
| Session Report / timeline | `Session Report`; `Round Event Entries Heats Starts at` | round word | none | No |
| Team List / Athlete Roster | `Team List`; count columns | index | none, or name only | Little value |
| SwimTopia Meet Maestro heat sheet | `Heat Sheet`, `Meet Maestro™` in browser header/footer | lane | event, heat, lane, seed | Yes |
| Club meet book | cover, table of contents, prose pages, then a heat sheet | — | only on heat-sheet pages | Heat-sheet pages only |
| Flat-HTML / real-time results page | `Licensed to …`, `=====` rules, Courier text | lane/place | as above | Yes |
| Meet Mobile app | not a PDF | — | — | Out of scope |
| HS entry and relay cards, lane/timer sheets | deck documents | — | — | Rarely sent to parents |

Sources: the Meet Program/H-P mixing is from the [MM7 Guide FAQ J.4](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf); title strings are from the [Metroplex psych sheet](https://irp.cdn-website.com/73d26e17/files/uploaded/revised+2+psych+sheet.pdf), [NCSA results](https://www.gomotionapp.com/recndncsa/UserFiles/Image/QuickUpload/sunday-finals-results_090555.pdf), [Marine Hills dual results](https://www.gomotionapp.com/reclssslwa/UserFiles/Image/QuickUpload/mh-v-lr-final-results-2025_064429.pdf), [Concord session report](https://www.gomotionapp.com/incosc/UserFiles/Image/QuickUpload/2025-concord-fall-invite-session-report_048744.pdf), [CT Open Water team entries](https://www.gomotionapp.com/cthhac/UserFiles/Image/QuickUpload/2026---ow-team-entries_038326.pdf) and [TAGS team list](https://www.gomotionapp.com/gslsc/UserFiles/Image/QuickUpload/2026-lc-tags-teams_075526.pdf); the flat-HTML form is from the [Plantation MM 3.0 results page](https://www.gomotionapp.com/fgcspst/UserFiles/Image/Sunset5-6-10Results.htm); Meet Mobile publishing is from [ACTIVE support](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Publishing-Heat-Sheets-to-Meet-Mobile).

The lesson for the parser is that **classification must be per page, not per document**. Meet books mix prose and heat sheets. Acrobat-merged packets mix HY-TEK reports with Word covers: the NCAA fixture combines a Word cover, a session report, heat sheets and a timeline script ([public fixture ncaa_d1_trials_program.pdf](../backend/tests/fixtures/public/ncaa_d1_trials_program.pdf)). A single HY-TEK Meet Program can even mix heat lists with psych lists.

## Column count is the master switch for heat-sheet layout

### The Meet Program dialog and its three tabs

Reports > Meet Program opens a dialog with an event/session selector, filters (gender, age range, team, round, individual/relay) and three tabs: "Columns/Format", "Include in Meet Program" and a psych-list sort tab ([Hy-Tek MM 8.0 Quick Reference Guide](https://williamli9300.github.io/swimOfficialsToolkit/HyTekQuickReferenceGuide/HyTekQuickReferenceGuide.html); [MM7 Guide p.311](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)). Columns/Format offers Single, Double or Triple columns, **Flat HTML**, **RTF Export** (which renders multi-column reports as one column), a **Referee format** that lists heats "NOT … by lane, but rather by time fastest to slowest", **Ignore Psych**, **Psych Multi-Age Split**, an Athlete ID column and a Time Stamp setting ([MM7 Guide p.309](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf); [IHSAA MM instructions](https://myihsaa-prod-ams.azurewebsites.net/api/resource-library/categories/93572b98-67cd-48c9-4206-08d644c3ff44/documents/7b25a302-5b40-4f48-094d-08d677db75f8/file)). "Use Team Abbreviation" and "Double Space" sit on the same dialog in the sister Track edition ([HY-TEK TFMM6 help](https://hytek.active.com/User_Guides_HTML/TFMM6/printmeetprogram.htm)). No source documents a "compact" mode or a font-size control.

### What the column count changes

The column count is more than a page-geometry choice. The guide says that "on 3 column reports, the Team Abbreviation is usually used. If you select the 2 column Report format and no Time STDs, MM will use the Short Team Name instead … If no Short Team Name was entered … MM will use the Team Abbreviation" ([MM7 Guide p.309](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)). The samples show three further side effects that the guide never mentions:

- **Event headers switch from `Event  N` to `#N`.** In every 3-column heat sheet sampled, event headers read `#N`. In every 1- and 2-column heat sheet they read `Event  N`. Continuation headers use `(#N …)` regardless of layout.
- **Relay legs lose their `1)`…`4)` prefixes in 3-column.**
- **Long names are truncated in 3-column.**

The user's own Colorado fixtures show this cleanly because the same league and the same teams appear in both layouts:

| Layout | Fixture | Event header | Individual row | Relay row + legs |
|---|---|---|---|---|
| 3-col (x≈18/212/407) | chcc_v_gcc_v_mvcc.pdf p.1, mtvernon_at_vc_jul15.pdf p.2 | `#16 Boys 11-12 50 SC Meter Freestyle` | `2 Kim-Herbert, Gra 11 VC 41.17 A LG` | `4 MVCCM-FO A 3:04.25` / `Greenlee, Payton or PJ 7  Bridges, Ellyson 7` |
| 2-col (x≈18/310) | as_session3.pdf p.8, friday_session4_a_lg.pdf p.1 | `Event  50   Boys 13-14 100 SC Meter Backstroke` | `4 Kim-Herbert, Grayson 14 VCS 1:09.35 ALL` | `1 VCC A` / `1) Noonan, Ainsley 7  2) Schmidt, Reese 8` |
| 1-col (x≈18 full width) | b25_relay_program.pdf p.1 | `Event  1   Boys 200 Yard Medley Relay` | — | `6 5A-Ralston Valley C NT` |

Sources: user fixtures [chcc_v_gcc_v_mvcc.pdf](../backend/tests/fixtures/user/chcc_v_gcc_v_mvcc.pdf), [mtvernon_at_vc_jul15.pdf](../backend/tests/fixtures/user/mtvernon_at_vc_jul15.pdf), [as_session3.pdf](../backend/tests/fixtures/user/as_session3.pdf), [friday_session4_a_lg.pdf](../backend/tests/fixtures/user/friday_session4_a_lg.pdf), [b25_relay_program.pdf](../backend/tests/fixtures/user/b25_relay_program.pdf).

Public samples agree. The 3-column Greenville and LHSAA programs use `#1 Girls 200 Yard Medley Relay`, as does the 3-column YMCA Central WI program (`#11 Girls 9-10 200 Yard Medley Relay`, legs without numbers). The 2-column YMCA, NCAA and IU programs use `Event  33 …` ([public fixtures](../backend/tests/fixtures/public/); [YMCA Central WI MM 8.0](https://www.gomotionapp.com/wswaygd/UserFiles/File/sat-am-heat-sheet_071797.pdf)). The 3-column template also truncates first names to 4-5 characters (`4 Napper, Camd JR CEDAR 1:56.08`), and record holders get cut off as well (`Pope John Paul II Hig`) ([public fixture hs_state_lhsaa_d4_finals.pdf p.1](../backend/tests/fixtures/public/hs_state_lhsaa_d4_finals.pdf)). The single-column template truncates long team names at about 30 characters, and the overflow runs into the relay letter: `3 Great Lakes Adaptive Sports AsA NT` ([COHO/Move United MM 8.0](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf)).

When the file goes through Microsoft Print to PDF, the Crystal template name is embedded in the PDF Title: `Crystal Reports ActiveX Designer - mm8heatsheet2colNoTstd.rpt`, `mm8heatsheet3col.rpt`, and in the user's high-school files `mm6heatsheet2col.rpt` ([public fixtures ymca_prelim_heats.pdf, hs_state_lhsaa_d4_finals.pdf](../backend/tests/fixtures/public/); [user fixture ever_b24_vs_awest.pdf](../backend/tests/fixtures/user/ever_b24_vs_awest.pdf)). The name encodes the column count and whether there is a time-standard column. **That metadata is a free layout oracle** whenever it is present.

### Include checkboxes add or remove fields and rows

The "Include in Meet Program" checkboxes each add or remove a field or a row type. The same choices apply to the 1-, 2- and 3-column layouts and to Flat HTML ([MM7 Guide p.310](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)).

| Include option | Printed effect | Example row |
|---|---|---|
| Entry Times | Adds the seed column; in finals the header becomes `Prelims` | `Lane Name Yr School Prelims` / `3 Groce, Lane SO ROCC-CO 2:05.52 4A` ([user fixture finals_program.pdf p.1](../backend/tests/fixtures/user/finals_program.pdf)) |
| Entry Times off | No seed column at all | `Lane Name Age Team` / `1 Silleck, Mira 14 MVCCM` ([user fixture as_session1.pdf](../backend/tests/fixtures/user/as_session1.pdf)) |
| Empty Lanes | Bare lane numbers; when off, a heat can start at lane 3 | `1   _____` ([Swimming Canada MM 8.0](https://www.gomotionapp.com/cangoksc/UserFiles/Image/QuickUpload/tri-meet-heat-sheet---as-of-october-16-2024-1-1-_002581.pdf)); lanes 3-5 only ([COHO](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf)) |
| Line for Results | `_____` after the seed; in double column with standards, the designator is dropped ([MM7 Guide p.310](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)) | `1 Mersfelder, Olivia 8 CCC-CO 42.73 _____` ([user fixture friday_session4_a_lg.pdf p.1](../backend/tests/fixtures/user/friday_session4_a_lg.pdf)) |
| Heat Start Times | `Starts at hh:mm AM` on heat lines, only when a specific session is selected ([ACTIVE support](https://activenetwork.my.salesforce-sites.com/hytekswimming/articles/en_US/Article/Heat-Start-Times-not-Included-in-Meet-Program)) | `Heat 1 of 2 Finals Starts at 08:31 AM` ([user fixture mtvernon_at_vc_jul15.pdf p.2](../backend/tests/fixtures/user/mtvernon_at_vc_jul15.pdf)) |
| Records | `<tag>: <time> <date> <holder>` lines under the event header | `Meet: 1:56.82 12/3/2022 Rock Canyon High School` / `A Stotler, J Wang, L Osborne, E Bishop` ([user fixture finals_program.pdf p.1](../backend/tests/fixtures/user/finals_program.pdf)) |
| Time Standards | `<time> <tag> <description>` lines, plus a designator beside qualifying seeds | `2:02.50 5A 5A State Qualifying`; row `1:58.18 5A` ([finals_program.pdf](../backend/tests/fixtures/user/finals_program.pdf)) |
| Relay Athlete Names (0/4/8) | 0 gives a team-only row; 4 gives two leg lines; 8 gives a numbered 4x2 grid including alternates ([IHSAA instructions](https://myihsaa-prod-ams.azurewebsites.net/api/resource-library/categories/93572b98-67cd-48c9-4206-08d644c3ff44/documents/7b25a302-5b40-4f48-094d-08d677db75f8/file)) | `1) Evan Haney 12 2) Sawyer Lehman 12 3) … 8) Jeremiah Bekhterev 11` ([public fixture hs_state_ihsaa_sat.pdf p.1](../backend/tests/fixtures/public/hs_state_ihsaa_sat.pdf)) |
| Round 1 / Qualifying Alternates | An `Alternates` or `C Final Alternates` block of numbered rows after the heats ([MM7 Guide p.310](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)) | `Alternates` / `1 Williams, Zoe AW-CO 2:30.12` ([finals_program.pdf p.1](../backend/tests/fixtures/user/finals_program.pdf)) |
| Athlete ID | An `ID#` column; in para meets it holds exception codes | `2 A 1 3 5 12+ Kelly, Violet O S6 19 S6-NAVI 4:26.53` ([COHO](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf)) |
| Separate A/B finals, Flighting, Logos in Footer | Reorder heats across events; footer images only ([MM7 Guide p.311](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)) | — |

Two of these interact badly with naive parsing. First, the alternates block uses the same `integer name age team time` grammar as lane rows, so an "Alternates" label must close the current heat. Otherwise alternate #1 becomes a phantom lane 1. Second, relay-record lines put four abbreviated holder names (`A Stotler, J Wang, …`) on the line under the record. These look like relay legs, but they belong to no lane.

### Event, heat and round lines

Heat lines follow `Heat N [of M] <round> [Starts at hh:mm AM]`. Round words seen include `Timed Finals`, `Prelims`, `Finals`, `A - Final`, `B - Final`, `C - Final`, `Consolation Final` and `Championship Final` ([COHO](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf); [IU Speedo Sectionals MM 8.0](https://natatorium.indianapolis.iu.edu/speedo-sectionals-2022-files/thursday-finals-meet-program.pdf)). The user's finals fixture prints `Heat 1 C - Final Starts at 01:09 PM`, with no "of M", followed by B and A finals ([user fixture finals_program.pdf](../backend/tests/fixtures/user/finals_program.pdf)). A Custom Finals Heat Order such as "BCA" changes that print order ([MM7 Guide p.160](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)).

When a heat crosses a page or column, MM prints a continuation header. Its forms include `Heat 5 Prelims (#17 Women 100 Yard Freestyle)` and `Heat 3 Timed Finals... (Event 33 Girls 25 Yard Freestyle Multi-Class)` ([B1G MM 8.0](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf); [COHO](https://moveunitedsport.org/app/uploads/2026/07/Heat-Sheet-Wed-SCY.pdf)).

Event titles vary by course word and by option. Course words include `Yard`, `LC Meter` and `SC Meter`; all of the user's summer-league files are `SC Meter`. HS dual meets add custom suffixes (`Boys 50 Yard Freestyle Junior Varsity`), and labels can be relabelled with options such as "Relays as 4x100" and "12 and Under as Under 13" ([MM8 Report Formats](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm); [user fixture ever_b24_vs_awest.pdf](../backend/tests/fixtures/user/ever_b24_vs_awest.pdf)).

Combined and alternating events add free-text notes under the header. Examples include `**Combined Event` / `E10 swims with E9` ([YMCA Central WI](https://www.gomotionapp.com/wswaygd/UserFiles/File/sat-am-heat-sheet_071797.pdf)) and the all-star meet's operator-typed variants: `**COMBINED EVENT` / `COMBINE EVENTS #1, #2, #3, AND #4`, `COMBINE HEAT 2 W/ #52`, `COMBINE W/ HEAT 2 OF #50` ([user fixtures as_session1.pdf, as_session3.pdf p.8](../backend/tests/fixtures/user/as_session3.pdf)). These comment lines contain `#N` tokens and must never be read as event headers.

### Diving uses Flight lines and scores instead of heats and times

MM seeds diving into a "Rank Order to actually make the dives" and defaults entries to NT ([MM7 Guide p.288-289](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf)). The user's high-school fixtures show the printed form that no public source supplied:

- The heat line becomes **`Flight 1 of 1 Finals`**.
- The column header drops "Seed Time" (`Lane Name Yr School`).
- The "Lane" column holds dive order, which runs past 8 (`10 Allen, Maverick 5A-VALO NP`).
- The seed cell is a score (`198.85`), the token `NP` (apparently "no points", meaning no prior score), or an exhibition score `X324.25`.

Sources: [b24_relays_program.pdf p.2](../backend/tests/fixtures/user/b24_relays_program.pdf), [evergreen_home_draft_2022.pdf p.1](../backend/tests/fixtures/user/evergreen_home_draft_2022.pdf), [ever_b24_vs_awest.pdf p.1](../backend/tests/fixtures/user/ever_b24_vs_awest.pdf). On psych sheets the event header reads `#9 Girls 1 mtr Diving` and rows carry scores such as `248.10` ([DIAA diving psych](https://education.delaware.gov/diaa/wp-content/uploads/sites/2/2024/02/psych-diving-prelim.pdf)). A score like `45.10` is indistinguishable from a sub-minute swim time, so **the event header must set a "diving" mode for the rows beneath it**.

### Page chrome is stable and easy to strip

Every HY-TEK page opens with the licensee on the left and `HY-TEK's MEET MANAGER 8.0 - 6:02 PM 2/20/2026 Page 1` on the right. Then come the meet name and dates, up to two custom header lines of up to 75 characters, and the report title ([MM7 Guide p.117-118](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf); [B1G MM 8.0](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf)). Several variations are documented:

- The time can be omitted (`7.0 - 12/5/2025 Page 1`).
- Dates follow regional settings (`2024-10-16`).
- Some licences print `HY-TEK's MM 8.0` ([North Texas results](https://www.gomotionapp.com/fastfins/UserFiles/Image/QuickUpload/25-6-9-a-bb-lc-prelims-finals-meet-results-035246_081902.pdf)).
- Page numbering restarts at 1 in each separately created report, so merged files repeat "Page 1" ([B1G](https://gophersports.com/documents/download/2026/2/21/Saturday_Trials_and_Heat_Sheet.pdf)).

HY-TEK pages have **no footer** unless footer logos are enabled. The last line of a page is a data row ([public fixtures](../backend/tests/fixtures/public/)). The user's MM 7.0 summer-league files print the banner at x≈417 with no time (`Cherry Hills Country Club … HY-TEK's MEET MANAGER 7.0 - Page 1`). Their custom header lines (`Cherry Hills Country Club` / `Swim and Dive Team`) spill down to y≈70, and that is low enough to collide with the first event header in column 2 if the header band is cut by a fixed y.

## Psych sheets, results and entries reuse the row grammar with different lead tokens

### Psych sheets

The Psych Sheet dialog repeats the Meet Program's layout options: 1/2/3 columns, Flat HTML, RTF Export, 1 Event Per Page and Double Space. It adds **Show Ranks** (tied entries share a rank), **Multi-age Split**, and a Fast-to-Slow / Slow-to-Fast / Alphabetical sort. The Alphabetical sort is "useful as a check-in report" and ignores ranks ([HY-TEK MM7 Psych Sheets Report](https://hytek.active.com/user_guides_html/swmm7/psychsheetreport.htm); [MM8](https://hytek.active.com/user_guides_html/swmm8/psychsheetreport.htm)).

Psych rows look like heat-sheet rows except that the lead integer is a rank and there is no heat line. Real rows from a 2-column MM 8.0 LCM psych sheet: `13 Mueller, Trek 13 IRON-NT 17:49.66`, `71 Boring, Sophia 14 SHRK-GU 2:24.40LB`, relay `1 TFA-NT A 2:01.39`, and a relay with a tag `MAC-AZ 9:09.72 JRSB`. The event's standards block reads `1:49.89 NAT Nat 19 Over` / `1:52.09 NAT8 Nat 18 Under` ([Metroplex psych sheet](https://irp.cdn-website.com/73d26e17/files/uploaded/revised+2+psych+sheet.pdf)). The PVCSC psych fixture fuses gender into age for mixed events (`1 Hartman, Charlie M12 NCAP 1:02.83`) and uses `Event  2 ...(Mixed 11-12 50 Yard Freestyle)` continuations ([public fixture club_psych_pvcsc.pdf](../backend/tests/fixtures/public/club_psych_pvcsc.pdf)).

### Results

Results add a place column, prelim and finals time columns, points, splits, standards achieved and DQ text. Report types are standard, Results by Heat, Dual Meet Format, AP News (semicolon-delimited) and British Ranking. Split options are None, Cumulative, Subtracted, Legal and Cumulative/Subtracted ([HY-TEK MM8 Results Report](https://hytek.active.com/user_guides_html/swmm8/resultsreport.htm)).

A 1-column NCSA finals row reads `1 McDonald, Haley 18 Lakeside Swim Team-KY 4:54.25 4:51.33 TYR 32`, and the split line under it reads `29.60 1:05.11 (35.51) 1:42.04 (36.93) …`. Section labels such as `C - Final ... (Event 24 Men 200 LC Meter Butterfly)` divide finals ([NCSA results](https://www.gomotionapp.com/recndncsa/UserFiles/Image/QuickUpload/sunday-finals-results_090555.pdf)).

A 2-column prelims/finals file prints `1 Elam, Maddy R 12 COR-NT 2:33.29 20`, then subtracted splits `33.78 39.13 40.33 40.05`, and in the prelim section `… 2:36.09 q` ([North Texas results](https://www.gomotionapp.com/fastfins/UserFiles/Image/QuickUpload/25-6-9-a-bb-lc-prelims-finals-meet-results-035246_081902.pdf)).

An MM 7.0 summer-league dual-meet result is the closest public analogue to the user's league:

- `1 Hister, Masha L 14LR 30.05 PRE` (age glued to team in extraction)
- `2 Queen, Brynn E 13MH-SS 34.08 4.0` (decimal points)
- `--- Stewart, Ben P 14LR X30.20` (exhibition)
- relay `1 LR A 2:42.27 8.0` with paired legs `Mead, Eliza E 8 Zumeta, Ellie K 7`
- relay DQ `--- LR B DQ`, with the reason on the next line

Source: [Marine Hills vs Lakeridge](https://www.gomotionapp.com/reclssslwa/UserFiles/Image/QuickUpload/mh-v-lr-final-results-2025_064429.pdf). **Split lines and DQ reason lines are continuation rows**, and the row parser must attach them to the preceding swimmer, not treat them as new rows.

### Team Entries

Team Entries is the one swimmer-bearing report with a different row structure. A team heading is followed by an athlete line, `1 Beach, Emmy L - Female - Age: 18 - Ind/Rel: 1 / 0`, then indented event lines such as `#1 Girls 11&O 2500 Free 2.5K NT`, and finally a team footer with totals ([CT Open Water team entries](https://www.gomotionapp.com/cthhac/UserFiles/Image/QuickUpload/2026---ow-team-entries_038326.pdf)). Its options include heat/lane, birth date, registration ID and an `X` before exhibition times ([MM8 Entry Lists](https://hytek.active.com/user_guides_html/swmm8/entrylistsreport.htm)). The parser must carry a "current athlete" across lines.

### Session Reports and Team Lists

Session Reports carry rows such as `Finals 1 Girls 15 & Over 400 IM 8 1 u 05:30 PM _______`. Here `u` marks an unseeded event and the footers give totals ([Concord session report](https://www.gomotionapp.com/incosc/UserFiles/Image/QuickUpload/2025-concord-fall-invite-session-report_048744.pdf)). Team Lists hold only counts. Both contain no swimmers, and the app should say so rather than fail.

## One character can mean four things: the notation catalog

Names, ages and teams are governed by global Report Preferences that apply to every report ([MM7 Guide p.115-118](https://www.swimnc.com/wp-content/uploads/2021/02/MEETMANAGER7.pdf); [MM8 Report Formats](https://hytek.active.com/user_guides_html/swmm8/reportformats.htm)).

**Name formats.** The documented forms are:

- last name first or not: `Smith, Jessica R` vs `Jessica R Smith`
- middle initial on or off
- legal vs preferred first name
- `Smith, J` / `J Smith`
- `S, Jessica` / `Jessica S`
- status prefixes: `*` foreign, `x` exhibition, `#` rookie, `%` disabled
- birth year in place of age (`92`), or age and birth year together (`14-92`, single column only)
- Upper/Lower or All Upper case

**Team options.** Teams can show:

- the home town in place of the team
- a 2nd club (with an 18-character fallback to the short name)
- a country code (`Hurricane Swim Club - USA`)
- the LSC suffix suppressed
- the alternate abbreviation

The fixtures add forms no option list predicts. The IHSAA state meet prints first name first with full school names (`4 Rocco Tajc 10 Harrison (West Lafayette) 45.90`) ([public fixture hs_state_ihsaa_sat.pdf p.7](../backend/tests/fixtures/public/hs_state_ihsaa_sat.pdf)). The user's league stores a nickname inside the first-name field (`Greenlee, Payton or PJ 7`) ([user fixture chcc_v_gcc_v_mvcc.pdf p.1](../backend/tests/fixtures/user/chcc_v_gcc_v_mvcc.pdf)). Jeffco high-school relay meets prefix the team with its classification (`4 4A-Wheat Ridge B NT`, `8 Miller, Josiah 5A-COLU 198.85`) ([user fixtures b25_relay_program.pdf, b24_relays_program.pdf](../backend/tests/fixtures/user/)). Within one league file, some teams carry an LSC and others do not: `CHCC-CO`, `MVCCM-FO`, `HGCST-RM`, alongside bare `VC`, `PINE`, `RRCC` ([user fixture friday_session4_a_lg.pdf](../backend/tests/fixtures/user/friday_session4_a_lg.pdf)).

The `Yr` column in HS files mixes class codes with grade numbers and blanks in the same event (`Heard, Hanna 10 GOLD-CO`, `Shepela, Johanna SO LITT-CO`, `Williams, Zoe AW-CO`) ([user fixture finals_program.pdf](../backend/tests/fixtures/user/finals_program.pdf)). College files use FR/SO/JR/SR/5Y ([public fixture ncaa_d1_trials_program.pdf p.4](../backend/tests/fixtures/public/ncaa_d1_trials_program.pdf)). Mixed events fuse gender into age (`2 Richard, Wren W4 MVCCM-FO 1:15.50`, `M14`) ([user fixture mtvernon_at_vc_jul15.pdf p.2](../backend/tests/fixtures/user/mtvernon_at_vc_jul15.pdf)).

The time cell is where the notation gets dense. HY-TEK's own results-indicator documentation defines the case-sensitive prefixes ([HY-TEK KB: Results Report Abbreviations](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Results-Report-Abbreviations); [MM8 Results Indicators](https://hytek.active.com/user_guides_html/swmm8/resultsindicators.htm)):

- **`X`** is an exhibition time.
- **lowercase `x`** means the result missed the qualifying time or exceeded the team's scoring limit.
- **`J`** is a judge's decision.
- **`q`** means the swimmer qualified for the next round.
- **`+`/`-`** after a standard flag over- and under-achievers.

The MM 3.0 HTML dual-meet sample fits the lowercase reading: the fourth relay (`'D'`) prints `x1:51.02`, beyond the scoring limit ([UMass FOR_UMResults_htm.pdf](https://umassathletics.com/documents/download/2017/1/28/FOR_UMResults_htm.pdf)). Entering `x`/`X` before an entry time makes the entry exhibition ([MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm)). That explains the capital `X` on heat-sheet seeds, which the earlier B1G sample left unexplained: the user's fixtures print `1 Byers, Brooke 8 CHCC-CO X8:40.14`, `XNT`, relay `1 DCC A X2:52.97` and diving `X324.25` ([user fixtures chcc_v_gcc_v_mvcc.pdf p.7, mvcc_v_chcc.pdf p.9, as_meet.pdf p.16, ever_b24_vs_awest.pdf](../backend/tests/fixtures/user/)).

| Token | Position | Meaning | Example | Source |
|---|---|---|---|---|
| `NT` | replaces time | No time (seed) | `2 CHCC-CO A NT` | [user chcc_v_gcc_v_mvcc.pdf](../backend/tests/fixtures/user/chcc_v_gcc_v_mvcc.pdf) |
| `NP` | replaces diving seed | No prior score (inferred) | `1 Canda, Daniel 4A-POMO NP` | [user b24_relays_program.pdf](../backend/tests/fixtures/user/b24_relays_program.pdf) |
| `X` | prefix to time/NT/score | Exhibition | `X8:40.14`, `XNT`, `X324.25`, `X30.20` | [user fixtures](../backend/tests/fixtures/user/); [Marine Hills](https://www.gomotionapp.com/reclssslwa/UserFiles/Image/QuickUpload/mh-v-lr-final-results-2025_064429.pdf) |
| `x` | prefix (results) | Non-scoring: missed qualifying time or over the scoring limit | `x1:51.02` | [HY-TEK KB](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Results-Report-Abbreviations); [UMass](https://umassathletics.com/documents/download/2017/1/28/FOR_UMResults_htm.pdf) |
| `J` | prefix (results) | Judge's decision | `J25.29 QUAL` | [HHSAA results](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf) |
| `J` | separate token after time | User-defined standard tag ("Wtr Jr") | `8:11.73# J 64` | [NCSA results](https://www.gomotionapp.com/recndncsa/UserFiles/Image/QuickUpload/sunday-finals-results_090555.pdf) |
| `*`, `#`, `!`, `$` | prefix to entry time | Special, unseeded entry (no proof of time, etc.) | none observed | [MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm) |
| `b`/`B` | typed before time; printed after course letter (inferred) | Bonus entry | `2:24.40LB`, `2:04.45YB` | [MM8 Add or Edit Entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm); [Metroplex psych](https://irp.cdn-website.com/73d26e17/files/uploaded/revised+2+psych+sheet.pdf) |
| `Y`/`S`/`L` | glued suffix | Off-course seed (actual course) | `1:57.58Y`, `1:11.30S` | [YMCA LC program](https://www.ymcaswimminganddiving.org/yusa/UserFiles/Image/QuickUpload/wednesday-prelim_014511.pdf); [MM8 entries](https://hytek.active.com/user_guides_html/swmm8/addoreditentries.htm) |
| `#` (or another record flag) | glued suffix | Record broken; flag defined on the record line | `59.86# TYR 32` | [NCSA results](https://www.gomotionapp.com/recndncsa/UserFiles/Image/QuickUpload/sunday-finals-results_090555.pdf) |
| `q` | after time | Qualified for the next round | `2:36.09 q`, `1:59.82 qQUAL` | [North Texas](https://www.gomotionapp.com/fastfins/UserFiles/Image/QuickUpload/25-6-9-a-bb-lc-prelims-finals-meet-results-035246_081902.pdf) |
| standard tag | after time | Time standard met | `ST`, `ALL`, `4A`, `KC`, `A LG`, `QUAL`, `ST-Q`, `JRSB` | [user mtvernon_at_vc_jul15.pdf](../backend/tests/fixtures/user/mtvernon_at_vc_jul15.pdf); [Iowa YMCA psych](https://www.gomotionapp.com/iysec/UserFiles/Image/QuickUpload/girls-2025-state-meet-psych-sheets_000446.pdf) |
| `_____` | after time | Line for results | `42.73 _____` | [user friday_session4_a_lg.pdf](../backend/tests/fixtures/user/friday_session4_a_lg.pdf) |
| `NS`, `DNF`, `DQ`, `DFS`, `OTL` | replaces result | Status | `--- LR B DQ`, `--- Miller, Skye SO PUN DFS` | [MM8 Enter Results](https://hytek.active.com/user_guides_html/swmm8/enterresults.htm); [HHSAA](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf) |
| `---` | place column | No place (DQ, NS, exhibition) | `--- Stewart, Ben P 14LR X30.20` | [Marine Hills](https://www.gomotionapp.com/reclssslwa/UserFiles/Image/QuickUpload/mh-v-lr-final-results-2025_064429.pdf) |
| `*N` | place column | Tie | `*11 Busse, Franziska JR HPA 2:02.54` | [HHSAA](https://hhsaa.org/assets/content/sports/swimming_diving/tournament/2025/02.15.25-complete-results.pdf) |
| `'A'` | relay letter, HTML/text output | Relay designator | `1 Massachusetts, University of-NE 'A'` | [UMass](https://umassathletics.com/documents/download/2017/1/28/FOR_UMResults_htm.pdf) |

The standards tags deserve special care because they are user-defined free text. In the user's summer-league files the standards block under `#16 Boys 11-12 50 SC Meter Freestyle` reads `33.50 ST` / `39.50 KC inv` / `45.50 A LG`, and qualifying rows then print either a one-token or a two-token designator: `38.49 KC` and `41.17 A LG` ([user fixture mtvernon_at_vc_jul15.pdf p.2](../backend/tests/fixtures/user/mtvernon_at_vc_jul15.pdf)). Mixed and combined events qualify the standards by age and gender: `30.00 13-14M ST`, `24.00 6&UW ST`, `5:50.00 15 - 16 ST`. The row designator can then come out partial, as `4:53.27 15 -` ([user fixtures mtvernon_at_vc_jul15.pdf, chcc_v_gcc_v_mvcc.pdf p.7](../backend/tests/fixtures/user/)). The all-star meet's single standard `1:38.00 ALL STAR` prints as `ALL` beside qualifying seeds ([user fixture as_session3.pdf p.8](../backend/tests/fixtures/user/as_session3.pdf)). **A seed suffix can therefore only be decoded against the standards block printed above that event**, never against a global list.

## Export path changes the bytes, not the layout

### Every path produces real text

Every HY-TEK path found produces a real text layer. The paths are:

- native Crystal PDF (Producer "Powered By Crystal", Cambria fonts)
- Microsoft Print to PDF (anonymised `CIDFont+F1/F2`, template name in the Title)
- macOS Quartz re-saves
- Flat HTML (Courier, fixed-width `<pre>`-style text)

None of the 9 public fixtures or 19 user fixtures is a scanned image ([public fixtures](../backend/tests/fixtures/public/); [user fixtures](../backend/tests/fixtures/user/)). The Flat HTML export is chosen under Columns/Format > Export File ([HY-TEK support: flat html](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Export-Meet-Results-Report-in-flat-html)), and meet hosts commonly email per-team Flat HTML psych sheets ([LHSAA Hytek Instructions](https://www.lhsaa.org/siteuploads/editorimg/file/Swimming/Hytek_Instructions_revised2.pdf)). The real-time results path publishes `evtindex.htm`, or `MeetResult.xml` in newer versions ([HY-TEK support: evtindex](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Realtime-Results-Meet-Manager-Not-Creating-evtindex-htm-File)). Meet Mobile renders data in-app and produces no PDF ([ACTIVE support](https://support.activenetwork.com/hytekswimming/articles/en_US/Article/Publishing-Heat-Sheets-to-Meet-Mobile)).

### Three extraction hazards the paths introduce

The paths differ in three ways that matter to extraction:

1. **The Microsoft Print to PDF path corrupts the "fl" ligature** into U+03D0 (`Butterϐly`). This shows in the YMCA and NCAA public fixtures and in the user's `ever_vs_valor.pdf` (`Event 6 Boys 100 Yard Butterϐly Varsity`), while native Crystal pages extract "Butterfly" correctly.
2. **Native Crystal exports emit fields out of order** (`'NCAP', '1:02.83', 'M12', 'Hartman, Charlie', '1'`), so text must be rebuilt from word coordinates.
3. **Some extractors glue fields** (`14LR`, `1:57.58Y_____`, `NCAA:14:12.08`) or merge an age into a truncated name (`Sosropartono, Skyl a1r5`).

Sources: [public fixtures](../backend/tests/fixtures/public/); [user fixture ever_vs_valor.pdf](../backend/tests/fixtures/user/ever_vs_valor.pdf); [Metroplex psych](https://irp.cdn-website.com/73d26e17/files/uploaded/revised+2+psych+sheet.pdf).

SwimTopia files, despite similar looks, are Chrome/Edge "Skia/PDF" prints with SegoeUI fonts, a `Meet Maestro™` Title and browser header/footer lines. One SwimTopia sample yields almost no text after page 1 because its glyphs are vector-outlined, so OCR is the only route there ([CK at HFII heat sheet](https://d1nmxxg9d5tdo.cloudfront.net/179/swim_meets/666313/files/CK_HFII_Heat_Sheet_5-31-25.pdf)).

### The user's test set

The user fixture folder now holds **19 files**. That is broader than "all MM 7.0 summer league":

- **MM 7.0 Cherry Hills/RMCCSL summer-league programs:** as_meet, as_session1-3, chcc_v_gcc_v_mvcc, mvcc_v_chcc, friday_session4_a_lg.
- **MM 8.0 "Rocky Mtn. Country Club SL" programs:** mtvernon_at_vc_jul15, vs_mtvernon.
- **MM 8.0 Jeffco high-school meets:** b24/b25 relays, boys_relay_meet_2023, last_chance_program, finals_program, ever_vs_valor.
- **MM 6.0 Evergreen HS duals,** printed through Microsoft Print to PDF: ever_b24_vs_awest(_updated), ever_vs_gold_vs_pomo_2023, evergreen_home_draft_2022.

All are SC Meters or Yards Meet Programs. Between them they cover 1-, 2- and 3-column layouts, line-for-results on and off, heat start times, entry times off, diving flights, C/B/A finals, alternates, records with relay holders, multi-token standards and exhibition `X` seeds ([user fixtures](../backend/tests/fixtures/user/)).

## Parser design implications

### Document and page classification

Classify each page, not each file, in three passes:

1. **Metadata routing.** "Powered By Crystal" or Creator "Crystal Reports" means HY-TEK native. "Microsoft: Print To PDF" with a `mm{6,8}heatsheet{1,2,3}col[NoTstd].rpt` Title means HY-TEK with a known template and column count. "Meet Maestro™" or Skia means SwimTopia. Courier-only fonts mean flat HTML.
2. **Banner and title.** Match `HY-TEK's (MEET MANAGER|MM) \d\.\d`, and never hard-code 8.0, because 3.0, 6.0, 7.0 and 8.0 all occur. Then take the title line beneath the meet-name lines: `^(Meet Program|Psych Sheet|Results|Session Report|Team Entries|Team List)\b`.
3. **Row-cue fallback.** `Heat N of M` or `Flight N of M` means a heat sheet. Place plus `Finals Time` means results. An athlete line with `- Female - Age:` means team entries. `Starts at` with no names means a session report.

Pages with no banner and no event headers are prose (meet-book pages) and must be skipped. **Inside a Meet Program, decide heat-list vs psych-list per event** (did a `Heat` line follow the column header?), because "Rpt H/P" mixing is legal.

### Column splitting

Never parse `get_text()` order. Take words with coordinates and cluster the x positions of anchor words (`Heat`, `Flight`, `Lane`, `Event`, `#N`, the column-header words) to find the columns. Observed starts on US Letter are x≈18/310 for 2-column and x≈18/212/407 for 3-column; single column spans the full width. Assign each word to a column band, then group by y with about 3 pt tolerance within each band. Strip the page-header band by detecting the banner, meet-name and title lines, not by a fixed y cutoff, because custom header lines push the band down to y≈70 on the user's league files. The PDF Title template name, when present, confirms the column count. The Microsoft path and the native path give the same geometry.

### Row grammar

After column assembly, every swimmer-bearing line fits one grammar:

```
row        := lead WS body [WS timecell] [WS standard]* [WS points] [WS "_____"]
lead       := INT | "*" INT | "---"                      # lane | rank | place (tie / no place)
body       := [idcodes WS] name WS [agefield WS] team     # individual
            | team WS [relayletter]                       # relay
name       := "Last, First[ M]" | "First[ M] Last" | "Last, F" | "F Last" | "First L"
              (optional status prefix * x # %, optional para class S6/SB9/SM7, may contain "or <nick>",
               may be truncated to 4-5 chars in 3-col)
agefield   := INT(5-99) | YY | INT-YY | [WM]INT | FR|SO|JR|SR|5Y|GR | grade INT | ε
team       := ABBR[-LSC] | Short Name[-LSC] | Full Name[-LSC] (truncated) | 4A-/5A- prefix forms
timecell   := [X|x|J|*|#|!|$] (TIME | NT | NP | SCORE) [Y|S|L][B][recordflag] [q]
            | NS | DNF | DQ | DFS | OTL
TIME       := (\d{1,2}:)?\d{1,2}\.\d{2}
```

The context decides the field meanings. The event header fixes individual vs relay, swim vs diving (a score vs a time) and age-group vs HS/college (Age/Team vs Yr/School). The column-header line (`Lane Name Age Team Seed Time`, `Lane Team Relay Seed Time`, `Lane Name Yr School Prelims`, `Lane Name School`, `Name Age Team Prelim Time Finals Time Points`) fixes which optional cells exist and gives x anchors for each. Assign tokens to fields by the x position of those header words, not by order. The name field is the hardest because it holds spaces. Anchor it as everything between the lead integer and the age/Yr x-position.

Event headers match `^(Event\s+|#)(\d+[A-Z]?)\s+(Girls|Boys|Women|Men|Mixed|Female|Male)\b…`, plus a continuation form wrapped in parentheses with a trailing `)`. Treat `#N` tokens inside `COMBINE …` comment lines as text, not headers.

### Token catalog handling

Build the standards tag set per event from the `<time> <tag> <desc>` lines under each header, and match row suffixes against it longest-first, so that `A LG` and `KC` both resolve. Keep prefix letters case-sensitive (`X` vs `x`). Treat a `J` glued to a time as a judge's decision, and a separate `J` token as a tag. Treat `#` before a time as a special entry and `#` glued after one as a record flag. Before matching, normalize `ϐ`→`fl` and similar ligature code points, and split glued tokens with patterns such as `(\d+)([A-Z]{2,})` (`14LR`) and `(TIME)(_+)`. Watch for collisions: the LSC `-NT` (North Texas) vs `NT`, and team `NS-IA` vs status `NS`.

### Relay handling

A relay row is `lane team [letter] timecell`. The legs follow as zero, two or four indented lines, two legs per line. **In 1- and 2-column layouts each leg carries a `n)` prefix** (`1) Noonan, Ainsley 7 2) Schmidt, Reese 8`). **In 3-column layouts it does not** (`Greenlee, Payton or PJ 7 Bridges, Ellyson 7`), so the split between leg 1 and leg 2 on a line must come from x position: the second name starts at about the mid-column x. With 8 names, legs 5-8 are alternates. Ages may be absent, gender-prefixed (`W9`) or bracketed (`(6)` in SwimTopia). A leg line ends when the next lane integer, heat line or event header appears.

Relay-record holder lines (`A Stotler, J Wang, L Osborne, E Bishop`) sit above the column header, not under a lane, so they must not attach to any relay. For highlighting, a swimmer matched in a leg should map to the relay row's event, heat and lane.

### Known extraction hazards

These must each have a test:

- columns interleaved on the same y
- field order scrambled within a row
- glued tokens
- the fl-ligature corruption
- 3-column truncation of first names and schools
- nicknames inside the name field
- alternates blocks using lane-row grammar
- split and DQ continuation lines
- combine-note lines containing `#N`
- diving scores that look like times, with dive order above 8
- empty-lane rows with no name
- heats continued across columns and pages via parenthesized headers
- the repeated "Page 1" in merged packets
- prose pages with event-like text
- vector-outlined SwimTopia pages that need OCR

Name matching for highlights should be prefix- and token-tolerant, accepting first-last vs last-first, a dropped middle initial, a truncated first name, and `or <nickname>`.

## Open gaps

| Gap | Why it matters | How to close it |
|---|---|---|
| The full checkbox list of the swim "Include in Meet Program" and "Include in Psych Sheet" panels (shown only as screenshots in the guides) | There could be fields not yet catalogued (event comments, sponsors, 2nd club) | Screenshot the dialog in the user's MM install |
| The trigger for `#N` vs `Event N` headers | Observed to track 3-column layout, but undocumented; psych sheets mix both | Print one session in 1/2/3 columns from the same database |
| Printed forms of Bonus (`B` after the course letter) and scratches on psych sheets | Inferred from one sample only | Find a psych sheet with known bonus entries |
| Meaning of `NP` on diving seeds | Read as "no points/no prior score" without a source | Check the HY-TEK diving help |
| `*` after a first name in MM 7.0 dual results (`Lo, Stephen * 14MH-SS`) | Conflicts with the documented `*` name prefix | More dual-meet results samples |
| Psych lists embedded in a Meet Program (Rpt "P") | No real sample seen | Generate one locally |
| Round 1 Results, Semis and Swim-off heat lines, circle-seeded prelims | Not observed in print | College or championship programs |
| Referee-format, Flighting, Separate A/B finals and RTF-export outputs | Each reorders or reflows rows | Generate locally |
| Unattached athletes (`UN-XX`?) and the Athlete ID option's choices | Team and ID column forms unknown | Docs or samples |
| Lane/Timer sheets and Check-In reports | No example rows obtained | Low priority (rarely sent to parents) |
| Modern MM 7/8 real-time `evtindex.htm` markup | Only an MM 3.0 HTML sample verified | Fetch a live real-time results site |
| How often parents receive phone photos or scans | Decides whether an OCR path is worth building | Usage telemetry once live |

## Conclusion

The option space is small enough to enumerate, and that changes the engineering problem. A per-meet format catalog would grow with every new league. A parser built on five invariants would not: the banner/title classifier, x-anchored column bands, the column-header line as a field map, the per-event standards block as a suffix dictionary, and the event header as the swim/diving and age/Yr mode switch. The user's 19 fixtures already exercise nearly every documented switch except the psych-list-in-program and referee modes, so the test set is close to sufficient for the option-driven design.

The most consequential and least documented finding is that **column count silently rewrites four things at once**: team-name form, event-header style, relay-leg numbering and name truncation. A parser that learns geometry first and grammar second will absorb those changes for free. One that pattern-matches text lines will break on the first triple-column program a parent uploads. The deterministic pass also gives the Opus extraction step cleaner, column-ordered input, which should cut both error rate and token cost.
