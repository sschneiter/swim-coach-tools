# Pricing, Positioning & Coach Roadmap

*Drafted 2026-11-05. The prices here are starting guesses to test, not final decisions.*

## 1. What similar tools cost

I found no tool that uses AI to read a meet program PDF and return a printable program with each swimmer highlighted in their own color. The closest products:

| Product | What it does | Price |
|---|---|---|
| Meet Mobile (Active/HY-TEK), 88K ratings | Live results and splits; heat sheets sold separately | $6.49/mo or $19.99/yr; heat sheets $1.99–$4.99 per meet, priced by the host |
| SwimminglyFan | Heat sheet in the app, alerts when your swimmer is up | $4.99 week pass, $7.99 season pass |
| Heat Guardian (iOS, one developer, 4 ratings) | Imports a heat sheet PDF and lists your swimmer's events, heats and lanes | Free, plus a $0.99 tip |
| SwimTopia Premium (team software) | Team management | About $150/yr per team |
| A yellow highlighter | Marking the program by hand | Free, takes 10–20 min |

**What this means:**
- Parents expect to pay about $2–7 a month or $8–25 a year for swim apps.
- Teams already pay around $150 a year for software.
- Meet Mobile's reviews complain about surprise auto-renewals, so make renewals obvious.

## 2. The value

**For a parent:** it saves 10–20 minutes of highlighting per meet, and they're less likely to miss an event. Each kid gets their own color, the program prints cleanly, and it works on a phone at the pool. A parent will pay about $3–5 a month.

**For a coach, the value is much bigger.** These are the three benefits Steve named:
1. **Save time.** Highlighting 30–150 swimmers per meet takes 30–60 minutes, and teams often have several coaches doing it.
2. **Don't miss races.**
3. **Highlight other swimmers of interest:** rivals, recruits, or the kids seeded next to your swimmers.

Coaches also get:
- **Colors by group.** Each coach on deck sees their own training or age group at a glance.
- **A "team only" version** of the program that drops everyone else, which works as a deck sheet.
- **Family sharing.** The coach uploads once and every family gets their kid's highlighted copy. This is the main growth channel: the coach is the buyer, and the parents come with the coach.

## 3. Recommended pricing

| Plan | Price to start with | What's included |
|---|---|---|
| Free | $0 | 1 program a month with every feature, multi-color included |
| Family | $4.99/mo or $24.99/yr | 8 programs a month, saved swimmers highlighted automatically on upload, unlimited colors |
| Team | about $119/yr (or $14.99/mo) per team | Up to 5 coaches, roster upload (CSV), colors by group, team-only programs, family share links, race timeline, turnaround warnings, re-seed alerts |
| Team Pro | about $249–299/yr | Everything in Team, plus split sheets, prelims → finals, cut times, results reports, projected scoring, season trends |

- **Families on a paying team get that team's meets free.** Coaches can pitch it as a perk, and clubs can fold the cost into team fees.
- **Annual costs about 5 months of monthly**, so year-round club families choose it. Summer-league families pay monthly for 2 months and cancel. That works like a season pass but stays a subscription.
- **No lifetime plan.** It goes against the subscription-only rule, and every program costs real AI money, so a lifetime buyer is an open-ended cost. Instead, offer **"Founding Family/Team: your annual price is locked for life"** to the first 100 signups.

### Cost per program comes first
- Opus 5.5 lists at $4 per million input tokens and $20 per million output.
- A 40–80 page program probably costs **$0.50–$1.50** to process. That's an estimate, so measure it on real PDFs.
- A Family user who hits the 8-program cap could cost more than $4.99.
- **Fix: save results by a fingerprint of the PDF.** Every parent at one meet uploads the same program, so after the first upload each extra one costs almost nothing.

## 4. App Store or web?

**Launch as a mobile-friendly web app (Lovable). Wrap it as a native app later.**
- **Web first:** no Apple review, no 15–30% cut, Stripe works as is, prices can change anytime for testing, and coaches mostly work on laptops.
- **Native later:** the real reason is the share sheet. A parent gets the PDF in email or the team app and taps Share → our app. iOS web apps can't receive shared files. The existing app can be wrapped (with Capacitor) once people are paying.
- **Apple rules:** as of mid-2026, Apple can't charge US commission when an app links out to web checkout (Epic v. Apple). That's still in court and could change.

## 5. Testing what people will pay

1. **Pricing survey (1–2 weeks).** Post it to swim-parent Facebook groups and our own team. Ask four questions: what price is too expensive, what's too cheap, what's expensive but you'd still consider, what's a bargain. Aim for 50+ parents and, separately, 15+ coaches.
2. **Real checkout split test.** Show each visitor one of three Family prices ($2.99, $4.99 or $6.99) with real Stripe checkout. Needs a few hundred visitors per price, so run it during the busy meet season.
3. **Coach pre-sale.** Offer 5–10 coaches a Founding Team plan at $99 a year, and pitch others at $149 and $249. A coach who actually pays tells us more than any survey.
4. **Timing.** Use the club short-course and high school seasons (now) for coach tests, and save the big parent test for summer league (May–June).

**Track:** free-to-paid conversion, programs per user per month, cost per program, and how many families each coach brings in.

## 6. The free offer

- **Free = 1 full-featured program a month.** Don't hold back multi-color: it's the "wow" moment.
- **Charge for frequency and convenience:** more meets per month, saved swimmers highlighted automatically, family sharing, and for coaches, rosters and groups.
- Swim families go to 2–4 meets a month in season, so they hit the limit naturally after one good experience.

## 7. Coach feature ideas

Split sheets and prelims → finals were Steve's ideas; the rest came out of the same brainstorm.

### Features that work from one program
1. **Split sheets**, formatted better than Meet Manager's.
2. **Race timeline for the team.** All the team's swims in race order, with estimated clock times from heat counts and typical heat lengths ("Event 14, Heat 3, about 10:42").
3. **Tight-turnaround warnings.** Flag back-to-back swims or a relay right after an individual event.
4. **Re-seed alerts.** When the host posts a new version of the program, compare it to the old one: "3 swimmers moved heats or lanes; 1 entry dropped."
5. **Cut times on the sheet.** Print next to each entry the cut that swimmer is chasing (JO, Sectionals, state…) and how far off they are.
6. **Splitting up who watches whom.** Assign swimmers or events to each coach, each with their own colors and their own sheet.
7. **Lists of other swimmers to watch.** Saved lists of rivals and recruits, highlighted in a separate color. College recruiters could become a separate paying group for this alone.

### Features that also need the results file
8. **Prelims → finals:**
   - split sheets seeded with prelims times
   - who made A, B or C finals
   - the scratch deadline countdown
   - suggested relay orders from prelims splits
9. **Post-meet report.** Time drops, best times, new cuts earned, split analysis (fade between the first and second half), and a one-page summary for each swimmer that the coach can send to families.
10. **Projected team score.** Score the psych sheet or program to forecast dual-meet or championship points, then see what changes when entries move.
11. **Progress across a season.** Each swimmer's trend across the meets the coach has uploaded. This is a reason to stay subscribed year-round.

### The groundwork underneath
Almost everything above needs one backend change. Right now extraction pulls out names and where they sit on the page. It also needs to record each entry's **event, heat, lane, seed time and team**, stored by meet. Checks on that data should flag contradictions, not gaps, because programs are often partial. Once that's in place, each feature is mostly new formatting on top of the same data.

## 8. Build plan

| Phase | Backend (Claude Code) | Frontend (Steve, in Lovable) |
|---|---|---|
| 0. Now | Measure cost per program on 5–10 real programs; save results by PDF fingerprint; add per-entry data (event, heat, lane, seed time, team) | — |
| 1. Family launch | Free and Family plans with caps, Stripe products, saved swimmer list | Pricing page, upgrade screen, saved-swimmer settings |
| 2. Team plan | Teams and coach seats, roster CSV import, group colors, team-only programs, family share links, race timeline, turnaround warnings | Team dashboard, roster upload, share flow |
| 3. Price testing | Random price assignment, tracking events | Survey, pricing page variants |
| 4. Team Pro | Split sheets, prelims → finals, re-seed alerts, cut times | Split sheet views and exports |
| 5. Native app | Accept files from the share sheet | Wrapped iOS/Android app in the stores |
| Later | Results import, post-meet reports, projected scoring, season trends | Report views |

## Sources
- [Meet Mobile on the App Store](https://apps.apple.com/us/app/meet-mobile-swim/id422154977)
- [SwimSwam: Meet Mobile starts charging for results](https://swimswam.com/meet-mobile-begin-charging-subscription-fees-meet-results/)
- [SwimminglyFan on the App Store](https://apps.apple.com/us/app/swimminglyfan/id1461138789)
- [Swimmingly pricing](https://swimmingly.app/pricing)
- [Heat Guardian on the App Store](https://apps.apple.com/app/id6782217203)
- [SwimTopia pricing (Capterra)](https://www.capterra.com/p/148278/SwimTopia/pricing/)
- [SwimTopia product tiers](https://help.swimtopia.com/hc/en-us/articles/4416069097883-SwimTopia-Product-Tiers)
- [Claude API pricing](https://claude.com/pricing)
- [TechCrunch: Apple/Epic Supreme Court appeal](https://techcrunch.com/2026/04/06/apple-epic-games-lawsuit-supreme-court-appeal-app-store-commission/)
- [The Next Web: Supreme Court denies Apple's stay](https://thenextweb.com/news/supreme-court-apple-epic-contempt-stay-denial)
