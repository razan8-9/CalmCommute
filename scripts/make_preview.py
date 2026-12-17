"""Generate the app preview: SVG (committed) + PNG/GIF (local only).

    python3 scripts/make_preview.py

Shows the sample network map with the quieter Northgate -> Harborfront
route highlighted, next to its plain-language directions. Everything is
labelled SAMPLE DATA; Riverton is fictional. PNG/GIF need Pillow and are
gitignored (binaries stay out of the repo); the SVG is the committed one.
"""

import html
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from calmcommute import load_network, plan_route  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H = 1280, 800
MAP = (45, 95, 630, 620)  # x, y, w, h of the map area in the preview


def project(station):
    x = MAP[0] + station.x / 100 * MAP[2]
    y = MAP[1] + station.y / 100 * MAP[3]
    return x, y


def panel_lines(network, route):
    lines = [
        ("CalmCommute — app preview", 27, True),
        ("SAMPLE DATA · fictional Riverton", 16, True),
        ("Not live transit — do not use for real travel.", 14, False),
        ("", 14, False),
        (f"{route.origin.name} → {route.destination.name} · quieter", 21, True),
        (f"{route.total_minutes} min total · {route.transfers} change · "
         f"leave by {route.leave_by.leave_by} for {route.leave_by.arrive_by}", 17, False),
        ("", 14, False),
    ]
    for step in route.steps:
        # Preview panel shows the short version; the full sensory notes
        # are in the CLI/web output.
        if step.startswith("What to expect"):
            step = step.split(". ")[0] + "."
        elif step.startswith(("Start at", "Arrive at")):
            step = step.split(". ")[0] + "."
        elif step.startswith("Change at"):
            step = ". ".join(step.split(". ")[:2]) + "."
        wrapped, current = [], ""
        for word in step.split():
            if len(current) + len(word) + 1 > 48:
                wrapped.append(current)
                current = word
            else:
                current = f"{current} {word}".strip()
        wrapped.append(current)
        lines.extend((text, 15, False) for text in wrapped)
        lines.append(("", 8, False))
    return lines


def make_svg(network, route):
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" font-family="system-ui, sans-serif">',
        f'<rect width="{W}" height="{H}" fill="#f6f4ef"/>',
        f'<rect x="24" y="24" width="{W - 48}" height="{H - 48}" rx="18" '
        f'fill="#fffdf8" stroke="#cfd8d3"/>',
    ]
    for edge in network.edges:
        a, b = network.stations[edge.a], network.stations[edge.b]
        x1, y1 = project(a)
        x2, y2 = project(b)
        parts.append(
            f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" '
            f'stroke="{network.lines[edge.line].color}" stroke-width="3" '
            f'stroke-opacity="0.4" stroke-linecap="round"/>')
    points = " ".join(f"{project(network.stations[s])[0]:.0f},"
                      f"{project(network.stations[s])[1]:.0f}"
                      for s in route.station_path)
    parts.append(f'<polyline points="{points}" fill="none" stroke="#ffffff" '
                 f'stroke-width="11" stroke-linejoin="round"/>')
    parts.append(f'<polyline points="{points}" fill="none" stroke="#1f2a2e" '
                 f'stroke-width="6" stroke-linejoin="round"/>')
    for station in network.stations.values():
        x, y = project(station)
        on_route = station.id in route.station_path
        parts.append(
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{8 if on_route else 5}" '
            f'fill="{"#0f766e" if on_route else "#fffdf8"}" '
            f'stroke="#1f2a2e" stroke-width="2"/>')
        parts.append(
            f'<text x="{x + 11:.0f}" y="{y + 4:.0f}" font-size="13" '
            f'fill="#1f2a2e">{html.escape(station.name)}</text>')
    y = 84
    for text, size, bold in panel_lines(network, route):
        if text:
            weight = ' font-weight="700"' if bold else ""
            fill = "#5c4a08" if "SAMPLE DATA" in text else "#1f2a2e"
            parts.append(f'<text x="725" y="{y}" font-size="{size}"{weight} '
                         f'fill="{fill}">{html.escape(text)}</text>')
        y += size + 9
    parts.append("</svg>")
    out = ROOT / "preview" / "app-preview.svg"
    out.write_text("\n".join(parts) + "\n", encoding="utf-8")
    return out


def make_rasters(network, route):
    """PNG still + GIF route animation. Local only; skipped without Pillow."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("Pillow not available: skipped PNG/GIF preview")
        return []

    def font(size, bold=False):
        name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        for base in ("/usr/share/fonts/truetype/dejavu/", ""):
            try:
                return ImageFont.truetype(base + name, size)
            except OSError:
                continue
        return ImageFont.load_default()

    def frame(highlight_upto):
        img = Image.new("RGB", (W, H), "#f6f4ef")
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([24, 24, W - 24, H - 24], 18,
                               fill="#fffdf8", outline="#cfd8d3", width=2)
        for edge in network.edges:
            draw.line([project(network.stations[edge.a]),
                       project(network.stations[edge.b])],
                      fill=network.lines[edge.line].color, width=3)
        pts = [project(network.stations[s]) for s in route.station_path[:highlight_upto]]
        if len(pts) > 1:
            draw.line(pts, fill="#ffffff", width=11, joint="curve")
            draw.line(pts, fill="#1f2a2e", width=6, joint="curve")
        for station in network.stations.values():
            x, y = project(station)
            on_route = station.id in route.station_path[:highlight_upto]
            r = 8 if on_route else 5
            draw.ellipse([x - r, y - r, x + r, y + r],
                         fill="#0f766e" if on_route else "#fffdf8",
                         outline="#1f2a2e", width=2)
            draw.text((x + 11, y - 7), station.name, fill="#1f2a2e", font=font(13))
        y = 60
        for text, size, bold in panel_lines(network, route):
            if text:
                draw.text((725, y), text, font=font(size, bold),
                          fill="#5c4a08" if "SAMPLE DATA" in text else "#1f2a2e")
            y += size + 9
        return img

    png = ROOT / "preview" / "app-preview.png"
    frame(len(route.station_path)).save(png)
    gif = ROOT / "preview" / "app-preview.gif"
    frames = [frame(n) for n in range(1, len(route.station_path) + 1)]
    frames += [frames[-1]] * 3
    frames[0].save(gif, save_all=True, append_images=frames[1:],
                   duration=650, loop=0)
    return [png, gif]


def main():
    network = load_network()
    route = plan_route(network, "northgate", "harborfront",
                       profile="quieter", arrive_by="09:30")
    print("wrote", make_svg(network, route))
    for path in make_rasters(network, route):
        print("wrote", path, "(local only, gitignored)")


if __name__ == "__main__":
    main()
