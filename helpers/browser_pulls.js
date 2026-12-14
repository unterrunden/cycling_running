// browser_pulls.js (14 Dec 2026): read Pat's own data from intervals.icu, Garmin Connect and komoot in the Claude desktop app's built-in
// browser (Pat signs in there himself; the sessions persist). Read-only: GET requests on the sites' own web APIs, the same ones their
// pages use. Paste the whole file with the javascript tool on a tab of the matching site, then call one function; each returns text
// (compact CSV / JSON) for the chat, which goes into data/ (icu_activities.csv, icu_wellness.csv, garmin_activities.csv,
// icu_settings.json, garmin_settings.json). Never returned or stored: e-mail, birth date, API keys, tokens, other people's data.
// IDs: intervals.icu athlete i709812; Garmin device 3618300574 (Edge 540); komoot user 6044500860509.
// Status: every request and parser ran in the 14 Dec session as single snippets; this file assembles them (first full run: check the output).

// ---- intervals.icu (tab on https://intervals.icu, signed in) ----
// The cookie session cannot use /api/v1 (401) or the JSON activity list (returns [] without the page's token); the CSV exports work.
async function icuPull(what = 'all') {
  const J = { Accept: 'application/json' }, out = {};
  const pick = (o, ks) => Object.fromEntries(ks.filter((k) => k in o).map((k) => [k, o[k]]));
  if (what === 'all' || what === 'settings') {
    const a = (await (await fetch('/api/athlete?deviceClass=desktop', { headers: J })).json()).athlete;
    out.settings = { id: a.id, weight: a.icu_weight, resting_hr: a.icu_resting_hr,
      bikes: (a.bikes || []).map((b) => [b.name, Math.round(b.distance / 100) / 10]),
      sport: a.sportSettings.map((s) => pick(s, ['types', 'ftp', 'indoor_ftp', 'w_prime', 'p_max', 'lthr', 'max_hr', 'hr_zones',
        'power_zones', 'threshold_pace', 'pace_zones', 'mmp_model', 'updated'])) };
  }
  if (what === 'all' || what === 'activities') {
    const t = await (await fetch('/api/athlete/' + (out.settings ? out.settings.id : 'i709812') + '/activities.csv')).text();
    const R = icuParseCSV(t.trim()), H = R[0], ix = (k) => H.indexOf(k);
    const ks = ['id', 'start_date_local', 'type', 'moving_time', 'elapsed_time', 'distance', 'icu_training_load', 'power_load', 'hr_load',
      'pace_load', 'icu_intensity', 'icu_average_watts', 'icu_normalized_watts', 'average_heartrate', 'max_heartrate', 'icu_rpe', 'icu_ftp',
      'icu_eftp', 'icu_pm_cp', 'icu_pm_w_prime', 'icu_pm_ftp', 'icu_pm_p_max', 'icu_fitness', 'icu_fatigue', 'icu_hrrc', 'trainer', 'gear'];
    const rd = (k, v) => { if (v === '' || v == null) return ''; if (['id', 'start_date_local', 'type', 'gear', 'trainer'].includes(k)) return v.replace(/,/g, ' ');
      const x = +v; if (isNaN(x)) return v; return ['icu_intensity', 'icu_fitness', 'icu_fatigue'].includes(k) ? String(Math.round(x * 10) / 10) : String(Math.round(x)); };
    out.activities = [ks.join(',')].concat(R.slice(1).reverse().map((r) => ks.map((k) => rd(k, r[ix(k)])).join(','))).join('\n');
  }
  if (what === 'all' || what === 'wellness') {
    const L = (await (await fetch('/api/athlete/i709812/wellness.csv')).text()).trim().split('\n'), H = L[0].split(',');
    const ks = ['date', 'weight', 'restingHR', 'vo2max', 'ctl', 'atl', 'Ride_eftp'];
    const f = (v, d) => (v === '' || v == null ? '' : isNaN(+v) ? v : String(Math.round(+v * 10 ** d) / 10 ** d));
    const rows = L.slice(1).reverse().map((l) => { const c = l.split(','); return ks.map((k, j) => f(c[H.indexOf(k)], j === 0 ? 0 : 1)); })
      .filter((v) => v.slice(1).some((x) => x !== '') && !(v[4] === '0' && v[5] === '0'));
    out.wellness = [ks.join(',')].concat(rows.map((v) => v.join(','))).join('\n');
  }
  return what === 'all' ? JSON.stringify(out.settings) + '\n\n' + out.activities + '\n\n' + out.wellness : (out[what] && typeof out[what] !== 'string' ? JSON.stringify(out[what]) : out[what]);
}
function icuParseCSV(t) {
  const rows = []; let row = [], f = '', q = false;
  for (let i = 0; i < t.length; i++) { const c = t[i];
    if (q) { if (c === '"') { if (t[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true; else if (c === ',') { row.push(f); f = ''; } else if (c === '\n') { row.push(f); rows.push(row); row = []; f = ''; } else if (c !== '\r') f += c; }
  if (f !== '' || row.length) { row.push(f); rows.push(row); } return rows;
}

// The CSV exports can lag edits (14 Dec: an RPE and two resting HR fixes showed at once in the per-activity / per-day JSON, while
// activities.csv and wellness.csv still had the old values): confirm edited values with icuCheck before trusting a fresh CSV.
async function icuCheck(activityIds = [], dates = []) {
  const J = { Accept: 'application/json' }, out = [];
  for (const id of activityIds) { const j = await (await fetch('/api/activity/' + id, { headers: J, cache: 'no-store' })).json();
    out.push(['act', id, (j.start_date_local || '').slice(0, 10), 'rpe', j.icu_rpe, 'feel', j.feel, 'load', j.icu_training_load].join('|')); }
  for (const d of dates) { const j = await (await fetch('/api/athlete/i709812/wellness/' + d, { headers: J, cache: 'no-store' })).json();
    out.push(['day', d, 'restingHR', j.restingHR ?? '', 'weight', j.weight ?? '', 'vo2max', j.vo2max ?? '', 'ctl', Math.round((j.ctl || 0) * 10) / 10,
      'atl', Math.round((j.atl || 0) * 10) / 10].join('|')); }
  return out.join('\n');
}

// ---- Garmin Connect (tab on https://connect.garmin.com, signed in) ----
// The gc-api needs the page's CSRF meta token as the 'connect-csrf-token' header.
async function garminPull(what = 'all', limit = 100) {
  const H = { Accept: 'application/json', 'connect-csrf-token': (document.querySelector('meta[name="csrf-token"]') || {}).content || '' };
  const g = async (u) => { const r = await fetch(u, { headers: H }); return r.status === 200 ? r.json() : 'HTTP ' + r.status; };
  const out = {}, today = new Date().toISOString().slice(0, 10);
  if (what === 'all' || what === 'settings') {
    const us = await g('/gc-api/userprofile-service/userprofile/user-settings');
    const u = us.userData || {};
    out.settings = { weight_kg: u.weight / 1000, height: u.height, vo2max_cycling: u.vo2MaxCycling, vo2max_running: u.vo2MaxRunning,
      hr_zones: await g('/gc-api/biometric-service/heartRateZones'), power_zones: await g('/gc-api/biometric-service/powerZones/sports/all'),
      devices: ((await g('/gc-api/device-service/deviceregistration/devices')) || []).map((d) => [d.productDisplayName, d.currentFirmwareVersion, d.deviceId]),
      ftp_history: ((await g('/gc-api/biometric-service/stats/functionalThresholdPower/range/2026-08-01/' + today + '?sport=CYCLING&aggregation=daily&aggregationStrategy=LATEST')) || []).map((x) => [x.from, x.value]),
      lthr_history: ((await g('/gc-api/biometric-service/stats/lactateThresholdHeartRate/range/2026-08-01/' + today + '?sport=CYCLING&aggregation=daily&aggregationStrategy=LATEST')) || []).map((x) => [x.from, x.value]) };
    const mm = await g('/gc-api/metrics-service/metrics/maxmet/daily/2026-08-01/' + today); let prev = null; out.settings.vo2max_changes = [];
    for (const d of mm || []) { const c = d.cycling || d.generic; if (c && c.vo2MaxPreciseValue !== prev) { out.settings.vo2max_changes.push([c.calendarDate, c.vo2MaxPreciseValue]); prev = c.vo2MaxPreciseValue; } }
  }
  if (what === 'all' || what === 'activities') {
    const A = await g('/gc-api/activitylist-service/activities/search/activities?limit=' + limit + '&start=0');
    const ks = ['activityId', 'startTimeLocal', 'typeKey', 'distance', 'duration', 'movingDuration', 'elapsedDuration', 'avgPower', 'normPower', 'maxPower',
      'averageHR', 'maxHR', 'aerobicTrainingEffect', 'anaerobicTrainingEffect', 'activityTrainingLoad', 'vO2MaxValue', 'trainingStressScore',
      'intensityFactor', 'deviceId', 'manufacturer'];
    const rd = (k, v) => (v == null ? '' : typeof v === 'number' ? (['aerobicTrainingEffect', 'anaerobicTrainingEffect', 'intensityFactor'].includes(k)
      ? String(Math.round(v * 100) / 100) : String(Math.round(v))) : String(v).replace(/,/g, ' '));
    out.activities = [ks.join(',')].concat(A.slice().reverse().map((a) => ks.map((k) => rd(k, k === 'typeKey' ? (a.activityType || {}).typeKey : a[k])).join(','))).join('\n');
  }
  return what === 'all' ? JSON.stringify(out.settings) + '\n\n' + out.activities : (typeof out[what] === 'string' ? out[what] : JSON.stringify(out[what]));
}

// ---- komoot (tab on https://www.komoot.com, signed in) ----
// Planned and recorded tours of Pat's account: id|date|changed|sport|m|up m|s|name|status. GPX of one planned tour (own account; for
// a route outside his unlocked regions komoot may refuse): '/api/v007/tours/<id>.gpx' - too large to return through the chat, so a
// GPX goes through a download into a folder Claude can stage (ask Pat first: downloads need his OK).
async function komootTours(uid = '6044500860509', types = ['tour_planned', 'tour_recorded']) {
  const out = [];
  for (const ty of types) {
    let page = 0, all = [];
    while (page < 20) {
      const r = await fetch('/api/v007/users/' + uid + '/tours/?type=' + ty + '&sort_field=date&sort_direction=desc&limit=50&page=' + page, { headers: { Accept: 'application/hal+json' } });
      if (r.status !== 200) { out.push(ty + '|HTTP ' + r.status); break; }
      const T = ((await r.json())._embedded || {}).tours || []; all = all.concat(T); if (T.length < 50) break; page++;
    }
    out.push(ty + '|' + all.length);
    for (const t of all) out.push([t.id, (t.date || '').slice(0, 10), (t.changed_at || '').slice(0, 10), t.sport, Math.round(t.distance),
      Math.round(t.elevation_up || 0), Math.round(t.duration || 0), (t.name || '').replace(/\|/g, '/'), t.status].join('|'));
  }
  return out.join('\n');
}
'loaded: icuPull, icuCheck, garminPull, komootTours';
