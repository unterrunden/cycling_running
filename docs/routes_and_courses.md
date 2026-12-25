# Routes and courses: Pat (cycling + running), status 25 Dec 2026 (segment names in the 21 Dec style, segments.md "Naming")

Purpose: one place where Claude finds every route Pat uses, sorted by purpose, so a route can be picked for a session. New routes are analysed with `routes_tool.py` (GitHub repo) and added with the template at the end.

## Conventions

### IDs and structure
- IDs are stable: C = cycling, U = running, S = Strava saved routes. Removed so far: the old 4DP v1 loop (komoot 3316196558), C5 (unchecked komoot suggestions) and C12 (near-duplicate of C8).
- Cycling routes are grouped by purpose (### category, #### route); running courses are listed directly (### course). Every entry: Type, Geometry, Wind, [Pat] notes, Good for, Status (template at the end).

### Geometry and physics
- Geometry is computed from the GPX: sharp turn = heading change of at least 55° within 100 m; ascent uses 60 m smoothing and a 2 m threshold, so komoot's own figures differ; "wind" names the effect of the two usual wind directions on the longest straight (reversed direction flips it).
- Physics model mass [12 Nov]: rider 56 kg (Pat, measured; 60 kg before was never weighed) + bike 10.1 + kit about 2 = 68 kg (cp_lib v1.8); distances computed with 72 kg are about 0.5-1% short on the flat (20 min at 185 W: 9.87 -> 9.94 km calm, 11.93 -> 12.01 km tailwind, 8.02 -> 8.07 km headwind), more on climbs; not recomputed entry by entry.
- Ride times [22 Nov]: `routes_tool.route_time` (physics per 20 m with grade and the wind component, at most 42 km/h, 4 s per sharp turn), times a calibration factor from real rides (21 Nov 1.043, 22 Nov 1.049; default 1.046); `analysis_tools.py --plan <gpx> --power <W> --start <hh:mm> --date <date> --wind <km/h> --wind-from <deg>` gives clock times every 10 km, sunset, climbs and shortcuts. Moving time only: add his real stops (21 Nov 18 min, 22 Nov 44 min).

### Pat's checks, wind and daylight
- [Pat] He checks every route himself before using it for efforts. Roads are assumed paved unless he says otherwise; surface, crossing and traffic-light notes are only recorded when he mentions them, komoot alerts only when he flags them.
- Wind in the area: usually from the south, second most common from the west.
- Daylight (Cologne, computed with `cp.sun_times`): sunset 17:02 on 5 Nov, 16:47 on 15 Nov, 16:39 on 21 Nov, 16:38 on 22 Nov, 16:32 on 29 Nov, 16:28 on 6 Dec, 16:26 on 13 Dec (the earliest); civil dusk about 35-40 min later. Weekday outdoor sessions after about 16:00 need lights and quiet roads; steady efforts belong on the trainer.

### Files
- GPX formats [Pat, 7 Nov]: komoot's own export works only for routes inside his unlocked area (Rhein-Erft-Kreis); routes starting outside it are exported with a third-party tool, which writes route points (`<rtept>`, creator "komootGPXport") instead of track points. `routes_tool.py` reads both.
- [21 Nov] Recorded rides on roads not in the zip get an entry from the Strava GPX of the ride (the planned route file, if there is one, replaces it later).
- [20 Dec] Current routes zip: exports/all_routes_26_12_20.zip (41 routes) = the 26_12_18 zip with "4dp v3.gpx" replaced by "4dp v4.gpx" (C1; Pat's corrected komoot export of 20 Dec evening, GPX name "4dp v4"; his first export of 19 Dec had a spur at km 43.1, now gone) [Pat 20 Dec: v4 everywhere]; the 26_12_18 zip was never committed and is gone. `course_sim.load_route` and `route_file` take a bare file name from the newest zip (e.g. "4dp v4.gpx").
- Routes zip history: all_routes_22_11.zip (22 Nov) -> all_routes_28_11.zip (28 Nov: + C31-C33 and U5-U7, 40 entries; renamed all_routes_26_11_28.zip on 9 Dec) -> all_routes_26_12_18.zip (18 Dec: 4dp v3, U9, U10; 41; never committed) -> all_routes_26_12_20.zip (20 Dec: 4dp v4). Older entries below may name an older zip; the files in it are the same. Road names along routes: `course_sim.route_roads` (OpenStreetMap / Nominatim, cached in data/route_roads.csv). Before a ride: `python3 routes_tool.py --card '<route name>' [W]` (22 Dec: totals, climbs, the tracked segments on the route with direction, status, PR and rank, the moving time at W); `--climbs` for the climb list. Every route below can be named by its file name in the zip.
- [22 Nov] The komoot connector (route details plus a GPX link) works for Pat's tours by ID, but its GPX is simplified and trimmed (C30: 82.9 km with the start 1.1 km from home, vs 85.2 km in Pat's export; C29: 56.7 vs komoot's 58.7 km): good for distance, elevation and a first look, not for the geometry of an entry. Use Pat's own export.

## How to pick a route (selection guide)
| Session | Routes | What the route must offer |
|---|---|---|
| Z2 endurance ride (60-90 km at weekends) | C10, C11, C14, C15, C17, C29 (ridden 21 Nov, many corners), C30 (86 km, ridden 22 Nov); shorter: C8, C9, C24, C32, C33 (the last three start about 11 km from home); Strava S routes | Flat to rolling, few stops, climbs under about 5% |
| First 100 km | C27 (century, Pat's plan; parked since 9 Dec until a clearly good day [Pat]: at least about 5 C, dry; Sundays preferred: less traffic); alternatives C25 (flatter), C16 (hillier) | Mostly flat, fuel and water stops, home before dusk |
| Steady state 10-30 min | C33 (8.6 / 8.0 km straights) and C32 (6.7 / 6.2 km), just south of Lechenich; C28 (km 21.5-32.9 S stretch and the following legs), C21 / C22 (17.7-18 km straight), C1 south stretch (10.7 km), C2 (11.7 km), C23 (10.2 and 9.5 km legs), C19, C17 (21 km), C14 (15.7 km), C10 (12.6 km) | 10+ km with at most 1-2 gentle direction changes and no traffic lights; constant slope is a plus |
| 60-min test outdoors | C28 from about km 17 (ends about km 47-48) | 30-31 km with few turns, wind roughly cancelling |
| 20-min test outdoors (the trainer is preferred) | C2 or C21 in any wind; the C1 south stretch in calm air or a headwind | About 9.5-12 km without interruptions (8 km into a 10 km/h headwind, 12 km with a 10 km/h tailwind) |
| 4DP | C1 | Straights for the sprints, 5 min and 20 min, about 1 km for the final minute, the big chainring |
| Short hard intervals (1-3 min) | C7 (Hessenweg) | Quiet, straight, both directions usable |
| Climbs / torque | C6 segments; C26 and C31 (Rureifel, about 1000 m; C31 has about 0.8 km at about 14%) for longer climbs | Steep ones (9-14%) need low gearing: 34x34 is the lowest |
| Easy run | U1, U2, U3, U4, U6, U7 (roads are fine too); U5 = the run home from the Schlosspark | No large intersections, traffic lights or other interruptions, no long steep climbs |
| Hard run / 5K | U1 (Schlosspark) | Flat, no stops, loop or out-and-back with a gentle turn |

## CYCLING

### Tests and steady state

#### C1: 4DP loop ("4dp v4", komoot tour 3373226373, re-saved 19-20 Dec; km 0-31.5 as ridden on 1 Nov, km 0-43.1 as v3)
- Type: loop from home, 62.0 km (61.98; ridden 20 Dec: 62.3 km by GPS), +157/-168 m, highest point 159 m (Rösberg); closes within 32 m. (The 31 Oct draft was 56.9 km; the 1 Nov version (v2, 55.1 km) shortened the Kerpen section; v3 of 17 Dec changed km 31.5-34.3 (+0.47 km, 55.48 km, +156/-162 m); v4 of 19-20 Dec replaces the ending from km 43.1: east to Metternich and the Rösberg descent home, +6.8 km.)
- [Pat 20 Dec] v4: adjusted after the tests to take the Rösberg descent as a small reward after the efforts; a bit more distance; lights if it is dusky by then. All efforts lie before km 35, so v3 and v4 are the same for the test.
- [Pat 18 Dec] The v3 change is intended: enough room and a good uninterrupted road for the 1 min on the L 33 or the B 265, depending on where he is after the 5-min recovery after the 20 min.
- Roads (OpenStreetMap, 18 Dec): L 162 through Mödrath to km 19.6; Vinger Weg (farm road) km 20.8-23.6; K 54 (Wissersheim, Rath) km 23.6-27.2; L 51 (Pingsheim, Erp) km 27.2-31.67; L 33 SE km 31.67-32.94; B 265 NE km 32.94-34.22; L 33 ESE to Friesheim km 34.22-37.6.
- Geometry (km: what; 28 sharp turns, 0.51/km):
  - 0-9.2: 4 corners at km 2.0-2.7, then 6.5 km WSW (240°): warm-up
  - 9.2-13.2: corner cluster (km 9.2, 9.9, 11.7 and six turns within km 12.4-13.2)
  - 13.2-15.7: 2.5 km NW (309°), the sprints; 15.9-19.6: 3.7 km NW (313°), the 5 min, roundabout at about km 18.7 [Pat]
  - 19.6 (-84°) and 20.8 (-88°) into the south stretch
  - 20.8-31.5: 10.7 km S (172°, +0.5%) with moderate bends at km 23.0/23.2 (48°/36°), a state-road intersection at about km 24.8 [Pat] and roundabouts later on [Pat]; this stretch runs on C2's south section (C2 km 0.8-11.6)
  - v3 (17 Dec): the L 51 on south to km 31.67 (left, 78°), 1.27 km SE on the L 33 (123-127°), sharp left at km 32.94 (101°) onto the B 265, 1.28 km NE (34-48°, slightly downhill), right at km 34.22 (129°) back onto the L 33; 34.2-37.6: 3.4 km ESE; turns within km 37.6-38.7 (Friesheim); 38.6-43.1: 4.5 km ESE
  - v4 (from km 43.08; Pat's corrected export of 20 Dec, 32 raw / 19 merged turns, no U-turn; his 19 Dec export had a 125-m spur north on the Kölner Straße with a 180° turn at km 43.28, 62.3 km): straight on east: 38.6-47.3 one 8.7-km ESE stretch (106°, flat; the L 163, Meckenheimer Straße) to Metternich; about 47.3 (-75°) Bergstraße, 0.9 km NE climbing +3.5% to 152 m; about 48.2 (-63°) onto the K 33: 4.7 km NE (35°) down through Rösberg, -1.5% (152 -> 83 m), the reward descent (48.2-52.9); about 52.9 (-75°) Merten: 6.4 km NNW (340°, -0.2%) on the L 183 (Bonn-Brühler-Straße, Walberberg) and the K 1 (Bonnstraße, Schwadorf, Geildorf) to 59.3; then the Nord-Süd-Weg north into Brühl and home at 62.0 (km values of the corrected file; the 19 Dec file read about 0.3 km more from 43.4). Roads: OpenStreetMap / Nominatim, data/route_roads.csv
  - v3 (17 Dec, replaced after km 43.1): 43.1 (-68°), then 12.0 km NNE (23°, -0.4%) home; last corner at km 55.0
  - v2 (1 Nov, replaced): 31.5 (-93°, leaving the state road), 1.3 km E (84°); 32.9 (-95°), 33.3 (+112°); 33.3-37.2: 3.9 km ESE; then as v3 minus 0.47 km
  - The 1-min options (v3 = v4 here; course_sim, 330 W): the L 33 SE from about km 31.8 (0.53-0.56 km in a S wind) or the B 265 from about km 33.05 (0.62-0.69 km, tail-cross wind, 37-42 km/h); the L 33 ESE from km 34.4 (3.2 km straight)
- Effort positions on 1 Nov (ride GPS matched to the route): sprints km 13.5-13.7 (from a standstill) and 14.0-14.1 (rolling); 5 min km 16.1-18.65 (ended at the roundabout); strap stop at km 20.8 (3:14); compensation bout km 20.9-22.6; 20 min km 22.7-32.7 (10.0 km); 1 min on km 31.6-32.2 eastbound after a short out-and-back in the recovery, which made the ride 2.6 km longer (57.7 km).
- Issues and fixes [Pat, after the 1 Nov test]:
  1. The 5 min ended right at the roundabout (about km 18.7) with cars approaching, so no finishing kick: start the 5 min slightly earlier (fine unless wind or power change a lot).
  2. The state-road intersection at about km 24.8 inside the 20 min is risky to cross at full speed: visible from both sides and fine with little traffic, but it needs attention. Roundabouts later in the block can slow him down if cars are in them (happened once).
  3. He was faster than expected and the wind was lighter, so the end of the 20 min ran into sections meant for recovery and not suited to the test (after leaving the state road at km 31.5). Possible fix: start the 20 min at the beginning of "Vinger Weg" as in the 31 Oct routing.
  - [Pat, 6 Nov] Decision: the route stays as ridden on 1 Nov (komoot 3373226373, unchanged); the issues came mostly from the strap stop, not the route. Keep issues 1-2 in mind (start the 5 min a little earlier; care at the km 24.8 intersection).
  - [mine] On 1 Nov the strap stop and compensation bout used the first 1.9 km of the straight. Started at about km 20.9, a 10 km block would have ended about km 30.9, before the exit.
  - 1 Nov 20 min on today's km: 22.67 -> 31.53, then 1.1 km on the old v2 section (182.8 W, 30.1 km/h, DWD wind 3-5 km/h). The 20 Dec plan with course positions: plans/4dp_26_12_20.md (final version of 20 Dec, 13:00: 5 min from km 15.35, 20 min from the Vinger Weg turn at km 20.85, 1 min on the L 33 from about 31.8-32.2 or the B 265).
  - 20 Dec 4DP as ridden (route km of the file; Edge distance about 0.2 km lower by km 15): sprints at 13.6 / 14.0; 5 min 15.79-18.82 (256 W, 36.0 km/h, the roundabout at 18.62 about 20 s before the end; start earlier next time, by about route km 15.35 = Edge 15.15, depending on the wind [Pat]); rest 1 stopped 33 s at the Mödrath junction (km 20.33); 20 min 20.83-30.62 from the Vinger Weg turn (218.5 W, 29.3 km/h into a light SE wind); rest 2 stopped 10 s at the L 51 / L 33 junction (31.68); 1 min 31.87-32.47 on the L 33 (359 W, 36.3 km/h).
- Wind (south stretch, 172°): south wind = headwind, west wind = crosswind, north wind = tailwind. 20 min at 185 W covers about 9.9 km in calm air, about 8.0 km with a 10 km/h headwind and about 11.9 km with a 10 km/h tailwind (my model then: 72 kg, CdA 0.38, +0.4%). On 1 Nov: 10.0 km at 183 W in near-calm air (Strava weather NE 4 km/h).
- Status: 4DP ridden Sun 1 Nov and Sun 20 Dec 2026 (results in coach_notes.md section 4); the Sat 31 Oct mock ride used most of the loop. [Pat 14 Dec] All later 4DPs indoors (comparability).

#### C28: "ftp" v2 (komoot tour 3386583719, 8 Nov; route export via the third-party tool)
- Type: loop from home, 62.5 km, +142/-144 m, steepest 500 m about +3.3% / -3.3%, 82-139 m; closes at home.
- [Pat] Built from solid sections already ridden for an outdoor 60-min FTP test: start at about km 17, end anywhere before km 47 to about 50 depending on wind and form. (The first version of 8 Nov, 48.8 km, was too short: its loop from km 12.8 closed after 23.3 km.)
- Geometry (29 sharp turns, 0.46/km): km 2.7-9.2 6.5 km WSW (240°); corner cluster km 9.9-13.2 (eight turns); 13.2-15.7 2.5 km NW; 15.9-20.3 4.4 km NW (317°); test part from km 17: four turns at km 20.3 (-105°), 20.8 (+90°), 20.9 (-58°), 21.5 (-76°); 21.5-32.9 11.5 km S (172°, +0.5%) = the C1/C2 state-road stretch (bends at km 24.2/24.4, the intersection Pat flagged on 1 Nov at km 26.0); +94° at 32.9; 32.9-36.5 3.5 km W (262°); +82° at 36.5; 36.5-42.5 6.1 km N (358°, -0.3%); +86° at 42.5; 42.5-50.9 8.4 km E (96°, -0.3%); then -82°/+58° at 50.9/51.1, 2.2 km NE, +84° at 53.3, 6.5 km ENE (60°) and the last corners near home (km 59.8-60.5).
- [mine] Length check: 60 min at 170-190 W (Stages) covers about 30-31 km in calm air (model then 72 kg, CdA 0.38; on 1 Nov 10.0 km in 20 min at 183 W), so from km 17 the hour ends about km 47-48 on the E leg, with 3 km of buffer to the turn at km 50.9. Inside the hour: 7 sharp turns, four of them in the first 4.5 km (km 20.3-21.5, while still fresh), then three 90° corners about 11, 15 and 21 km in. Net +22 m from km 17 to 47 (barely noticeable).
- Wind: the legs nearly cancel (S 11.5 km, W 3.5 km, N 6.1 km, E 5-8 km): south wind = headwind on the long S leg and tailwind on the N leg; west wind = headwind on the W leg, tailwind on the E leg (the finish).
- Status: new on 8 Nov 2026, not ridden as a whole yet; the 60-min test was done indoors on 12 Nov (175.1 W), so this stays the outdoor option for a later hour test (a Sunday, for daylight and traffic; start by about 14:00 in late November, sunset about 16:30).

#### C2: "15km uninterrupted" (komoot tour 3335957752)
- Type: point-to-point, 15.0 km, +58 m; start near Langenich (50.867 N, 6.682 E, about 16 km from home), end near Gladbach (50.762 N, 6.659 E). Ride out, test, ride back.
- Geometry: south for 11.7 km (161-194°) at +0.2-0.7% (83 to 133 m); soft -48° at km 3.1; sharp +97° at km 11.7; then 3.3 km west.
- [Pat] Paved throughout. Open fields, no wind shelter. Km 0.8-11.6 is the same road as the C1 south stretch; he rode about 8 km of it in the 1 Nov 4DP.
- Good for: 20-min test and steady-state blocks in any wind (the effort ends before km 11.7 unless there is a strong northerly tailwind).

#### C3: "15km uninterrupted 2" (komoot tour 3335967084)
- Type: point-to-point, 15.0 km, +59 m; start near Brüggen/Gymnich (50.855 N, 6.731 E).
- Geometry: south with six direction changes (+49° km 0.3, -39° km 1.4, +38° km 3.6, +84° km 8.6, -84° km 10.3, +89° km 11.8); longest stretch 4.9 km (km 3.6-8.6).
- Good for: 20-min test in a headwind or calm only; a tailwind would carry him through the sharp bends.

#### C21: "20km uninterrupted" (komoot tour 3379318400)
- Type: point-to-point, 20.0 km, +44/-21 m, steepest 500 m +2.0%; start 50.8115 N, 6.5598 E (23.8 km west of home), end 50.6882 N, 6.7405 E.
- Geometry: 2 sharp turns (km 0.3, -67°; km 2.4, -56°), then 17.7 km straight SE (133°, +0.1%, km 2.4-20.0).
- Wind (133°): south wind = quartering headwind, west wind = tailwind. It is identical to the first 20 km of C22.
- Good for: 17.7 km without a sharp turn (only C17's 21 km straight is longer): a 20-min test in any wind (17.7 km covers even a strong tailwind) and steady state up to about 35 min. The start is about 24 km from home, which serves as the warm-up.
- Status: new on 5 Nov 2026, not ridden yet.

#### C22: "30km uninterrupted" (komoot tour 3379328216)
- Type: point-to-point, 30.0 km, +47/-62 m, steepest 500 m +2.0%; same start as C21, end 50.7588 N, 6.7951 E (about 12 km from home, near the start of C23).
- Geometry: km 0-20.3 as C21 (18.0 km SE straight), then +105° at km 20.3 and 9.7 km NNE (26°, -0.5%) to the end.
- Wind: SE leg as C21; NNE leg: south wind = tailwind, west wind = crosswind.
- Good for: two long steady-state blocks; ends on the way home.
- Status: new on 5 Nov 2026, not ridden yet.

#### C19: "uninterrupted loop (16km)" (komoot tour 3372490972; file of 9 Nov: loop only, route export via the third-party tool)
- Type: loop, 16.5 km, +23/-22 m (flat, 119-139 m, steepest 500 m +0.8%), closes within 19 m; start and end at 50.8027 N, 6.6870 E (15.3 km straight line from home), just before the corner between the ESE and SSE legs. [Pat, 9 Nov] The file now holds only the loop (the earlier komoot export, limited to start and end inside the Rhein-Erft-Kreis, included a 5.3 km approach from 50.8005 N, 6.7627 E).
- Geometry: 4 corners (km 0.1 +58° where the file starts just before the corner, 4.5 +96°, 8.0 +82°, 14.1 +80°); legs: 4.4 km SSE (164°, +0.4%), 3.5 km W (262°), 6.1 km N (358°, -0.3%), 2.5 km ESE (105°, -0.1%); no other bends of 35° or more.
- Wind: N leg: south = tailwind, west = crosswind; SSE leg: south = headwind; W leg: west = headwind; ESE leg: west = tailwind.
- Good for: steady state or a 20-min effort (9.5-10 km in calm air at 185 W = two legs and two corners); laps for longer blocks (one lap about 32-33 min at 30 km/h); about 15 km from home each way.
- Status: not ridden yet.

#### C4: Berrenrather Börde test loops 1-3 (komoot planner: loop 1 = 3335949710, loop 2 = 3335951013, loop 3 = 3319717819)
- Three small loops near Knapsack/Brüggen (start about 50.861 N, 6.782 E, 8.1 km from home), each with four corners of about 76-95°.
  - Loop 1: 3.9 km, +10 m, 1.02 corners/km, longest straight about 1.2 km; on a cycleway parallel to the K50 without direct traffic contact.
  - Loop 2: 3.6 km, +4 m, 1.11 corners/km, longest straight about 1.0 km.
  - Loop 3: 6.0 km, +13 m, 0.67 corners/km, longest straight about 2.1 km (2.1 km N, 1.2 km S/SSE legs). [Pat] It crosses the K50 twice in each direction; the crossings are easy to see but can cause short delays when cars pass.
- A 20-min effort covers about 9.5-10 km: roughly 6-7 corners on loop 3 versus about 10 on loop 1 (about 10 corners cost an estimated 2-3% of average power). Loop 3 is the best of the three.
- [Pat] The ride out can serve as a warm-up or for steady-state work.

### Endurance loops from home (by length)

#### C20: house loop to Hürth and back via the state road (strava_10km_house_loop.gpx)
- Type: loop from home, 10.0 km, +81/-82 m, 9 sharp turns; longest straights 2.1 km N (359°), 2.1 km WSW (248°), 1.9 km SSW (193°). [Pat] A very small cycling route (also runnable).
- The same route as Strava saved route S12 "Threshold Sprint 10km" (about 90% overlap).
- Good for: a short recovery spin or a quick opener ride.

#### C9: Road cycling 27km (komoot tour 3267868308)
- Type: loop from home, 27.4 km, +111/-116 m, steepest 500 m +4.9%, highest point 153 m.
- Geometry: 10 sharp turns (0.36/km); longest straights 10.3 km NNE (23°, -0.4%, from km 16.7), 6.3 km SW (231°, from km 2.8), 4.6 km SE (130°, from km 11.1).
- Wind (10.3 km straight): south = tailwind, west = quartering tailwind.
- Good for: a short loop with a 10 km straight for a steady block.
- Status: [Pat] ridden once.

#### C8: Road ride 44km (komoot tour 3213993327)
- Type: loop, 44.3 km, +176/-175 m, steepest 500 m +3.5%, highest point 136 m; start 0.7 km from home (50.8384 N, 6.8885 E).
- Geometry: 33 sharp turns (0.75/km); longest straights 5.0 km NE (54°, from km 36.6), 4.3 km NNE (from km 2.1, -0.8%), 4.1 km SSE (from km 32.5).
- Wind (5.0 km straight): south = quartering tailwind, west = tailwind.
- Good for: easy or moderate rides from the door; many corners, not for steady state.
- Status: [Pat] ridden twice on a route that follows it closely.

#### C15: Road cycling 50km (komoot tour 3216293914)
- Type: loop from home, 50.0 km, +178/-178 m, steepest 500 m +7.2%, highest point 160 m.
- Geometry: 18 sharp turns (0.36/km); longest straights 12.2 km NNE (22°, -0.4%, from km 36.4), 11.9 km NW (318°, from km 24.4), 5.8 km SSE (from km 2.6).
- Wind (12.2 km straight): south = tailwind, west = quartering tailwind.
- Good for: endurance ride with two 12 km straights for steady blocks.
- Status: [Pat] ridden once, soon after he got the road bike.

#### C11: Road cycling 60km (komoot tour 3280455509)
- Type: loop from home, 60.3 km, +184/-186 m, steepest 500 m +7.3%, highest point 159 m.
- Geometry: 17 sharp turns (0.28/km); longest straights 11.6 km NNW (331°, from km 24.8), 8.8 km SSE (163°, from km 0.5), 7.7 km WNW (291°, from km 36.4).
- Wind (11.6 km straight): south = tailwind, west = quartering headwind.
- Good for: endurance ride with 8-12 km straights and one short steeper climb.
- Status: not ridden yet.

#### C14: Road ride 60km, second 60 km route (komoot tour 3213949240)
- Type: loop from home, 60.0 km, +186/-197 m, steepest 500 m +7.2%, highest point 167 m.
- Geometry: 15 sharp turns (0.25/km); longest straights 15.7 km NW (323°, -0.2%, from km 41.5), 11.4 km SSW (210°, +0.6%, from km 7.6), 9.4 km NNE (17°, from km 32.0).
- Wind (15.7 km straight): south = tailwind, west = quartering headwind.
- Good for: endurance ride; the 15.7 km NW leg suits a steady block with a southerly wind at the back.
- Status: not ridden yet.

#### C29: Road cycling 59km (komoot tour 3401385578, made by Pat just before the 21 Nov ride; geometry below from the recorded track)
- Type: loop from home; komoot 58.7 km, +259 m (planned; Pat's file 'Road cycling 59km.gpx' in all_routes_22_11.zip: 58.7 km, +207 m by my smoothing, 36 sharp turns); the recorded track 60.6 km (Strava 60.4 km), +283/-277 m (60 m smoothing; the Edge recorded +367 m), steepest 500 m +4.7%, highest point 161 m; closes within 21 m.
- Geometry: 41 sharp turns (0.68/km); longest straights 8.9 km ESE (107°, km 36.6-45.5), 7.0 km NNW (341°, km 52.3-59.3), 5.0 km NNE (32°, -1.3%, km 46.2-51.2), 4.3 km WSW (253°, -0.9%, km 11.4-15.7).
- Wind (8.9 km straight): south = crosswind, west = tailwind.
- Overlap [mine, points within 40 m of a route in the zip]: about 72% lies on known routes (C11 40%, C27 35%, C25 28%, C1 27%); new roads mainly in km 5.9-25.4 (about 16 km).
- Good for: a 60 km endurance loop from the door; many corners (0.68/km), so not for long steady blocks.
- Segments on it (21 Nov): Such dir ein schnelles Hinterrad, Erp -> Friesheim, L33 Ost, Knallgas runter (segments_other.md; Knallgas runter in segments_bornheim.md); the Römersprint road is ridden in reverse (km 57.9-58.6), so no effort.
- Status: ridden Sat 21 Nov 2026 (60.4 km, Stages NP 157 W; 13 stops over 20 s, the longest 3.5 min at km 13.9). [Pat 22 Nov] A komoot tour, not shared before the ride; its GPX is in all_routes_22_11.zip [Pat 22 Nov].

#### C10: Speedy loop (62km) (komoot tour 3268834956)
- Type: loop from home, 62.0 km, +184/-195 m, steepest 500 m +4.9%, highest point 153 m.
- Geometry: 22 sharp turns (0.35/km); longest straights 12.6 km SE (131°, +0.2%, from km 16.8), 10.9 km NNE (24°, -0.4%, from km 50.6), 9.5 km N (353°, from km 37.8).
- Wind (12.6 km straight): south = quartering headwind, west = tailwind.
- [Pat] Few crossings in the loop section. C23 lies entirely on this route.
- Good for: endurance ride with three 9-13 km straights for 10-20 min steady blocks.
- Status: [Pat] ridden once.

#### C17: Road cycling 73km (komoot tour 3262741021)
- Type: loop from home, 73.7 km, +247/-251 m, steepest 500 m +7.1%, highest point 174 m.
- Geometry: 35 sharp turns (0.47/km); longest straights 21.1 km SW (218°, +0.5%, km 11.9-33.1), 7.0 km NNW (from km 37.8), 4.4 km N (from km 46.0).
- Wind (21.1 km straight): south = headwind, west = quartering headwind; the way back is downwind.
- Good for: a long steady state or a 20-min test on the 21 km straight.
- Status: not ridden yet; [plan 20 Nov] the base for the weekend long ride (75-85 km: C17 plus a few km); [Pat 22 Nov] the Sun 22 Nov long ride uses his own 85 km route instead (C30).

#### C30: Road cycling 85km / 86km (komoot tour 3402107035; Pat's file of 22 Nov, route export via the third-party tool; v2 'Road cycling 86km.gpx' in all_routes_22_11.zip)
- Type: loop from home, 85.2 km, +266/-267 m (komoot +323 m), steepest 500 m +5.4%, 59-160 m; closes at home; furthest point 23.1 km from home (km 38.8).
- Geometry: 46 sharp turns (0.54/km); longest straights 7.7 km SSW (208°, +0.4%, km 7.4-15.0), 7.7 km ENE (72°, -0.4%, km 45.9-53.6), 6.7 km WNW (287°, km 17.7-24.4), 6.5 km NNW (340°, km 75.9-82.4), 5.6 km SE (131°, km 59.0-64.6). Climbs: km 6-10 up the Ville (+90 m; steepest km 7.8-8.9, +36 m at 3.2%, 4.2% over 500 m) and km 70.3-71.2 (+29 m, up to 5.4%); descents of 4% or more at km 12.8-13.2 and km 74.3-75.3.
- Wind (the two 7.7 km straights): SSW leg: south = headwind, west = quartering headwind; ENE leg: south = crosswind, west = tailwind. Out to the west and north-west, back east: an east wind is a tailwind out and a headwind on km 39-54.
- Overlap [mine, points within 40 m]: about 91% on known routes (C25 34%, C27 33%, C29 29%, C16 26%, C18 25%, C1 23%); new roads km 1.7-2.9, 3.7-5.7 and 43.8-45.6 (about 5 km).
- Segments in riding direction: Kurfürsten Sprint km 0.6-1.1, Mount Phantasialand km 7.4-9.0, Knallgas runter km 74.6-75.4; in reverse: Otto-Wels-Sprint km 4.1-5.7, Erp -> Friesheim km 21.2-23.7.
  - [22 Nov, `segments_tool.on_route` on v2, start km] Kurfürsten Sprint and Kurfürsten Sprint lang 0.6, No10 revers 2.3, Mount Phantasialand 7.4, RM Phanta go 8.1, Swister Turm runter 12.8, Nörvenich 5 km TT 45.9, Nörvenich 6 km TT 47.5, Erdbeer-Radweg 57.6, Sprint von A553 zur A61 64.8, Mur von Metternich 71.7, Metternich Climb 71.8, Knallgas runter 75.8, Ortsschildsprint Brühl City 81.5; in reverse Otto-Wels-Sprint 5.7, Zum Swister Turm 13.5, Erp -> Friesheim 23.7.
- v2 [Pat 22 Nov, 12:06]: 86.4 km, +267 m, 49 sharp turns; it differs only at km 53.7-54.5 (past the ED petrol station in Gymnich, 15 m off at km 54.1: the refill) and km 57.1-60.8 (vs v1 km 56.2-59.6); the km figures below are v1.
- [Pat] Refill first planned just after km 55 in Dirmerzheim (v1 passes it at km 55.0); [Pat 22 Nov] the ED petrol station instead (slightly earlier, on the route). [mine; Sunday opening hours from Google Maps, 22 Nov] Alternatives on or near the route: JET petrol station Siemensstraße, Lechenich (24 h, about 60 m off at km 59.2); Esso Römerhofweg (Sun 08-22 h, 350 m off at km 58.7); ED petrol station Gymnich (Sun 08-21 h, 370 m off at km 53.6); Bäckerei Lennartz, Lechenich (Sun 07-17 h, 850 m off at km 57-59).
- Shortcuts [mine, straight-line gaps; check the roads]: km 18-22 to km 59-62 (Lechenich) 3.5-4.5 km = about 50 km in total; km 29 to km 42 about 4.5 km = about 75 km; from km 55 straight home about 9 km = about 65 km.
- Time [mine, model calibrated on the 21 Nov ride, factor 1.043]: about 3:36 h moving at 120 W (23.7 km/h) with a light ENE wind, about 4:00 h with stops; km 55 after about 2:13 h moving. Ridden 22 Nov: 3:36 h moving at 131 W with 29 stops (the model with his real power gives factor 1.049).
- Good for: an 80-90 km Z2 long ride, the rehearsal before the first 100 km; moderate corners.
- Segments: No10 revers is the Langenackerstraße in Brühl-Ost [Pat 22 Nov], early in the ride (Brühl-Ost is km 1-5).
- Status: ridden Sun 22 Nov 2026, the week-2 long ride (v2 with slight deviations [Pat]): start 12:57, 86.5 km, +424 m (Strava), 3:36 h moving at 131 W (NP 143), 4:21 h elapsed with 29 stops of 20 s or more (44 min; 9 min at km 31.6, about 9 min at the ED station); the full route, finish 17:17 (39 min after sunset); in all_routes_22_11.zip.
- [Pat 22 Nov] Roadworks on the Bonn-Brühler-Straße near the end (also on the 21 Nov ride); the wind barely noticeable.

#### C27: century (komoot tour 3379567079), Pat's plan for the first 100 km ride
- Current file [Pat 23 Nov]: komoot's own export (track points) of the same tour with changed waypoints: reversed on 22 Nov (home via the Rösberg descent, so the refill comes earlier, in Düren), and on 23 Nov the start via Heide (Knappschaftsstraße), km 27-33 via Eschweiler über Feld and the B 264 (Aachener Straße, Golzheim) and km 57-62 via the B 477 and Weilerweg (Disternich); the two waypoint spurs of 22 Nov are gone. 88% of it lies on the 22 Nov file. In `all_routes_22_11.zip` as century.gpx (23 Nov handover).
- Type: loop from home, 100.1 km, +262/-267 m (my smoothing), steepest 500 m +4.4% (km 80.4), steepest descent -7.2% over 500 m (km 88.8-89.3), 63-187 m; closes at home; furthest point 29.1 km from home at the refill (km 39.2, Düren-Rölsdorf).
- Geometry: 50 sharp turns (0.50/km); out west on the northern line (Liblar, Gymnich, Nörvenich, Golzheim, Düren: km 3-39), back east on the southern line (Kreuzau, the Vettweiß side, Disternich, Erftstadt-Friesheim, Weilerswist: km 40-80), up the Ville from Heimerzheim and down to Merten (km 80-90), home north via Brühl (km 90-100). Longest straights: 11.3 km ESE (115°, km 68.9-80.3), 9.0 km WSW (256°, km 14.5-23.6), 7.8 km WSW (241°, km 29.8-37.6), 7.0 km SSE (149°, km 40.2-47.2), 6.5 km WSW (240°, km 2.9-9.4). Climbs of 3% or more over 500 m: km 2.2 (+3.1%), km 39.5-40.3 (up to 4.0%, right after the refill), km 80.3-81.1 (up to 4.3%, the Ville).
- Wind [mine, time model at 120 W]: out west, back east, so an east wind is a tailwind out and a headwind for the second half (ESE 14 km/h: 1:24 h to the refill, 2:54 h back; the 11.3 km straight at km 69-80 points straight into it), a west wind the reverse (WSW 17 km/h: 2:14 / 2:12 h).
- Distance from home [mine, straight line, km of route : km from home]: 0:0, 10:8, 20:15, 30:22, 40:29, 50:24, 60:19, 70:12, 80:14, 90:8, 100:0.
- Time [mine, model factor 1.046, 23 Nov]: at 120 W 4:19 h moving with an ESE wind of 14 km/h, 4:08 calm, 4:27 WSW 17 km/h, 4:30 E 20 km/h, 4:32 SW 20 km/h; 115 W +5 min, 125 W -5 min. From an 11:15 start (moving only, ESE): km 25 12:08, the refill 12:39, km 75 14:31, km 89 15:11, home 15:34; add the stops ([Pat 22 Nov] target under 15-20 min).
- Time for Sat 5 / Sun 6 Dec [mine, 30 Nov; sunset 16:28 both days; `analysis_tools.py --plan`, 120 W]: 4:09 h calm, 4:14 h WNW 10 km/h, 4:21 h ESE 15 km/h; plus perhaps 2-3% for the cold air (0-3 C) and winter kit, not in the model; from 11:15 home 15:23-15:35 moving only; sunset 16:28 (civil dusk 17:07); start 11:00-11:30, 11:45 at the latest; every clock check 5 min earlier than for 29 Nov.
- Shortcuts [mine, straight-line gaps; check the roads]: km 15-20 to km 64.6 (6.6-7.1 km) = about 62-65 km in total; km 22-25 to km 53.5 (6.6-7.2 km) = about 76-78 km; from km 33 on no cut saves more than about 7 km.
- Refills [mine; OSM via Nominatim, 22 Nov; verify the Sunday hours]: JET, Nideggener Straße 175, Düren-Rölsdorf (km 39.2, 20 m off; Pat's waypoint; Sun 08-23 h); PM Friedrich-Ebert-Platz, Düren (km 37.0, 32 m, 24/7); Westfalen, Nikolaus-Otto-Straße, Düren-Kreuzau (km 41.4, 56 m; 05:30-21 h / 24/7); Markant Distelrath (km 35.1, 26 m); Total Morschenich (km 33.8, 30 m, 24/7). Earlier: Aral Bahnhofstraße 57, Hochkirchen/Nörvenich (km 23.8, 170 m); Aral Liblar (km 8.3). Later top-ups: Aral Bonner Straße 70, Weilerswist (km 74.4, 52 m, 24/7), Shell Parkallee 3, Weilerswist (km 74.5, 110 m), Shell Vorgebirgsstraße 97, Heimerzheim (km 81.2, 39 m), Shell Bonn-Brühler-Straße 6, Merten (km 90.2, 31 m), PM Pingsdorfer Straße 51, Brühl (km 96.8, 24/7).
- Segments on it [23 Nov, `segments_tool.on_route`, start km]: in riding direction Erp -> Friesheim 64.7, L33 Ost 70.2, Knallgas runter 88.7 (the Rösberg descent), Ortsschildsprint Brühl City 94.6; in reverse Kierberger Sprint 0.9, Liblarer -> Bleibtreu See 5.5, Erdbeer-Radweg 11.4, Nörvenich 6 km TT 20.7, Nörvenich 5 km TT 22.2, Kurfürsten Sprint and Kurfürsten Sprint lang 99.3.
- Overlap [mine, points within 40 m of the other routes in the zip]: 66% (C30 31%, C25 31%, C29 25%, C1 24%); not on any of them: km 22.3-49.6 (most of the stretch from Nörvenich via Düren to the Kreuzau side), km 61.3-63.3 and km 85.0-88.2 (the Ville above Rösberg).
- [Pat] The current plan for the first 100 km ride; he may adjust it. [Pat, 6 Nov] Planned for Sun 29 Nov (all weekends possible, Sundays preferred); [Pat 28 Nov] moved to Sun 6 Dec (provisional; Thursday's forecast decides; fallback Sun 13 Dec); sunset 16:28 on 6 Dec, 16:26 on 13 Dec. [Pat 9 Dec] Parked until a clearly good day (at least about 5 C, dry, ideally sunny), in the break or next year.
- [plan, 23 Nov; for 29 Nov, superseded: the plan for 6 Dec is in coach_notes.md section 7] Week 3, Sun 29 Nov: start 11:00-11:30 (11:45 at the latest), Stages 115-125 W (cap 135) evenly, no segment efforts, refill at the JET Rölsdorf; clock checks: km 25 by 13:00, leave the refill by 13:40 (coach_notes.md section 7). Sat 28: reconnaissance of km 80-100.
- Earlier versions of the tour: 5 Nov (101.4 km, +312 m, the reverse order: up the Ville first, out on the southern line, back on the northern one, refill Aral Nörvenich at km 77, furthest point 30.3 km from home at km 59.3); 22 Nov (100.0 km, the reversed order with two waypoint spurs, refill at km 38.0).
- Status: not ridden as a whole yet; parts were ridden on C30, C29 and C1.

#### C25: 100km 3 (komoot tour 3379365619)
- Type: loop from home, 100.4 km, +268/-269 m, steepest 500 m +4.2%, highest point 164 m; furthest point 25.3 km from home (route km 56.7).
- Geometry: 39 sharp turns (0.39/km); longest straights 10.2 km SSW (204°, +0.4%, km 0.5-10.7), 9.4 km ESE (103°, km 74.1-83.5), 7.5 km NNW (342°, km 51.4-58.9). Only climb of 3% or more: km 4.2 (1.6 km, +45 m).
- Wind (10.2 km straight): south = headwind, west = quartering headwind.
- Good for: a flatter 100 km alternative to C27.
- Status: new on 5 Nov 2026, not ridden yet.

#### C16: Road cycling 100km 2 (komoot tour 3257037426)
- Type: loop from home, 100.3 km, +595/-596 m, steepest 500 m +7.3%, highest point 415 m.
- Geometry: 52 sharp turns (0.52/km); longest straights 12.0 km NNE (21°, from km 75.9), 11.0 km NNE (23°, from km 87.9), 6.5 km SSE (from km 2.5).
- Wind (12.0 km straight): south = tailwind, west = quartering tailwind.
- Good for: a reference for a hilly 100 km.
- Status: not ridden yet.

#### C26: 111km (komoot tour 3379483490)
- Type: loop from home, 111.0 km, about +930-950 m (a 59 m elevation spike in the komoot data at km 65.8; with a median filter +927 m), steepest 500 m +9.9%, highest point 512 m; furthest point 40.9 km from home (route km 57.7, about 50.615 N, 6.439 E).
- Geometry: 68 sharp turns (0.61/km); longest straights 18.5 km WSW (243°, +0.9%, km 20.1-38.6), 10.9 km NNE (24°, km 99.6-110.5), 8.3 km NNE (km 83.9-92.2). Main climbs: km 40.5 (2.4 km, +108 m), km 43.5 (1.6 km, +68 m), km 45.6 (1.7 km, +73 m), km 53.9 (4.3 km, +226 m).
- Wind (18.5 km straight): south = quartering headwind, west = headwind on the way out; downwind home.
- Good for: a long hilly ride with real climbs. [mine] Better after the first 100 km than before it.
- [mine 28 Nov, tentative] The highest point (512 m near 50.615 N, 6.439 E) is about where the Kermeter direttissima segment tops out (513 m; Heimbach, far-away list in segments_other.md), so the km 53.9 climb is probably on or near it.
- Status: new on 5 Nov 2026, not ridden yet.

#### C31: Road cycling 120km (komoot tour 3409018165; Pat's GPX of 28 Nov, route export via the third-party tool)
- Type: loop from home, 119.3 km (komoot 119.4 km), +1010/-1012 m by my smoothing (komoot +1085 m; one 26 m single-point elevation spike at km 53.3 sits on a real steep ramp), steepest 500 m +15.7%, highest point 424 m (km 48.7, at Schmidt); furthest point 39.3 km from home (route km 49.1, about 50.667 N, 6.411 E).
- Distance from home [mine, straight line, route km : km]: 0:0, 10:8, 20:15, 30:24, 40:33, 50:39, 60:35, 70:31, 80:24, 90:16, 100:12, 110:8.
- Geometry: 74 sharp turns (0.62/km); longest straights 9.5 km WSW (243°, +1.4%, km 31.3-40.8), 9.3 km ENE (60°, -0.8%, km 69.9-79.2), 9.0 km ENE (62°, km 81.5-90.5), 8.8 km ESE (107°, km 92.4-101.2).
- Climbs [mine; komoot elevations]: km 42.6: 6.1 km +242 m (4.0%, 182 -> 424 m, steepest 500 m 7.7%); km 53.1: 1.9 km +143 m (7.5%, 226 -> 369 m) with about 0.8 km at about 14% (km 53.2-54.0, 232 -> 343 m in the raw points; steepest 500 m 15.7%); km 63.0: 3.2 km +169 m (5.3%, 155 -> 324 m, steepest 500 m 8.4%); km 73.4: 0.8 km +34 m.
- Segments [mine, tentative: length, grade and top match, but these to-do segments have no geometry yet]: the km 42.6 climb looks like 'Schmidt ganz und gar' (6.58 km, 4.0%, up to 415 m) and the km 53.1 climb ends at 369 m like 'Grillhütte Scheidbaum Climb' (2.22 km, 7.7%, 197-369 m). Tracked segments on it (`segments_tool.on_route`, start km): Erp -> Friesheim 93.1, L33 Ost 98.0, Knallgas runter 109.0 (the Rösberg descent), Ortsschildsprint Brühl City 114.7; in reverse Kierberger Sprint 0.9, Liblarer -> Bleibtreu See 5.2, Seestraße 6.5, Bonnstraße Climb 116.2.
- Power on the steep ramp [mine, physics at 68 kg]: at 14% 130 W gives about 4.7 km/h (37 rpm on 34x34), 180 W 6.5 km/h (52 rpm), 200 W 7.2 km/h (57 rpm), so about 6.5-7.5 min at 180-200 W (threshold or above), or walking: not compatible with a Z2 cap. The 7.5% average at 130-150 W is about 8.4-9.6 km/h (67-76 rpm), the 4% climb about 13.7-15.4 km/h.
- Wind (9.5 km WSW leg): west = headwind out, and the ENE legs bring him home downwind; south = quartering headwind out.
- Time [mine, model factor 1.046 from flat rides]: about 5:36 h moving at 120 W calm (5:29 at 125 W, 5:43 at 115 W) plus stops. In December (sunset 16:26-16:28) that means starting by about 10:30-10:45; at 300-424 m the Eifel is a few degrees colder than home (frost and ice in winter).
- Overlap [mine, `routes_tool.route_overlap`]: 67% on known routes (best 111km 32%, century 25%); new: km 48.5-74.3 (the Eifel part) and short pieces at km 8.4-11.5, 19.9-22.2, 80.4-81.5, 103.7-108.3.
- Good for: a hilly long ride and the Rureifel climbs (spring on, or a mild dry winter day). [mine] After the first 100 km; not a base-phase Z2 ride (the 14% ramp and about 30 min of climbing at 4% need tempo to threshold power).
- Status: new on 28 Nov 2026 (Pat), not ridden yet; in all_routes_28_11.zip.

#### C18: Road ride 150km (komoot tour 3214003257)
- Type: loop from home, 150.1 km, +847/-852 m, steepest 500 m +9.7%, highest point 511 m (some elevation spikes in the komoot data).
- Geometry: 66 sharp turns (0.44/km); longest straights 12.2 km ESE (from km 126.3), 10.1 km NNE (from km 139.5), 9.7 km SSW (from km 22.9).
- Good for: a reference for a very long ride (not planned).
- Status: not ridden yet.

### Loops away from home

#### C23: 30km loop (komoot tour 3379330088)
- Type: loop, 29.6 km, +52/-51 m, steepest 500 m +2.2%; start 50.7538 N, 6.8076 E (11.7 km from home); furthest point 16.3 km from home.
- Geometry: 8 sharp turns (0.27/km; turnarounds of -179° at km 1.1 and -148° at km 29.2); longest straights 10.2 km ESE (119°, km 1.1-11.3), 9.5 km N (353°, -0.2%, km 19.7-29.2), 4.0 km WNW (km 14.9-18.9), 3.7 km WSW (km 11.3-14.9).
- Wind: ESE leg: south = quartering headwind, west = tailwind; N leg: south = tailwind, west = crosswind.
- It lies entirely on C10 and about 93% on C24. The 11.7 km there serve as the warm-up.
- Good for: two 10 km steady-state legs.
- Status: new on 5 Nov 2026, not ridden yet.

#### C24: 50km loop (komoot tour 3379348878)
- Type: loop, 49.5 km, +94/-95 m, steepest 500 m +2.2% (no climb of 3% or more); start 50.7482 N, 6.8380 E (11.3 km from home); furthest point 21.7 km from home.
- Geometry: 15 sharp turns (0.30/km); longest straights 8.4 km ESE (105°, km 41.1-49.5), 7.6 km ENE (78°, km 32.2-39.8), 6.8 km ESE (123°, km 0.0-6.8), 5.0 km NW (km 15.2-20.2).
- Wind (8.4 km straight): south = crosswind, west = tailwind.
- Good for: a flat endurance loop (about 72 km with the ride there and back).
- Status: new on 5 Nov 2026, not ridden yet.

#### C32: 38 km loop (komoot tour 3409210047; Pat's GPX of 28 Nov)
- Type: loop away from home, 38.0 km, +70/-71 m by my smoothing (komoot +93 m), steepest 500 m +2.2%, highest point 141 m; start 50.7900 N, 6.7555 E, just south of Lechenich [Pat] (11.4 km WSW of home in a straight line), the same start as C33.
- Geometry: 14 sharp turns (0.37/km); longest straights 6.7 km ENE (77°, km 25.1-31.8), 6.2 km NW (324°, km 12.5-18.7), 4.6 km SW (215°, +0.7%, km 0-4.6), 3.7 km W (263°, km 6.0-9.7).
- Wind (6.7 km ENE leg): south = crosswind, west = tailwind; the W and SW legs at the start go into a west wind.
- Overlap [mine]: 87% on known routes (Road cycling 86km 51%, 100km 3 28%, century 25%, C24 24%); new only at the start and the end (km 0-3.3, 36.6-38.0). Segments on it: Nörvenich 5 km TT (km 26.5, forward).
- [Pat 29 Nov] Both C32 and C33 start just south of Lechenich, close enough to reach quickly for a time trial or an intense session there; no route from home to the start yet (just the loops).
- Time [mine]: about 1:32 h moving at 120 W calm; the ride to the start and back comes on top (by road probably 2 x 12-14 km [mine, not routed]).
- komoot sport type: touring bicycle (not road bike), so komoot may have chosen paths; Pat checks routes himself.
- Good for: a flat, quiet loop; [Pat] time trials or intense sessions near Lechenich; the 6.2-6.7 km straights suit steady-state blocks.
- Status: new on 28 Nov 2026 (Pat), not ridden yet; in all_routes_28_11.zip.

#### C33: 50 km loop 2 (komoot tour 3409219686; Pat's GPX of 28 Nov)
- Type: loop away from home, 50.1 km, +97/-98 m by my smoothing (komoot +124 m), steepest 500 m +2.2%, highest point 164 m; start 50.7900 N, 6.7551 E, just south of Lechenich [Pat] (11.5 km WSW of home), the same start as C32.
- Geometry: 19 sharp turns (0.38/km); longest straights 8.6 km E (81°, km 35.2-43.8), 8.0 km NNW (332°, km 18.1-26.1), 5.3 km WNW (303°, km 10.1-15.4), 4.7 km SW (215°, km 0-4.7).
- Wind (8.6 km E leg): south = crosswind, west = tailwind; the WNW leg goes into a west wind.
- Overlap [mine]: 61% on known routes (century 27%, 100km 3 25%, the 20 / 30 km uninterrupted routes 15% each; under 15% on C24 despite the similar name); new stretches km 0-3.3, 5.3-6.8, 7.3-10.0, 18.1-19.2, 25.1-28.2, 30.3-33.1, 33.4-37.1, 48.6-50.1. Segments on it: Nörvenich 5 km TT (km 38.5, forward).
- Time [mine]: about 2:02 h moving at 120 W calm, plus the ride to the start and back.
- komoot sport type: touring bicycle (as C32).
- Good for: a flat loop with two 8 km straights: [Pat] time trials or intense sessions near Lechenich, steady state.
- Status: new on 28 Nov 2026 (Pat), not ridden yet; in all_routes_28_11.zip.

### Intervals and segments

#### C7: Anaerobic 1-3 minute Power Intervals (komoot tour 3252126507)
- Type: loop from home, 23.3 km, +58/-62 m, steepest 500 m +2.9%; 22 sharp turns (0.95/km); longest straights 3.0 km ENE (64°, km 8.4-11.4), 2.9 km W (267°, from km 16.7), 2.4 km NW (308°, from km 20.4).
- [Pat] The 1-3 min intervals of the 4-week sprint plan (31 Aug-27 Sep) were done on the Hessenweg between Walberberg and Keldenich: quiet and straight, used in both directions; the usual wind (from the Walberberg side) is a tailwind towards Keldenich. Used about 5 times during that plan, never before it. [mine] The 3.0 km ENE stretch at km 8.4-11.4 (50.798 N, 6.927 E to 50.809 N, 6.965 E) matches it by position and heading.
- Good for: short hard intervals close to home; not for steady state.

#### C6: benchmark segments (moved to the segment docs on 6 Nov 2026)
- Segment definitions, PRs and every tracked effort now live in the segment docs (segments.md and the town files, built by `segments_tool.py`); the notes below are the older list, all of it now in those docs.
- Kurfürsten Sprint (0.48 km, 43 s) 305 W; Vochem Berg III (0.56 km, 4.9%, 1:25) 277 W; Flammgasse Climb (Bornheim, 0.57 km, 9.8%, 2:16) 270 W; Mount Phantasialand (1.56 km, 3.5%, 3:41) 248 W; Raus aus der Stadt (1.16 km, 1:55) 246 W.
- Kierberger Sprint (0.74 km): 279 W in 1:15 on 17 Oct (271 W in 1:09 on 27 Sep is still the best time).
- Theodor-Heuss Downforce (1.27 km descent): 256 W in 1:43 (27 Sep).
- Mühlenbach Climb (0.77 km, 4.2%): 192 W in 2:27 on 17 Oct, the first effort with a power meter (earlier 2:35 at about 169 W, estimated).
- Fischenich Ahoi (1.58 km, 3.5%): 4:42 at about 189 W (Aug, no power meter then).
- Fischenich Berg (1.05 km, +51 m): 175 s at 257 W (17 Oct): in segments.md since 8 Nov.
- Fischenich Berg Gleise -> Ampel (0.85 km, +42 m): 143 s at 261 W (17 Oct, PR 2:23): in segments.md since 8 Nov.
- Die UtkDoe Challenge (0.94 km, flat): 76 s at 283 W (8 Oct, PR).
- Not yet attempted: Vochem (8704202, 1.44 km, 3%; [Pat 8 Nov] the relevant one, not Vochem Climb) and the steep climbs (Venusberg (Die Mauer), Stationsweg Kreuzberg, Jennerstraße Climb, Climb zur Jugendakademie and 16 more in Bonn, Bornheim, the Siebengebirge and the Ahr valley): all in the to-do list of segments.md since 8 Nov.

### Special courses

#### C13: "segments to pr (60 s - 4 min)" (komoot tour 3312761158)
- Type: loop from home, 36.5 km, +234/-236 m, steepest 500 m +7.5%; 40 sharp turns (1.10/km); longest straights 4.1 km NNW (from km 12.2), 3.7 km S (from km 0.1), 2.7 km NW (from km 18.2).
- [Pat] Made for the 27 Sep segment challenge at the end of the 4-week sprint plan: PR attempts on segments near the 90 s goal duration with very easy riding in between; he did not ride all of them in the order of the route.
- Good for: segment hunting (60 s-4 min efforts); not for everyday rides.
- Status: ridden once (27 Sep, segment challenge).

### Strava saved routes (S, from the Strava export of 27 Oct)
Starred in Strava in August (18) and September (1); all start at or near home except S2 and S10. Not analysed in depth. Duplicates of existing entries are kept here only as a pointer (S4 = U4, S12 = C20).

| ID | Name | km | Ascent (m) | Start from home (km) | Sharp turns | Longest straight | Overlaps |
|---|---|---|---|---|---|---|---|
| S1 | Recovery Balance Gravel 30km | 29.4 | +169 | 0.0 | 27 | 3.2 km S | Same area as S3, S7, S11 |
| S2 | Leversbach | 101.0 | +511 | 7.8 | 32 | 15.7 km NE | - (top 330 m) |
| S3 | Threshold Endurance 32km | 31.8 | +187 | 0.0 | 27 | 4.3 km ENE | 80-86% shared with S1 |
| S4 | 10km progressive run | 10.0 | +74 | 0.1 | 16 | 1.5 km NNE | = U4 (run) |
| S5 | Threshold Sprint 10km 2 | 10.0 | +23 | 0.0 | 7 | 4.1 km N | - |
| S6 | Endurance Short 33km | 32.8 | +75 | 0.0 | 23 | 6.4 km SE | - |
| S7 | Recovery Balance 22km | 21.8 | +96 | 0.0 | 23 | 2.7 km ENE | Lies entirely on S1, S3 and S11 |
| S8 | Endurance Short 50km | 50.3 | +224 | 0.1 | 33 | 4.4 km WSW | - |
| S9 | Endurance Gravel 31km | 30.9 | +151 | 0.0 | 24 | 7.1 km SSE | - |
| S10 | Rhein ride | 28.1 | +6 | 9.4 | 3 | 13.0 km S | Rhine out-and-back (13 km each way) |
| S11 | Endurance Balance Gravel 40km | 40.1 | +172 | 0.0 | 29 | 4.0 km SSW | Contains S7 |
| S12 | Threshold Sprint 10km | 9.9 | +70 | 0.1 | 11 | 2.1 km S | = C20 (about 90%) |
| S13 | Threshold Short 15km | 15.1 | +112 | 0.0 | 14 | 2.6 km WSW | - |
| S14 | VO2 max intervals 32km | 32.0 | +176 | 0.0 | 17 | 5.1 km S | - |
| S15 | Threshold Endurance 1h10min | 29.6 | +129 | 0.7 | 18 | 8.3 km NNE | 82-97% shared with S17 |
| S16 | Recovery Balance 26km | 25.8 | +59 | 0.0 | 16 | 5.3 km NNE | - |
| S17 | Threshold Endurance 28km | 27.6 | +80 | 0.0 | 17 | 8.3 km NNE | See S15 |
| S18 | Threshold Balance MTB 20km | 19.4 | +144 | 0.6 | 25 | 2.3 km SSE | - |
| S19 | Threshold Short 13km | 12.9 | +34 | 0.0 | 12 | 3.4 km W | - |

## RUNNING

### U1: Schlosspark Brühl loop (main course)
- Loop of about 1.265 km by GPS (Strava/Samsung just above 1.25 km, komoot 1.30 km), flat, mostly gravel, a few sharper turns (about 3 per lap), no crossings or stops; start 2.4 km from home (50.8249 N, 6.9111 E). 4 laps are about 5.06-5.1 km: time the 5.0 km mark or let Strava pick the best 5K. Pacing per km only. Wet leaves and roots make the sharp turns slippery.
- Good for: 5K trials, hard runs, easy runs and the weekly long run (from 10 Nov, +1 lap a week): one lap takes about 7:35 at 6:00/km, so 6 laps about 45 min, 7 laps about 53 min, 10 laps about 76 min. On long runs the sharp turns add up: keep them easy on wet leaves.
- Status: the regular course (5K trial 23:30 on 28 Oct; first long run 10 Nov: 4 laps at 6:00/km, the phone died at 4.25 km; no run in week 2 because of rain; next 6 laps in week 3).

### U2: Heider Bergsee 5 km loop (komoot "heider bergsee 5k loop", tour 3353737868)
- 5.00 km, +30/-20 m, steeper ups and downs; harder than the Schlosspark.
- Good for: easy runs; not for a 5K trial.
- [Pat] Ridden several times on the MTB; best full lap 11:40.

### U8 (provisional): home -> Heider Bergsee -> home (Pat's run of 6 Dec, from the Strava track; no planned route file yet)
- 10.0 km, +63 m (Strava), once round the lake; more elevation than the Schlosspark, so not for fast running [Pat]; no closing time.
- Status: run 6 Dec 2026 in 57:00 moving (section 5 of coach_notes.md). [mine] Geometry not analysed yet: Pat's GPX (or komoot) would add it properly.

### U3: Heider Bergsee 10 km loop (komoot tour 3372509723)
- Loop, 10.0 km, +53/-53 m, steepest 500 m +2.5%; start 2.2 km from home (50.8309 N, 6.8707 E); 16 sharp turns, longest straight 1.3 km.
- Good for: a long easy run with small ups and downs; not for fast running.

### U4: house loop 10 km (strava_10k_house_loop.gpx; Strava saved route S4 "10km progressive run")
- Loop from home, 10.0 km, +72/-78 m, steepest 500 m +4.6%; 16 sharp turns, longest straight 1.6 km.
- [Pat] Roads to the forest/lake area, then gravel paths, then roads and paved paths back home.
- Good for: a 10 km run from the door.

### U5: Schlosspark to home (komoot tour 3406189727; Pat's file 'schlosspark_to_home_walkrun.gpx' of 25 Nov)
- One way from the Schlosspark (start 50.8247 N, 6.9120 E, by the U1 loop) home via the Nord-Süd-Weg: 3.14 km, +24/-2 m, steepest 500 m +3.4%, 4 sharp turns, longest straight 1.3 km NNW (+1.6%); 86% of it is on no other course.
- Good for: the run home after U1 laps (the Schlosspark closes at 17:00 from November to February [Pat 25 Nov]).
- Status: run on 25 Nov 2026 (5 laps of U1, then home: 8.85 km in total).

### U6: Heider Bergsee 7.5 km loop (komoot tour 3409184985; Pat's GPX of 28 Nov)
- Loop, 7.50 km, +35/-35 m by my smoothing (komoot +44 m), steepest 500 m +2.2%, highest point 116 m; start 50.8310 N, 6.8718 E (2.1 km from home in a straight line, the U3 start area); 12 sharp turns (1.6/km), longest straight 1.7 km W.
- Overlap [mine]: 95% on U7, about 70% on U3 and 67% on U2: the same forest and lake paths.
- Good for: an easy or long run with small ups and downs and no closing time; in winter daylight is the limit (sunset about 16:26-16:32 in December [mine]).
- Status: new on 28 Nov 2026 (Pat), not run yet; in all_routes_28_11.zip.

### U7: Heider Bergsee 8.75 km loop (komoot tour 3409186745; Pat's GPX of 28 Nov)
- Loop, 8.76 km, +35/-35 m by my smoothing (komoot +44 m), steepest 500 m +2.2%, highest point 116 m; start 50.8310 N, 6.8710 E (2.2 km from home); 14 sharp turns (1.6/km), longest straight 1.1 km NNW.
- U6 plus a 1.5 km extension (km 4.1-5.6, the only stretch not on U2, U3 or U6); 59% on U2, 58% on U3.
- Good for: the long-run build without the park's closing time (as U6).
- Status: new on 28 Nov 2026 (Pat), not run yet; in all_routes_28_11.zip.

### U9: Schlosspark loop with the castle part, 1.6 km (komoot tour 3429059252 "schlosspark 1.7 km loop"; Pat's GPX of 18 Dec, third-party route export)
- Loop, 1.675 km on komoot, 1.61 km by GPS (18 Dec: 4 laps of 1.603-1.620 km; komoot reads the park loops 3-4% long), flat (+6 m by my smoothing); the main part near the castle; komoot start 50.8251 N, 6.9106 E (about 2.4 km from home; Pat's 18 Dec run came in from the Kurfürstenstraße).
- Geometry: a rounded north-west corner (about 180° over about 140 m in three or four bends on the 18 Dec track; komoot draws it as right-angle steps), otherwise straight park avenues; 4 sharp turns by routes_tool.
- Strava: private segment "Schlosspark extended loop" (42652802, 1.607 km): 9:22 / 9:42 / 9:34 / 9:35 on 18 Dec (easy).
- Good for: easy and long runs with fewer laps than U1 (5.6 laps for 9 km); time a 5.0 km mark only by the phone (no whole-lap 5K).
- Status: run on 18 Dec 2026 (4 laps, 5:49 /km); added [Pat 18 Dec].

### U10: Schlosspark 900 m loop, open front part (komoot tour 3429070931 "schlosspark 900 m loop"; Pat's GPX of 18 Dec, komoot's own export)
- Loop, 0.889 km on komoot, 0.845 km by GPS [mine, 23-24 Dec: 5 laps of 839-848 m, the track within 1-2 m of komoot's line; komoot's extra 44 m are two small spurs in its north-west corner, a jog of about 20 m and back], flat; a long narrow rectangle. Run anticlockwise on 24 Dec: the east straight north about 290 m (344°), the north-west turn (about 180° in three or four bends over about 150 m, shared with U9), the west straight south about 250 m (164°), a corner of about 85°, the south leg east about 110 m (78°), a corner of about 95°. For lap pacing use 0.845 km (1500 m = 1.78 laps; a lap at 3:47 /km = 3:12, at 4:28 /km = 3:46).
- Geometry: [Pat 18 Dec] without the sharp turns of U1; the other two corners about 80-95°; the two 300 m straights suit strides and lap-timed reps.
- Good for: intervals by laps while the 400 m track is closed (21 Dec-6 Jan [Pat 18 Dec]): 1 lap per rep at 5000 m goal pace takes about 3:46 (4:28 /km); time-based reps (the 4 Jan 3-min VO2max reps); the 24 Dec benchmark.
- Wind: a WSW wind is a crosswind on both straights, a headwind in the north-west turn and a tailwind on the south leg; on 24 Dec (22-25 km/h in the open) it cost an estimated 1-2 s over 1500 m and 2-5 s over 3000 m [mine].
- Strava: private segment "Schlosspark short loop" (42674909, 846 m; the page shows 0.84 km) [Pat 25 Dec: created it, the last Schlosspark segment for now]: 7 efforts, PR 3:12 on 24 Dec (the first lap of the 1500 m, 3:47 /km), 3:44 / 3:56 / 4:02 in the 3000 m (the 4:02 includes the run-in to its start), 4:25 on 23 Dec (the easy lap with the strides), the 24 Dec warm-up lap 4:58 and a pass over the rest 11:24 (elapsed, with the timer paused); 4 tracked (segments_run.md).
- Status: added [Pat 18 Dec]; run 23 Dec (one lap with the strides) and 24 Dec (the benchmark: 1500 m 5:50, 3000 m 13:25).

## Template for new routes
```
#### <ID>: <name> (<source: komoot tour id / file name>)   (running courses: ###)
- Type: loop|point-to-point|out-and-back, distance, ascent/descent, steepest 500 m, highest point; start (coordinates, distance from home)
- Geometry: sharp turns, longest straights (km, heading, grade), climbs
- Wind: effect of south and west winds on the longest straight
- [Pat] notes (surface, crossings, traffic only when he mentions them)
- Good for / not good for
- Status: ridden on <dates> / not ridden yet
```
