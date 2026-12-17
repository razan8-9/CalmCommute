"""Data model for CalmCommute.

The network is loaded from a JSON file. The bundled file describes
Riverton, a fictional sample city: it is SAMPLE DATA, not a real
transit network, and must not be used for actual travel.
"""

from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_network.json"

TIME_BANDS = ("morning_peak", "midday", "evening_peak", "evening")
CROWDING_LEVELS = ("low", "moderate", "high")


@dataclass(frozen=True)
class Station:
    id: str
    name: str
    x: float
    y: float
    step_free: bool
    landmark: str
    sensory_notes: str


@dataclass(frozen=True)
class Line:
    id: str
    name: str
    mode: str  # "metro", "tram" or "bus"
    color: str
    stations: tuple[str, ...]  # station ids in order, terminus to terminus

    def terminus_towards(self, from_id: str, to_id: str) -> str:
        """Id of the terminus you are heading towards on this line."""
        i, j = self.stations.index(from_id), self.stations.index(to_id)
        return self.stations[-1] if j > i else self.stations[0]


@dataclass(frozen=True)
class Edge:
    """One hop between neighbouring stations on one line (undirected)."""

    line: str
    a: str
    b: str
    minutes: int
    step_free: bool
    noise: int  # 1 (quiet) to 5 (loud)
    crowding: dict  # time band -> "low" / "moderate" / "high"
    sensory_notes: str

    def other(self, station_id: str) -> str:
        return self.b if station_id == self.a else self.a

    def crowding_at(self, time_band: str) -> str:
        return self.crowding.get(time_band, "moderate")


@dataclass
class Network:
    city: str
    notice: str
    transfer_wait_minutes: int
    stations: dict[str, Station]
    lines: dict[str, Line]
    edges: list[Edge]
    adjacency: dict[str, list[Edge]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.adjacency = {sid: [] for sid in self.stations}
        for edge in self.edges:
            self.adjacency[edge.a].append(edge)
            self.adjacency[edge.b].append(edge)

    def resolve_station(self, query: str) -> Station:
        """Look a station up by id or name (case-insensitive).

        Raises ValueError with close-match suggestions for unknown names,
        so a typo in the CLI is helpful instead of a stack trace.
        """
        q = query.strip().lower().replace("_", "-").replace(" ", "-")
        if q in self.stations:
            return self.stations[q]
        for station in self.stations.values():
            if station.name.lower() == query.strip().lower():
                return station
        names = [s.name for s in self.stations.values()] + list(self.stations)
        close = difflib.get_close_matches(query, names, n=3, cutoff=0.5)
        hint = f" Did you mean: {', '.join(close)}?" if close else ""
        raise ValueError(f"Unknown station: {query!r}.{hint} "
                         f"Run `python -m calmcommute stations` to list stations.")


def load_network(path: str | Path | None = None) -> Network:
    """Load and validate a network JSON file (defaults to the sample data)."""
    path = Path(path) if path else DEFAULT_DATA_PATH
    raw = json.loads(path.read_text(encoding="utf-8"))

    stations = {}
    for s in raw["stations"]:
        if s["id"] in stations:
            raise ValueError(f"Duplicate station id: {s['id']}")
        stations[s["id"]] = Station(
            id=s["id"], name=s["name"], x=s["x"], y=s["y"],
            step_free=bool(s["step_free"]), landmark=s["landmark"],
            sensory_notes=s["sensory_notes"],
        )

    lines = {}
    for ln in raw["lines"]:
        for sid in ln["stations"]:
            if sid not in stations:
                raise ValueError(f"Line {ln['id']} references unknown station {sid}")
        lines[ln["id"]] = Line(
            id=ln["id"], name=ln["name"], mode=ln["mode"], color=ln["color"],
            stations=tuple(ln["stations"]),
        )

    edges = []
    for e in raw["edges"]:
        if e["line"] not in lines:
            raise ValueError(f"Edge references unknown line {e['line']}")
        for sid in (e["from"], e["to"]):
            if sid not in stations:
                raise ValueError(f"Edge references unknown station {sid}")
        if e["minutes"] <= 0:
            raise ValueError(f"Edge {e['from']}->{e['to']} has non-positive minutes")
        if not 1 <= e["noise"] <= 5:
            raise ValueError(f"Edge {e['from']}->{e['to']} noise must be 1-5")
        for band, level in e["crowding"].items():
            if band not in TIME_BANDS or level not in CROWDING_LEVELS:
                raise ValueError(f"Edge {e['from']}->{e['to']} bad crowding {band}={level}")
        edges.append(Edge(
            line=e["line"], a=e["from"], b=e["to"], minutes=int(e["minutes"]),
            step_free=bool(e["step_free"]), noise=int(e["noise"]),
            crowding=dict(e["crowding"]), sensory_notes=e["sensory_notes"],
        ))

    return Network(
        city=raw.get("city", "Sample city"),
        notice=raw.get("notice", "SAMPLE DATA"),
        transfer_wait_minutes=int(raw.get("transfer_wait_minutes", 3)),
        stations=stations, lines=lines, edges=edges,
    )
