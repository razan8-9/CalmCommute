"""Command-line interface for CalmCommute.

Examples (SAMPLE DATA, fictional Riverton — not live transit):

    python -m calmcommute stations
    python -m calmcommute plan northgate harborfront --prefer quieter
    python -m calmcommute plan "North Park" "Beach Road" --prefer fewest-transfers
    python -m calmcommute plan clinic university --arrive-by 09:30 --buffer 10
    python -m calmcommute samples
"""

from __future__ import annotations

import argparse
import sys

from .model import TIME_BANDS, load_network
from .routing import PROFILES, NoRouteError, plan_route

BANNER = "CalmCommute — SAMPLE DATA (fictional Riverton, not live transit)"

SAMPLE_TRIPS = [
    ("northgate", "harborfront", "fastest"),
    ("northgate", "harborfront", "quieter"),
    ("northgate", "harborfront", "step-free"),
    ("north-park", "beach-road", "fastest"),
    ("north-park", "beach-road", "fewest-transfers"),
    ("clinic", "university", "balanced"),
]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="calmcommute",
        description="Sensory-friendly trip planner over SAMPLE DATA "
                    "(fictional Riverton). Not live transit.")
    parser.add_argument("--data", help="path to a network JSON file "
                                       "(default: bundled sample data)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("stations", help="list sample stations")

    plan = sub.add_parser("plan", help="plan a trip between two stations")
    plan.add_argument("origin", help="station id or name, e.g. northgate")
    plan.add_argument("destination", help="station id or name, e.g. harborfront")
    plan.add_argument("--prefer", choices=PROFILES, default="balanced",
                      help="what to optimise for (default: balanced)")
    plan.add_argument("--time-band", choices=TIME_BANDS, default="midday",
                      help="when you travel; affects crowding (default: midday)")
    plan.add_argument("--arrive-by", metavar="HH:MM",
                      help="work out a leave-by time for this arrival time")
    plan.add_argument("--buffer", type=int, metavar="MINUTES",
                      help="buffer minutes for leave-by (default: suggested)")

    sub.add_parser("samples", help="show sample trips under different preferences")
    return parser


def _print_route(route) -> None:
    print(route.summary())
    print()
    for i, step in enumerate(route.steps, 1):
        print(f"{i}. {step}")
    if route.leave_by:
        lb = route.leave_by
        print()
        print(lb.describe())
        if lb.buffer_was_suggested:
            print(f"   Buffer suggestion: {'; '.join(lb.buffer_reasons)}.")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    network = load_network(args.data)
    print(BANNER)
    print(network.notice)
    print()

    try:
        if args.command == "stations":
            for station in sorted(network.stations.values(), key=lambda s: s.name):
                access = "step-free" if station.step_free else "stairs only"
                print(f"{station.id:<18} {station.name:<20} {access:<12} "
                      f"near {station.landmark}")
        elif args.command == "plan":
            route = plan_route(network, args.origin, args.destination,
                               profile=args.prefer, time_band=args.time_band,
                               arrive_by=args.arrive_by,
                               buffer_minutes=args.buffer)
            _print_route(route)
        elif args.command == "samples":
            for origin, destination, profile in SAMPLE_TRIPS:
                route = plan_route(network, origin, destination, profile=profile)
                print(f"[{profile}] {route.summary()}")
                print(f"   via: {' → '.join(network.stations[s].name for s in route.station_path)}")
    except (ValueError, NoRouteError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
