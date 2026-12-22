// strava_browser.js (v5, 20 Dec 2026; v4 10 Dec): read Pat's Strava segment data in his own Chrome (Claude in Chrome extension) or in the Claude desktop
// app's built-in browser (signed in to Strava since 14 Dec; the same calls, javascript tool on a strava.com tab), slowly paced.
// Use: open any strava.com page in a tab of the Claude tab group while Pat is signed in, paste this file with the javascript tool, then
//   patSyncStart([...ids], {private: [42621843], me: '<his Strava display name>'})       new segments: page + effort history (M / E lines)
//   patSyncStart([...ids], {pageOnly: true, me: '<display name>'})                      rank refresh: the page only (P lines)
//   patSyncStart([...ids], {historyOnly: true})                                         after a ride: his efforts only (H / E lines)
//     [v4, Pat 10 Dec: refresh right after each ride, only the segments ridden: segments_tool.ride_refresh_plan(connector result)
//      gives the IDs for the history run and the few pages to read (a new PR or no rank yet)]
//   patSyncStatus()  -> progress (state, done / total, requests, last id, errors, minutes)
//   patSyncDump()    -> writes the lines not yet read into the tab as one <pre>; read them with get_page_text, save them (lines_NN.txt)
//   patSyncRestore() -> v5: the lines of the last run from localStorage (after a closed tab), then patSyncDump()
// v5 (20 Dec): a private segment is recognised from the page: the words 'Private Segment' AND the segment's own count 'attempts by 1 person'
// (the first 'attempts by N' on the page). 'Private Segment' is in every segment page's text, and 'attempts by 1 person' can appear further
// down, so either test alone flagged all 32 public segments of 20 Dec (segments_tool fixes such lines: people > 1 = public). opt.private still forces it. Pat's private segments get no rank (the leaderboard shows only him).
// 'me' (for the Local Legend check) comes from the Strava connector's get_athlete_profile at run time: no names are stored in the repo.
// Without it the Local Legend field stays empty.
// Pacing [Pat 9 Dec: Strava once blocked him for a day; 9 Dec: HTTP 429 after about 120 requests in 10 min at 2.6-4 s gaps, and still
// 429 twenty minutes later]: one request at a time, 13-17 s apart (about 60 requests per 15 min), at most 'max' requests per run
// (default 50), and the job STOPS at the first 429 / 403 (no retry: wait at least several hours, better until the next day). New
// segments cost two requests, a page-only refresh one. Keep the tab open and visible.
// Lines (parsed by segments_tool.parse_strava_lines, which checks n and sum per segment):
//   M|id|type|private|name|town|km|gain|grade|lo|hi|diff|cat|attempts|people|place|of|ll|ll_n|n|sum
//     (type Ride / Run; place / of = his current leaderboard place / athletes; ll = he is the Local Legend, ll_n = his 90-day efforts;
//      n = his effort count, sum = the elapsed seconds of all his efforts: a checksum after copying)
//   E|id|activity|start local (to the second since v4; v3 cut the seconds)|elapsed s|moving s|W|HR|HR max|cadence|his own rank
//   H|id|n|sum (history only; the checksum as in M), followed by its E lines
//   P|id|...same as M up to ll_n...|n (Segment Efforts on the page)|PR text (All-Time PR on the page)
//     The P fields 'Segment Efforts' and 'All-Time PR' were read from the page text on 9 Dec but the P mode itself is untested: check the
//     first two P lines against the Strava pages before trusting the rest. A changed effort count means: fetch that segment's history.
// Only Pat's own data and the segment's public stats are kept (no other athletes' names). The segment's own line is available too
// (/stream/segments/<id>?streams[]=latlng&streams[]=distance&streams[]=altitude) but not needed: reference lines are cut from his rides.

function patSyncStart(ids, opt = {}) {
  const PRIV = new Set(opt.private || []), ME = opt.me || '', PAGE = !!opt.pageOnly, HIST = !!opt.historyOnly;
  const g0 = opt.gap ?? 13000, g1 = opt.jitter ?? 4000, MAX = opt.max ?? 50;
  window.__pj = { lines: [], done: 0, total: ids.length, errs: [], state: 'running', t0: Date.now(), last: null, req: 0 };
  window.__dumped = 0;
  // v5: a copy of the lines in localStorage every 5 s, so a closed tab loses nothing (20 Dec: the tab vanished after 37 requests and
  // 95 unread lines were lost); patSyncRestore() in a new strava.com tab brings them back.
  clearInterval(window.__saver);
  window.__saver = setInterval(() => { try { localStorage.setItem('patSync_lines', JSON.stringify({ t: Date.now(), state: window.__pj.state,
    req: window.__pj.req, done: window.__pj.done, lines: window.__pj.lines })); } catch (e) {} if (window.__pj.state !== 'running') clearInterval(window.__saver); }, 5000);
  (async () => {
    const J = { Accept: 'application/json', 'X-Requested-With': 'XMLHttpRequest' };
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const gap = () => sleep(g0 + Math.random() * g1);
    const num = (x) => (x == null ? '' : String(parseFloat(String(x).replace(/,/g, ''))));
    const clean = (s) => (s || '').replace(/\|/g, '/').trim();
    async function get(url, json) {
      if (window.__pj.req >= MAX) { window.__pj.state = 'batch limit'; throw new Error('batch limit'); }
      window.__pj.req++;
      const r = await fetch(url, { headers: json ? J : { Accept: 'text/html' } });
      if (r.status === 200) return json ? r.json() : r.text();
      window.__pj.errs.push(url + ' ' + r.status);
      if (r.status === 429 || r.status === 403) { window.__pj.state = 'blocked ' + r.status; throw new Error('blocked'); }
      return null;
    }
    for (const id of ids) {
      if (window.__pj.stop) { window.__pj.state = 'stopped'; break; }
      try {
        if (HIST) {
          const h = await get('/athlete/segments/' + id + '/history', true);
          const E = ((h && h.efforts) || []).slice().sort((a, b) => (a.start_date < b.start_date ? -1 : 1));
          const n = h ? (h.athlete_effort_count ?? E.length) : '', sum = E.reduce((a, x) => a + (x.elapsed_time || 0), 0);
          window.__pj.lines.push(h ? ['H', id, n, sum].join('|') : ['H', id, 'ERR'].join('|'));
          for (const x of E) window.__pj.lines.push(['E', id, x.activity_id_str, (x.start_date_local || '').slice(0, 19), x.elapsed_time,
            x.moving_time, x.avg_watts == null ? '' : Math.round(x.avg_watts * 10) / 10, x.avg_hr == null ? '' : Math.round(x.avg_hr),
            x.max_hr == null ? '' : Math.round(x.max_hr), x.avg_cadence == null ? '' : Math.round(x.avg_cadence), x.athlete_rank ?? ''].join('|'));
          window.__pj.done++; window.__pj.last = id; await gap(); continue;
        }
        const html = await get('/segments/' + id, false); let M = null;
        if (html) {
          const doc = new DOMParser().parseFromString(html, 'text/html');
          const t = (doc.body.textContent || '').replace(/\s+/g, ' ');
          const g = (re) => { const m = t.match(re); return m ? m[1] : null; };
          const title = doc.title || '', dist = t.match(/Distance\s*([\d.,]+)\s*(km|m)(?![a-z])/);
          const ll = t.match(/Most Efforts\s*(.{1,80}?)\s*Local Legend\s*-?\s*([\d,]+)\s*efforts/);
          const type = (title.match(/Strava (\w+) Segment/) || [])[1] || '', isLL = !!(ME && ll && ll[1].includes(ME));
          M = [PAGE ? 'P' : 'M', id, type, (PRIV.has(id) || (/Private Segment/.test(t) && num(g(/attempts by ([\d,]+) (?:people|person)/)) === '1')) ? 1 : 0, clean(title.split(' | ')[0]), clean((title.match(/Segment in ([^,|]+)/) || [])[1]),
            dist ? (dist[2] === 'km' ? num(dist[1]) : String(parseFloat(dist[1]) / 1000)) : '',
            num(g(/Elevation Gain\s*(-?[\d.,]+)\s*m/)), num(g(/Avg Grade\s*(-?[\d.,]+)\s*%/)), num(g(/Lowest Elev\s*(-?[\d.,]+)\s*m/)),
            num(g(/Highest Elev\s*(-?[\d.,]+)\s*m/)), num(g(/Elev Difference\s*(-?[\d.,]+)\s*m/)), g(/Climb Category\s*(HC|[1-4])/) || '',
            num(g(/([\d,]+) attempts by/)), num(g(/attempts by ([\d,]+) (?:people|person)/)), num(g(/MY CURRENT PLACE\s*([\d,]+)\s*\//i)),
            num(g(/MY CURRENT PLACE\s*[\d,]+\s*\/\s*([\d,]+)/i)), isLL ? 1 : 0, isLL ? num(ll[2]) : ''];
          if (PAGE) M.push(num(g(/Segment Efforts\s*([\d,]+)/)), clean(g(/All-Time PR\s*(\d{1,2}:\d{2}(?::\d{2})?|\d+\s*s)/)));
        }
        if (PAGE) {
          window.__pj.lines.push(M ? M.join('|') : ['M', id, 'ERR'].join('|'));
        } else {
          await gap();
          const h = await get('/athlete/segments/' + id + '/history', true);
          const E = ((h && h.efforts) || []).slice().sort((a, b) => (a.start_date < b.start_date ? -1 : 1));
          const n = h ? (h.athlete_effort_count ?? E.length) : '', sum = E.reduce((a, x) => a + (x.elapsed_time || 0), 0);
          if (M) { M.push(n, sum); window.__pj.lines.push(M.join('|')); } else window.__pj.lines.push(['M', id, 'ERR'].join('|'));
          for (const x of E) window.__pj.lines.push(['E', id, x.activity_id_str, (x.start_date_local || '').slice(0, 19), x.elapsed_time,
            x.moving_time, x.avg_watts == null ? '' : Math.round(x.avg_watts * 10) / 10, x.avg_hr == null ? '' : Math.round(x.avg_hr),
            x.max_hr == null ? '' : Math.round(x.max_hr), x.avg_cadence == null ? '' : Math.round(x.avg_cadence), x.athlete_rank ?? ''].join('|'));
        }
      } catch (e) {
        window.__pj.errs.push(id + ' ' + String(e).slice(0, 80));
        if (window.__pj.state !== 'running') break;                        // blocked or batch limit: stop, the segment is not counted
      }
      window.__pj.done++; window.__pj.last = id;
      await gap();
    }
    if (window.__pj.state === 'running') window.__pj.state = 'done';
  })();
  return 'started ' + ids.length + (PAGE ? ' (page only)' : HIST ? ' (history only)' : '');
}

function patSyncStatus() {
  const p = window.__pj;
  return JSON.stringify({ state: p.state, done: p.done, total: p.total, req: p.req, last: p.last, lines: p.lines.length,
    dumped: window.__dumped, errs: p.errs.slice(-3), min: ((Date.now() - p.t0) / 60000).toFixed(1), hidden: document.hidden });
}

function patSyncRestore() {
  const j = JSON.parse(localStorage.getItem('patSync_lines') || 'null');
  if (!j) return 'nothing stored';
  window.__pj = { lines: j.lines, done: j.done, total: j.done, errs: [], state: 'restored (' + j.state + ')', t0: j.t, last: null, req: j.req };
  window.__dumped = 0;
  return 'restored ' + j.lines.length + ' lines from ' + new Date(j.t).toLocaleTimeString() + ', state ' + j.state + ', ' + j.req + ' requests';
}

function patSyncDump() {
  const p = window.__pj, a = window.__dumped || 0, b = p.lines.length; window.__dumped = b;
  const pre = document.createElement('pre'); pre.textContent = p.lines.slice(a, b).join('\n');
  document.body.innerHTML = ''; document.body.appendChild(pre);
  return JSON.stringify({ chunk: [a, b], chars: pre.textContent.length, done: p.done, state: p.state });
}
