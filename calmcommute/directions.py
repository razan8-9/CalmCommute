"""Plain-language directions, sensory notes and the leave-by calculator.

Kept separate from routing so the wording can change without touching
the graph search. Everything here works off the legs a route is made of.
"""

from __future__ import annotations

from dataclasses import dataclass

NOISE_WORDS = {1: "very quiet", 2: "quiet", 3: "moderate noise",
               4: "loud", 5: "very loud"}
CROWDING_WORDS = {"low": "usually seats available",
                  "moderate": "some standing at busy moments",
                  "high": "crowded, likely standing"}


def _stops_word(n: int) -> str:
    return "1 stop" if n == 1 else f"{n} stops"


def generate_steps(network, origin, destination, legs, transfer_wait_minutes: int) -> list[str]:
    """Step-by-step directions a person can follow without a map."""
    if not legs:
        return [f"You're already at {origin.name}. No travel needed."]

    steps = [
        f"Start at {origin.name} — head toward {origin.landmark}. "
        f"{origin.sensory_notes}"
    ]
    for i, leg in enumerate(legs):
        line = network.lines[leg.line_id]
        terminus = network.stations[line.terminus_towards(leg.from_id, leg.to_id)]
        passing = [network.stations[s].name for s in leg.stops[1:-1]]
        passing_text = f", passing {', '.join(passing)}" if passing else ""
        steps.append(
            f"Board the {leg.line_name} ({leg.mode}) toward {terminus.name}. "
            f"Ride {_stops_word(len(leg.stops) - 1)} "
            f"(about {leg.minutes} min){passing_text}. "
            f"Get off at {network.stations[leg.to_id].name}."
        )
        steps.append(f"What to expect on this leg: {leg.sensory_summary()}")
        if i < len(legs) - 1:
            change_at = network.stations[leg.to_id]
            steps.append(
                f"Change at {change_at.name} (near {change_at.landmark}). "
                f"Allow about {transfer_wait_minutes} minutes to change. "
                f"{change_at.sensory_notes}"
            )
    steps.append(
        f"Arrive at {destination.name}, near {destination.landmark}. "
        f"{destination.sensory_notes}"
    )
    return steps


@dataclass(frozen=True)
class LeaveBy:
    arrive_by: str
    leave_by: str
    total_minutes: int
    buffer_minutes: int
    buffer_was_suggested: bool
    buffer_reasons: tuple[str, ...]
    previous_day: bool

    def describe(self) -> str:
        day = " (the previous day)" if self.previous_day else ""
        return (f"Leave by {self.leave_by}{day} to arrive by {self.arrive_by} "
                f"({self.total_minutes} min travel + {self.buffer_minutes} min buffer).")


def parse_time(text: str) -> int:
    """'HH:MM' -> minutes since midnight. Raises ValueError on bad input."""
    parts = text.strip().split(":")
    if len(parts) != 2:
        raise ValueError(f"Time must look like HH:MM, got {text!r}")
    try:
        hours, minutes = int(parts[0]), int(parts[1])
    except ValueError:
        raise ValueError(f"Time must look like HH:MM, got {text!r}") from None
    if not (0 <= hours <= 23 and 0 <= minutes <= 59):
        raise ValueError(f"Time out of range: {text!r}")
    return hours * 60 + minutes


def format_time(minutes_since_midnight: int) -> str:
    m = minutes_since_midnight % (24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}"


def suggested_buffer(legs) -> tuple[int, list[str]]:
    """A buffer suggestion with its reasons, so it never feels like magic.

    Base 5 minutes for getting to the stop and small delays, plus time
    for each change, plus extra when a leg is expected to be crowded
    (you might let a full vehicle go and take the next one).
    """
    buffer = 5
    reasons = ["5 min base for getting to the stop and small delays"]
    transfers = max(0, len(legs) - 1)
    if transfers:
        buffer += 3 * transfers
        reasons.append(f"+{3 * transfers} min for {transfers} change(s)")
    if any(leg.worst_crowding == "high" for leg in legs):
        buffer += 5
        reasons.append("+5 min because a leg is expected to be crowded")
    if any(not leg.step_free for leg in legs):
        buffer += 3
        reasons.append("+3 min because part of the route involves stairs")
    return buffer, reasons


def leave_by(arrive_by: str, total_minutes: int, legs,
             buffer_minutes: int | None = None) -> LeaveBy:
    """Work backwards from an arrival time: arrival - travel - buffer."""
    if total_minutes < 0:
        raise ValueError("total_minutes cannot be negative")
    if buffer_minutes is not None and buffer_minutes < 0:
        raise ValueError("buffer cannot be negative")
    suggested, reasons = suggested_buffer(legs)
    buffer = suggested if buffer_minutes is None else buffer_minutes
    leave = parse_time(arrive_by) - total_minutes - buffer
    return LeaveBy(
        arrive_by=format_time(parse_time(arrive_by)),
        leave_by=format_time(leave),
        total_minutes=total_minutes,
        buffer_minutes=buffer,
        buffer_was_suggested=buffer_minutes is None,
        buffer_reasons=tuple(reasons),
        previous_day=leave < 0,
    )
