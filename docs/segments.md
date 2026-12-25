<!-- auto:status -->
# Segments: conventions, ability and observations (status 25 Dec 2026, efforts to 24 Dec)
<!-- /auto:status -->

Strava segments Pat tracks, with every effort found in his ride files. Since 9 Dec [Pat: the doc had grown too large] this file holds the conventions,
the ability curve, the observations and the update steps; the tables and the effort archive are in one generated file per town (Brühl, Hürth,
Bornheim and the other towns), written by `segments_tool.py` (v2.1) from `data/segments.json` and the newest export. Nothing was removed by the split.
Sources: Pat's Strava values (6, 8, 22 and 28 Nov), the connector's efforts (5 Dec) and, from the next batch on, his Strava pages read in his browser
(page, effort history, geometry; coach_notes.md section 11).

<!-- auto:files -->
| File (Project and docs/) | Towns | Attempted | Ridden | To do | Efforts / tracked |
|---|---|---|---|---|---|
| segments_bruehl.md | Brühl | 19 | 26 | 32 (0 far) | 246 / 30 |
| segments_huerth.md | Hürth | 6 | 13 | 16 (0 far) | 48 / 12 |
| segments_bornheim.md | Bornheim | 5 | 3 | 10 (0 far) | 25 / 8 |
| segments_other.md | Ahrbrück, Alfter, Bad Godesberg, Bonn, Erftstadt, Frechen, Hardtberg (Bonn), Heimbach, Kerpen, Königswinter, Nideggen, Nörvenich, Wachtberg, Weilerswist, Wesseling | 31 | 19 | 28 (6 far) | 199 / 34 |
| segments_run.md | Brühl | 3 | 5 | 12 (0 far) | 37 / 10 |
| segments_indoor.md | - | 0 | 0 | 0 (0 far) | 0 / 0 |
| all | 18 towns | 64 | 66 | 98 | 555 / 94 |
<!-- /auto:files -->

<!-- auto:ll -->
Local Legend (Strava page, 25 Dec; his efforts in the last 90 days): Mühlenbach Climb (Brühl, 2); Mühlenbach Climb Short (Brühl, 3).
<!-- /auto:ll -->

## How to read this
- Tracking [Pat 7 Nov, 22 Nov; v1.5]: an effort with power is tracked when its elapsed-based power (standing time counts as 0 W) is at least
  80% of the PR effort's power, at least 70% of his ability at that duration (the capability curve below) and at least 90% of FTP (167 W at
  185 W), so easy passes and long Z2 stretches drop out even when they are the PR. Efforts without power (August) count by time: at most 1.25 x
  (climbs, grade >= 3%) or 1.08 x (elsewhere) the time of the fastest tracked powered effort; if the segment has powered efforts but none is
  tracked, only no-power efforts faster than all of them; with no powered effort at all, against the PR time. Segments marked counted-only
  (Erdbeer-Radweg [Pat]) keep their count but list nothing. Counts always include every effort, so they match Strava.
- v1.8 [9 Dec]: efforts without power (August) get a physics estimate of the power for their speed, scaled by his measured efforts on the
  same segment nearest in time (the model reads about 10% high on climbs and up to x1.8 low on flat sprints with accelerations; efforts
  with a stop are left out of the scaling) and kept between his faster and slower measured efforts there; the Notes column says
  'no power meter: about N W estimated'. They still count by time as above and must also reach 70% of his ability. No estimate on the
  Heider Bergsee MTB lap (`"physics": false`). Run segments: tracked at 78% of his running ability or more (best speed by duration:
  'capability_run' in `data/segments.json`, refreshed 25 Dec from the 24 Dec short bests; the threshold was 85% until 25 Dec: with the
  faster curve the laps of his all-out 5Ks sit at 79-83%, easy and steady runs at 74% or less [mine 25 Dec]).
- Listing [Pat 22 Nov]: at most 10 tracked efforts per segment (the fastest 8 and the slowest 2); the rest is summarised under the table.
- Sources (v1.8, 9 Dec): for the segments read from Strava in Pat's browser (61 on 9 Dec), Strava's list of his efforts is the archive
  (time, elapsed-based W, HR, cadence as Strava shows them) and his rides only add the stops, the HR checks and the reference line; the
  others still come from the ride files alone. ID column [Pat 9 Dec]: the segment link and below it, in brackets, the activity of his
  fastest effort (from Strava, else the ride file with the PR date and time). Titles are shortened [Pat 9 Dec: no '[StaBo]', country
  letters or flags; Strava's title stays in 'strava_name']. 'part of X' / 'contains X' notes come from overlapping efforts on the same ride.
  Private segments (his Schlosspark loop, 42621843) have no leaderboard: '- (private)'.
<!-- auto:ability -->
Ability (capability curve, 2026-12-20; max of his outdoor and indoor Stages bests): 5 s 717 W, 15 s 527 W, 30 s 449 W, 1 min 361 W, 2 min 302 W, 3 min 278 W, 5 min 258 W, 8 min 237 W, 10 min 232 W, 15 min 221 W, 20 min 218 W, 30 min 199 W, 45 min 175 W, 60 min 175 W.
<!-- /auto:ability -->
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
- Rank [Pat 28 Nov; from 9 Dec read from the Strava page for new segments and after a ride with a new PR, otherwise Pat's list by hand about monthly (10 Dec)]: his placement on the Strava leaderboard (his best effort) / the number of
  athletes on it; Top % = rank / athletes (10 of 100 = 10%; one decimal below 10%). To-do segments show the athlete count only. The values
  are kept as a dated list in `data/segments.json` ('ranks'), so progress can be followed; the tables show the newest. Field size matters: a top
  20% on a 31-athlete segment says less than on a 5000-athlete one, and flat segments depend on wind, drafting and e-bikes.
- Ridden, no real effort yet [Pat 28 Nov]: segments with efforts, none near his ability (mostly August-September rides). They are not in the
  attempted list, but every effort is counted (found count = Strava's) and none is tracked (`"track": false`, status 'ridden'); after a real
  effort a segment moves to the attempted list.
- Far away [mine; Pat 28 Nov asked for the grouping]: to-do segments more than about 30 km in a straight line from home (Heimbach and
  Nideggen in the Rureifel about 35-40 km, Ahrbrück in the Ahr valley about 40 km; approximate town distances [mine]): only reachable on
  rides of about 80-100 km or more. The Bonn region (Bad Godesberg, Wachtberg, Bonn about 15-26 km, Königswinter about 28 km) stays in the
  main to-do list; attempted and ridden segments stay in their lists wherever they are.

## Naming [Pat 21 Dec: a consistent, readable style; names unique; no insider extras; mine 21 Dec]
- The creator's title stays the core of the name (it is how the segment is found on Strava); Strava's own title is kept in `strava_name` in
  data/segments.json. Tidy-up rules: a route from place to place is written 'A -> B' (spaced arrow; also for Strava's '-', '-->', '>' and 'to');
  road numbers without a space (L33, K54, B265, A61) and in brackets when they only qualify a route ('Wissersheim -> Erp (L51)'); 'Straße'
  written out (not 'Str.', 'Str', 'strasse'); the first letter capitalised, no all-caps, no trailing '!', '...' or smileys; units with a space
  ('400 m', '6 km'); creators' prefixes and tags dropped ([StaBo], 'MO:', emojis, empty brackets, 'follow the bus', a name tag); same-named
  segments get a distinguishing bracket ('Heider Bergsee (run loop)' / '(MTB loop)'). Hyphenated street and person names stay as they are
  (Otto-Wels-Straße, Theodor-Heuss, Nord-Süd-Weg). New segments get the style when they are added (the name in data/segments.json is set by hand).
- 21 Dec: 67 names tidied, for example 'Bleibtreu-->Liblarer 256' -> 'Bleibtreu -> Liblarer (B265)', 'Laaaaaaaaaaange Linkskurve' -> 'Lange
  Linkskurve', 'K54 (to Pingsheim) ∞ T' -> 'K54 -> Pingsheim', 'Metternich (Ville) - Südwestauffahrt über die Bergstraße ()' -> 'Metternich -> K33',
  'FliessSprint N->S' -> 'Fliesssprint N -> S', 'Sprint Fischenisch-Brühl' -> 'Sprint Fischenich -> Brühl', 'Euskirchener Str. Down Thomas' ->
  'Euskirchener Straße Down', 'DER ALTE WEG' -> 'Der alte Weg'. The full old -> new list: SCRIPT_CATALOGUE.md (21 Dec). Older entries in
  coach_notes.md keep the names of their day.

## Observations [mine]
- 9-10 Dec batch [Pat 9 Dec: 15 run and 61 ride links]: 78 segments read from Strava (61 on 9 Dec until Strava refused further
  requests with HTTP 429, the other 17 on 10 Dec at one request every 13-17 s, no refusal), 75 of them new (15 run, 60 ride; Mühlenbach
  Climb, Col de Berrenrath and L264 Full run to Kreisel were in the list already; Badorfer Rampe, also in it, was not re-read;
  13869937 was listed twice). Notable: Heider
  Bergsee MTB lap 2 / 65, Schultheiß Sprint (run) 9 / 26; attempted (a tracked effort): Fischenich Bergsprint,
  Flamm-& Buschgasse Climb (27 Sep, 244 W; contains Flammgasse Climb), Hessenweg Teilstück (the sprint-plan intervals of 3 Sep),
  Katzenbuckel Weilerswist, Kierberger Berg, Kaiser Col der Große and schmitten; most other new ride segments were ridden only easily
  (August-September). Phantasialand got 'driveby' in its name [Pat]. Berrenrath lift off moved to ridden on 10 Dec: the ramp raised his 3 / 5 min ability (278 / 258 W), and its only real effort fell under
  70% of it (as did six older efforts, none of them a segment's only tracked one). Ranks of every segment: Pat's list by hand on 14 Dec (all 186 with a leaderboard; the 10 Dec list was never answered).
- 20 Dec batch [Pat 20 Dec: 24 segments from the 4DP ride, 5 from 17 Dec, 5 from 16 Dec; ignore those already listed]: 32 new (Vom Schützen
  zum Stern and Mur von Metternich were in the list already), all public; ranks read from the pages. In the 4DP's 5 min: Keine Ausreden
  2:00 at 260 W (503 / 4929), Ausnahmsweise Radweg 2:46 at 257 W (727 / 4712); in its 20 min: K54 (to Pingsheim) 4:46 at 216 W (2322 / 3986),
  L51 Leaving Pingsheim 292 s at 218 W (PR 284 s, 1 Nov), Bastis Amateure 3:37 at 213 W, Airport Nörvenich Nord - Süd 359 s
  at 213 W (1 s off its 1 Nov PR, against the wind). New PRs on known segments: Ortsschildsprint Brühl City 49 s at 286 W (80 / 3310,
  was 61 s), Knallgas runter 55 s (1730 / 7583), Rösberg down full 88 s, rapid 40 s at 317 W. Every ride-file pass count equals
  Strava's (84 reference lines). 21 Dec: Fliesssprint N -> S added [Pat] (PR 121 s on 1 Nov; 127 s at 214 W inside the 4DP's 20 min;
  4326 / 7543); 85 reference lines, all counts equal. Run segment Kierberger Straße 36-84 (27604015; Strava: Kierberger 36-84) added [Pat 21 Dec]
  from the transition run: 2 easy passes (89 s, 86 s), status ridden (not tracked), 105 / 169; 19 run segments, 227 in all.
- Reference lines (10 Dec fix): strava_browser.js up to v3 kept Strava's effort start to the minute, so the 35 lines cut on 9 Dec from
  Strava's effort windows started up to a minute early and missed passes (Wendelin mit Wums 11 / 10, Mühlenbach Climb Short 4 / 1,
  Rheinstraße -> Kölnstraße 5 / 1, Hessenweg Teilstück 8 / 1, Katzenbuckel Weilerswist 5 / 2; its 8 Sep pass read 163 W against
  Strava's 206 W). Recut with the start second searched by distance and Strava's W (v1.9): every ride-file pass count now equals
  Strava's (38 of 38); v4 keeps the seconds.
<!-- auto:obs -->
- Closest to his ability (best tracked effort / capability curve): Heimsprint 96% (2026-12-17, 337 W); Katzenbuckel Weilerswist 92% (2026-12-17, 271 W); Mount Phantasialand 92% (2026-09-27, 248 W); Fischenich Berg 92% (2026-10-17, 257 W); Flammgasse Climb 92% (2026-09-27, 270 W); Neben der 18 bis nach Istanbul 91% (2026-12-05, 253 W). These PRs need a fresh, full effort to beat.
- Most room: Kaiser Col der Große 70% (2026-09-09, 205 W); Swisterberg -> Autobahn 71% (2026-09-08, 172 W); Fliesssprint N -> S 71% (2026-12-20, 214 W); Kierberger Berg 73% (2026-09-09, 204 W); Mur von Metternich 73% (2026-12-16, 233 W); Schmitten 73% (2026-09-13, 204 W); Ortsschildsprint Brühl City 74% (2026-12-20, 141 W); Fischenich Ahoi 74% (2026-08-11, ~193 W). A fresh full effort should beat these.
- Attempted, no tracked effort yet (13; PRs from easy riding or counted only): Mühlenbach Climb, Such dir ein schnelles Hinterrad, Erp -> Friesheim, L33 Ost, Römersprint, Nörvenich 6 km TT, Nörvenich 5 km TT, Swister Turm runter, Sprint von A553 zur A61, Mit Schwung in die Stadt, Eisenwerk Brühl, Erdbeer-Radweg, Wissersheim Sprint.
- PR dates (attempted ride segments, Strava's PR): 27 Sep 8, 20 Dec 8, 1 Nov 6, 17 Oct 4, 17 Dec 4, 20 Sep 3, 16 Dec 3, 22 Nov 3.
- Most ridden (Strava's effort count): Theodor-Heuss Downforce (19), Schlosspark main loop (17), Liblarer -> Bleibtreu See (17), Gruhlsee -> Fischenich (14), Kierberger Sprint (13).
<!-- /auto:obs -->
- 5 Dec segment ride [Pat: high-intensity, not all-out efforts in easy riding]: No10 revers 1:09 at 302 W (the KOM [Pat]; was 1:15 / 264 W), neben der 18 bis nach Istanbul 3:02 at 253 W (98% of his curve; moved from ridden to attempted), the 1 / 2-min outdoor bests 361 / 293 W raised the curve, so Mühlenbach Climb (192 W) and Mur von Metternich (191 W) fell under the 70%-of-ability bar and are counted, no longer tracked. Hard efforts on segments not in the list [connector]: Kendenicher Straße (38130079) 1:51 at 293 W, Uphill Sprint (28072346) 1:18 at 332 W, Challenge 2024 (36369841) 1:47 at 304 W, Rampe Alt-Hürth (2977725) 2:07 at 272 W, Wahlberg Feldweg Sprint (39193776) 0:48 at 273 W: Pat decides whether to add them (his Strava values, or the connector's).
- Leaderboards (14 Dec) [Pat's ranks, all 186; `helpers/rank_list.py`]: 96 changed since the last entry, almost all by 1-3 places as others ride (the athlete counts grew by 0-0.4%, which also confirms the order of his reply); his own gains: No10 revers 3 -> 1 / 97 (the KOM of 5 Dec), neben der 18 bis nach Istanbul 59 -> 56 / 666, Heider Bootsweg 845 -> 760 / 1551 (11 Dec run). Best placements by top %: Kierberger Sprint 1 (tied) / 474, Raus aus der Stadt 26 / 3296, No10 revers 1 / 97, Kurfürsten Sprint 26 / 1580, Heider Bergsee 2 / 65, RM Phanta go 142 / 4331, Mount Phantasialand 173 / 4216.
- Leaderboards (28 Nov) [Pat's ranks]: best on short, explosive segments: Kierberger Sprint 1st (tied) of 473, Raus aus der Stadt 26 / 3293 (0.8%),
  Kurfürsten Sprint 26 / 1579 (1.6%), No10 revers 3 / 97, RM Phanta go 142 / 4327 (3.3%), Mount Phantasialand 173 / 4212 (4.1%), Die UtkDoe
  Challenge 102 / 2371 (4.3%), VochemBerg III 9 / 202 (4.5%). The longest benchmark ridden near his ability, Long and windy road (7.87 km,
  15:55, 182 W on 1 Nov = 84% of his curve since the 1 Dec test), is only 702 / 1238 (57%): the leaderboards mirror the power profile (strong to about 3-5 min,
  ordinary at 15 min+). The lowest placements are PRs from easy riding (Nörvenich TTs at Z2, Erdbeer-Radweg), not a weakness.
- HR on segments: the highest strap HR in a segment effort is still 191 bpm (29 Sep, Kierberger Sprint, 75 s above 300 W: a smooth rise);
  his cycling max is set to 195 [Pat 12 Nov] (194 on the trainer on 11 Nov). 22 Nov: No10 revers 177 average, 183 at the end.
- Repeatable flat benchmarks: Long and windy road (7.87 km, 1 Nov PR 182 W = 84% of ability since the 1 Dec curve: a fresh effort should beat it) and the Nörvenich 5 km / 6 km TTs (both so far
  only at Z2 pace, 133-135 W); all wind-dependent. The climbs (Mount Phantasialand, RM Phanta go, Flammgasse, Mühlenbach, the Fischenich and
  Metternich climbs) are the least wind-sensitive.
- On the plan routes, in riding direction: C27 century (29 Nov; file of 23 Nov): Erp-Friesheim (km 64.7), L33 ost (70.2), Knallgas runter (88.7,
  the Rösberg descent), Ortsschildsprint Brühl City (94.6); in reverse: Kierberger Sprint, Liblarer->Bleibtreu See, Erdbeer-Radweg, the Nörvenich
  TTs, the Kurfürsten Sprints (the 5 Nov version had them the other way round). C30 v2 (22 Nov): Kurfürsten Sprint (lang) km 0.6, No10 revers 2.3, Mount Phantasialand 7.4, RM Phanta go 8.1, Swister Turm
  runter 12.8, the Nörvenich TTs 45.9 / 47.5, Erdbeer-Radweg 57.6, Sprint von A553 zur A61 64.8, Mur von Metternich / Metternich Climb 71.7,
  Knallgas runter 75.8, Ortsschildsprint Brühl City 81.5.
- The steepest to-do climbs reach 13.5-13.8% (Stationsweg Kreuzberg, Venusberg "Die Mauer"); Rampe nach Hemmerich and Wand von Merten (ridden easily once, 20 Aug) probably
  have 100-200 m at 10-14% [tentative, quäldich / climbfinder]. With 34x34 as the lowest gear (2.10 m wheel, 68 kg) 13.8% means about 58 rpm at
  200 W, 72 rpm at 250 W and 86 rpm at 300 W: fine all out, a grind at easier power.


## Updating
0. After each ride (v1.9) [Pat 10 Dec: right after each ride, indoor rides too, only the segments ridden]: the connector's
   get_activity_performance gives the ride's segment efforts; `ride_refresh_plan` -> the listed segments ridden (history only, one
   request each, `strava_browser.js` v5 `historyOnly`; v5 keeps a copy of the lines in localStorage, `patSyncRestore()` after a closed tab) and the few pages to read (a new PR or no rank yet); 13-17 s per request, at most
   50 per run, stop at the first HTTP 429. Then `parse_strava_lines` (no problems allowed) -> `merge_strava` -> `save_strava` ->
   `sync_segments` -> `set_status` -> `segments_tool.py` (README 'Segment refresh after each ride'). Ranks of the segments not ridden:
   Pat's list by hand about monthly (or a slow page-only run). New segments: page + history.
   20 Dec: 32 new segments from the 16, 17 and 20 Dec rides [Pat] (page + history, 64 requests in two runs at 15-20 s, every
   checksum matched; a first run was lost when the Chrome tab closed after 37 requests), the 10 known segments of the 20 Dec ride
   (history only) and 2 pages (new PRs): about 115 requests in 75 min, no 429. Privacy comes from the page: 'Private Segment' plus
   the segment's own 'attempts by 1 person' (`parse_strava_lines` treats any line with more than one athlete as public). Renamed
   [Pat 20 Dec]: Bleibtreu -> Liblarer 265 (Strava '256'), Metternich to K33 (Strava 'Metternich (Ville) - Südwestauffahrt über die
   Bergstraße'), Bliesheim-A61, K54 (to Pingsheim); Mur von Metternich is the tracked one, not 'De Mur van Metternich'.
1. New export in the repo -> update `data/segments.json` 'capability' if a best changed -> `python3 segments_tool.py` -> new `data/segments_archive.csv` (tracked efforts) and these tables; check the
   found counts against Strava. Pat's weekly ranks (in table order) -> append to each segment's 'ranks' list with the date.
2. New segment: Pat sends the link and Strava values (distance, gain, grade, low/high elevation, PR time, W, cadence, HR avg/max,
   efforts, category) -> `fingerprint()` locates the PR ride -> `add_segment()` -> commit `data/segments.json`. A to-do segment gets its
   reference line from the first ride over it (same fingerprint once Pat sends the PR values).
3. A PR on a segment without power/HR: also give the elevation difference; check the effort count.
4. Pat reports a ride with bad HR -> add it to `hr_unusable` in `data/segments.json` (whole ride, or a minute range); `cp.hr_artefact_scan` and
   `cp.hr_gaps` find candidates.
5. A segment to count but not list (Pat's choice, e.g. Erdbeer-Radweg): `"track": false` in its `data/segments.json` entry.
6. A PR effort that includes a stop (no fingerprint match): locate it from the connector's segment effort (elapsed and moving time,
   average power) in the ride file, then `add_segment()` with those samples (Erdbeer-Radweg, 22 Nov). Strava's segment power and cadence
   are elapsed-based (stopped seconds count as 0): compare those (L264 Full run to Kreisel, Up to Hürthpark, 28 Nov). Validate every new
   reference line with `find_efforts()`: pass count = Strava's effort count, fastest pass = PR time. A pass Strava does not count (GPS):
   its ride key into the segment's 'exclude_keys' (Up to Hürthpark, 11 Aug).
7. The tracking thresholds (`min_rel_power` 0.80, `min_cap_frac` 0.70, `min_ftp_frac` 0.90 with `ftp`, `max_listed` 10, `keep_worst` 2) live in
   `data/segments.json` 'tracking'; raise `ftp` with the planning FTP.
