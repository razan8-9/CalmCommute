# CalmCommute

![CalmCommute app preview — sample data](preview/app-preview.svg)

> **SAMPLE DATA:** Riverton is a fictional city I invented for this project.
> Nothing here is live transit information, and it must not be used for
> actual travel. The sample-data label shows up in the CLI, the web demo,
> and the data file itself, on purpose.

## The problem I kept hitting

Every trip planner I've used answers one question: what's fastest? But
fastest is often the crowded underground leg with the echoing announcements
and the stairs-only exit. If you use a wheelchair, or crowds and noise cost
you real energy, or you just need to know what a trip will *feel* like
before you commit to it, "14 minutes" is not enough information — and
sometimes it's actively the wrong answer.

I wanted a planner where comfort and access are the thing being optimised,
not a filter you apply afterwards. So CalmCommute lets you pick what
matters — fastest, fewest changes, step-free only, quieter, or a balanced
mix — and every route comes with plain-language directions, landmarks
("head toward the clock tower entrance"), a "what to expect" sensory note
per leg, and a leave-by time worked backwards from when you need to arrive.

## What it does

- **Sample network:** fictional Riverton — 22 stations, 6 lines (metro,
  tram, bus), each hop with minutes, step-free flags, expected crowding by
  time of day (morning peak / midday / evening peak / evening), a noise
  rating, and sensory notes. It's hand-written JSON in
  [`data/sample_network.json`](data/sample_network.json).
- **Python core (standard library only):** Dijkstra over (station, line)
  states, because the cost of the next hop depends on whether you have to
  change lines to take it. Each preference is just a different way of
  pricing an edge and a change (details below).
- **CLI:** list stations, plan trips, compare sample trips.
- **Static web demo:** [`web/index.html`](web/index.html) — no server, no
  build step at runtime. The routing is mirrored in JavaScript over the
  same sample JSON, embedded in the page. Calm colours, native form
  controls, keyboard friendly, results announced politely to screen
  readers, and the written directions are the primary output (the map is
  a bonus, not the only way to read the route).
- **Leave-by calculator:** arrival time minus travel minus buffer. If you
  don't give a buffer, it suggests one and shows its reasons — base time,
  extra per change, extra if a leg is expected to be crowded (you might
  let a full vehicle go), extra if stairs are involved. No magic numbers
  without an explanation attached.

The same trip, Northgate → Harborfront at midday, shows why this matters:

| Preference | Route | Time |
| --- | --- | --- |
| Fastest | Metro M1 via Market Square (crowded, stairs only there) | 14 min |
| Quieter | Tram T2 along the canal, change at Old Town to Tram T1 | 24 min |
| Step-free | Same canal route — Market Square is removed from the graph | 24 min |

And North Park → Beach Road: fastest changes twice (47 min), while
fewest-changes stays on the slow direct bus (55 min, zero changes). Neither
is "correct" — it depends on the person and the day. That's the point.

## Decisions and tradeoffs

- **Step-free is a hard constraint, not a penalty.** If you ask for
  step-free, stations and edges with stairs are removed from the graph
  entirely. A "mostly step-free" route that strands someone at a stairs-only
  station is worse than honestly saying there's no route — so when the
  origin or destination itself is stairs-only, the planner says so instead
  of quietly routing you there.
- **Quieter is priced, not filtered.** Crowding and noise inflate the cost
  of a leg (a crowded, loud 4-minute hop can cost more than a calm
  9-minute one), so the planner can trade time for calm in proportion
  instead of banning busy lines outright. The weights are my judgement
  calls, they're in one place in `calmcommute/routing.py`, and they're
  easy to argue with — which is how it should be.
- **Fewest-changes uses a huge change cost** (1000 per change), so minutes
  only break ties between routes with the same number of changes. Simple,
  and it guarantees the promise the label makes.
- **The JavaScript mirror duplicates the formulas instead of calling a
  server.** That keeps the demo a single static file anyone can open, at
  the cost of maintaining the logic twice. I pay that cost openly: a test
  extracts the script from the page, runs it under Node over a sweep of
  trips, preferences, and time bands, and checks it agrees with the Python
  core on path, total time, and changes. If the two ever drift, the test
  fails.
- **Directions use landmarks and termini, not just station names.**
  "Board the Tram T2 toward South Pier, ride 3 stops, get off at Old Town"
  plus what to expect on the way. Each station in the data has a landmark
  field for exactly this.
- **Sample data, labelled everywhere.** Inventing a small fictional city
  let me design the exact situations I wanted to test (a stairs-only
  station on the fastest route, a calm canal tram, a slow direct bus)
  without pretending to have real timetable data. The honest limit is
  below.

## How to run it

Python 3.10+, no dependencies.

```bash
# list the sample stations
python -m calmcommute stations

# plan a trip (station ids or names both work)
python -m calmcommute plan northgate harborfront --prefer quieter
python -m calmcommute plan "North Park" "Beach Road" --prefer fewest-transfers
python -m calmcommute plan clinic university --arrive-by 09:30
python -m calmcommute plan clinic university --arrive-by 09:30 --buffer 10

# compare the same trips under different preferences
python -m calmcommute samples

# web demo: just open the file
open web/index.html        # or xdg-open on Linux
```

Preferences: `fastest`, `fewest-transfers`, `step-free`, `quieter`,
`balanced` (the default). Time bands: `morning_peak`, `midday` (default),
`evening_peak`, `evening` — crowding changes with the band, so the quieter
route in the morning may not be the quieter route at midday.

Tests (standard-library `unittest`; the JS-mirror test also uses Node if
it's available and skips cleanly if not):

```bash
python -m unittest discover -s tests -v
```

Regenerating things after editing the sample data:

```bash
python scripts/build_web.py     # re-embeds the JSON into web/index.html
python scripts/make_preview.py  # redraws preview/app-preview.svg (+ local PNG/GIF)
```

## Where it stands, and its limits

This is a working planner over invented data. The routing, preference
profiles, directions, leave-by maths, CLI, web demo, and tests are real;
the city is not. Specifically:

- **No real transit data.** Crowding and noise are my hand-written guesses
  per leg and time band, not measurements. A real version would need a
  GTFS feed (and GTFS-pathways for step-free routing) plus some honest
  source for crowding — that's the obvious next step, and the data model
  was shaped with it in mind, but I haven't done it.
- **No timetables.** Travel time is hop minutes plus a flat 3-minute
  change allowance. Real departure times would change leave-by from
  "leave by 08:58" to "catch the 08:52", which is better and also a much
  bigger project.
- **No walking legs.** Every trip starts and ends at a station. Getting
  from your door to the stop — the part where step-free information
  matters most — isn't modelled.
- **The sensory data is only as good as whoever writes it.** In Riverton
  that's me, inventing. In a real city it would need to come from the
  people who actually travel those routes, and stay up to date when a
  lift breaks. I don't have a good answer for that yet; I'd rather say so
  than fake it.

## Layout

```
calmcommute/   Python core: model, routing, directions, CLI
data/          sample_network.json (fictional Riverton, labelled sample data)
web/           index.html — static demo, JS mirror of the routing
tests/         unittest suite, including the Python/JS agreement check
scripts/       build_web.py, make_preview.py
preview/       app-preview.svg
```

## Licence

MIT — see [LICENSE](LICENSE).
