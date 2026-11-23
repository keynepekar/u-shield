"""Build the standalone CICIoT2023 replay from versioned derived data."""
import argparse
import csv
import json
import math
from pathlib import Path

import views

ROOT = Path(__file__).resolve().parent
VERTICES = ((355, 276), (65, 276), (210, 276 - 145 * math.sqrt(3)))  # b, d, u
COLORS = ("#14694d", "#176e8b", "#ab431d")
LABELS = ("Belief in attack", "Belief in benign", "Uncertainty")


def point(masses):
    return tuple(sum(mass * vertex[axis] for mass, vertex in zip(masses, VERTICES))
                 for axis in range(2))


def coordinates(masses):
    x, y = point(masses)
    return f"{x:.2f},{y:.2f}"


def mass_line(index, value, color, dash):
    endpoints = []
    for other in range(3):
        if other != index:
            weights = [0.0, 0.0, 0.0]
            weights[index] = value
            weights[other] = 1 - value
            endpoints.append(coordinates(weights))
    return (f'<polyline points="{" ".join(endpoints)}" fill="none" stroke="{color}" '
            f'stroke-width="1.8" stroke-dasharray="{dash}" />')


def triangle(masses):
    guide = "".join(mass_line(i, step / 4, "#dbe8e1", "0")
                    for i in range(3) for step in range(1, 4))
    lines = "".join(mass_line(i, mass, COLORS[i], "5 5") for i, mass in enumerate(masses))
    x, y = point(masses)
    outline = " ".join(f"{vx},{vy}" for vx, vy in VERTICES)
    return f"""
    <svg viewBox="0 0 420 305" role="img" aria-label="Subjective Logic opinion triangle">
      <polygon points="{outline}" fill="#eef7f1" stroke="#829d8e" stroke-width="2"/>
      {guide}{lines}
      <circle cx="{x:.2f}" cy="{y:.2f}" r="7" fill="#15362b" stroke="white" stroke-width="2"/>
      <g font-size="17" font-weight="700" text-anchor="middle">
        <text x="210" y="17" fill="{COLORS[2]}">u = 1</text>
        <text x="65" y="299" fill="{COLORS[1]}">d = 1</text>
        <text x="355" y="299" fill="{COLORS[0]}">b = 1</text>
      </g>
    </svg>"""


def card(row, name, subtitle, heading="h2"):
    masses = tuple(float(row[key]) for key in ("belief", "disbelief", "uncertainty"))
    if not all(0 <= value <= 1 for value in masses) or not math.isclose(sum(masses), 1):
        raise ValueError(f"Invalid masses for {name}")
    projected = float(row["projected_probability"])
    if not math.isclose(projected, masses[0] + float(row["base_rate"]) * masses[2]):
        raise ValueError(f"Invalid projected probability for {name}")
    meters = "".join(
        f'<div class="meter" style="--color:{color};--value:{mass:.5%}">'
        f'<div class="meter-label"><span><b>{symbol}</b> {label}</span><strong>{mass:.2%}</strong></div>'
        f'<div class="track"><div class="fill"></div><div class="dot"></div></div></div>'
        for symbol, label, mass, color in zip("bdu", LABELS, masses, COLORS)
    )
    decision = row["decision"]
    return f"""
    <section class="card {decision.lower()}">
      <header><div><{heading}>{name}</{heading}><p>{subtitle}</p></div><span class="badge">{decision}</span></header>
      {triangle(masses)}
      <div class="meters">{meters}</div>
      <div class="metrics"><span>Forest attack score <b>{float(row["probability"]):.2%}</b></span>
      <span>SL projection <b>{projected:.2%}</b></span></div>
    </section>"""


def render():
    with (ROOT / "cases.csv").open(encoding="utf-8-sig", newline="") as source:
        rows = {row["subtype"]: row for row in csv.DictReader(source)}
    benign = card(rows["benign"], "Benign", "Normal traffic (ID test)")
    attack = card(rows["SYN"], "SYN flood", "Known subtype (ID test)")
    abstain = card(rows["ICMP"], "ICMP flood", "Held-out subtype (OOD test)")
    data = json.loads((ROOT / "replay-data.json").read_text(encoding="utf-8"))
    udp_card = card(data["udp"]["example"], "UDP flood", "One held-out test record", heading="h3")
    page = f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>U-SHIELD · Subjective Logic replay</title>
<style>
* {{box-sizing:border-box}}
body {{margin:0;background:#edf4ef;color:#19342a;font:16px/1.4 system-ui,sans-serif}}
main {{width:min(1260px,96%);margin:18px auto}}
h1 {{font-size:clamp(25px,4vw,43px);letter-spacing:-.045em;margin:1px 0}}
h2 {{font-size:26px;margin:0}} p {{margin:2px 0}}
.cards {{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}}
.card {{background:#fff;border:1px solid #cadbd0;border-radius:18px;padding:14px 20px}}
header,.meter-label,.metrics {{display:flex;align-items:center;justify-content:space-between;gap:10px}}
header p {{color:#486358}} .badge {{font-weight:800;border-radius:20px;padding:5px 11px;background:#dcefe2}}
.benign .badge {{background:#deeff5;color:#18576a}}
.abstain .badge {{background:#f9e6d8;color:#873714}}
svg {{display:block;width:100%;height:clamp(160px,31vh,270px);margin:5px auto}}
.meters {{display:grid;gap:8px}}
.meter-label {{font-size:15px}} .meter-label b,.meter-label strong {{color:var(--color)}}
.track {{height:6px;background:#dce8e0;border-radius:10px;position:relative;margin:3px 5px}}
.fill {{height:100%;width:var(--value);background:var(--color);border-radius:10px}}
.dot {{position:absolute;top:50%;left:var(--value);transform:translate(-50%,-50%);width:13px;height:13px;background:var(--color);border:2px solid white;border-radius:50%}}
.metrics {{border-top:1px solid #dce8e0;margin-top:13px;padding-top:8px;display:grid;gap:4px}}
.metrics span {{display:flex;gap:8px;align-items:baseline}} .metrics b {{font-size:18px}}
{views.STYLE}
@media(max-width:950px) {{.cards {{grid-template-columns:1fr}}}}
</style>
<body class="public-demo">
<main>
  <h1>U-SHIELD on CICIoT2023</h1>
  <small class="offline-label">Offline dataset replay</small>
  {views.CONTROLS}
  <div id="overview" class="cards">{benign}{attack}{abstain}</div>
  {views.panels(data, udp_card)}
</main>{views.script(data)}</body></html>"""
    return "\n".join(line.rstrip() for line in page.splitlines()) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "index.html")
    args = parser.parse_args()
    args.output.write_text(render(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
