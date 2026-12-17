"""Regenerate web/index.html with the sample network JSON embedded.

Run after editing data/sample_network.json:

    python3 scripts/build_web.py

The page is fully static (no server, no fetch), so the data has to be
embedded. Embedding from the same JSON file the Python core reads keeps
the two from drifting apart. SAMPLE DATA: fictional Riverton.
"""

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CalmCommute — sensory-friendly trip planner (sample data)</title>
<style>
  :root {
    --bg: #f6f4ef; --card: #fffdf8; --ink: #1f2a2e; --muted: #4b5a5e;
    --accent: #0f766e; --accent-ink: #ffffff; --border: #cfd8d3;
    --warn-bg: #fdf3d7; --warn-ink: #5c4a08; --focus: #b45309;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--ink);
    font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
    line-height: 1.55;
  }
  main { max-width: 880px; margin: 0 auto; padding: 1rem 1rem 3rem; }
  .banner {
    background: var(--warn-bg); color: var(--warn-ink);
    border: 1px solid #e3cf8a; border-radius: 10px;
    padding: 0.7rem 1rem; font-weight: 600;
  }
  h1 { font-size: 1.9rem; margin: 1.2rem 0 0.3rem; }
  .lede { color: var(--muted); margin-top: 0; max-width: 62ch; }
  .card {
    background: var(--card); border: 1px solid var(--border);
    border-radius: 14px; padding: 1rem 1.2rem; margin: 1rem 0;
  }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
  @media (max-width: 620px) { .grid { grid-template-columns: 1fr; } }
  label, legend { font-weight: 650; display: block; margin-bottom: 0.35rem; }
  select, input[type="time"], input[type="number"] {
    width: 100%; padding: 0.6rem; font: inherit; color: var(--ink);
    background: #fff; border: 1.5px solid var(--border); border-radius: 8px;
  }
  fieldset { border: 0; padding: 0; margin: 1rem 0 0; }
  .prefs { display: flex; flex-wrap: wrap; gap: 0.5rem; }
  .prefs label {
    font-weight: 550; border: 1.5px solid var(--border); border-radius: 999px;
    padding: 0.45rem 0.9rem; cursor: pointer; background: #fff; margin: 0;
  }
  .prefs input { accent-color: var(--accent); margin-right: 0.35rem; }
  .prefs label:has(input:checked) {
    background: var(--accent); color: var(--accent-ink); border-color: var(--accent);
  }
  button {
    font: inherit; font-weight: 700; cursor: pointer; margin-top: 1.1rem;
    background: var(--accent); color: var(--accent-ink);
    border: 0; border-radius: 10px; padding: 0.75rem 1.6rem;
  }
  :focus-visible { outline: 3px solid var(--focus); outline-offset: 2px; }
  .summary { font-size: 1.12rem; font-weight: 700; }
  ol.steps li { margin: 0.55rem 0; }
  .expect { color: var(--muted); }
  .leaveby { font-weight: 700; }
  .hint { color: var(--muted); font-size: 0.92rem; }
  svg { width: 100%; height: auto; display: block; }
  .station-label { font-size: 2.6px; fill: var(--ink); }
  @media (prefers-reduced-motion: reduce) {
    * { transition: none !important; animation: none !important; }
  }
</style>
</head>
<body>
<main>
  <p class="banner">SAMPLE DATA — Riverton is a fictional city invented for
  this demo. This is not live transit information; do not use it for real travel.</p>

  <h1>CalmCommute</h1>
  <p class="lede">Most trip planners optimise for speed. This one lets you
  optimise for how a trip <em>feels</em>: step-free only, quieter and less
  crowded, fewest changes — with plain-language directions, landmarks, and
  a “what to expect” note for every leg.</p>

  <form class="card" id="planner">
    <div class="grid">
      <div>
        <label for="origin">From</label>
        <select id="origin" name="origin"></select>
      </div>
      <div>
        <label for="destination">To</label>
        <select id="destination" name="destination"></select>
      </div>
      <div>
        <label for="time-band">When</label>
        <select id="time-band" name="time-band">
          <option value="morning_peak">Morning peak</option>
          <option value="midday" selected>Midday</option>
          <option value="evening_peak">Evening peak</option>
          <option value="evening">Evening</option>
        </select>
      </div>
      <div>
        <label for="arrive-by">Arrive by (optional)</label>
        <input type="time" id="arrive-by" name="arrive-by" value="09:30">
      </div>
      <div>
        <label for="buffer">Buffer minutes (optional)</label>
        <input type="number" id="buffer" name="buffer" min="0" max="120"
               placeholder="Suggested for you">
        <p class="hint">Leave empty and I’ll suggest one, with reasons.</p>
      </div>
    </div>

    <fieldset>
      <legend>What matters most?</legend>
      <div class="prefs" id="prefs">
        <label><input type="radio" name="prefer" value="balanced" checked>Balanced</label>
        <label><input type="radio" name="prefer" value="fastest">Fastest</label>
        <label><input type="radio" name="prefer" value="quieter">Quieter</label>
        <label><input type="radio" name="prefer" value="step-free">Step-free only</label>
        <label><input type="radio" name="prefer" value="fewest-transfers">Fewest changes</label>
      </div>
    </fieldset>

    <button type="submit">Plan my trip</button>
  </form>

  <section class="card" aria-live="polite" id="results">
    <p class="summary" id="summary">Choose two stations and plan a trip.</p>
    <ol class="steps" id="steps"></ol>
    <p class="leaveby" id="leaveby"></p>
    <p class="hint" id="buffer-note"></p>
  </section>

  <section class="card">
    <h2>Sample network map</h2>
    <p class="hint">Fictional Riverton, sample data. Your route is highlighted.
    The written directions above are the primary output; the map is a bonus.</p>
    <div id="map" role="img" aria-label="Map of the fictional Riverton sample network"></div>
  </section>

  <noscript><p class="banner">This demo needs JavaScript for routing.
  The Python CLI works without it: <code>python -m calmcommute plan northgate harborfront --prefer quieter</code></p></noscript>
</main>

<script>
"use strict";
/* CalmCommute web demo. SAMPLE DATA: fictional Riverton, not live transit.
   The routing below mirrors calmcommute/routing.py formula for formula;
   tests/test_js_mirror.py checks the two implementations agree. */
const NETWORK = __NETWORK_JSON__;

const CROWDING_FACTOR = { low: 0, moderate: 0.6, high: 1.5 };
const CROWDING_RANK = { low: 0, moderate: 1, high: 2 };
const NOISE_WORDS = { 1: "very quiet", 2: "quiet", 3: "moderate noise", 4: "loud", 5: "very loud" };
const CROWDING_WORDS = {
  low: "usually seats available",
  moderate: "some standing at busy moments",
  high: "crowded, likely standing"
};

function stationById(data, id) { return data.stations.find(s => s.id === id); }
function lineById(data, id) { return data.lines.find(l => l.id === id); }

function edgeCost(edge, profile, timeBand) {
  const crowd = CROWDING_FACTOR[edge.crowding[timeBand] || "moderate"];
  if (profile === "quieter") return edge.minutes * (1 + crowd + (edge.noise - 1) * 0.25);
  if (profile === "balanced") return edge.minutes * (1 + crowd * 0.4 + (edge.noise - 1) * 0.08);
  return edge.minutes;
}
function transferCost(profile, wait) {
  if (profile === "fewest-transfers") return 1000 + wait;
  if (profile === "quieter") return wait + 5;
  if (profile === "balanced") return wait + 8;
  return wait;
}
function isBetter(nw, old) {
  if (nw[0] < old[0] - 1e-9) return true;
  if (Math.abs(nw[0] - old[0]) <= 1e-9) return nw[1] < old[1] || (nw[1] === old[1] && nw[2] < old[2]);
  return false;
}
function compareState(a, b) { /* [value, station, line] deterministic order */
  for (let i = 0; i < 3; i++) if (a[0][i] !== b[0][i]) return a[0][i] - b[0][i];
  if (a[1] !== b[1]) return a[1] < b[1] ? -1 : 1;
  const la = a[2] || "", lb = b[2] || "";
  return la === lb ? 0 : (la < lb ? -1 : 1);
}

function planRoute(data, originId, destinationId, profile, timeBand) {
  profile = profile || "balanced"; timeBand = timeBand || "midday";
  const origin = stationById(data, originId), destination = stationById(data, destinationId);
  if (!origin) throw new Error("Unknown station: " + originId);
  if (!destination) throw new Error("Unknown station: " + destinationId);
  if (originId === destinationId) {
    return { originId, destinationId, profile, timeBand, legs: [],
             stationPath: [originId], travelMinutes: 0, totalMinutes: 0, transfers: 0,
             steps: ["You're already at " + origin.name + ". No travel needed."] };
  }
  if (profile === "step-free" && !(origin.step_free && destination.step_free)) {
    const bad = origin.step_free ? destination : origin;
    throw new Error(bad.name + " is not step-free (stairs only), so there is no step-free route " +
                    (bad === origin ? "from" : "to") + " it in the sample data.");
  }
  const adjacency = {};
  data.stations.forEach(s => { adjacency[s.id] = []; });
  data.edges.forEach(e => { adjacency[e.from].push(e); adjacency[e.to].push(e); });
  const wait = data.transfer_wait_minutes;
  const key = (station, line) => station + "|" + (line || "");
  const best = new Map(), previous = new Map(), settled = new Set();
  best.set(key(originId, null), [0, 0, 0]);
  const stateOf = k => { const i = k.lastIndexOf("|"); return [k.slice(0, i), k.slice(i + 1) || null]; };

  while (true) {
    let pick = null;
    for (const [k, value] of best) {
      if (settled.has(k)) continue;
      const [station, line] = stateOf(k);
      const cand = [value, station, line, k];
      if (!pick || compareState(cand, pick) < 0) pick = cand;
    }
    if (!pick) break;
    const [, stationId, currentLine, stateKey] = pick;
    settled.add(stateKey);
    if (stationId === destinationId) break;
    const [cost, duration, transfers] = best.get(stateKey);
    for (const edge of adjacency[stationId]) {
      const next = edge.from === stationId ? edge.to : edge.from;
      if (profile === "step-free" && (!edge.step_free || !stationById(data, next).step_free)) continue;
      const changing = currentLine !== null && edge.line !== currentLine;
      const value = [
        cost + edgeCost(edge, profile, timeBand) + (changing ? transferCost(profile, wait) : 0),
        duration + edge.minutes + (changing ? wait : 0),
        transfers + (changing ? 1 : 0)
      ];
      const nextKey = key(next, edge.line);
      if (!best.has(nextKey) || isBetter(value, best.get(nextKey))) {
        best.set(nextKey, value);
        previous.set(nextKey, [stateKey, edge]);
      }
    }
  }

  let end = null;
  for (const [k, value] of best) {
    const [station, line] = stateOf(k);
    if (station !== destinationId) continue;
    const cand = [value, station, line, k];
    if (!end || compareState(cand, end) < 0) end = cand;
  }
  if (!end) throw new Error("No " + profile + " route from " + origin.name +
                            " to " + destination.name + " in the sample data.");

  const edges = [];
  let k = end[3];
  while (k !== key(originId, null)) {
    const [prevKey, edge] = previous.get(k);
    edges.push(edge); k = prevKey;
  }
  edges.reverse();

  const legs = [], stationPath = [originId];
  let at = originId;
  for (const edge of edges) {
    const next = edge.from === at ? edge.to : edge.from;
    stationPath.push(next);
    const last = legs[legs.length - 1];
    if (last && last.lineId === edge.line) {
      last.toId = next; last.stops.push(next); last.minutes += edge.minutes; last.edges.push(edge);
    } else {
      const line = lineById(data, edge.line);
      legs.push({ lineId: edge.line, lineName: line.name, mode: line.mode,
                  fromId: at, toId: next, stops: [at, next],
                  minutes: edge.minutes, edges: [edge] });
    }
    at = next;
  }
  legs.forEach(leg => {
    leg.worstCrowding = leg.edges.map(e => e.crowding[timeBand] || "moderate")
      .sort((a, b) => CROWDING_RANK[b] - CROWDING_RANK[a])[0];
    leg.maxNoise = Math.max.apply(null, leg.edges.map(e => e.noise));
    leg.stepFree = leg.edges.every(e => e.step_free);
    const notes = [];
    leg.edges.forEach(e => { if (!notes.includes(e.sensory_notes)) notes.push(e.sensory_notes); });
    leg.sensorySummary = leg.worstCrowding + " crowding (" + CROWDING_WORDS[leg.worstCrowding] +
      "), " + NOISE_WORDS[leg.maxNoise] + ", " + (leg.stepFree ? "step-free" : "involves stairs") +
      ". " + notes.join(" ");
    delete leg.edges;
  });

  return {
    originId, destinationId, profile, timeBand, legs, stationPath,
    travelMinutes: edges.reduce((sum, e) => sum + e.minutes, 0),
    totalMinutes: end[0][1], transfers: end[0][2],
    steps: generateSteps(data, origin, destination, legs, wait)
  };
}

function generateSteps(data, origin, destination, legs, wait) {
  if (!legs.length) return ["You're already at " + origin.name + ". No travel needed."];
  const steps = ["Start at " + origin.name + " — head toward " + origin.landmark +
                 ". " + origin.sensory_notes];
  legs.forEach((leg, i) => {
    const line = lineById(data, leg.lineId);
    const fromIdx = line.stations.indexOf(leg.fromId), toIdx = line.stations.indexOf(leg.toId);
    const terminus = stationById(data, toIdx > fromIdx ? line.stations[line.stations.length - 1]
                                                      : line.stations[0]);
    const passing = leg.stops.slice(1, -1).map(id => stationById(data, id).name);
    const n = leg.stops.length - 1;
    steps.push("Board the " + leg.lineName + " (" + leg.mode + ") toward " + terminus.name +
      ". Ride " + n + (n === 1 ? " stop" : " stops") + " (about " + leg.minutes + " min)" +
      (passing.length ? ", passing " + passing.join(", ") : "") +
      ". Get off at " + stationById(data, leg.toId).name + ".");
    steps.push("What to expect on this leg: " + leg.sensorySummary);
    if (i < legs.length - 1) {
      const changeAt = stationById(data, leg.toId);
      steps.push("Change at " + changeAt.name + " (near " + changeAt.landmark +
        "). Allow about " + wait + " minutes to change. " + changeAt.sensory_notes);
    }
  });
  steps.push("Arrive at " + destination.name + ", near " + destination.landmark +
             ". " + destination.sensory_notes);
  return steps;
}

function suggestedBuffer(legs) {
  let buffer = 5;
  const reasons = ["5 min base for getting to the stop and small delays"];
  const transfers = Math.max(0, legs.length - 1);
  if (transfers) { buffer += 3 * transfers; reasons.push("+" + 3 * transfers + " min for " + transfers + " change(s)"); }
  if (legs.some(l => l.worstCrowding === "high")) { buffer += 5; reasons.push("+5 min because a leg is expected to be crowded"); }
  if (legs.some(l => !l.stepFree)) { buffer += 3; reasons.push("+3 min because part of the route involves stairs"); }
  return { buffer, reasons };
}
function leaveBy(arriveBy, totalMinutes, legs, bufferMinutes) {
  const suggested = suggestedBuffer(legs);
  const buffer = (bufferMinutes === null || bufferMinutes === undefined || bufferMinutes === "")
    ? suggested.buffer : Number(bufferMinutes);
  const parts = arriveBy.split(":").map(Number);
  const leave = parts[0] * 60 + parts[1] - totalMinutes - buffer;
  const wrapped = ((leave % 1440) + 1440) % 1440;
  const fmt = m => String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");
  return { leaveBy: fmt(wrapped), arriveBy: fmt(parts[0] * 60 + parts[1]),
           bufferMinutes: buffer, bufferWasSuggested: buffer === suggested.buffer &&
             (bufferMinutes === null || bufferMinutes === undefined || bufferMinutes === ""),
           bufferReasons: suggested.reasons, previousDay: leave < 0 };
}

/* ---- browser UI (skipped under Node, where tests import the routing) ---- */
if (typeof document !== "undefined") {
  const $ = id => document.getElementById(id);
  const sorted = NETWORK.stations.slice().sort((a, b) => a.name.localeCompare(b.name));
  for (const selectId of ["origin", "destination"]) {
    const select = $(selectId);
    sorted.forEach(s => {
      const opt = document.createElement("option");
      opt.value = s.id;
      opt.textContent = s.name + (s.step_free ? "" : " (stairs only)");
      select.appendChild(opt);
    });
  }
  $("origin").value = "northgate";
  $("destination").value = "harborfront";

  function drawMap(route) {
    const W = 100, H = 100;
    let svg = '<svg viewBox="0 0 ' + W + " " + H + '" aria-hidden="true">';
    NETWORK.edges.forEach(e => {
      const a = stationById(NETWORK, e.from), b = stationById(NETWORK, e.to);
      svg += '<line x1="' + a.x + '" y1="' + a.y + '" x2="' + b.x + '" y2="' + b.y +
             '" stroke="' + lineById(NETWORK, e.line).color +
             '" stroke-width="0.7" stroke-opacity="0.45" stroke-linecap="round"/>';
    });
    if (route && route.stationPath.length > 1) {
      const pts = route.stationPath.map(id => {
        const s = stationById(NETWORK, id); return s.x + "," + s.y;
      }).join(" ");
      svg += '<polyline points="' + pts + '" fill="none" stroke="#ffffff" stroke-width="2.4" stroke-linejoin="round"/>';
      svg += '<polyline points="' + pts + '" fill="none" stroke="#1f2a2e" stroke-width="1.3" stroke-linejoin="round"/>';
    }
    NETWORK.stations.forEach(s => {
      const onRoute = route && route.stationPath.includes(s.id);
      svg += '<circle cx="' + s.x + '" cy="' + s.y + '" r="' + (onRoute ? 1.5 : 1) +
             '" fill="' + (onRoute ? "#0f766e" : "#fffdf8") + '" stroke="#1f2a2e" stroke-width="0.35"/>';
      svg += '<text class="station-label" x="' + (s.x + 1.6) + '" y="' + (s.y + 0.8) + '">' +
             s.name + "</text>";
    });
    $("map").innerHTML = svg + "</svg>";
  }

  function plan() {
    const profile = document.querySelector('input[name="prefer"]:checked').value;
    try {
      const route = planRoute(NETWORK, $("origin").value, $("destination").value,
                              profile, $("time-band").value);
      const origin = stationById(NETWORK, route.originId);
      const destination = stationById(NETWORK, route.destinationId);
      $("summary").textContent = route.legs.length
        ? origin.name + " → " + destination.name + " via " +
          route.legs.map(l => l.lineName).join(" → ") + ": " + route.totalMinutes +
          " min total (" + route.travelMinutes + " min riding, " + route.transfers + " change(s))."
        : origin.name + ": already there.";
      $("steps").innerHTML = "";
      route.steps.forEach(step => {
        const li = document.createElement("li");
        li.textContent = step;
        if (step.startsWith("What to expect")) li.className = "expect";
        $("steps").appendChild(li);
      });
      if ($("arrive-by").value) {
        const lb = leaveBy($("arrive-by").value, route.totalMinutes, route.legs,
                           $("buffer").value === "" ? null : Number($("buffer").value));
        $("leaveby").textContent = "Leave by " + lb.leaveBy +
          (lb.previousDay ? " (the previous day)" : "") + " to arrive by " + lb.arriveBy +
          " (" + route.totalMinutes + " min travel + " + lb.bufferMinutes + " min buffer).";
        $("buffer-note").textContent = lb.bufferWasSuggested
          ? "Buffer suggestion: " + lb.bufferReasons.join("; ") + "." : "";
      } else {
        $("leaveby").textContent = ""; $("buffer-note").textContent = "";
      }
      drawMap(route);
    } catch (err) {
      $("summary").textContent = err.message;
      $("steps").innerHTML = ""; $("leaveby").textContent = ""; $("buffer-note").textContent = "";
      drawMap(null);
    }
  }
  $("planner").addEventListener("submit", event => { event.preventDefault(); plan(); });
  $("planner").addEventListener("change", plan);
  plan();
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { NETWORK, planRoute, leaveBy, suggestedBuffer };
}
</script>
</body>
</html>
"""


def main() -> None:
    data = json.loads((ROOT / "data" / "sample_network.json").read_text(encoding="utf-8"))
    html = TEMPLATE.replace("__NETWORK_JSON__", json.dumps(data, indent=2))
    out = ROOT / "web" / "index.html"
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(html)} bytes, sample data embedded)")


if __name__ == "__main__":
    main()
