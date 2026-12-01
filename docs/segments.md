# Segments: definitions and effort archive (status 1 Dec 2026, efforts to 22 Nov)

Strava segments Pat tracks, with every effort found in his ride files. Sources: Pat's Strava values (6, 8, 22 and 28 Nov) for the segment data,
PR, effort count and leaderboard rank; places from the Strava segment pages; efforts rebuilt by `segments_tool.py` v1.6 from the Strava export of
30 Nov (strava_export_30_11.zip, 48 outdoor rides; virtual rides and indoor files typed Ride are skipped; no outdoor ride since 22 Nov, so the
rerun on 30 Nov changed nothing). Rerun the tool on each new export.
35 attempted segments (158 efforts, 53 tracked); 15 ridden without a real effort yet (60 efforts, counted only); every found count equals
Strava's. 61 segments on the to-do list: 55 near (home area, Ville, Vorgebirge, Bonn region) and 6 far away (Rureifel, Ahr valley).

## How to read this
- Tracking [Pat 7 Nov, 22 Nov; v1.5]: an effort with power is tracked when its elapsed-based power (standing time counts as 0 W) is at least
  80% of the PR effort's power, at least 70% of his ability at that duration (the capability curve below) and at least 90% of FTP (167 W at
  175 W), so easy passes and long Z2 stretches drop out even when they are the PR. Efforts without power (August) count by time: at most 1.25 x
  (climbs, grade >= 3%) or 1.08 x (elsewhere) the time of the fastest tracked powered effort; if the segment has powered efforts but none is
  tracked, only no-power efforts faster than all of them; with no powered effort at all, against the PR time. Segments marked counted-only
  (Erdbeer-Radweg [Pat]) keep their count but list nothing. Counts always include every effort, so they match Strava.
- Listing [Pat 22 Nov]: at most 10 tracked efforts per segment (the fastest 8 and the slowest 2); the rest is summarised under the table.
- Ability (capability curve, 2026-12-01; max of his outdoor and indoor Stages bests): 5 s 686 W, 15 s 527 W, 30 s 449 W, 1 min 345 W, 2 min 279 W,
  3 min 259 W, 5 min 248 W, 8 min 237 W, 10 min 232 W, 15 min 217 W, 20 min 215 W, 30 min 192 W, 45 min 175 W, 60 min 175 W (15 / 20 / 30 min raised on 1 Dec from the 20-min test, tracking FTP 185 W: only Long and windy road's % of ability changed, 94% -> 84%; 8 / 10 / 15 min
  raised on 28 Nov from the 26 Nov indoor 10-min all-out; no tracked effort changed). 'Best vs ability' and
  '% of ability' = elapsed-based power / this curve at the effort's duration; update the curve with new bests (`segments.json` 'capability').
- Time is elapsed (as Strava). W and cadence are averaged over the recorded samples, which equals Strava's segment values when the effort
  has no auto-paused stop; with a stop Strava counts it as 0 W (the Notes column shows the elapsed-based value). '% of PR W' uses the
  elapsed-based power. W/kg at 56 kg [Pat 12 Nov, measured; about 56 kg on average to 22 Nov]. HR from the Polar H9.
- HR is blanked where it is unusable: 17 Oct [Pat: 'HR data inaccurate and not usable']; 10 Sep min 13-58 (strap gaps and dropouts);
  5 Sep min 20-36 (75-130 bpm at about 180 W); 29 Sep min 54-58 (doubtful). 'HR?' = artefact by `segments_tool.hr_flag`: 30 s+ at 200 W+
  with HR at the end below 145 or falling, a 2-min+ effort at 200 W+ averaging below 140, or 2 min+ at 150 W+ ending below 135; 'HR partial'
  = HR on less than 80% of the effort. Average HR alone is not used: HR lags 30-90 s, so genuine 45-s efforts often average 128-142 bpm.
- Power is on the Stages scale (left-only crank meter). [mine] Physics check of 8 outdoor climbs (6 Nov, 68 kg system): the Stages reads
  about 0-5% below the physics estimate (meter / physics energy median about 0.95). The KICKR comparison (indoor only) is in coach_notes.md
  section 3. Comparisons between outdoor efforts are unaffected.
- Validation [Strava vs tool]: 27 Sep, 9 efforts: time within 0-3 s, power within about 1 W, HR within 0.3 bpm; all PR times rebuild within
  1-3 s (RM Phanta go: the tool's fastest is 2:19 on 27 Sep, Strava's PR 2:20 on 19 Aug). 21/22 Nov against the connector's efforts:
  Erp-Friesheim 303 s / 156 W / HR 149 vs 303 s / 156.3 W / 148.6; Metternich Climb 94 s / 236 W vs 94 s / 235.5 W; Swister Turm runter
  100 vs 100 s; Sprint von A553 zur A61 298 vs 299 s; Kurfürsten Sprint lang 108 vs 108 s; RM Phanta go 202 vs 201 s. One difference:
  Ortsschildsprint Brühl City on 22 Nov is 2:20 in the file with a 60 s auto-paused stop, 1:18 on Strava (Strava leaves that paused minute out).
- Römersprint on 21 Nov: ridden in reverse (the segment's end at ride km 57.9, its start at km 58.6), so no effort; Pat saw it missing on Strava.
- Elevations: absolute segment elevations on Strava can be offset (Kurfürsten Sprint 6-14 m, Fischenich Berg 21-72 m vs Edge 75-125 m,
  Climb zur Jugendakademie -7 to 43 m, Sprint von A553 zur A61 32-42 m); the differences agree with the Edge within about 3 m. For the to-do
  list the check is internal: grade x length matches the elevation difference within 1-3 m for every entry; Cäcilienhöhe, Venusberg "Die Mauer"
  and Wand von Merten show gain 0 on Strava (data glitches; their differences are consistent). [Pat 22 Nov] Grades of the segments in this area
  are often sketchy (Strava's grade is an average over the segment).
- Pat marked as not all out: the PRs on Mühlenbach Climb and Ab auf den Müll!, Liblarer->Bleibtreu See (mostly easy drive-throughs) and every
  segment added on 22 Nov (none of those PRs were all out).
- Rank [Pat 28 Nov; he updates it weekly around the Monday refresh]: his placement on the Strava leaderboard (his best effort) / the number of
  athletes on it; Top % = rank / athletes (10 of 100 = 10%; one decimal below 10%). To-do segments show the athlete count only. The values
  are kept as a dated list in `segments.json` ('ranks'), so progress can be followed; the tables show the newest. Field size matters: a top
  20% on a 31-athlete segment says less than on a 5000-athlete one, and flat segments depend on wind, drafting and e-bikes.
- Ridden, no real effort yet [Pat 28 Nov]: segments with efforts, none near his ability (mostly August-September rides). They are not in the
  attempted list, but every effort is counted (found count = Strava's) and none is tracked (`"track": false`, status 'ridden'); after a real
  effort a segment moves to the attempted list.
- Far away [mine; Pat 28 Nov asked for the grouping]: to-do segments more than about 30 km in a straight line from home (Heimbach and
  Nideggen in the Rureifel about 35-40 km, Ahrbrück in the Ahr valley about 40 km; approximate town distances [mine]): only reachable on
  rides of about 80-100 km or more. The Bonn region (Bad Godesberg, Wachtberg, Bonn about 15-26 km, Königswinter about 28 km) stays in the
  main to-do list; attempted and ridden segments stay in their lists wherever they are.

## Attempted segments
| ID | Segment | Place | km | Gain m | Grade % | Strava PR | Efforts | Tracked | Best tracked W | Best vs ability | Rank / athletes | Top % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [23234747](https://www.strava.com/segments/23234747) | Mount Phantasialand | Brühl | 1.56 | 55 | 3.5 | 3:41 (27.09.) | 6 | 4 | 248 | 97% | 173 / 4212 | 4.1% |
| [38595955](https://www.strava.com/segments/38595955) | VochemBerg III | Brühl | 0.56 | 27 | 4.9 | 1:25 (27.09.) | 1 | 1 | 277 | 89% | 9 / 202 | 4.5% |
| [41002017](https://www.strava.com/segments/41002017) | Raus aus der Stadt | Brühl | 1.16 | 2 | -0.4 | 1:55 (27.09.) | 7 | 1 | 246 | 87% | 26 / 3293 | 0.8% |
| [13203814](https://www.strava.com/segments/13203814) | Theodor-Heuss Downforce | Brühl | 1.27 | 0 | -2.4 | 1:43 (27.09.) | 19 | 3 | 255 | 87% | 555 / 4338 | 13% |
| [30701495](https://www.strava.com/segments/30701495) | Fischenich Ahoi | Hürth | 1.58 | 61 | 3.5 | 4:42 (11.08.) | 1 | 1 | - | - | 6 / 31 | 19% |
| [14456798](https://www.strava.com/segments/14456798) | Kurfürsten Sprint | Brühl | 0.48 | 0 | -1.3 | 0:43 (27.09.) | 4 | 2 | 305 | 77% | 26 / 1579 | 1.6% |
| [6678444](https://www.strava.com/segments/6678444) | Flammgasse Climb | Bornheim | 0.57 | 57 | 9.8 | 2:16 (27.09.) | 2 | 1 | 270 | 99% | 25 / 239 | 10% |
| [42273304](https://www.strava.com/segments/42273304) | Kierberger Sprint | Brühl | 0.74 | 4 | -0.2 | 1:09 (27.09.) | 13 | 4 | 301 | 91% | 1 (tied) / 473 | 0.2% |
| [27969520](https://www.strava.com/segments/27969520) | Mühlenbach Climb | Brühl | 0.77 | 33 | 4.2 | 2:27 (17.10.) | 3 | 2 | 192 | 71% | 26 / 78 | 33% |
| [8001608](https://www.strava.com/segments/8001608) | Die UtkDoe Challenge | Kerpen | 0.94 | 0 | -0.9 | 1:16 (08.10.) | 9 | 4 | 283 | 88% | 102 / 2371 | 4.3% |
| [10822662](https://www.strava.com/segments/10822662) | Ab auf den Müll! | Erftstadt | 1.79 | 2 | -0.5 | 3:16 (22.09.) | 13 | 5 | 211 | 82% | 2237 / 4929 | 45% |
| [17867626](https://www.strava.com/segments/17867626) | Long and windy road - Formtest | Erftstadt | 7.87 | 39 | 0.5 | 15:55 (01.11.) | 2 | 1 | 182 | 84% | 702 / 1238 | 57% |
| [13164514](https://www.strava.com/segments/13164514) | Otto-Wels-Sprint | Brühl | 1.70 | 6 | -0.6 | 3:12 (07.08.) | 4 | 2 | 207 | 80% | 920 / 2135 | 43% |
| [8327378](https://www.strava.com/segments/8327378) | Liblarer->Bleibtreu See | Erftstadt | 1.90 | 17 | 0.9 | 3:53 (02.10.) | 17 | 5 | 202 | 80% | 1749 / 7343 | 24% |
| [21410880](https://www.strava.com/segments/21410880) | Fischenich Berg Gleise -> Ampel | Hürth | 0.85 | 42 | 4.9 | 2:23 (17.10.) | 2 | 2 | 261 | 97% | 198 / 1703 | 12% |
| [979311](https://www.strava.com/segments/979311) | Fischenich Berg | Hürth | 1.05 | 51 | 4.9 | 2:55 (17.10.) | 2 | 2 | 257 | 98% | 162 / 1465 | 11% |
| [13395002](https://www.strava.com/segments/13395002) | Such dir ein schnelles Hinterrad! | Kerpen | 0.90 | 0 | -2.8 | 1:18 (30.10.) | 3 | 0 | - | - | 8200 / 12615 | 65% |
| [7228295](https://www.strava.com/segments/7228295) | Erp-Friesheim | Erftstadt | 2.52 | 2 | -0.1 | 5:03 (21.11.) | 3 | 0 | - | - | 2488 / 3668 | 68% |
| [27440949](https://www.strava.com/segments/27440949) | L33 ost | Erftstadt | 2.47 | 3 | -0.1 | 4:31 (20.09.) | 3 | 0 | - | - | 808 / 2190 | 37% |
| [17985090](https://www.strava.com/segments/17985090) | Knallgas runter | Bornheim | 0.81 | 0 | -7.2 | 1:02 (21.11.) | 2 | 0 | - | - | 4301 / 7576 | 57% |
| [18357516](https://www.strava.com/segments/18357516) | Römersprint | Brühl | 0.62 | 0 | -0.3 | 1:08 (10.09.) | 9 | 0 | - | - | 527 / 3466 | 15% |
| [28467890](https://www.strava.com/segments/28467890) | Metternich Climb | Weilerswist | 0.35 | 29 | 8.2 | 1:34 (22.11.) | 1 | 1 | 236 | 78% | 980 / 1883 | 52% |
| [3171185](https://www.strava.com/segments/3171185) | Mur von Metternich | Weilerswist | 0.60 | 27 | 4.5 | 2:22 (22.11.) | 1 | 1 | 191 | 71% | 1003 / 1794 | 56% |
| [32958179](https://www.strava.com/segments/32958179) | Nörvenich 6k TT | Nörvenich | 6.13 | 2 | -0.4 | 13:14 (22.11.) | 1 | 0 | - | - | 962 / 1045 | 92% |
| [4462552](https://www.strava.com/segments/4462552) | Nörvenich 5km TT | Nörvenich | 4.92 | 2 | -0.4 | 10:56 (22.11.) | 1 | 0 | - | - | 1605 / 1677 | 96% |
| [10165958](https://www.strava.com/segments/10165958) | Swister Turm runter | Weilerswist | 0.98 | 3 | -4.0 | 1:24 (29.09.) | 2 | 0 | - | - | 1235 / 4593 | 27% |
| [14573652](https://www.strava.com/segments/14573652) | Sprint von A553 zur A61 | Erftstadt | 0.98 | 10 | 1.0 | 2:09 (20.09.) | 3 | 0 | - | - | 2678 / 3938 | 68% |
| [7715142](https://www.strava.com/segments/7715142) | Zum Swister Turm | Weilerswist | 0.47 | 23 | 5.0 | 1:27 (08.09.) | 5 | 3 | 228 | 74% | 1031 / 5975 | 17% |
| [41393364](https://www.strava.com/segments/41393364) | Ortsschildsprint Brühl City | Brühl | 0.50 | 0 | -0.3 | 1:01 (27.09.) | 2 | 0 | - | - | 1164 / 3307 | 35% |
| [17478206](https://www.strava.com/segments/17478206) | Mit Schwung in die Stadt | Brühl | 0.48 | 2 | -2.1 | 0:43 (30.08.) | 4 | 0 | - | - | 589 / 3195 | 18% |
| [17971906](https://www.strava.com/segments/17971906) | RM Phanta go | Brühl | 0.92 | 42 | 4.5 | 2:20 (19.08.) | 6 | 5 | 255 | 94% | 142 / 4327 | 3.3% |
| [31536033](https://www.strava.com/segments/31536033) | Kurfürsten Sprint lang | Brühl | 0.82 | 0 | -0.7 | 1:23 (12.08.) | 4 | 1 | - | - | 89 / 1432 | 6.2% |
| [40613488](https://www.strava.com/segments/40613488) | Eisenwerk Brühl | Brühl | 0.55 | 0 | 0.0 | 1:07 (17.08.) | 1 | 1 | - | - | 611 / 1777 | 34% |
| [9963429](https://www.strava.com/segments/9963429) | Erdbeer-Radweg | Erftstadt | 1.13 | 0 | 0.0 | 6:14 (22.11.) | 1 | 0 | - | - | 2908 / 2923 | 99% |
| [35140485](https://www.strava.com/segments/35140485) | No10 revers | Brühl | 0.63 | 0 | 0.0 | 1:15 (22.11.) | 1 | 1 | 264 | 81% | 3 / 97 | 3.1% |

## Ridden, no real effort yet (counted, not tracked; Pat's Strava values of 28-29 Nov, geometry from the PR ride)
| ID | Segment | Place | km | Gain m | Grade % | Elev. diff m | Strava PR | W | Cad | HR avg/max | Efforts | Rank / athletes | Top % | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [33705029](https://www.strava.com/segments/33705029) | Col de Berrenrath | Hürth | 0.64 | 28 | 4.4 | 28 | 1:55 (24.09.) | 210 | 83 | 168/173 | 1 | 5801 / 11585 | 50% |  |
| [4165363](https://www.strava.com/segments/4165363) | Bonnstraße Climb | Brühl | 0.78 | 0 | 0.1 | 1 | 1:28 (12.09.) | 192 | 78 | 169/177 | 5 | 338 / 2616 | 13% | misleading title: flat (Pat) |
| [8749238](https://www.strava.com/segments/8749238) | Liblarer Strasse | Brühl | 1.05 | 57 | 5.4 | 57 | 4:28 (10.09.) | 165 | 67 | 156/179 | 1 | 186 / 367 | 51% | 15 s stopped inside the PR effort |
| [30664183](https://www.strava.com/segments/30664183) | Vochemer Climber | Hürth | 0.32 | 23 | 6.3 | 23 | 1:02 (11.08.) | - | - | -/- | 2 | 49 / 389 | 13% | no power or HR on the PR ride yet (Pat) |
| [18071374](https://www.strava.com/segments/18071374) | Up to Hürthpark | Hürth | 0.38 | 18 | 4.7 | 18 | 1:56 (23.09.) | 125 | 53 | 146/170 | 1 | 2509 / 2957 | 85% | the 53 rpm (Pat: 'holy cadence') is Strava's elapsed-based average with a 21 s stop inside (pedalling cadence about 75); a 94 s pass on 11 Aug is not counted by Strava |
| [39623311](https://www.strava.com/segments/39623311) | neben der 18 bis nach Istanbul | Hürth | 1.61 | 8 | 0.5 | 8 | 3:03 (11.08.) | - | - | -/- | 5 | 59 / 664 | 8.9% | no power or HR on the PR ride yet (Pat); top-3 title (Pat) |
| [14456885](https://www.strava.com/segments/14456885) | Sprint Fischenisch-Brühl | Hürth | 0.55 | 0 | 0.0 | 0 | 1:01 (11.08.) | - | - | -/- | 6 | 1107 / 5962 | 19% | no power or HR on the PR ride yet (Pat); Strava elevation 14 m is an offset (the area is about 60-70 m), some ups and downs may cancel out (Pat) |
| [9740506](https://www.strava.com/segments/9740506) | Zur Brauerei entlang der Gleise | Brühl | 0.94 | 0 | -0.2 | 3 | 1:50 (09.08.) | - | - | -/- | 9 | 994 / 5852 | 17% | no power or HR on the PR ride yet (Pat); Strava low/high 1-4 m is wrong (offset), the 3 m difference fits |
| [4646637](https://www.strava.com/segments/4646637) | Brühl Heide - Bergstraße, Villestraße | Brühl | 0.55 | 36 | 4.3 | 24 | 1:21 (30.08.) | 269 | 83 | -/- | 6 | 46 / 710 | 6.5% | no HR on the PR ride (before 1 Sep); gain 36 m > difference 24 m: includes dips |
| [24665894](https://www.strava.com/segments/24665894) | Kreiselabenteuer | Brühl | 1.12 | 5 | 0.2 | 3 | 2:21 (30.08.) | 163 | 83 | -/- | 5 | 664 / 1693 | 39% | no HR on the PR ride; elevation shaky but may be right (Pat) |
| [15143862](https://www.strava.com/segments/15143862) | Vochem Anstieg Renault-Nissan-Str | Brühl | 0.43 | 4 | 0.9 | 4 | 1:02 (30.08.) | 165 | 83 | -/- | 8 | 832 / 1440 | 58% | no HR on the PR ride |
| [33751405](https://www.strava.com/segments/33751405) | L264 Full run to Kreisel | Frechen | 4.78 | 9 | -0.7 | 37 | 11:01 (31.08.) | 144 | 73 | -/- | 1 | 2133 / 2812 | 76% | no HR on the PR ride; 65 s stopped inside the PR effort (Strava's 144 W / 73 rpm are elapsed-based) |
| [5737299](https://www.strava.com/segments/5737299) | Seestrasse | Erftstadt | 1.23 | 2 | -1.1 | 16 | 2:09 (05.09.) | 175 | 77 | 125/132 | 7 | 4061 / 9470 | 43% | PR HR 125 / 132 at 175 W is low: the 5 Sep strap problems (min 20-36) |
| [19133857](https://www.strava.com/segments/19133857) | Am Eisenwerk vorbei | Brühl | 0.76 | 5 | 0.1 | 4 | 1:47 (01.09.) | 126 | 81 | 163/179 | 2 | 2324 / 3519 | 66% | HR 163 / 179 at 126 W is high (Pat: 'holy heart rate'; first day with the strap) |
| [4712252](https://www.strava.com/segments/4712252) | Wand von Merten | Bornheim | 0.73 | 0 (?) | 7.4 | 55 | 3:04 (20.08.) | - | - | -/- | 1 | 262 / 1059 | 25% | Strava gain shows 0 (Pat: '0 (?)'); [mine, tentative] probably Sommersberg from Merten (climbfinder: 0.9 km, 7.4% avg, top 155 m, steepest 100 m 14.1%); ridden once on 20 Aug, not nearly all out [Pat 29 Nov] |

## Not attempted yet: home area, Ville, Vorgebirge and Bonn region
Athletes column: the leaderboard size (28 Nov) [Pat; the seven rows from Pehler Hülle Climb to Brückensprint "SE neu" completed on 29 Nov].
| ID | Segment | Place | km | Gain m | Grade % | Elev. diff m | Cat | Athletes | Note |
|---|---|---|---|---|---|---|---|---|---|
| [20763365](https://www.strava.com/segments/20763365) | Von Brühl nach Hürth | Brühl | 5.94 | 34 | 0.1 | 12 | - | 633 | min/max elevation implausible (Pat) |
| [12834459](https://www.strava.com/segments/12834459) | Bergstraße vollständig | Bonn | 0.82 | 95 | 11.6 | 95 | 4 | 640 |  |
| [26322407](https://www.strava.com/segments/26322407) | Buschgasse Brühl Road | Brühl | 0.56 | 35 | 6.2 | 35 | - | 153 |  |
| [8704202](https://www.strava.com/segments/8704202) | Vochem | Brühl | 1.44 | 50 | 3.0 | 43 | - | 61 | the relevant Vochem segment (Pat 8 Nov; replaces Vochem Climb 9213838) |
| [13840678](https://www.strava.com/segments/13840678) | Climb zur Jugendakademie | Bornheim | 0.56 | 49 | 8.7 | 49 | - | 202 | Strava low/high elevation offset (negative low) |
| [9512280](https://www.strava.com/segments/9512280) | Quellenstraße | Bad Godesberg | 0.34 | 30 | 8.7 | 30 | - | 666 |  |
| [2112959](https://www.strava.com/segments/2112959) | Cäcilienhöhe | Bad Godesberg | 1.63 | 0 (?) | 6.5 | 106 | 4 | 272 | Strava shows gain 0 (data glitch); grade x length = 106 m matches the elevation difference |
| [10985999](https://www.strava.com/segments/10985999) | Kirchberg Climb | Bad Godesberg | 0.54 | 64 | 11.6 | 64 | - | 104 |  |
| [752100](https://www.strava.com/segments/752100) | Drachenfelsstraße 47 Climb | Königswinter | 2.28 | 168 | 7.3 | 168 | 3 | 4582 |  |
| [1557793](https://www.strava.com/segments/1557793) | Am Heidchen 28 Climb | Königswinter | 1.09 | 108 | 9.9 | 108 | 4 | 3159 |  |
| [9587957](https://www.strava.com/segments/9587957) | Königswinter Bhf. -> Petersberg | Königswinter | 3.72 | 297 | 7.0 | 259 | 3 | 3120 | gain 297 m > difference 259 m: includes dips |
| [752098](https://www.strava.com/segments/752098) | Petersberg 1 Climb | Königswinter | 2.10 | 178 | 8.7 | 178 | 3 | 6158 | verified segment (Strava) |
| [15304012](https://www.strava.com/segments/15304012) | Pech nach Gimmersdorf, Grüner Weg | Wachtberg | 1.86 | 70 | 3.7 | 70 | - | 1351 | the Strava name carries a "⇘" arrow: check the direction |
| [2212734](https://www.strava.com/segments/2212734) | Hummerichsweg Climb | Bad Godesberg | 1.23 | 89 | 6.9 | 84 | 4 | 1038 |  |
| [793241](https://www.strava.com/segments/793241) | Annaberger Hof Climb | Bad Godesberg | 1.49 | 103 | 6.9 | 103 | 4 | 2787 |  |
| [7880047](https://www.strava.com/segments/7880047) | Rankenberg Auffahrt | Bornheim | 1.51 | 79 | 5.1 | 78 | - | 1035 |  |
| [27994416](https://www.strava.com/segments/27994416) | Kardorfer Junggesellenfest | Bornheim | 1.18 | 77 | 6.5 | 77 | - | 12 |  |
| [1062584](https://www.strava.com/segments/1062584) | Jennerstraße Climb | Bornheim | 0.54 | 54 | 9.6 | 54 | - | 2126 |  |
| [1778331](https://www.strava.com/segments/1778331) | Stationsweg Kreuzberg | Bonn | 0.44 | 60 | 13.5 | 60 | - | 469 |  |
| [11772652](https://www.strava.com/segments/11772652) | Lengsdorf Climb | Hardtberg (Bonn) | 0.39 | 35 | 9.0 | 35 | - | 150 |  |
| [2145413](https://www.strava.com/segments/2145413) | Venusberg "Die Mauer" | Bonn | 0.61 | 0 (?) | 13.8 | 85 | 4 | 389 | Strava shows gain 0 (data glitch); grade x length = 84 m matches the difference |
| [2341690](https://www.strava.com/segments/2341690) | Wallfahrtsweg | Bonn | 0.85 | 82 | 9.6 | 82 | 4 | 367 |  |
| [861775](https://www.strava.com/segments/861775) | Rampe nach Hemmerich | Bornheim | 1.28 | 75 | 5.8 | 75 | - | 4924 | [mine, tentative] probably the Kardorf -> Burg Hemmerich road (quäldich 'Burg Hemmerich' NE ascent from Kardorf: top about 158 m, up to 10% from about 700 m and 12-13% in the village) |
| [18864527](https://www.strava.com/segments/18864527) | last 13% | Bornheim | 0.32 | 16 | 5.0 | 16 | - | 5173 | Strava grade 5% inaccurate (Pat); grade x length matches the 16 m difference, so the name probably refers to a short steepest part [mine] |
| [34919991](https://www.strava.com/segments/34919991) | Das Beste kommt meistens zum Schluss | Bornheim | 0.54 | 50 | 9.2 | 50 | - | 25 |  |
| [12240283](https://www.strava.com/segments/12240283) | Pehler Hülle Climb | Brühl | 0.29 | 17 | 5.8 | 17 | - | 399 |  |
| [12327935](https://www.strava.com/segments/12327935) | Badorfer Rampe | Brühl | 0.23 | 12 | 5.0 | 12 | - | 288 |  |
| [12240330](https://www.strava.com/segments/12240330) | Steingasse > Kirche Climb | Brühl | 0.76 | 36 | 4.6 | 36 | - | 168 |  |
| [26852206](https://www.strava.com/segments/26852206) | Auf der Höhe der Zeit | Brühl | 0.93 | 44 | 4.7 | 44 | - | 114 |  |
| [30876139](https://www.strava.com/segments/30876139) | Eckdorfer Rampe | Brühl | 0.76 | 28 | 3.5 | 28 | - | 276 |  |
| [42273230](https://www.strava.com/segments/42273230) | Rund um Schwadorf | Brühl | 1.32 | 4 | 0.0 | 5 | - | 44 |  |
| [30717355](https://www.strava.com/segments/30717355) | Brückensprint "SE neu" | Brühl | 0.31 | 6 | 2.4 | 8 | - | 432 |  |
| [39665688](https://www.strava.com/segments/39665688) | Quinny's Bergsprint | Brühl | 0.51 | 9 | 1.5 | 9 | - | 327 |  |
| [35060694](https://www.strava.com/segments/35060694) | Weiherhofsprint | Brühl | 0.97 | 0 | -0.1 | 2 | - | 859 |  |
| [35610832](https://www.strava.com/segments/35610832) | Rund ums Pumpenhaus | Brühl | 1.87 | 2 | -0.1 | 4 | - | 5 |  |
| [27204940](https://www.strava.com/segments/27204940) | Schussgasse komplett | Bornheim | 1.40 | 114 | 7.9 | 111 | 4 | 33 |  |
| [24901094](https://www.strava.com/segments/24901094) | Roisdorfer Wand | Bornheim | 0.36 | 19 | 4.8 | 19 | - | 28 |  |
| [24533405](https://www.strava.com/segments/24533405) | Hühnerbuschweg | Alfter | 0.35 | 32 | 9.0 | 32 | - | 1215 |  |
| [4501591](https://www.strava.com/segments/4501591) | Kamelberg | Bornheim | 0.39 | 34 | 8.6 | 34 | - | 920 |  |
| [10059923](https://www.strava.com/segments/10059923) | Rodderweg -> Liblarer Str. | Brühl | 0.24 | 12 | 4.4 | 12 | - | 899 |  |
| [35010329](https://www.strava.com/segments/35010329) | DER ALTE WEG | Hürth | 0.72 | 31 | 4.0 | 31 | - | 113 |  |
| [31351728](https://www.strava.com/segments/31351728) | Col de Fischenich | Hürth | 1.07 | 45 | 4.2 | 45 | - | 673 |  |
| [32092192](https://www.strava.com/segments/32092192) | Fischenich Bf to Zur Krone | Hürth | 0.85 | 36 | 4.2 | 36 | - | 54 |  |
| [2977711](https://www.strava.com/segments/2977711) | Rampe Kendenich | Hürth | 1.49 | 57 | 3.7 | 57 | - | 819 |  |
| [14725370](https://www.strava.com/segments/14725370) | Am Haus Broich Climb | Frechen | 0.31 | 19 | 6.0 | 19 | - | 163 |  |
| [3712262](https://www.strava.com/segments/3712262) | Lindwenbuschweg Rampe | Frechen | 0.31 | 0 (?) | 4.9 | 15 | - | 1883 | the street is Lindenbuschweg (Pat); Strava gain 0 (glitch; grade x length about 15 m matches the difference) |
| [12527051](https://www.strava.com/segments/12527051) | Schallmauer | Frechen | 0.40 | 0 (?) | 5.3 | 22 | - | 132 | Strava gain 0 (glitch; grade x length about 21 m matches the difference) |
| [19537773](https://www.strava.com/segments/19537773) | Villering | Hürth | 0.33 | 15 | 4.3 | 15 | - | 41 |  |
| [21000176](https://www.strava.com/segments/21000176) | Barbara will rauf zum Sportplatz | Hürth | 0.42 | 15 | 3.6 | 15 | - | 158 |  |
| [32387920](https://www.strava.com/segments/32387920) | Hoch zum See | Hürth | 0.51 | 19 | 3.6 | 19 | - | 553 |  |
| [9852066](https://www.strava.com/segments/9852066) | Schizo Hill - Anstieg Otto Maigler See | Hürth | 0.48 | 19 | 3.9 | 19 | - | 4605 |  |
| [12109528](https://www.strava.com/segments/12109528) | Brunnenrampe | Hürth | 0.22 | 12 | 5.5 | 12 | - | 1302 |  |
| [11791085](https://www.strava.com/segments/11791085) | Stumbshoframpe | Hürth | 0.32 | 12 | 3.8 | 12 | - | 556 |  |
| [35779189](https://www.strava.com/segments/35779189) | den Burgpark hoch... | Hürth | 0.81 | 8 | 1.0 | 8 | - | 120 |  |
| [39345403](https://www.strava.com/segments/39345403) | Col de RWÉ | Hürth | 0.77 | 32 | 4.1 | 32 | - | 721 |  |

## Far away (more than about 30 km from home: Rureifel and Ahr valley)
| ID | Segment | Place | km | Gain m | Grade % | Elev. diff m | Cat | Athletes | Note |
|---|---|---|---|---|---|---|---|---|---|
| [14357385](https://www.strava.com/segments/14357385) | UP to the clouds | Ahrbrück | 9.65 | 382 | 3.8 | 370 | 2 | 31 | Pat: "ultimate challenge"; a long-ride target; Ahr valley, about 40 km from home |
| [15188203](https://www.strava.com/segments/15188203) | Grillhütte Scheidbaum Climb | Heimbach | 2.22 | 172 | 7.7 | 172 | 3 | 398 | Rureifel, about 37 km from home |
| [761761](https://www.strava.com/segments/761761) | L15 Climb | Heimbach | 4.02 | 213 | 5.2 | 211 | 3 | 8946 | Rureifel, about 37 km from home |
| [19078605](https://www.strava.com/segments/19078605) | Kermeter direttissima | Heimbach | 5.94 | 308 | 4.9 | 293 | 3 | 509 | Rureifel (Kermeter), about 37 km from home; gain 308 m > difference 293 m: includes dips |
| [5318413](https://www.strava.com/segments/5318413) | schmidt ganz und gar | Nideggen | 6.58 | 267 | 4.0 | 266 | 3 | 4167 | Rureifel (up to Schmidt), about 35-40 km from home |
| [9951865](https://www.strava.com/segments/9951865) | Weidenauerberg climb | Heimbach | 0.63 | 71 | 10.6 | 68 | - | 6086 | Rureifel, about 37 km from home |

## Effort archive (tracked efforts, newest first)
### Mount Phantasialand (23234747), 1.56 km, 55 m, 3.5 %
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-27 15:49 | 3:41 | 1 | 25.6 | 248 | 4.43 | 100 | 97% | 88 | 182/189 |  |
| 2026-08-29 19:30 | 4:03 | 3 | 23.2 | 219 | 3.91 | 88 | 86% | 87 | -/- |  |
| 2026-08-19 15:44 | 3:45 | 2 | 25.1 | - | - | - | - | - | -/- |  |
| 2026-08-09 19:29 | 4:10 | 4 | 22.6 | - | - | - | - | - | -/- |  |
2 more effort(s) below the tracking threshold not listed.

### VochemBerg III (38595955), 0.56 km, 27 m, 4.9 %
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-27 16:41 | 1:25 | 1 | 23.6 | 277 | 4.94 | 100 | 89% | 84 | 178/187 |  |

### Raus aus der Stadt (41002017), 1.16 km, 2 m, -0.4 %
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-27 18:10 | 1:55 | 1 | 36.5 | 246 | 4.40 | 100 | 87% | 91 | 174/182 |  |
6 more effort(s) below the tracking threshold not listed.

### Theodor-Heuss Downforce (13203814), 1.27 km, 0 m, -2.4 %
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-27 17:48 | 1:43 | 1 | 44.5 | 255 | 4.56 | 100 | 87% | 96 | 179/184 |  |
| 2026-09-22 17:14 | 1:48 | 3 | 42.1 | 229 | 4.09 | 90 | 79% | 93 | 175/180 | stop 18s |
| 2026-08-30 18:54 | 1:46 | 2 | 43.3 | 209 | 3.72 | 82 | 72% | 100 | -/- |  |
16 more effort(s) below the tracking threshold not listed.

### Fischenich Ahoi (30701495), 1.58 km, 61 m, 3.5 % - no power or HR yet
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-08-11 17:44 | 4:42 | 1 | 19.8 | - | - | - | - | - | -/- |  |

### Kurfürsten Sprint (14456798), 0.48 km, 0 m, -1.3 % - segment min/max elevation implausible (Pat)
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-27 17:07 | 0:43 | 1 | 40.5 | 305 | 5.45 | 100 | 77% | 96 | 169/177 |  |
| 2026-08-12 12:55 | 0:44 | 2 | 40.0 | - | - | - | - | - | -/- |  |
2 more effort(s) below the tracking threshold not listed.

### Flammgasse Climb (6678444), 0.57 km, 57 m, 9.8 %
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-27 16:04 | 2:16 | 1 | 14.9 | 270 | 4.82 | 100 | 99% | 79 | 184/189 |  |
1 more effort(s) below the tracking threshold not listed.

### Kierberger Sprint (42273304), 0.74 km, 4 m, -0.2 %
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-17 18:24 | 1:14 | 3 | 36.1 | 277 | 4.95 | 102 | 85% | 98 | -/- | HR data inaccurate and not usable (Pat: 17 Oct, derailleur failure ride) |
| 2026-10-02 16:28 | 1:22 | 5 | 32.9 | 236 | 4.22 | 87 | 75% | 84 | 171/182 |  |
| 2026-09-29 19:28 | 1:10 | 2 | 38.4 | 301 | 5.38 | 111 | 91% | 95 | 178/191 |  |
| 2026-09-27 18:48 | 1:09 | 1 | 38.9 | 270 | 4.83 | 100 | 81% | 93 | 173/180 |  |
9 more effort(s) below the tracking threshold not listed.

### Mühlenbach Climb (27969520), 0.77 km, 33 m, 4.2 % - not nearly all out (Pat)
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-17 17:43 | 2:27 | 1 | 19.0 | 192 | 3.42 | 100 | 71% | 83 | -/- | HR data inaccurate and not usable (Pat: 17 Oct, derailleur failure ride) |
| 2026-08-07 16:18 | 2:35 | 2 | 18.0 | - | - | - | - | - | -/- |  |
1 more effort(s) below the tracking threshold not listed.

### Die UtkDoe Challenge (8001608), 0.94 km, 0 m, -0.9 %
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-08 18:04 | 1:16 | 1 | 44.2 | 283 | 5.05 | 100 | 88% | 94 | 175/182 |  |
| 2026-10-08 17:49 | 1:18 | 2 | 43.0 | 253 | 4.52 | 90 | 80% | 93 | 155/178 |  |
| 2026-09-30 18:15 | 1:25 | 3 | 39.2 | 253 | 4.51 | 89 | 81% | 93 | 179/185 |  |
| 2026-09-15 16:31 | 1:34 | 5 | 35.9 | 231 | 4.12 | 82 | 76% | 87 | 173/181 |  |
5 more effort(s) below the tracking threshold not listed.

### Ab auf den Müll! (10822662), 1.79 km, 2 m, -0.5 % - not all out (Pat)
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-02 16:07 | 3:19 | 3 | 32.6 | 192 | 3.43 | 103 | 75% | 88 | 169/177 |  |
| 2026-09-22 16:59 | 3:15 | 1 | 33.3 | 186 | 3.32 | 100 | 72% | 85 | 162/169 |  |
| 2026-09-17 17:09 | 3:23 | 5 | 32.0 | 194 | 3.47 | 105 | 76% | 83 | 161/178 |  |
| 2026-09-17 17:00 | 3:16 | 2 | 33.0 | 211 | 3.76 | 113 | 82% | 86 | 167/179 |  |
| 2026-09-17 16:49 | 3:19 | 3 | 32.5 | 203 | 3.62 | 109 | 79% | 85 | 160/178 |  |
8 more effort(s) below the tracking threshold not listed.

### Long and windy road - Formtest (17867626), 7.87 km, 39 m, 0.5 %
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-01 14:52 | 15:55 | 1 | 29.7 | 182 | 3.24 | 100 | 84% | 86 | 172/178 |  |
1 more effort(s) below the tracking threshold not listed.

### Otto-Wels-Sprint (13164514), 1.70 km, 6 m, -0.6 % - PR on the very first road ride (Pat)
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-10 19:50 | 3:13 | 2 | 31.3 | 207 | 3.69 | - | 80% | 84 | 167/173 |  |
| 2026-08-07 16:01 | 3:12 | 1 | 31.4 | - | - | - | - | - | -/- |  |
2 more effort(s) below the tracking threshold not listed.

### Liblarer->Bleibtreu See (8327378), 1.90 km, 17 m, 0.9 % - mostly easy drive-throughs, never all out (Pat)
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-02 16:17 | 3:53 | 1 | 29.4 | 202 | 3.61 | 100 | 80% | 88 | 171/175 |  |
| 2026-09-22 17:08 | 4:09 | 5 | 27.5 | 187 | 3.34 | 93 | 74% | 82 | 166/169 |  |
| 2026-09-12 17:31 | 3:59 | 3 | 28.6 | 182 | 3.24 | 90 | 72% | 82 | 169/178 |  |
| 2026-09-05 20:00 | 4:00 | 4 | 28.6 | 180 | 3.21 | 89 | 71% | 76 | 166/169 |  |
| 2026-09-05 19:34 | 3:58 | 2 | 28.7 | 180 | 3.21 | 89 | 71% | 76 | -/- | HR unusable: 5 Sep min 20-36 (HR 75-130 at about 180 W, found 8 Nov) |
12 more effort(s) below the tracking threshold not listed.

### Fischenich Berg Gleise -> Ampel (21410880), 0.85 km, 42 m, 4.9 % - PR HR unusable (17 Oct); Pat: ~173 avg / ~182 max, not trustworthy
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-17 18:04 | 2:23 | 1 | 20.8 | 261 | 4.65 | 100 | 97% | 87 | -/- | HR data inaccurate and not usable (Pat: 17 Oct, derailleur failure ride) |
| 2026-09-10 19:01 | 2:38 | 2 | 18.9 | 223 | 3.97 | 85 | 84% | 68 | -/- | HR unusable: strap gaps and dropouts 10 Sep min 13-58 (km about 5-22; Pat's screenshot: frozen line km 7.3-13.5 = missing data, drop to 0 at km 13.6) |

### Fischenich Berg (979311), 1.05 km, 51 m, 4.9 % - Strava low/high elevation 21-72 m is offset by about -54 m (Edge 75-125 m; Gleise -> Ampel on the same climb matches the Edge within 2 m); the 51 m difference is right. PR HR unusable (17 Oct)
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-17 18:04 | 2:55 | 1 | 21.6 | 257 | 4.59 | 100 | 98% | 88 | -/- | HR data inaccurate and not usable (Pat: 17 Oct, derailleur failure ride) |
| 2026-09-10 19:01 | 3:20 | 2 | 19.0 | 216 | 3.85 | 84 | 84% | 71 | -/- | HR unusable: strap gaps and dropouts 10 Sep min 13-58 (km about 5-22; Pat's screenshot: frozen line km 7.3-13.5 = missing data, drop to 0 at km 13.6) |

### Metternich Climb (28467890), 0.35 km, 29 m, 8.2 % - not all out (Pat 22 Nov); felt slightly steeper than 8.2% (Pat)
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-22 16:30 | 1:34 | 1 | 13.9 | 236 | 4.21 | 100 | 78% | 99 | 165/177 |  |

### Mur von Metternich (3171185), 0.60 km, 27 m, 4.5 % - not all out (Pat 22 Nov); contains Metternich Climb (Pat: the 'pre' and 'post' parts)
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-22 16:30 | 2:22 | 1 | 15.7 | 191 | 3.41 | 100 | 71% | 93 | 164/177 |  |

### Zum Swister Turm (7715142), 0.47 km, 23 m, 5.0 % - not all out (Pat 22 Nov)
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-20 16:20 | 1:34 | 2 | 17.9 | 221 | 3.95 | 97 | 73% | 81 | 167/170 |  |
| 2026-09-08 17:43 | 1:27 | 1 | 19.3 | 228 | 4.08 | 100 | 74% | 76 | 177/187 |  |
| 2026-08-20 19:57 | 1:41 | 3 | 16.6 | - | - | - | - | - | -/- |  |
2 more effort(s) below the tracking threshold not listed.

### RM Phanta go (17971906), 0.92 km, 42 m, 4.5 % - PR without power or HR (19 Aug); not all out (Pat 22 Nov)
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-29 18:34 | 2:41 | 5 | 20.6 | 209 | 3.73 | 82 | 79% | 78 | 174/179 |  |
| 2026-09-27 15:50 | 2:19 | 1 | 24.0 | 255 | 4.55 | 100 | 94% | 87 | 187/189 |  |
| 2026-08-29 19:32 | 2:27 | 3 | 22.6 | 244 | 4.36 | 95 | 90% | 88 | -/- |  |
| 2026-08-19 15:45 | 2:20 | 2 | 23.8 | - | - | - | - | - | -/- |  |
| 2026-08-09 19:31 | 2:35 | 4 | 21.6 | - | - | - | - | - | -/- |  |
1 more effort(s) below the tracking threshold not listed.

### Kurfürsten Sprint lang (31536033), 0.82 km, 0 m, -0.7 % - PR without power or HR (12 Aug); Strava gain 0 is not quite right: a dip and rise at a railway bridge (Pat)
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-08-12 12:55 | 1:23 | 1 | 35.7 | - | - | - | - | - | -/- |  |
3 more effort(s) below the tracking threshold not listed.

### Eisenwerk Brühl (40613488), 0.55 km, 0 m, 0.0 % - PR without power or HR (17 Aug)
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-08-17 18:51 | 1:07 | 1 | 29.6 | - | - | - | - | - | -/- |  |

### No10 revers (35140485), 0.63 km, 0 m, 0.0 % - Langenackerstraße, Brühl-Ost (Pat 22 Nov); first attempt on 22 Nov, about 5 min into the ride (cold); [mine] the 75 s, 263 W connector effort
| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-22 13:02 | 1:15 | 1 | 31.8 | 264 | 4.71 | 100 | 81% | 99 | 177/183 |  |

### Attempted, no tracked effort yet (every effort below the threshold, or counted only)
| Segment | Efforts | Best effort | W | % of ability | Note |
|---|---|---|---|---|---|
| Such dir ein schnelles Hinterrad! (13395002) | 3 | 2026-10-30 15:12 (1:18) | 194 | 61% | not all out (Pat 22 Nov) |
| Erp-Friesheim (7228295) | 3 | 2026-11-21 15:53 (5:03) | 156 | 63% | not all out (Pat 22 Nov); PR on the 21 Nov ride (Pat wrote 22/11; the connector effort and the file match 21 Nov) |
| L33 ost (27440949) | 3 | 2026-09-20 14:52 (4:31) | 144 | 58% | not all out (Pat 22 Nov) |
| Knallgas runter (17985090) | 2 | 2026-11-21 16:37 (1:02) | 177 | 52% | descent; not all out (Pat 22 Nov); PR on the 21 Nov ride (Pat wrote 22/11) |
| Römersprint (18357516) | 9 | 2026-09-10 19:35 (1:08) | 206 | 62% | not all out (Pat 22 Nov); ridden on 21 Nov but not in that ride's Strava segment list (Pat) |
| Nörvenich 6k TT (32958179) | 1 | 2026-11-22 15:14 (13:14) | 135 | 65% | not all out (Pat 22 Nov); the 22 Nov long ride at Z2 |
| Nörvenich 5km TT (4462552) | 1 | 2026-11-22 15:10 (10:56) | 133 | 60% | not all out (Pat 22 Nov); inside the 6k TT |
| Swister Turm runter (10165958) | 2 | 2026-09-29 18:46 (1:24) | 205 | 65% | descent; not all out (Pat 22 Nov) |
| Sprint von A553 zur A61 (14573652) | 3 | 2026-09-20 16:14 (2:09) | 163 | 59% | not all out (Pat 22 Nov); Strava low/high elevation offset (32-42 m; the area is about 100 m) |
| Ortsschildsprint Brühl City (41393364) | 2 | 2026-09-27 16:16 (1:01) | 118 | 34% | not all out (Pat 22 Nov) |
| Mit Schwung in die Stadt (17478206) | 4 | 2026-08-30 18:58 (0:43) | 245 | 62% | not all out (Pat 22 Nov); no HR on the PR ride; Pat: the gain should be higher (a rise after the bridge) |
| Erdbeer-Radweg (9963429) | 1 | 2026-11-22 15:47 (6:14) | 58 | 24% | counted only (Pat) |

## Observations [mine]
- Leaderboards (28 Nov) [Pat's ranks]: best on short, explosive segments: Kierberger Sprint 1st (tied) of 473, Raus aus der Stadt 26 / 3293 (0.8%),
  Kurfürsten Sprint 26 / 1579 (1.6%), No10 revers 3 / 97, RM Phanta go 142 / 4327 (3.3%), Mount Phantasialand 173 / 4212 (4.1%), Die UtkDoe
  Challenge 102 / 2371 (4.3%), VochemBerg III 9 / 202 (4.5%). The longest benchmark ridden near his ability, Long and windy road (7.87 km,
  15:55, 182 W on 1 Nov = 84% of his curve since the 1 Dec test), is only 702 / 1238 (57%): the leaderboards mirror the power profile (strong to about 3-5 min,
  ordinary at 15 min+). The lowest placements are PRs from easy riding (Nörvenich TTs at Z2, Erdbeer-Radweg), not a weakness.
- Closest to his ability (best tracked effort / capability curve): Flammgasse Climb 99% (2026-09-27, 270 W); Fischenich Berg 98% (2026-10-17, 257 W); Long and windy road - Formtest 84% (97% before the 28 Nov and 94% before the 1 Dec capability update; 2026-11-01, 182 W); Mount Phantasialand 97% (2026-09-27, 248 W); Fischenich Berg Gleise -> Ampel 97% (2026-10-17, 261 W): the 27 Sep
  segment challenge, the 17 Oct climbs and the 1 Nov 4DP week; these PRs need a fresh, full effort to beat.
- Most room: Mur von Metternich 71%; Mühlenbach Climb 71%; Zum Swister Turm 74%; Kurfürsten Sprint 77%; Metternich Climb 78%; Liblarer->Bleibtreu See 80%; Otto-Wels-Sprint 80%; No10 revers 81%. A fresh full effort should beat these (No10 revers was
  ridden 5 min into a ride at about 3 C; Metternich Climb and Mur von Metternich came 3:30 h into the 22 Nov long ride).
- No tracked effort yet (12 segments, all PRs from easy riding): Such dir ein schnelles Hinterrad!, Erp-Friesheim, L33 ost, Knallgas runter, Römersprint, Nörvenich 6k TT, Nörvenich 5km TT, Swister Turm runter, Sprint von A553 zur A61, Ortsschildsprint Brühl City, Mit Schwung in die Stadt, Erdbeer-Radweg. Any real effort sets a tracked mark there.
- PR dates (the tool's fastest effort per segment): 2026-09-27 9, 2026-11-22 6, 2026-10-17 3, 2026-11-21 2, 2026-09-20 2, 2026-09-08 1.
- HR on segments: the highest strap HR in a segment effort is still 191 bpm (29 Sep, Kierberger Sprint, 75 s above 300 W: a smooth rise);
  his cycling max is set to 195 [Pat 12 Nov] (194 on the trainer on 11 Nov). 22 Nov: No10 revers 177 average, 183 at the end.
- Repeatable flat benchmarks: Long and windy road (7.87 km, 1 Nov PR 182 W = 84% of ability since the 1 Dec curve: a fresh effort should beat it) and the Nörvenich 5 km / 6 km TTs (both so far
  only at Z2 pace, 133-135 W); all wind-dependent. The climbs (Mount Phantasialand, RM Phanta go, Flammgasse, Mühlenbach, the Fischenich and
  Metternich climbs) are the least wind-sensitive. Most ridden: Theodor-Heuss Downforce (19 efforts), Liblarer->Bleibtreu See (17), Ab auf den Müll!
  and Kierberger Sprint (13 each).
- On the plan routes, in riding direction: C27 century (29 Nov; file of 23 Nov): Erp-Friesheim (km 64.7), L33 ost (70.2), Knallgas runter (88.7,
  the Rösberg descent), Ortsschildsprint Brühl City (94.6); in reverse: Kierberger Sprint, Liblarer->Bleibtreu See, Erdbeer-Radweg, the Nörvenich
  TTs, the Kurfürsten Sprints (the 5 Nov version had them the other way round). C30 v2 (22 Nov): Kurfürsten Sprint (lang) km 0.6, No10 revers 2.3, Mount Phantasialand 7.4, RM Phanta go 8.1, Swister Turm
  runter 12.8, the Nörvenich TTs 45.9 / 47.5, Erdbeer-Radweg 57.6, Sprint von A553 zur A61 64.8, Mur von Metternich / Metternich Climb 71.7,
  Knallgas runter 75.8, Ortsschildsprint Brühl City 81.5.
- The steepest to-do climbs reach 13.5-13.8% (Stationsweg Kreuzberg, Venusberg "Die Mauer"); Rampe nach Hemmerich and Wand von Merten (ridden easily once, 20 Aug) probably
  have 100-200 m at 10-14% [tentative, quäldich / climbfinder]. With 34x34 as the lowest gear (2.10 m wheel, 68 kg) 13.8% means about 58 rpm at
  200 W, 72 rpm at 250 W and 86 rpm at 300 W: fine all out, a grind at easier power.

## Updating
1. New export in the repo -> update `segments.json` 'capability' if a best changed -> `python3 segments_tool.py` -> new `segments_archive.csv` (tracked efforts) and these tables; check the
   found counts against Strava. Pat's weekly ranks (in table order) -> append to each segment's 'ranks' list with the date.
2. New segment: Pat sends the link and Strava values (distance, gain, grade, low/high elevation, PR time, W, cadence, HR avg/max,
   efforts, category) -> `fingerprint()` locates the PR ride -> `add_segment()` -> commit `segments.json`. A to-do segment gets its
   reference line from the first ride over it (same fingerprint once Pat sends the PR values).
3. A PR on a segment without power/HR: also give the elevation difference; check the effort count.
4. Pat reports a ride with bad HR -> add it to `hr_unusable` in `segments.json` (whole ride, or a minute range); `cp.hr_artefact_scan` and
   `cp.hr_gaps` find candidates.
5. A segment to count but not list (Pat's choice, e.g. Erdbeer-Radweg): `"track": false` in its `segments.json` entry.
6. A PR effort that includes a stop (no fingerprint match): locate it from the connector's segment effort (elapsed and moving time,
   average power) in the ride file, then `add_segment()` with those samples (Erdbeer-Radweg, 22 Nov). Strava's segment power and cadence
   are elapsed-based (stopped seconds count as 0): compare those (L264 Full run to Kreisel, Up to Hürthpark, 28 Nov). Validate every new
   reference line with `find_efforts()`: pass count = Strava's effort count, fastest pass = PR time. A pass Strava does not count (GPS):
   its ride key into the segment's 'exclude_keys' (Up to Hürthpark, 11 Aug).
7. The tracking thresholds (`min_rel_power` 0.80, `min_cap_frac` 0.70, `min_ftp_frac` 0.90 with `ftp`, `max_listed` 10, `keep_worst` 2) live in
   `segments.json` 'tracking'; raise `ftp` with the planning FTP.
