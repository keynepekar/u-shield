"""Render three recorded synthetic opinions in a local browser."""
import argparse
import csv
import math
from pathlib import Path
import os
import subprocess
import tempfile
import webbrowser

ROOT = Path(__file__).resolve().parent
VERTICES = ((355, 276), (65, 276), (210, 276 - 145 * math.sqrt(3)))  # b, d, u
COLORS = ("#14694d", "#176e8b", "#ab431d")
LABELS = ("Belief in attack", "Belief in benign", "Uncertainty")

PRESENTER_CONTROLS = """
  <nav class="presenter" aria-label="Replay views" hidden>
    <button type="button" data-view="all" aria-keyshortcuts="0" aria-pressed="true">Overview <kbd>0</kbd></button>
    <button type="button" data-view="benign" aria-keyshortcuts="1" aria-pressed="false">Benign <kbd>1</kbd></button>
    <button type="button" data-view="attack" aria-keyshortcuts="2" aria-pressed="false">SYN <kbd>2</kbd></button>
    <button type="button" data-view="abstain" aria-keyshortcuts="3" aria-pressed="false">ICMP <kbd>3</kbd></button>
    <button type="button" data-view="compare" aria-keyshortcuts="4" aria-pressed="false">Compare SYN and ICMP <kbd>4</kbd></button>
    <button type="button" data-view="udp" aria-keyshortcuts="5" aria-pressed="false">UDP result <kbd>5</kbd></button>
  </nav>"""

UDP_RESULT = """
  <section class="result" aria-labelledby="udp-title" hidden>
    <h2 id="udp-title">Most correct alerts were withheld on held-out UDP</h2>
    <p>Exploratory CICIoT2023 run · 68 CSV files · seed 42 · 136,000 sampled records</p>
    <table>
      <caption>Random forest on the same 43,999 test rows across policies</caption>
      <thead><tr><th scope="col">Policy</th><th scope="col">UDP alerts / 42,000</th>
        <th scope="col">Benign abstentions / 1,999</th><th scope="col">Coverage</th></tr></thead>
      <tbody>
        <tr><th scope="row">Forest alone</th><td>41,997</td><td>0</td><td>100.00%</td></tr>
        <tr><th scope="row">Margin rejection</th><td>9</td><td>0</td><td>4.57%</td></tr>
        <tr><th scope="row">SL support rejection</th><td>13</td><td>604</td><td>3.20%</td></tr>
      </tbody>
    </table>
    <p class="result-note">Labels come from dataset folders. Capture independence remains unverified.</p>
  </section>"""

PRESENTER_SCRIPT = """
<script>
  const views = {
    all: ['benign', 'attack', 'abstain'],
    benign: ['benign'],
    attack: ['attack'],
    abstain: ['abstain'],
    compare: ['attack', 'abstain'],
    udp: [],
  };
  const presenter = document.querySelector('.presenter');
  const gallery = document.querySelector('.cards');
  const result = document.querySelector('.result');
  const replayContext = document.querySelectorAll('.intro, footer');
  const buttons = Array.from(presenter.querySelectorAll('button'));
  const cards = Array.from(gallery.querySelectorAll('.card'));

  function show(view) {
    const visible = views[view];
    const showResult = view === 'udp';
    gallery.hidden = showResult;
    result.hidden = !showResult;
    for (const element of replayContext) {
      element.hidden = showResult;
    }
    gallery.dataset.layout = visible.length === 1 ? 'single' : view;
    for (const card of cards) {
      card.hidden = !visible.some(verdict => card.classList.contains(verdict));
    }
    for (const button of buttons) {
      button.setAttribute('aria-pressed', String(button.dataset.view === view));
    }
  }

  for (const button of buttons) {
    button.addEventListener('click', () => show(button.dataset.view));
  }
  document.addEventListener('keydown', event => {
    if (event.ctrlKey || event.altKey || event.metaKey || event.repeat) return;
    const key = /^Digit[0-5]$/.test(event.code) ? event.code.slice(-1) : event.key;
    const button = buttons.find(control => control.getAttribute('aria-keyshortcuts') === key);
    if (button) {
      event.preventDefault();
      button.focus({preventScroll: true});
      show(button.dataset.view);
    }
  });
  presenter.hidden = false;
</script>"""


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


def card(row, name, subtitle):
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
      <header><div><h2>{name}</h2><p>{subtitle}</p></div><span class="badge">{decision}</span></header>
      {triangle(masses)}
      <div class="meters">{meters}</div>
      <div class="metrics"><span>Forest attack score <b>{float(row["probability"]):.2%}</b></span>
      <span>SL projection <b>{projected:.2%}</b></span></div>
    </section>"""


def render(predictions, public=False):
    with predictions.open(encoding="utf-8-sig", newline="") as source:
        rows = {
            row["subtype"]: row
            for row in csv.DictReader(source)
            if public or (
                row["model"] == "random_forest"
                and row.get("policy", "sl_support") == "sl_support"
                and (row["evaluation"], row["record_id"]) in {
                    ("id", "benign-0-0"), ("id", "ddos_alpha-1-0"), ("ood", "ddos_beta-0-0")
                }
            )
        }
    benign = card(rows["benign"], "Benign", "Normal traffic (ID test)")
    if public:
        attack = card(rows["SYN"], "SYN flood", "Known subtype (ID test)")
        abstain = card(rows["ICMP"], "ICMP flood", "Held-out subtype (OOD test)")
        title = "U-SHIELD on CICIoT2023"
        kicker = ""
        intro = ('<p class="intro">Offline replay · Three selected records · '
                 'Random forest with SL support rejection</p>')
        footer = ("<footer>ICMP held out · 16 CSV files · seed 42. "
                  "The forest score informs the binary verdict. Low support can withhold it.</footer>")
    else:
        attack = card(rows["ddos_alpha"], "Alpha", "Known subtype (ID test)")
        abstain = card(rows["ddos_beta"], "Beta", "Held-out subtype (OOD test)")
        kicker = '<div class="kicker">U-SHIELD · OFFLINE REPLAY · SYNTHETIC DATA</div>'
        title = "Support and abstention in three predictions"
        intro = '<p class="intro">Alpha was represented in training. Beta was held out until testing.</p>'
        footer = "<footer>Synthetic smoke test · Recorded predictions · Random Forest · Seed 42 · b + d + u = 1 · SL projection = b + 0.5u</footer>"
    page_class = ' class="public-demo"' if public else ""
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
.kicker {{font-size:13px;font-weight:750;letter-spacing:.12em;color:#46675a}}
.intro {{margin:0 0 12px;color:#486358}}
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
footer {{margin:9px 0;color:#486358;font-size:14px}}
.public-demo {{min-height:100vh;display:flex;flex-direction:column}}
.public-demo main {{margin:auto;padding:20px 0}}
.public-demo h1,.public-demo .intro,.public-demo footer {{text-align:center}}
.public-demo h1 {{margin:0 0 4px}}
.public-demo .intro {{margin-bottom:18px}}
.presenter {{display:flex;flex-wrap:wrap;justify-content:center;gap:6px;margin:0 0 16px}}
.presenter button {{border:1px solid #829d8e;border-radius:8px;background:#fff;color:#19342a;
                    font:inherit;font-weight:650;padding:6px 10px;cursor:pointer}}
.presenter button[aria-pressed="true"] {{background:#19342a;color:#fff;border-color:#19342a}}
.presenter button:focus-visible {{outline:3px solid #176e8b;outline-offset:2px}}
.presenter kbd {{margin-left:3px;font-size:12px}}
[hidden] {{display:none!important}}
.cards[data-layout="single"] {{grid-template-columns:minmax(0,620px);justify-content:center}}
.cards[data-layout="compare"] {{grid-template-columns:repeat(2,minmax(0,515px));justify-content:center}}
.result {{max-width:930px;margin:auto;background:#fff;border:1px solid #cadbd0;
          border-radius:18px;padding:clamp(12px,3vw,30px)}}
.result table {{width:100%;border-collapse:collapse;margin:12px 0}}
.result caption {{text-align:left;color:#486358;padding:9px 0}}
.result th,.result td {{padding:clamp(5px,1vw,14px);border-bottom:1px solid #cadbd0}}
.result th {{text-align:left}} .result td {{text-align:right;font-variant-numeric:tabular-nums}}
.result thead {{background:#e4f1e8}}
.result-note {{color:#486358;font-size:14px}}
@media(max-width:950px) {{.cards {{grid-template-columns:1fr}}}}
@media(max-width:660px) {{.cards[data-layout="compare"] {{grid-template-columns:minmax(0,515px)}}}}
</style>
<body{page_class}>
<main>
  {kicker}
  <h1>{title}</h1>
  {intro}
  {PRESENTER_CONTROLS if public else ""}
  <div class="cards">{benign}{attack}{abstain}</div>
  {UDP_RESULT if public else ""}
  {footer}
</main>{PRESENTER_SCRIPT if public else ""}</body></html>"""
    return "\n".join(line.rstrip() for line in page.splitlines()) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--recalculate", action="store_true", help="fit models and replay a fresh run")
    modes.add_argument("--public", action="store_true", help="replay three CICIoT2023 predictions")
    parser.add_argument("--repo", type=Path, default=ROOT.parent.parent)
    parser.add_argument("--render-only", action="store_true")
    args = parser.parse_args()
    predictions = ROOT / ("public-demo.csv" if args.public else "predictions.csv")
    if args.recalculate:
        import sys

        repo = args.repo.resolve()
        pipeline = repo / "examples" / "synthetic_pipeline.py"
        if not pipeline.is_file():
            parser.error("pass --repo with the path of an up-to-date U-SHIELD clone")
        output = Path(tempfile.mkdtemp(prefix="ushield-demo-")) / "run"
        env = {**os.environ, "PYTHONPATH": str(repo / "src")}
        subprocess.run([sys.executable, str(pipeline), "--seed", "42", "--output", str(output)],
                       cwd=repo, env=env, check=True)
        predictions = output / "predictions.csv"

    filename = "U-SHIELD - CICIoT2023.html" if args.public else "U-SHIELD - Synthetic.html"
    page = Path(tempfile.gettempdir()) / filename
    page.write_text(render(predictions, public=args.public), encoding="utf-8")
    print(page)
    if not args.render_only and not webbrowser.open(page.as_uri()):
        raise SystemExit(f"Open this file in your browser: {page}")


if __name__ == "__main__":
    main()


