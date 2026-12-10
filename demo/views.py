"""Presenter views for the public offline replay."""
import json

CONTROLS = """
<nav class="presenter" aria-label="Replay views" hidden>
  <button type="button" aria-keyshortcuts="1" aria-controls="overview" aria-pressed="true">1. Overview</button>
  <button type="button" aria-keyshortcuts="2" aria-controls="explore" aria-pressed="false">2. Explore</button>
  <button type="button" aria-keyshortcuts="3" aria-controls="mixed" aria-pressed="false">3. Mixed test</button>
  <button type="button" aria-keyshortcuts="4" aria-controls="udp" aria-pressed="false">4. UDP result</button>
</nav>"""

EXPLORE = """
<section id="explore" class="replay-panel" aria-labelledby="explore-title" hidden>
  <h2 id="explore-title">Explore the CICIoT2023 replay</h2>
  <label class="replay-picker">Records per group
    <select id="sample-size">
      <option value="25">25</option>
      <option value="100" selected>100</option>
      <option value="250">250</option>
      <option value="500">500</option>
      <option value="1000">1,000</option>
      <option value="all">All available</option>
    </select>
  </label>
  <div class="charts">
    <figure><h3>Verdicts with support rejection</h3><div class="chart-legend" id="verdicts-legend"></div><div id="verdicts"></div></figure>
    <figure><h3>Uncertainty (u)</h3><div class="chart-legend" id="uncertainty-legend"></div><div id="uncertainty"></div></figure>
  </div>
</section>"""

MIXED = """
<section id="mixed" class="replay-panel" aria-labelledby="mixed-title" hidden>
  <h2 id="mixed-title">Benign, known and held-out traffic</h2>
  <label class="replay-picker">Mix
    <select id="mix-size">
      <option value="balanced">Balanced (100 each)</option>
      <option value="mostly-benign">Mostly benign (1,000 / 100 / 25)</option>
      <option value="all">All available</option>
    </select>
  </label>
  <div class="comparison">
    <table>
      <caption>Same test records for both policies</caption>
      <thead><tr><th scope="col">Traffic group</th><th scope="col">Forest alone</th><th scope="col">Support rejection</th></tr></thead>
      <tbody id="mix-body"></tbody>
      <tfoot id="mix-total"></tfoot>
    </table>
  </div>
</section>"""

POLICIES = (
    ("no_rejection", "Forest alone"),
    ("margin", "Margin rejection"),
    ("sl_support", "Support rejection"),
)


def udp_panel(udp, opinion_card):
    attacks = udp["udp_records"]
    rows = []
    for key, label in POLICIES:
        result = udp["policies"][key]
        alerts = result["alerts"]
        rows.append(f"""
        <tr><th scope="row">{label}</th>
          <td><div class="udp-alerts"><strong>{alerts:,}</strong>
            <div class="chart-bar udp-bar" aria-hidden="true"><span style="width:{alerts/attacks:.6%}"></span></div>
          </div></td>
          <td>{result["benign_abstentions"]:,}</td><td>{result["coverage"]:.2%}</td></tr>""")
    return f"""
<section id="udp" class="replay-panel" aria-labelledby="udp-title" hidden>
  <h2 id="udp-title">Most correct alerts were withheld on held-out UDP</h2>
  <div class="udp-layout">
    <div class="comparison">
      <table>
        <caption>Same random forest and {udp["test_records"]:,} test records for all three policies</caption>
        <thead><tr><th scope="col">Policy</th><th scope="col">UDP alerts / {attacks:,}</th>
          <th scope="col">Benign abstentions / {udp["benign_records"]:,}</th><th scope="col">Coverage</th></tr></thead>
        <tbody>{"".join(rows)}
        </tbody>
      </table>
      <p class="result-note">Run on {udp["sampled_records"]:,} sampled records</p>
    </div>
    {opinion_card}
  </div>
</section>"""


def panels(data, udp_card):
    return EXPLORE + MIXED + udp_panel(data["udp"], udp_card)


def script(data):
    content = json.dumps({key: data["icmp"][key] for key in ("explore", "mix")})
    return f'<script type="application/json" id="replay-data">{content}</script>\n' + SCRIPT


SCRIPT = """
<script>
  const presenter = document.querySelector('.presenter');
  const buttons = Array.from(presenter.querySelectorAll('button'));
  function show(selected) {
    for (const button of buttons) {
      const active = button === selected;
      button.setAttribute('aria-pressed', String(active));
      document.getElementById(button.getAttribute('aria-controls')).hidden = !active;
    }
  }

  for (const button of buttons) button.addEventListener('click', () => show(button));
  document.addEventListener('keydown', event => {
    if (event.ctrlKey || event.altKey || event.metaKey || event.repeat ||
        event.target.closest('select, input, textarea, [contenteditable]')) return;
    const key = /^Digit[1-4]$/.test(event.code) ? event.code.slice(-1) : event.key;
    const button = buttons.find(control => control.getAttribute('aria-keyshortcuts') === key);
    if (button) {
      event.preventDefault();
      button.focus({preventScroll: true});
      show(button);
    }
  });

  const data = JSON.parse(document.getElementById('replay-data').textContent);
  const groups = ['Benign (ID)', 'SYN (ID)', 'ICMP (OOD)'];
  const variants = {
    verdicts: {names: ['Benign', 'Attack', 'Abstain'], colors: ['#176e8b', '#14694d', '#ab431d']},
    uncertainty: {names: ['0–<25%', '25–<50%', '50–<75%', '75–100%'],
                  colors: ['#cee5da', '#8abda8', '#46846d', '#225746']}
  };
  const format = new Intl.NumberFormat('en-US');
  const sampleSize = document.getElementById('sample-size');
  const mixSize = document.getElementById('mix-size');

  function node(tag, cls, text) {
    const item = document.createElement(tag);
    if (cls) item.className = cls;
    if (text !== undefined) item.textContent = text;
    return item;
  }
  function bar(counts, n, colors) {
    const track = node('div', 'chart-bar');
    track.setAttribute('aria-hidden', 'true');
    counts.forEach((count, i) => {
      const segment = node('span', '');
      segment.style.width = (100 * count / n) + '%';
      segment.style.backgroundColor = colors[i];
      track.append(segment);
    });
    return track;
  }
  function details(counts, names) {
    return counts.map((count, i) => names[i] + ' ' + format.format(count)).join(' · ');
  }
  function drawExplore() {
    for (const [key, {names, colors}] of Object.entries(variants)) {
      const chart = document.getElementById(key);
      chart.replaceChildren(...data.explore[sampleSize.value].map((sample, i) => {
        const group = node('div', 'chart-group');
        const label = node('div', 'chart-label');
        label.append(node('span', '', groups[i]),
          node('span', 'chart-detail', format.format(sample.n) + ' / ' + format.format(sample.available)));
        group.append(label, bar(sample[key], sample.n, colors),
                     node('div', 'chart-detail', details(sample[key], names)));
        return group;
      }));
    }
  }
  function mixRow(label, n, baseline, support) {
    const row = node('tr', '');
    const name = node('th', '', label);
    name.scope = 'row';
    name.append(node('small', 'chart-detail', format.format(n) + ' records'));
    row.append(name);
    for (const counts of [baseline, support]) {
      const cell = node('td', '');
      const {names, colors} = variants.verdicts;
      cell.append(bar(counts, n, colors), node('div', 'chart-detail', details(counts, names)));
      row.append(cell);
    }
    return row;
  }
  function drawMix() {
    const mix = data.mix[mixSize.value];
    document.getElementById('mix-body').replaceChildren(...mix.map((group, i) =>
      mixRow(groups[i], group.n, group.no_rejection, group.sl_support)));
    const total = mix.reduce((sum, group) => sum + group.n, 0);
    const sumVerdicts = key => variants.verdicts.names.map((_, i) =>
      mix.reduce((sum, group) => sum + group[key][i], 0));
    document.getElementById('mix-total').replaceChildren(
      mixRow('Total', total, sumVerdicts('no_rejection'), sumVerdicts('sl_support')));
  }
  for (const [key, {names, colors}] of Object.entries(variants)) {
    const legend = document.getElementById(key + '-legend');
    names.forEach((name, i) => {
      const item = node('span', '');
      const swatch = node('i', 'chart-swatch');
      swatch.style.backgroundColor = colors[i];
      swatch.setAttribute('aria-hidden', 'true');
      item.append(swatch, document.createTextNode(name));
      legend.append(item);
    });
  }
  sampleSize.addEventListener('change', drawExplore);
  mixSize.addEventListener('change', drawMix);
  drawExplore();
  drawMix();
  presenter.hidden = false;
</script>"""

STYLE = """
.public-demo {min-height:100vh;display:flex;flex-direction:column}
.public-demo main {margin:auto;padding:24px 0}
.public-demo h1 {text-align:center;margin:0;font-size:clamp(36px,4.8vw,56px)}
.offline-label {display:block;text-align:center;color:#486358;font-size:14px}
.presenter {display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin:26px 0 20px}
.presenter button,.replay-picker select {
  border:1px solid #829d8e;border-radius:8px;background:#fff;color:#19342a;
  font:inherit;font-weight:650;padding:7px 10px;cursor:pointer
}
.presenter button[aria-pressed="true"] {background:#19342a;color:#fff;border-color:#19342a}
.presenter button:focus-visible,.replay-picker select:focus-visible {outline:3px solid #176e8b;outline-offset:2px}
[hidden] {display:none!important}
.replay-panel {width:min(100%,1030px);margin:auto}
.replay-panel h2 {font-size:clamp(23px,3vw,32px);letter-spacing:-.025em;margin:0 0 12px}
.replay-picker {display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin:0 0 14px;font-weight:600}
.charts {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.charts figure,.comparison {margin:0;background:#fff;border:1px solid #cadbd0;border-radius:14px;padding:clamp(10px,2vw,22px)}
.charts h3 {font-size:21px;margin:0 0 6px}
.chart-legend {display:flex;flex-wrap:wrap;gap:4px 14px;margin:0 0 15px;color:#486358;font-size:14px}
.chart-legend span {display:inline-flex;gap:5px;align-items:center}
.chart-swatch {width:10px;height:10px;border-radius:2px}
.chart-group + .chart-group {margin-top:13px}
.chart-label {display:flex;justify-content:space-between;gap:8px;font-weight:650}
.chart-detail {display:block;color:#486358;font-size:14px;font-weight:400;font-variant-numeric:tabular-nums}
.chart-bar {display:flex;height:12px;border-radius:4px;overflow:hidden;margin:5px 0 3px;background:#e5eee8}
.comparison table {width:100%;border-collapse:collapse}
.comparison caption {text-align:left;color:#486358;padding:0 0 10px}
.comparison th,.comparison td {text-align:left;padding:clamp(4px,1vw,13px);border-bottom:1px solid #cadbd0}
.comparison thead,.comparison tfoot {background:#e4f1e8}
.comparison td {font-variant-numeric:tabular-nums}
#udp {width:min(100%,1260px)}
.udp-layout {display:grid;grid-template-columns:minmax(0,1fr) minmax(300px,34%);gap:16px;align-items:start}
.udp-layout .card h3 {font-size:22px;margin:0}
.udp-layout .card svg {height:clamp(160px,25vh,225px)}
.udp-alerts {min-width:4ch}
.udp-bar span {background:#14694d}
.result-note {margin:12px 0 0;color:#52675c;font-size:13px}
@media(max-width:850px) {
  .udp-layout {grid-template-columns:minmax(0,1fr)}
  .udp-layout .card {width:min(100%,460px);justify-self:center}
}
@media(max-width:680px) {
  .charts {grid-template-columns:1fr}
  .comparison th,.comparison td {font-size:14px}
  .comparison .chart-detail {font-size:12px}
  #udp table {table-layout:fixed}
  #udp th {overflow-wrap:anywhere}
}
"""
