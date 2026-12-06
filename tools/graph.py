#!/usr/bin/env python3
"""Render a POST store as a review graph page.

usage: python3 tools/graph.py <store-dir> <contracts-dir> <out.html>

Labels are the file names in the contracts directory. They are for people; the store knows only hashes.
"""
import hashlib, json, os, re, sys

store, cdir, out = sys.argv[1], sys.argv[2], sys.argv[3]

def canon(raw):
    lines = [" ".join(l.split()) for l in raw.splitlines() if l.split()]
    return "\n".join(lines) + "\n"

labels = {}
for name in sorted(os.listdir(cdir)):
    if name.endswith(".contract"):
        text = canon(open(os.path.join(cdir, name)).read())
        labels[hashlib.sha256(text.encode()).hexdigest()] = name[:-9]

def read(*parts):
    return open(os.path.join(store, *parts)).read()

nodes = {}
for ch in sorted(os.listdir(os.path.join(store, "bindings"))):
    lines = read("contracts", ch).splitlines()
    claims, steps, head = [], [], {}
    for l in lines:
        t = l.split()
        if t[0] in ("claim", "claim2"):
            claims.append({"inputs": 1 if t[0] == "claim" else 2, "grade": t[1], "max": int(t[2]), "expr": " ".join(t[3:])})
        elif t[0] == "steps":
            steps.append({"grade": t[1], "max": int(t[2]), "a": int(t[3]), "b": int(t[4])})
        else:
            head[t[0]] = " ".join(t[1:])
    wits = []
    for wh in sorted(os.listdir(os.path.join(store, "bindings", ch))):
        ev = read("bindings", ch, wh).splitlines()
        text = read("witnesses", wh).strip()
        most = sum(int(l.split()[-1]) for l in ev if l.startswith("steps "))
        wits.append({
            "hash": wh, "tokens": len(text.split()), "text": text,
            "depth": next((l.split()[1] for l in ev if l.startswith("depth ")), "quick"),
            "cases": [l for l in ev if l.startswith("claim ") or l.startswith("steps ")],
            "most": most, "calls": sorted(set(re.findall(r"@([0-9a-f]{64})", text))),
        })
    admitted = sorted((w for w in wits if w["depth"] == "deep"), key=lambda w: (w["most"], w["hash"]))
    serving = admitted[0]["hash"] if admitted else None
    nodes[ch] = {"hash": ch, "label": labels.get(ch, ch[:8]), "head": head, "claims": claims,
                 "steps": steps, "witnesses": wits, "serving": serving,
                 "deps": next((w["calls"] for w in wits if w["hash"] == serving), [])}

def depth(h, seen=()):
    deps = [d for d in nodes[h]["deps"] if d in nodes and d not in seen]
    return 0 if not deps else 1 + max(depth(d, seen + (h,)) for d in deps)

top = max(depth(h) for h in nodes)
cols = {}
for h in sorted(nodes, key=lambda h: nodes[h]["label"]):
    cols.setdefault(top - depth(h), []).append(h)
for c, hs in cols.items():
    for r, h in enumerate(hs):
        nodes[h]["x"], nodes[h]["y"] = 20 + c * 300, 16 + r * 60
width = 20 + (top + 1) * 300 - 80
height = 16 + max(len(hs) for hs in cols.values()) * 60

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>POST store graph</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<style>
/* Layout idea: a summary strip, the dependency graph, and a detail panel beside it. */
:root {
  --bg: #f1f2f6; --surface: #ffffff; --ink: #171a26; --muted: #5b6276; --line: #d3d7e2; --accent: #6a3bd1;
  --proved: #14776a; --enforced: #2a62c2; --measured: #a96c05; --assumed: #c1354a;
  --font-body: "IBM Plex Sans", system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-mono: "IBM Plex Mono", ui-monospace, "SF Mono", Menlo, monospace;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --bg: #11131b; --surface: #1a1d29; --ink: #e7e9f1; --muted: #979eb2; --line: #313649; --accent: #ab8fff;
    --proved: #45c0aa; --enforced: #73a3f6; --measured: #e2aa46; --assumed: #f17383;
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --bg: #11131b; --surface: #1a1d29; --ink: #e7e9f1; --muted: #979eb2; --line: #313649; --accent: #ab8fff;
  --proved: #45c0aa; --enforced: #73a3f6; --measured: #e2aa46; --assumed: #f17383;
}
* { box-sizing: border-box; }
html, body { margin: 0; }
body { background: var(--bg); color: var(--ink); font-family: var(--font-body); font-size: 15px; line-height: 1.45; }
.page { max-width: 1280px; margin: 0 auto; padding: 24px 20px 48px; display: flex; flex-direction: column; gap: 16px; }
header h1 { font-size: 22px; font-weight: 600; margin: 0; }
header p { margin: 4px 0 0; color: var(--muted); max-width: 72ch; }
.mono { font-family: var(--font-mono); font-size: 12px; overflow-wrap: anywhere; }
.summary { display: flex; flex-wrap: wrap; gap: 12px; }
.tile { background: var(--surface); border: 1px solid var(--line); border-radius: 6px; padding: 12px 14px; flex: 1 1 200px; min-width: 0; }
.tile .k { color: var(--muted); font-size: 12.5px; }
.tile .v { font-size: 20px; font-weight: 600; font-variant-numeric: tabular-nums; }
.tile.wide { flex: 2 1 340px; }
.bar { display: flex; height: 10px; border-radius: 3px; overflow: hidden; margin: 8px 0 6px; gap: 2px; }
.barkey { display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: 12.5px; color: var(--muted); font-variant-numeric: tabular-nums; }
.pill { display: inline-block; font-size: 11.5px; font-weight: 600; border-radius: 4px; padding: 1px 7px; border: 1px solid currentColor; white-space: nowrap; background: color-mix(in srgb, currentColor 10%, var(--surface)); }
.g-proved { color: var(--proved); } .g-enforced { color: var(--enforced); } .g-measured { color: var(--measured); } .g-assumed { color: var(--assumed); }
.main { display: grid; grid-template-columns: minmax(0, 1fr) 400px; gap: 16px; align-items: start; }
@media (max-width: 980px) { .main { grid-template-columns: minmax(0, 1fr); } }
.graph { background: var(--surface); border: 1px solid var(--line); border-radius: 6px; overflow-x: auto; margin: 0; }
.graph svg { display: block; width: 100%; min-width: 520px; height: auto; }
.graph figcaption { border-top: 1px solid var(--line); padding: 10px 14px; color: var(--muted); font-size: 13px; }
.edge { fill: none; stroke: var(--muted); stroke-width: 1.5; }
.mk path { fill: var(--muted); }
.node { cursor: pointer; }
.node rect.box { stroke: var(--line); stroke-width: 1.2; }
.node text { fill: var(--ink); font-family: var(--font-body); font-size: 13px; }
.node text.name { font-weight: 600; }
.node text.sub { fill: var(--muted); font-family: var(--font-mono); font-size: 10.5px; }
.node text.letter { font-size: 10.5px; font-weight: 600; text-anchor: middle; }
.node.sel rect.box { stroke: var(--ink); stroke-width: 2.2; }
[tabindex]:focus-visible, button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.card { background: var(--surface); border: 1px solid var(--line); border-radius: 6px; padding: 14px 16px; }
.card h2 { font-size: 16px; font-weight: 600; margin: 0; }
.card h3 { font-size: 12.5px; font-weight: 600; color: var(--muted); margin: 16px 0 6px; }
.rows { display: grid; grid-template-columns: auto 1fr; gap: 4px 12px; margin: 10px 0 0; font-size: 13.5px; }
.rows dt { color: var(--muted); } .rows dd { margin: 0; min-width: 0; }
ul.list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 10px; }
ul.claims li { display: grid; grid-template-columns: 82px 1fr; gap: 8px; font-size: 13.5px; }
.why { color: var(--muted); font-size: 12.5px; margin-top: 2px; }
.quiet { color: var(--muted); font-size: 13.5px; }
ul.list button { font: inherit; color: var(--ink); background: none; border: 0; padding: 0; cursor: pointer; text-decoration: underline; text-decoration-color: var(--line); text-underline-offset: 3px; }
details summary { cursor: pointer; font-size: 12.5px; color: var(--muted); }
</style>
</head>
<body>
<div class="page">
  <header>
    <h1>POST store graph</h1>
    <p>Every contract in the store that has a witness bound to it, drawn from the store's own files. Labels come from contract file names. The store itself knows only hashes.</p>
  </header>
  <section class="summary" id="summary" aria-label="Summary"></section>
  <div class="main">
    <figure class="graph">
      <svg id="svg" viewBox="0 0 __W__ __H__" role="img" aria-label="Contracts in the store, with an arrow from each contract to the contracts its serving witness calls."></svg>
      <figcaption>An arrow means the serving witness of one contract calls another. Colour shows the weakest grade among a contract's claims. Dots show each claim. Select a contract for its claims and witnesses.</figcaption>
    </figure>
    <div id="panel"></div>
  </div>
</div>
<script>
const N = __DATA__;
const IDS = Object.keys(N);
const W = 200, H = 46;
const RANK = { proved: 3, enforced: 2, measured: 1, assumed: 0 };
const GRADES = ["proved", "enforced", "measured", "assumed"];
const LETTER = { proved: "P", enforced: "E", measured: "M", assumed: "A" };
const BUILT_IN = ["always finishes", "touches nothing"];
const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const pill = g => `<span class="pill g-${g}">${g}</span>`;
const short = h => h.slice(0, 8);
let sel = IDS.find(id => N[id].deps.length) || IDS[0];

function grades(id) {
  const n = N[id];
  return n.claims.map(c => c.grade).concat(n.steps.map(s => s.grade)).concat(BUILT_IN.map(() => "proved"));
}
function weakest(id, seen = []) {
  let g = grades(id).reduce((a, b) => RANK[b] < RANK[a] ? b : a, "proved");
  for (const d of N[id].deps) if (N[d] && !seen.includes(d)) {
    const e = weakest(d, seen.concat(id));
    if (RANK[e] < RANK[g]) g = e;
  }
  return g;
}
function serving(id) { return N[id].witnesses.find(w => w.hash === N[id].serving); }

function renderSummary() {
  const counts = { proved: 0, enforced: 0, measured: 0, assumed: 0 };
  let total = 0, wits = 0, admitted = 0;
  IDS.forEach(id => { grades(id).forEach(g => { counts[g]++; total++; });
    N[id].witnesses.forEach(w => { wits++; if (w.depth === "deep") admitted++; }); });
  document.getElementById("summary").innerHTML = `
    <div class="tile wide">
      <div class="k">${total} claims across ${IDS.length} contracts, by grade</div>
      <div class="bar">${GRADES.map(g => `<span style="flex:${counts[g]};background:var(--${g})"></span>`).join("")}</div>
      <div class="barkey">${GRADES.map(g => `<span><b class="g-${g}">${counts[g]}</b> ${g}</span>`).join("")}</div>
    </div>
    <div class="tile"><div class="v">${admitted} of ${wits}</div><div class="k">witnesses that passed the deep check</div></div>
    <div class="tile"><div class="v">${counts.proved}</div><div class="k">proved claims, all of them guaranteed by the witness form</div></div>`;
}

function renderGraph() {
  let s = `<defs><marker id="mk" class="mk" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z"/></marker></defs>`;
  for (const a of IDS) for (const b of N[a].deps) if (N[b]) {
    const A = N[a], B = N[b];
    const x1 = A.x + W, y1 = A.y + H / 2, x2 = B.x - 3, y2 = B.y + H / 2, mx = (x1 + x2) / 2;
    s += `<path class="edge" d="M${x1} ${y1}C${mx} ${y1} ${mx} ${y2} ${x2} ${y2}" marker-end="url(#mk)"/>`;
  }
  for (const id of IDS) {
    const n = N[id], wk = weakest(id), gs = grades(id);
    let dots = "";
    gs.slice(0, 16).forEach((g, i) => { dots += `<circle cx="${n.x + W - 12 - i * 8}" cy="${n.y + 35}" r="2.8" fill="var(--${g})"/>`; });
    s += `<g class="node${sel === id ? " sel" : ""}" data-id="${id}" tabindex="0" role="button" aria-label="${esc(n.label)}">
      <rect class="box" x="${n.x}" y="${n.y}" width="${W}" height="${H}" rx="4" style="fill:color-mix(in srgb, var(--${wk}) 9%, var(--surface))"/>
      <rect x="${n.x}" y="${n.y}" width="5" height="${H}" fill="var(--${wk})"/>
      <rect x="${n.x + W - 26}" y="${n.y + 6}" width="18" height="15" rx="3" fill="none" stroke="var(--${wk})"/>
      <text class="letter" x="${n.x + W - 17}" y="${n.y + 17.5}" style="fill:var(--${wk})">${LETTER[wk]}</text>
      ${dots}
      <text class="name" x="${n.x + 14}" y="${n.y + 19}">${esc(n.label)}</text>
      <text class="sub" x="${n.x + 14}" y="${n.y + 35}">#${short(id)}</text>
    </g>`;
  }
  document.getElementById("svg").innerHTML = s;
}

function renderPanel() {
  const n = N[sel], sv = serving(sel);
  const caseLine = i => sv ? (sv.cases.find(l => l.startsWith("claim " + i + " ")) || "") : "";
  const stepLine = i => sv ? (sv.cases.find(l => l.startsWith("steps " + i + " ")) || "") : "";
  const ran = l => { const m = l.match(/cases (\d+) (all|sampled)/); return m ? `${Number(m[1]).toLocaleString()} cases run, ${m[2] === "all" ? "the whole domain" : "a sample of the domain"}` : "not yet run"; };
  const claims = n.claims.map((c, i) => `<li><div>${pill(c.grade)}</div><div><span class="mono">${esc(c.expr)}</span>
      <div class="why">Covers ${c.inputs === 1 ? "every input" : "every pair of inputs"} from 0 to ${c.max.toLocaleString()}. ${ran(caseLine(i))}.</div></div></li>`).join("");
  const steps = n.steps.map((s, i) => { const m = stepLine(i).match(/most (\d+)/);
    return `<li><div>${pill(s.grade)}</div><div>At most ${s.a}·n + ${s.b} steps
      <div class="why">Covers every input from 0 to ${s.max.toLocaleString()}. ${ran(stepLine(i))}${m ? `. The most used was ${Number(m[1]).toLocaleString()}` : ""}.</div></div></li>`; }).join("");
  const built = BUILT_IN.map(t => `<li><div>${pill("proved")}</div><div>${t}<div class="why">Holds for every witness, because the form has no unbounded loop and no operation that touches anything.</div></div></li>`).join("");
  const deps = n.deps.filter(d => N[d]);
  const wits = n.witnesses.map(w => `<li><div><span class="mono">#${short(w.hash)}</span> · ${w.tokens} tokens · ${w.depth === "deep" ? "deep check passed" : "quick check only"}${w.most ? ` · ${w.most.toLocaleString()} steps at most` : ""}${w.hash === n.serving ? " · <b>serves calls</b>" : ""}</div>
      <details><summary>Witness text</summary><div class="mono">${esc(w.text)}</div></details></li>`).join("");
  document.getElementById("panel").innerHTML = `<div class="card">
    <h2>${esc(n.label)}</h2>
    <div class="mono quiet">contract #${n.hash}</div>
    <dl class="rows">
      <dt>takes</dt><dd>${esc(n.head.takes || "")}</dd>
      <dt>gives</dt><dd>${esc(n.head.gives || "")}</dd>
      <dt>touches</dt><dd>${esc(n.head.touches || "")}</dd>
    </dl>
    <h3>Claims</h3>
    <ul class="list claims">${claims}${steps}${built}</ul>
    <h3>Relies on</h3>
    ${deps.length ? `<ul class="list">${deps.map(d => `<li><button data-go="${d}">${esc(N[d].label)}</button> <span class="quiet">weakest grade ${weakest(d)}</span></li>`).join("")}</ul>` : `<div class="quiet">Nothing. Its serving witness calls no other unit.</div>`}
    <h3>Witnesses bound to this contract</h3>
    <ul class="list">${wits}</ul>
  </div>`;
}
function render() { renderGraph(); renderPanel(); }
function pick(id) { sel = id; render(); }
const svg = document.getElementById("svg");
svg.addEventListener("click", e => { const g = e.target.closest(".node"); if (g) pick(g.dataset.id); });
svg.addEventListener("keydown", e => {
  if (e.key !== "Enter" && e.key !== " ") return;
  const g = e.target.closest(".node"); if (!g) return;
  e.preventDefault(); const id = g.dataset.id; pick(id);
  const again = svg.querySelector(`[data-id="${id}"]`); if (again) again.focus();
});
document.getElementById("panel").addEventListener("click", e => { const b = e.target.closest("[data-go]"); if (b) pick(b.dataset.go); });
renderSummary(); render();
</script>
</body>
</html>
"""
html = PAGE.replace("__DATA__", json.dumps(nodes)).replace("__W__", str(width + 100)).replace("__H__", str(height))
open(out, "w").write(html)
print(f"{len(nodes)} contracts written to {out}")
