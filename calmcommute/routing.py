"""Preference-aware routing over the sample transit graph.

Dijkstra over (station, line) states, because the cost of the next hop
depends on whether you have to change lines to take it. Each preference
profile is just a different way of pricing an edge and a change:

- fastest:          minutes, plus the change wait. Nothing else.
- fewest-transfers: each change costs so much that minutes only break
                    ties between routes with the same number of changes.
- step-free:        fastest, but stations/edges with stairs are removed
                    from the graph entirely. No "mostly step-free".
- quieter:          minutes inflated by expected crowding and noise, so
                    a longer calm route can beat a short crowded one.
- balanced:         minutes with a mild crowding/noise penalty and a
                    real penalty per change. My default.

The web demo (web/index.html) mirrors these exact formulas in JavaScript;
tests/test_js_mirror.py checks the two agree on sample routes.

All data is SAMPLE DATA for fictional Riverton, not live transit.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import directions
from .model import TIME_BANDS, Edge, Network, Station

PROFILES = ("fastest", "fewest-transfers", "step-free", "quieter", "balanced")

CROWDING_FACTOR = {"low": 0.0, "moderate": 0.6, "high": 1.5}
CROWDING_RANK = {"low": 0, "moderate": 1, "high": 2}


class NoRouteError(ValueError):
    """Raised when no route exists under the chosen preference."""


@dataclass
class Leg:
    """A continuous ride on one line."""

    line_id: str
    line_name: str
    mode: str
    from_id: str
    to_id: str
    stops: list[str]          # station ids, including both ends
    minutes: int
    edges: list[Edge]
    time_band: str

    @property
    def worst_crowding(self) -> str:
        return max((e.crowding_at(self.time_band) for e in self.edges),
                   key=lambda c: CROWDING_RANK[c])

    @property
    def max_noise(self) -> int:
        return max(e.noise for e in self.edges)

    @property
    def step_free(self) -> bool:
        return all(e.step_free for e in self.edges)

    def sensory_summary(self) -> str:
        notes = []
        for e in self.edges:
            if e.sensory_notes not in notes:
                notes.append(e.sensory_notes)
        access = "step-free" if self.step_free else "involves stairs"
        return (f"{self.worst_crowding} crowding "
                f"({directions.CROWDING_WORDS[self.worst_crowding]}), "
                f"{directions.NOISE_WORDS[self.max_noise]}, {access}. "
                + " ".join(notes))


@dataclass
class Route:
    origin: Station
    destination: Station
    profile: str
    time_band: str
    legs: list[Leg]
    station_path: list[str]
    travel_minutes: int       # time on vehicles
    total_minutes: int        # travel + change waits
    transfers: int
    cost: float               # profile cost units, not minutes
    steps: list[str]
    leave_by: directions.LeaveBy | None = None

    def summary(self) -> str:
        if not self.legs:
            return f"{self.origin.name}: already there."
        lines = " → ".join(leg.line_name for leg in self.legs)
        return (f"{self.origin.name} → {self.destination.name} via {lines}: "
                f"{self.total_minutes} min total "
                f"({self.travel_minutes} min riding, {self.transfers} change(s)).")


def _edge_cost(edge: Edge, profile: str, time_band: str) -> float:
    crowd = CROWDING_FACTOR[edge.crowding_at(time_band)]
    if profile == "quieter":
        return edge.minutes * (1 + crowd + (edge.noise - 1) * 0.25)
    if profile == "balanced":
        return edge.minutes * (1 + crowd * 0.4 + (edge.noise - 1) * 0.08)
    return float(edge.minutes)


def _transfer_cost(profile: str, wait_minutes: int) -> float:
    if profile == "fewest-transfers":
        return 1000.0 + wait_minutes
    if profile == "quieter":
        return wait_minutes + 5.0
    if profile == "balanced":
        return wait_minutes + 8.0
    return float(wait_minutes)


def plan_route(network: Network, origin_query: str, destination_query: str,
               profile: str = "balanced", time_band: str = "midday",
               arrive_by: str | None = None,
               buffer_minutes: int | None = None) -> Route:
    if profile not in PROFILES:
        raise ValueError(f"Unknown preference {profile!r}. Choose from: {', '.join(PROFILES)}")
    if time_band not in TIME_BANDS:
        raise ValueError(f"Unknown time band {time_band!r}. Choose from: {', '.join(TIME_BANDS)}")
    origin = network.resolve_station(origin_query)
    destination = network.resolve_station(destination_query)

    if origin.id == destination.id:
        steps = directions.generate_steps(network, origin, destination, [],
                                          network.transfer_wait_minutes)
        route = Route(origin, destination, profile, time_band, [], [origin.id],
                      0, 0, 0, 0.0, steps)
        if arrive_by:
            route.leave_by = directions.leave_by(arrive_by, 0, [], buffer_minutes)
        return route

    if profile == "step-free" and not (origin.step_free and destination.step_free):
        bad = origin if not origin.step_free else destination
        raise NoRouteError(
            f"{bad.name} is not step-free (stairs only), so there is no "
            f"step-free route {'from' if bad is origin else 'to'} it in the sample data.")

    wait = network.transfer_wait_minutes
    # State: (station_id, line_id or None at the start).
    # Value: (cost, duration, transfers) compared lexicographically so
    # ties break the same way in Python and in the JavaScript mirror.
    start = (origin.id, None)
    best: dict[tuple, tuple[float, int, int]] = {start: (0.0, 0, 0)}
    previous: dict[tuple, tuple[tuple, Edge]] = {}
    settled: set[tuple] = set()

    while True:
        candidates = [(value, state) for state, value in best.items()
                      if state not in settled]
        if not candidates:
            break
        # Deterministic pick: value first, then station/line names.
        _, state = min(candidates,
                       key=lambda item: (item[0], item[1][0], item[1][1] or ""))
        settled.add(state)
        station_id, current_line = state
        if station_id == destination.id:
            break
        cost, duration, transfers = best[state]
        for edge in network.adjacency[station_id]:
            if profile == "step-free":
                nxt = edge.other(station_id)
                if not edge.step_free or not network.stations[nxt].step_free:
                    continue
            changing = current_line is not None and edge.line != current_line
            new_value = (
                cost + _edge_cost(edge, profile, time_band)
                + (_transfer_cost(profile, wait) if changing else 0.0),
                duration + edge.minutes + (wait if changing else 0),
                transfers + (1 if changing else 0),
            )
            next_state = (edge.other(station_id), edge.line)
            old = best.get(next_state)
            if old is None or _is_better(new_value, old):
                best[next_state] = new_value
                previous[next_state] = (state, edge)

    end_states = [(value, state) for state, value in best.items()
                  if state[0] == destination.id]
    if not end_states:
        raise NoRouteError(
            f"No {profile} route from {origin.name} to {destination.name} "
            f"in the sample data.")
    (cost, duration, transfers), state = min(
        end_states, key=lambda item: (item[0], item[1][0], item[1][1] or ""))

    # Walk predecessors back to the start, collecting edges in order.
    edges: list[Edge] = []
    while state != start:
        prev_state, edge = previous[state]
        edges.append(edge)
        state = prev_state
    edges.reverse()

    legs = _group_into_legs(network, origin.id, edges, time_band)
    station_path = [origin.id]
    for edge in edges:
        station_path.append(edge.other(station_path[-1]))
    travel = sum(e.minutes for e in edges)
    steps = directions.generate_steps(network, origin, destination, legs, wait)
    route = Route(origin, destination, profile, time_band, legs, station_path,
                  travel, duration, transfers, cost, steps)
    if arrive_by:
        route.leave_by = directions.leave_by(arrive_by, duration, legs, buffer_minutes)
    return route


def _is_better(new: tuple, old: tuple) -> bool:
    if new[0] < old[0] - 1e-9:
        return True
    if abs(new[0] - old[0]) <= 1e-9:
        return (new[1], new[2]) < (old[1], old[2])
    return False


def _group_into_legs(network: Network, origin_id: str, edges: list[Edge],
                     time_band: str) -> list[Leg]:
    legs: list[Leg] = []
    at = origin_id
    for edge in edges:
        nxt = edge.other(at)
        if legs and legs[-1].line_id == edge.line:
            leg = legs[-1]
            leg.to_id = nxt
            leg.stops.append(nxt)
            leg.minutes += edge.minutes
            leg.edges.append(edge)
        else:
            line = network.lines[edge.line]
            legs.append(Leg(line_id=edge.line, line_name=line.name, mode=line.mode,
                            from_id=at, to_id=nxt, stops=[at, nxt],
                            minutes=edge.minutes, edges=[edge], time_band=time_band))
        at = nxt
    return legs
