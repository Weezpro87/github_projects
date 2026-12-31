#!/usr/bin/env python3
"""
Reads the generated SHOCKER kit (run build_pack.py first) and assembles the
self-contained interactive tutorial: Shocker_Academy.html. Fully offline —
all audio is embedded as base64, so it works from a double-click on the SD
card with no internet connection, and also renders as a live Claude Artifact.
"""
import os
import json
import base64

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "SHOCKER")

with open(os.path.join(ROOT, "kit_index.json")) as f:
    INDEX = json.load(f)

GENRE_ORDER = ["Trap", "BoomBap", "LoFi", "Drill"]
GENRE_LABEL = {"Trap": "Trap", "BoomBap": "Boom Bap", "LoFi": "Lo-Fi", "Drill": "Drill"}
LANES = INDEX["lanes"]

PAD_LABELS = {
    "KICK": "Kick", "KICK_ALT": "Kick Alt", "SNARE": "Snare", "CLAP": "Clap",
    "HAT_CLOSED": "Hat Closed", "HAT_OPEN": "Hat Open", "HAT_ROLL": "Hat Roll",
    "BASS": "808 Bass", "PERC1": "Perc Wood", "PERC2": "Perc Conga",
    "FX": "FX Impact", "TEXTURE": "Texture",
}


def rgb_to_hex(rgb):
    return "#%02x%02x%02x" % tuple(rgb)


def b64_wav(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def build_kit_json():
    kit = {}
    for name in GENRE_ORDER:
        g = INDEX["genres"][name]
        pads = []
        for s in g["samples"]:
            full_path = os.path.join(ROOT, name, s["rel_path"])
            pads.append({
                "id": s["pad"],
                "label": PAD_LABELS.get(s["pad"], s["pad"]),
                "cat": s["category"],
                "src": "data:audio/wav;base64," + b64_wav(full_path),
            })
        kit[name] = {
            "label": GENRE_LABEL[name],
            "bpm": g["bpm"],
            "color": rgb_to_hex(g["color"]),
            "pads": pads,
        }
    return kit


def build_templates_json():
    return INDEX["templates"]


CATEGORY_COLOR_VARS = {
    "Kicks": "var(--c-kick)", "SnaresClaps": "var(--c-snare)",
    "Hats": "var(--c-hat)", "Bass808": "var(--c-bass)", "PercsFX": "var(--c-fx)",
}

HTML_TEMPLATE = r"""<meta charset="utf-8">
<meta name="claude:viewport-fit-sides" content="cover">
<title>Shocker Academy</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
<style>
/* layout: quiet gold-on-black hero with a hairline rule, genre tabs below switch an
   active kit jewel-tone; pad grid + step sequencer sit side-by-side on desktop */
:root{
  --bg:#0c0b0a; --surface:#18160f; --surface-2:#211e16; --fg:#eee8db; --muted:#a99a7f;
  --border:#352f22; --accent:#c9a25a; --accent-2:#8f7447; --gold-hi:#f3dfa6;
  --c-kick:#c9752b; --c-snare:#d4af6a; --c-hat:#2f7d7a; --c-bass:#6b4e9e; --c-fx:#8c3b52;
  color-scheme: dark;
  font-family:'Inter',system-ui,sans-serif;
}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--fg);margin:0;padding-inline:max(16px, env(safe-area-inset-left,0px)) max(16px, env(safe-area-inset-right,0px));padding-block:0 32px}
h1,h2,h3{font-family:'Anton',sans-serif;letter-spacing:.03em;text-wrap:balance;margin:0;font-weight:400}
.mono{font-family:'JetBrains Mono',monospace}
a{color:var(--accent)}
button{font-family:inherit;cursor:pointer}

.hero{
  margin-top:calc(-1 * env(safe-area-inset-top,0px));
  padding-top:calc(env(safe-area-inset-top,0px) + 2.4rem);
  padding-bottom:1.8rem;
  background:
    radial-gradient(ellipse 70% 60% at 50% 0%, color-mix(in srgb, var(--accent) 10%, transparent), transparent 60%),
    var(--bg);
  border-bottom:1px solid var(--border);
}
.hero-inner{max-width:980px;margin:0 auto}
.hero h1{font-size:clamp(2.6rem,9vw,4.6rem);line-height:.95;
  background:linear-gradient(180deg, var(--gold-hi), var(--accent-2));
  -webkit-background-clip:text;background-clip:text;color:transparent;}
.hero .rule{width:min(260px,40%);height:1px;background:linear-gradient(90deg, var(--accent-2), transparent);margin:1rem 0}
.hero p{color:var(--muted);font-size:1.05rem;max-width:62ch;margin-top:.9rem}
.hero .tagline{color:var(--muted);font-weight:600;letter-spacing:.18em;text-transform:uppercase;font-size:.75rem}

.wrap{max-width:980px;margin:0 auto}

.tabs{display:flex;gap:.5rem;flex-wrap:wrap;margin:1.6rem 0 1.2rem;min-width:0}
.tab{border:1px solid var(--border);background:var(--surface);color:var(--muted);
  border-radius:4px;padding:.55rem 1.1rem;font-weight:700;font-size:.85rem;letter-spacing:.03em}
.tab[aria-pressed="true"]{color:#0c0b0a;border-color:transparent}
.tab .dot{display:inline-block;width:.5em;height:.5em;border-radius:50%;margin-right:.6em;vertical-align:middle}

.panel{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:1.2rem;margin-bottom:1.2rem}
.panel h2{font-size:1.3rem;margin-bottom:.2rem}
.panel .sub{color:var(--muted);font-size:.9rem;margin-bottom:1rem}

.workstation{display:grid;grid-template-columns:1fr;gap:1.2rem;min-width:0}
.workstation>div{min-width:0}
@media (min-width:860px){.workstation{grid-template-columns:1fr 1.3fr}}

.padgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:.6rem}
.pad{aspect-ratio:1;border:none;border-radius:6px;padding:.5rem;display:flex;flex-direction:column;
  justify-content:space-between;align-items:flex-start;color:#0c0b0a;font-weight:700;
  transform:scale(1);transition:transform .06s ease;min-width:0}
.pad:active{transform:scale(.93)}
.pad .num{font-size:.7rem;font-family:'JetBrains Mono',monospace;opacity:.75}
.pad .lbl{font-size:.78rem;line-height:1.1;text-align:left}

.seq-top{display:flex;justify-content:space-between;align-items:center;gap:.6rem;flex-wrap:wrap;margin-bottom:.8rem}
.transport{display:flex;align-items:center;gap:.6rem}
.playbtn{background:var(--accent);color:#0c0b0a;border:none;border-radius:4px;padding:.6rem 1.1rem;font-weight:700;letter-spacing:.03em}
.bpm{color:var(--muted);font-size:.85rem}
.seq{display:flex;flex-direction:column;gap:.4rem;min-width:0;overflow-x:auto}
.seq-row{display:grid;grid-template-columns:5.5rem repeat(16,minmax(1.4rem,1fr));gap:.25rem;align-items:center;min-width:28rem}
.seq-row .lane-name{font-size:.72rem;color:var(--muted);font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.step{aspect-ratio:1;border:1px solid var(--border);background:var(--surface-2);border-radius:5px;padding:0}
.step[data-on="1"]{background:var(--accent);border-color:var(--accent)}
.step[data-beat="1"]{border-left:2px solid var(--muted)}
.step[data-playing="1"]{outline:2px solid var(--accent-2);outline-offset:1px}

.assistant-row{display:flex;align-items:center;justify-content:space-between;gap:1rem;flex-wrap:wrap;margin-bottom:.6rem}
.switch{position:relative;width:46px;height:26px;border-radius:999px;background:var(--surface-2);border:1px solid var(--border);flex:none}
.switch[data-on="1"]{background:var(--accent)}
.switch i{position:absolute;top:2px;left:2px;width:20px;height:20px;border-radius:50%;background:var(--fg);transition:transform .15s ease}
.switch[data-on="1"] i{transform:translateX(20px);background:#0c0b0a}
.switch-label{display:flex;align-items:center;gap:.6rem;font-weight:600;background:none;border:none;color:var(--fg);padding:0}
.assist-body select{background:var(--surface-2);color:var(--fg);border:1px solid var(--border);border-radius:8px;padding:.5rem;font-family:inherit;width:100%}
.assist-controls{display:flex;gap:.6rem;flex-wrap:wrap;margin-top:.6rem}
.btn-ghost{background:transparent;border:1px solid var(--border);color:var(--fg);border-radius:4px;padding:.5rem .9rem;font-weight:600}
.tip{margin-top:.8rem;padding:.8rem 1rem;border-radius:10px;background:color-mix(in srgb, var(--accent) 14%, var(--surface-2));
  border:1px solid color-mix(in srgb, var(--accent) 40%, var(--border));font-size:.9rem;color:var(--fg)}

details.lesson{border:1px solid var(--border);border-radius:8px;margin-bottom:.6rem;background:var(--surface-2);overflow:hidden}
details.lesson summary{padding:.8rem 1rem;font-weight:700;cursor:pointer;list-style:none;display:flex;justify-content:space-between}
details.lesson summary::-webkit-details-marker{display:none}
details.lesson summary::after{content:"+";color:var(--muted)}
details.lesson[open] summary::after{content:"\2212"}
details.lesson .body{padding:0 1rem 1rem;color:var(--muted);font-size:.92rem;line-height:1.55}
details.lesson .body b{color:var(--fg)}

.footer{color:var(--muted);font-size:.85rem;text-align:center;margin-top:2rem}
.pill{display:inline-block;background:var(--surface-2);border:1px solid var(--border);border-radius:999px;padding:.2rem .7rem;font-size:.75rem;color:var(--muted)}

.midi-row{display:flex;align-items:center;gap:.6rem;flex-wrap:wrap}
.midi-dot{width:.6em;height:.6em;border-radius:50%;background:var(--muted);flex:none}
.midi-dot[data-state="on"]{background:#2ee07a}
.midi-dot[data-state="learning"]{background:var(--accent-2);animation:pulse 1s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
.midi-status{font-size:.9rem;color:var(--muted)}
.midi-select{background:var(--surface-2);color:var(--fg);border:1px solid var(--border);border-radius:8px;padding:.5rem;font-family:inherit;min-width:0;flex:1 1 180px}
.midi-unsupported{font-size:.88rem;color:var(--muted);line-height:1.5}
.pad[data-midi="1"]::after{content:"\266A";position:absolute;margin-left:.1rem;opacity:.8}
.pad{position:relative}
</style>

<div class="hero">
  <div class="hero-inner wrap">
    <div class="tagline">MPC Kit Collection &middot; Made for Weez</div>
    <h1>SHOCKER</h1>
    <div class="rule"></div>
    <p>Four original drum kits &mdash; Trap, Boom Bap, Lo-Fi, Drill &mdash; built from scratch for your MPC.
       Preview every pad, build a beat in the sequencer, and flip the Beat Assistant on when you want a
       starter pattern and a tip instead of a blank grid.</p>
  </div>
</div>

<div class="wrap">
  <div class="tabs" id="genreTabs" role="tablist"></div>

  <div class="panel">
    <div class="seq-top">
      <div>
        <h2 id="genreTitle">Trap</h2>
        <div class="sub">Tap a pad to preview it. Build in the sequencer below, or load a starter pattern.</div>
      </div>
      <span class="pill mono" id="bpmPill">140 BPM</span>
    </div>
    <div class="workstation">
      <div>
        <div class="padgrid" id="padGrid"></div>
      </div>
      <div>
        <div class="seq-top">
          <div class="transport">
            <button class="playbtn" id="playBtn" type="button">&#9654; Play</button>
            <span class="bpm mono" id="bpmLabel"></span>
          </div>
        </div>
        <div class="seq" id="seqGrid"></div>
      </div>
    </div>
  </div>

  <div class="panel" id="midiPanel">
    <div class="midi-row" style="justify-content:space-between">
      <div class="midi-row">
        <span class="midi-dot" id="midiDot" data-state="off"></span>
        <strong>Connect your MPC</strong>
      </div>
      <span class="pill">USB-C &middot; class-compliant MIDI</span>
    </div>
    <div id="midiSupported" hidden>
      <div class="midi-row" style="margin-top:.7rem">
        <select class="midi-select" id="midiOutSelect"><option>No MIDI outputs found</option></select>
        <button class="btn-ghost" id="midiRefreshBtn" type="button">Refresh</button>
      </div>
      <div class="assist-controls">
        <button class="btn-ghost" id="midiLearnBtn" type="button">Learn pad mapping</button>
        <button class="btn-ghost" id="midiTestBtn" type="button">Test note</button>
      </div>
      <div class="midi-status" id="midiStatus">Plug your MPC Sample in over USB-C, then pick it from the list above.</div>
    </div>
    <div id="midiUnsupported" class="midi-unsupported" hidden>
      Web MIDI isn't available here &mdash; either this browser doesn't support it (use Chrome or Edge), or
      you're viewing this inside a sandboxed preview. Open the downloaded <span class="mono">Shocker_Academy.html</span>
      directly on your computer in Chrome/Edge to connect your actual hardware. Pad previews and the sequencer still
      work either way &mdash; this only adds triggering the real device over USB.
    </div>
  </div>

  <div class="panel">
    <div class="assistant-row">
      <button class="switch-label" id="assistToggle" type="button">
        <span class="switch" id="assistSwitch" data-on="1"><i></i></span>
        Beat Assistant
      </button>
      <span class="sub" style="margin:0">Starter patterns &amp; tips, on or off.</span>
    </div>
    <div id="assistBody" class="assist-body">
      <select id="templatePicker"></select>
      <div class="assist-controls">
        <button class="btn-ghost" id="loadTemplateBtn" type="button">Load into sequencer</button>
        <button class="btn-ghost" id="clearBtn" type="button">Clear grid</button>
      </div>
      <div class="tip" id="templateTip"></div>
    </div>
  </div>

  <div class="panel">
    <h2 style="font-size:1.1rem;margin-bottom:.8rem">Learn</h2>
    <div id="lessons"></div>
  </div>

  <div class="footer">
    Built for Weez &middot; SHOCKER MPC Pack &middot; every sound here is original and synthesized &mdash;
    nothing sampled, nothing cleared, all yours.
  </div>
</div>

<script>
const KIT = __KIT_DATA_JSON__;
const TEMPLATES = __TEMPLATES_JSON__;
const LANES = __LANES_JSON__;
const GENRE_ORDER = __GENRE_ORDER_JSON__;
const CAT_VAR = __CAT_VAR_JSON__;

let currentGenre = GENRE_ORDER[0];
let audioCtx = null;
const bufferCache = {};
let assistantOn = true;
try { const v = localStorage.getItem('shocker_assist'); if (v !== null) assistantOn = v === '1'; } catch(e) {}

const seqState = {};
GENRE_ORDER.forEach(g => { seqState[g] = {}; LANES.forEach(l => seqState[g][l] = new Array(16).fill(false)); });

let playing = false;
let stepTimer = null;
let currentStep = 0;

const midi = { access: null, output: null, baseNote: 36 };
try { const v = localStorage.getItem('shocker_midi_base'); if (v !== null) midi.baseNote = parseInt(v, 10); } catch(e) {}

function padIndexOf(genre, padId){ return KIT[genre].pads.findIndex(p => p.id === padId); }

function sendMidiNoteForPad(padIndex){
  if (!midi.output || padIndex < 0) return;
  const note = midi.baseNote + padIndex;
  const now = performance.now();
  try {
    midi.output.send([0x99, note, 100]);
    midi.output.send([0x89, note, 0], now + 150);
  } catch(e) { /* device may have disconnected */ }
}

function updatePadMidiMarkers(){
  document.querySelectorAll('#padGrid .pad').forEach(el => { el.dataset.midi = midi.output ? '1' : '0'; });
}

function ensureCtx(){
  if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  if (audioCtx.state === 'suspended') audioCtx.resume();
  return audioCtx;
}

async function getBuffer(genre, padId){
  const key = genre + ':' + padId;
  if (bufferCache[key]) return bufferCache[key];
  const pad = KIT[genre].pads.find(p => p.id === padId);
  const res = await fetch(pad.src);
  const arr = await res.arrayBuffer();
  const ctx = ensureCtx();
  const buf = await new Promise((resolve, reject) => ctx.decodeAudioData(arr.slice(0), resolve, reject));
  bufferCache[key] = buf;
  return buf;
}

async function playPad(genre, padId){
  try {
    const ctx = ensureCtx();
    const buf = await getBuffer(genre, padId);
    const src = ctx.createBufferSource();
    src.buffer = buf;
    src.connect(ctx.destination);
    src.start();
  } catch(e) { /* decoding/playback best-effort */ }
  sendMidiNoteForPad(padIndexOf(genre, padId));
}

function renderTabs(){
  const el = document.getElementById('genreTabs');
  el.innerHTML = '';
  GENRE_ORDER.forEach(g => {
    const btn = document.createElement('button');
    btn.className = 'tab';
    btn.setAttribute('role','tab');
    btn.setAttribute('aria-pressed', g === currentGenre ? 'true' : 'false');
    btn.style.background = g === currentGenre ? KIT[g].color : '';
    btn.innerHTML = '<span class="dot" style="background:' + KIT[g].color + '"></span>' + KIT[g].label;
    btn.onclick = () => { currentGenre = g; renderAll(); };
    el.appendChild(btn);
  });
}

function renderPadGrid(){
  const el = document.getElementById('padGrid');
  el.innerHTML = '';
  KIT[currentGenre].pads.forEach((p, i) => {
    const b = document.createElement('button');
    b.className = 'pad';
    b.style.background = CAT_VAR[p.cat] || '#999';
    b.innerHTML = '<span class="num mono">A' + (i+1) + '</span><span class="lbl">' + p.label + '</span>';
    b.onclick = () => playPad(currentGenre, p.id);
    el.appendChild(b);
  });
  updatePadMidiMarkers();
}

function renderSeqGrid(){
  const el = document.getElementById('seqGrid');
  el.innerHTML = '';
  const state = seqState[currentGenre];
  LANES.forEach(lane => {
    const row = document.createElement('div');
    row.className = 'seq-row';
    const nameEl = document.createElement('div');
    nameEl.className = 'lane-name';
    nameEl.textContent = (KIT[currentGenre].pads.find(p=>p.id===lane) || {label:lane}).label;
    row.appendChild(nameEl);
    for (let s = 0; s < 16; s++){
      const cell = document.createElement('button');
      cell.className = 'step';
      cell.dataset.on = state[lane][s] ? '1' : '0';
      if (s % 4 === 0) cell.dataset.beat = '1';
      cell.onclick = () => {
        state[lane][s] = !state[lane][s];
        cell.dataset.on = state[lane][s] ? '1' : '0';
      };
      row.appendChild(cell);
    }
    el.appendChild(row);
  });
}

function renderTemplates(){
  const picker = document.getElementById('templatePicker');
  picker.innerHTML = '';
  (TEMPLATES[currentGenre] || []).forEach((t, i) => {
    const opt = document.createElement('option');
    opt.value = i;
    opt.textContent = t.name + ' (' + t.bpm + ' BPM)';
    picker.appendChild(opt);
  });
  updateTip();
}

function updateTip(){
  const picker = document.getElementById('templatePicker');
  const t = (TEMPLATES[currentGenre] || [])[Number(picker.value) || 0];
  document.getElementById('templateTip').textContent = t ? t.tip : '';
}

function applyAssistantVisibility(){
  document.getElementById('assistBody').hidden = !assistantOn;
  document.getElementById('assistSwitch').dataset.on = assistantOn ? '1' : '0';
}

function renderLessons(){
  const el = document.getElementById('lessons');
  const g = currentGenre;
  const genreLesson = GENRE_LESSONS[g];
  el.innerHTML = '';
  const items = [
    ['Why ' + KIT[g].label + ' sounds like that', genreLesson],
    ['Mixing notes (why the low end stays mono)', MIX_LESSON],
    ['Install this on your MPC', INSTALL_LESSON],
    ['Connect your MPC live over USB-MIDI', MIDI_LESSON],
    ['Customize or regenerate the kit', CUSTOMIZE_LESSON],
  ];
  items.forEach(([title, body], i) => {
    const d = document.createElement('details');
    d.className = 'lesson';
    if (i === 0) d.open = true;
    d.innerHTML = '<summary>' + title + '</summary><div class="body">' + body + '</div>';
    el.appendChild(d);
  });
}

function stopPlayback(){
  playing = false;
  if (stepTimer) clearTimeout(stepTimer);
  document.getElementById('playBtn').textContent = '▶ Play';
  document.querySelectorAll('.step[data-playing="1"]').forEach(s => s.dataset.playing = '0');
}

function stepOnce(){
  if (!playing) return;
  const state = seqState[currentGenre];
  document.querySelectorAll('.seq-row').forEach(row => {
    row.querySelectorAll('.step').forEach((cell, idx) => {
      cell.dataset.playing = idx === currentStep ? '1' : '0';
    });
  });
  LANES.forEach(lane => { if (state[lane][currentStep]) playPad(currentGenre, lane); });
  currentStep = (currentStep + 1) % 16;
  const ms = (60000 / KIT[currentGenre].bpm) / 4;
  stepTimer = setTimeout(stepOnce, ms);
}

document.getElementById('playBtn').onclick = () => {
  ensureCtx();
  if (playing) { stopPlayback(); return; }
  playing = true;
  currentStep = 0;
  document.getElementById('playBtn').textContent = '■ Stop';
  stepOnce();
};

document.getElementById('assistToggle').onclick = () => {
  assistantOn = !assistantOn;
  try { localStorage.setItem('shocker_assist', assistantOn ? '1' : '0'); } catch(e) {}
  applyAssistantVisibility();
};

document.getElementById('templatePicker').onchange = updateTip;

document.getElementById('loadTemplateBtn').onclick = () => {
  const picker = document.getElementById('templatePicker');
  const t = (TEMPLATES[currentGenre] || [])[Number(picker.value) || 0];
  if (!t) return;
  const state = seqState[currentGenre];
  LANES.forEach(lane => state[lane] = new Array(16).fill(false));
  Object.entries(t.steps).forEach(([lane, steps]) => {
    if (state[lane]) steps.forEach(s => state[lane][s] = true);
  });
  renderSeqGrid();
};

document.getElementById('clearBtn').onclick = () => {
  LANES.forEach(lane => seqState[currentGenre][lane] = new Array(16).fill(false));
  renderSeqGrid();
};

function renderAll(){
  stopPlayback();
  renderTabs();
  document.getElementById('genreTitle').textContent = KIT[currentGenre].label;
  document.getElementById('bpmPill').textContent = KIT[currentGenre].bpm + ' BPM';
  document.getElementById('bpmLabel').textContent = KIT[currentGenre].bpm + ' BPM / 16th-note steps';
  renderPadGrid();
  renderSeqGrid();
  renderTemplates();
  applyAssistantVisibility();
  renderLessons();
}

__LESSON_TEXT_JS__

function showMidiUnsupported(){
  document.getElementById('midiSupported').hidden = true;
  document.getElementById('midiUnsupported').hidden = false;
}

function populateMidiOutputs(){
  const sel = document.getElementById('midiOutSelect');
  const outputs = Array.from(midi.access.outputs.values());
  sel.innerHTML = '';
  if (outputs.length === 0){
    const o = document.createElement('option');
    o.textContent = 'No MIDI outputs found — plug in your MPC';
    sel.appendChild(o);
    midi.output = null;
    document.getElementById('midiDot').dataset.state = 'off';
  } else {
    outputs.forEach((o, i) => {
      const opt = document.createElement('option');
      opt.value = o.id;
      opt.textContent = o.name || ('MIDI output ' + i);
      sel.appendChild(opt);
    });
    midi.output = outputs[0];
    document.getElementById('midiDot').dataset.state = 'on';
  }
  updatePadMidiMarkers();
}

async function initMidi(){
  if (!navigator.requestMIDIAccess){ showMidiUnsupported(); return; }
  try {
    midi.access = await navigator.requestMIDIAccess({ sysex: false });
    document.getElementById('midiSupported').hidden = false;
    document.getElementById('midiUnsupported').hidden = true;
    populateMidiOutputs();
    midi.access.onstatechange = populateMidiOutputs;
  } catch(e) {
    showMidiUnsupported();
  }
}

document.getElementById('midiRefreshBtn').onclick = () => { if (midi.access) populateMidiOutputs(); };

document.getElementById('midiOutSelect').onchange = (ev) => {
  midi.output = (midi.access && midi.access.outputs.get(ev.target.value)) || null;
  document.getElementById('midiDot').dataset.state = midi.output ? 'on' : 'off';
  updatePadMidiMarkers();
};

document.getElementById('midiTestBtn').onclick = () => {
  if (!midi.output) { document.getElementById('midiStatus').textContent = 'Pick a MIDI output first.'; return; }
  sendMidiNoteForPad(0);
  document.getElementById('midiStatus').textContent = 'Sent a test note for pad A1 (note ' + midi.baseNote + ').';
};

document.getElementById('midiLearnBtn').onclick = () => {
  if (!midi.access) return;
  const statusEl = document.getElementById('midiStatus');
  const dot = document.getElementById('midiDot');
  const inputs = Array.from(midi.access.inputs.values());
  if (inputs.length === 0){
    statusEl.textContent = 'No MIDI input seen from your MPC yet — check the USB-C cable and that it shows up as a MIDI device.';
    return;
  }
  dot.dataset.state = 'learning';
  statusEl.textContent = 'Tap pad A1 on your MPC now…';
  const onMsg = (ev) => {
    const data = ev.data;
    const status = data[0] & 0xf0, note = data[1], vel = data[2];
    if (status === 0x90 && vel > 0){
      midi.baseNote = note;
      try { localStorage.setItem('shocker_midi_base', String(note)); } catch(e) {}
      statusEl.textContent = 'Learned — A1 is note ' + note + '. The rest of the pads map from there.';
      dot.dataset.state = midi.output ? 'on' : 'off';
      inputs.forEach(inp => inp.removeEventListener('midimessage', onMsg));
    }
  };
  inputs.forEach(inp => inp.addEventListener('midimessage', onMsg));
  setTimeout(() => {
    inputs.forEach(inp => inp.removeEventListener('midimessage', onMsg));
    if (dot.dataset.state === 'learning'){
      dot.dataset.state = midi.output ? 'on' : 'off';
      statusEl.textContent = 'Didn\'t catch a pad hit — try again.';
    }
  }, 8000);
};

initMidi();
renderAll();
</script>
"""

GENRE_LESSONS_PY = {
    "Trap": ("Trap drums run on 808s and hats, not loud snares. Claps sit on 2 &amp; 4, "
             "hats run dense 16ths (with the odd triplet roll breaking the grid), and the "
             "808 slides in pitch instead of just thumping &mdash; that glide is what makes "
             "a trap bassline feel melodic instead of static. Typical tempo: 130&ndash;150 BPM, "
             "often felt as a slower half-time groove."),
    "BoomBap": ("Boom bap is kick-and-snare first: a warm, lowpassed kick, a thick snare on "
                "2 &amp; 4, and straight 8th-note hats that leave room for the groove to breathe. "
                "The &ldquo;boom bap&rdquo; name literally describes the kick (boom) and snare "
                "(bap). Swing and sample dust (we added a vinyl-crackle bed) are what separate "
                "it from a quantized modern beat. Typical tempo: 85&ndash;95 BPM."),
    "LoFi": ("Lo-fi takes boom-bap drums and degrades them on purpose: bitcrushed sample rate, "
             "a soft lowpass, a little pitch wobble (like a worn tape machine), and a constant "
             "vinyl-hiss bed underneath. Arrangements stay sparse &mdash; the imperfection is the "
             "point, so leave space instead of filling every 16th. Typical tempo: 70&ndash;85 BPM."),
    "Drill": ("Drill takes trap's 808 slides further and darker: longer, more dramatic pitch "
              "glides, syncopated triplet-feel hi-hats, and a punchier, clickier kick. Patterns "
              "often break expectation &mdash; a kick that lands a 16th early, a hat roll instead "
              "of a straight fill. Typical tempo: 138&ndash;145 BPM, programmed with a triplet feel."),
}

MIX_LESSON_PY = (
    "Every kick and 808 in this pack is rendered dead-center mono on purpose &mdash; sub-bass "
    "stereo width causes phase cancellation on mono speakers (phones, laptops, club subs) and "
    "just wastes headroom. Claps, open hats, and FX get a touch of stereo width (a few "
    "milliseconds of delay on one channel) because the ear can't localize bass but can hear "
    "width in the mids and highs. Every one-shot in the kit was also loudness-matched before "
    "a gentle limiter, so no single pad will suddenly jump out when you're building a beat."
)

INSTALL_LESSON_PY = (
    "<b>SD card:</b> format it FAT32 or exFAT, then copy the whole <span class='mono'>SHOCKER</span> "
    "folder to the card root (or into your MPC's Expansions location if you use one). "
    "<b>On MPC standalone:</b> Browse &rarr; Locations &rarr; your SD card &rarr; SHOCKER &rarr; "
    "pick a genre folder &rarr; Programs, and load the .xpm. <b>On MPC Beats / MPC software:</b> "
    "point the file browser at the same folder and load the program the same way, or just drag "
    "a .WAV from Samples straight onto a pad. <b>If a .xpm won't load:</b> MPC's program format "
    "changes across firmware versions, so treat the .xpm as a head start, not a guarantee &mdash; "
    "the .WAV one-shots always work. Open the genre's Samples folder, drag each file onto a pad "
    "in order (A1, A2, A3&hellip;), and use the included PADMAP.png as your reference &mdash; it's "
    "built to be printed or kept on a second screen next to the hardware."
)

MIDI_LESSON_PY = (
    "MPC Sample doesn't have a developer SSH mode, but like essentially every piece of modern MIDI gear, it shows up "
    "as a class-compliant MIDI device the moment you plug it into a computer over USB-C &mdash; no special mode, "
    "no risk to the firmware. The <b>Connect your MPC</b> panel above uses that: pick your MPC from the MIDI output "
    "list, hit <b>Learn pad mapping</b>, tap pad A1 on the hardware, and every pad click or sequencer step in this "
    "tutorial also fires the matching MIDI note at your actual device from then on. It assumes your pads are mapped "
    "to consecutive notes starting from A1 (the normal default) on MIDI channel 10, which is the standard drum "
    "channel &mdash; if your program uses a different layout, re-run Learn after you tap whichever pad you've set "
    "as the first one. This only works when the page is open directly in Chrome or Edge on your own computer, not "
    "inside a sandboxed preview, since USB device access needs a real browser permission prompt."
)

CUSTOMIZE_LESSON_PY = (
    "This whole kit is generated by a Python script (<span class='mono'>build_pack.py</span>), "
    "not recorded from anywhere &mdash; every drum is synthesized math, so there's nothing to "
    "clear and everything to tweak. Change a genre's numbers (decay time, pitch, drive, swing) "
    "and re-run it to get a new variation. Swap in your own photography or graffiti art for "
    "<span class='mono'>Shocker_Logo.png</span> and the pad-map PNGs &mdash; they're plain images, "
    "not baked into the samples. The starter patterns are plain JSON files too "
    "(<span class='mono'>Templates/&lt;Genre&gt;/*.json</span>), so you can write your own and "
    "they'll work the same way the built-in ones do."
)


def build_lesson_js():
    def esc(s):
        return json.dumps(s)
    lines = ["const GENRE_LESSONS = {"]
    for g, text in GENRE_LESSONS_PY.items():
        lines.append("  %s: %s," % (json.dumps(g), esc(text)))
    lines.append("};")
    lines.append("const MIX_LESSON = %s;" % esc(MIX_LESSON_PY))
    lines.append("const INSTALL_LESSON = %s;" % esc(INSTALL_LESSON_PY))
    lines.append("const MIDI_LESSON = %s;" % esc(MIDI_LESSON_PY))
    lines.append("const CUSTOMIZE_LESSON = %s;" % esc(CUSTOMIZE_LESSON_PY))
    return "\n".join(lines)


def main():
    kit = build_kit_json()
    templates = build_templates_json()
    cat_var = {cat: ("var(--c-kick)" if cat == "Kicks" else
                      "var(--c-snare)" if cat == "SnaresClaps" else
                      "var(--c-hat)" if cat == "Hats" else
                      "var(--c-bass)" if cat == "Bass808" else "var(--c-fx)")
               for cat in ["Kicks", "SnaresClaps", "Hats", "Bass808", "PercsFX"]}

    html = HTML_TEMPLATE
    html = html.replace("__KIT_DATA_JSON__", json.dumps(kit))
    html = html.replace("__TEMPLATES_JSON__", json.dumps(templates))
    html = html.replace("__LANES_JSON__", json.dumps(LANES))
    html = html.replace("__GENRE_ORDER_JSON__", json.dumps(GENRE_ORDER))
    html = html.replace("__CAT_VAR_JSON__", json.dumps(cat_var))
    html = html.replace("__LESSON_TEXT_JS__", build_lesson_js())

    out_path = os.path.join(ROOT, "Shocker_Academy.html")
    with open(out_path, "w") as f:
        f.write(html)
    print("wrote", out_path, "(%d bytes)" % os.path.getsize(out_path))


if __name__ == "__main__":
    main()
