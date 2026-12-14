/* global React, ReactDOM, StickRig, StickMoves, StickArenas */
const { useState, useEffect, useRef, useMemo, useCallback } = React;

const MOVE_LIST = [
  { key: 'idle',       label: 'Idle',         group: 'Stance' },
  { key: 'stance',     label: 'Fight Stance', group: 'Stance' },
  { key: 'run',        label: 'Run',          group: 'Locomotion' },
  { key: 'jump',       label: 'Jump',         group: 'Locomotion' },
  { key: 'jab',        label: 'Jab',          group: 'Attack' },
  { key: 'hook',       label: 'Hook',         group: 'Attack' },
  { key: 'uppercut',   label: 'Uppercut',     group: 'Attack' },
  { key: 'kick',       label: 'Kick',         group: 'Attack' },
  { key: 'roundhouse', label: 'Roundhouse',   group: 'Attack' },
  { key: 'block',      label: 'Block',        group: 'Defense' },
  { key: 'hit',        label: 'Hit React',    group: 'Defense' },
  { key: 'ko',         label: 'Knockout',     group: 'Defense' },
];

// Named fighter color schemes (customizable per figure).
const PALETTES = {
  zone:   { ink: '#3aa0ff', accent: '#1a5aa8', fx: '#7fd4ff', label: 'ZONE' },
  rush:   { ink: '#ff4d4d', accent: '#a81818', fx: '#ffb347', label: 'RUSH' },
  ivy:    { ink: '#5fb85f', accent: '#1f5a1f', fx: '#c8f07f', label: 'IVY'  },
  pyre:   { ink: '#ff8a3d', accent: '#a83d0a', fx: '#ffd23d', label: 'PYRE' },
  void:   { ink: '#b48aff', accent: '#5a2ea8', fx: '#ff6ec7', label: 'VOID' },
  ghost:  { ink: '#e8e8e8', accent: '#8a8a8a', fx: '#ffffff', label: 'GHOST'},
};

// ==========================================================
// <Figure> — renders a single animated stick figure
// ==========================================================
function Figure({
  move = 'idle', palette = PALETTES.zone, strokeWidth = 7,
  silhouette = false, showSkeleton = false, speed = 1,
  facing = 1, scale = 1, x = 0, y = 0, paused = false,
  loopOverride = null, onLoopComplete = null,
  impactFx = 'subtle',
}) {
  const [time, setTime] = useState(0);
  const rafRef = useRef(0);
  const t0 = useRef(performance.now());
  const lastMove = useRef(move);

  useEffect(() => {
    if (lastMove.current !== move) {
      t0.current = performance.now();
      lastMove.current = move;
      setTime(0);
    }
  }, [move]);

  useEffect(() => {
    if (paused) return;
    let raf;
    const tick = (now) => {
      const moveData = StickMoves[move];
      const dur = moveData.duration / Math.max(0.1, speed);
      const elapsed = (now - t0.current);
      const loop = loopOverride ?? moveData.loop;
      let u = elapsed / dur;
      if (loop) {
        u = u - Math.floor(u);
      } else {
        if (u >= 1) {
          u = 1;
          if (onLoopComplete) onLoopComplete();
        }
      }
      setTime(u);
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [move, paused, speed, loopOverride, onLoopComplete]);

  const pose = useMemo(() => {
    const track = StickMoves[move].track;
    const loop = loopOverride ?? StickMoves[move].loop;
    const sampled = StickRig.sampleTrack(track, time, loop);
    return { ...sampled, facing };
  }, [move, time, facing, loopOverride]);

  const svg = useMemo(() => StickRig.renderFigureSVG(pose, {
    stroke: palette.ink,
    accent: palette.accent,
    width: strokeWidth,
    silhouette,
    showSkeleton,
  }), [pose, palette, strokeWidth, silhouette, showSkeleton]);

  // Optional impact FX: show burst during strike windows of attack moves
  const showFx = impactFx !== 'none' &&
    ['jab', 'hook', 'uppercut', 'kick', 'roundhouse'].includes(move) &&
    time > 0.4 && time < 0.7;

  const fxPoint = useMemo(() => {
    if (!showFx) return null;
    const solved = StickRig.solvePose(pose);
    // Pick a tip depending on move
    if (move === 'kick' || move === 'roundhouse') {
      return facing > 0 ? solved.rToe : solved.lToe;
    }
    return facing > 0 ? solved.lWrist : solved.rWrist;
  }, [showFx, pose, move, facing]);

  return (
    <g transform={`translate(${x} ${y}) scale(${scale * facing} ${scale})`}>
      <g dangerouslySetInnerHTML={{ __html: svg }} />
      {showFx && fxPoint && (
        <ImpactBurst
          x={fxPoint.x} y={fxPoint.y}
          color={palette.fx}
          intensity={impactFx}
          u={(time - 0.4) / 0.3}
        />
      )}
    </g>
  );
}

// ==========================================================
// <ImpactBurst> — scalable hit flash
// ==========================================================
function ImpactBurst({ x, y, color = '#fff', intensity = 'subtle', u = 0 }) {
  const scale = intensity === 'juicy' ? 1.6 : intensity === 'comic' ? 1.9 : 1;
  const r = 8 + u * 28 * scale;
  const opacity = 1 - u;
  const rays = intensity === 'none' ? 0 : intensity === 'subtle' ? 6 : 10;
  return (
    <g transform={`translate(${x} ${y})`} opacity={opacity}>
      <circle r={r} fill="none" stroke={color} strokeWidth="3"/>
      <circle r={r * 0.5} fill={color} opacity="0.35"/>
      {Array.from({ length: rays }).map((_, i) => {
        const a = (i / rays) * Math.PI * 2;
        const r0 = r * 0.7;
        const r1 = r * (1.3 + (i % 2) * 0.4);
        return (
          <line key={i}
            x1={Math.cos(a) * r0} y1={Math.sin(a) * r0}
            x2={Math.cos(a) * r1} y2={Math.sin(a) * r1}
            stroke={color} strokeWidth="2.5" strokeLinecap="round"/>
        );
      })}
      {intensity === 'comic' && u < 0.5 && (
        <g transform={`scale(${1 + u})`}>
          <polygon points="0,-30 8,-10 30,-8 12,4 18,24 0,14 -18,24 -12,4 -30,-8 -8,-10"
                   fill={color} opacity="0.6"/>
        </g>
      )}
    </g>
  );
}

// ==========================================================
// <ArenaStage> — renders an arena with two fighters
// ==========================================================
function ArenaStage({ arenaKey, moveA, moveB, paletteA, paletteB, strokeWidth, silhouette, showSkeleton, speed, impactFx }) {
  const w = 960, h = 600;
  const arena = StickArenas[arenaKey];
  const bg = useMemo(() => arena.render(w, h), [arena]);

  // Position figures on the ground
  const ground = arena.platforms.find(p => p.kind === 'ground');
  const gy = ground.y;
  const ax = ground.x + 200, bx = ground.x + ground.w - 200;

  return (
    <svg viewBox={`0 0 ${w} ${h}`} style={{ width: '100%', height: '100%', display: 'block', borderRadius: 12 }}>
      <g dangerouslySetInnerHTML={{ __html: bg }} />
      <Figure move={moveA} palette={paletteA} strokeWidth={strokeWidth}
        silhouette={silhouette} showSkeleton={showSkeleton} speed={speed}
        facing={1} x={ax} y={gy} impactFx={impactFx}/>
      <Figure move={moveB} palette={paletteB} strokeWidth={strokeWidth}
        silhouette={silhouette} showSkeleton={showSkeleton} speed={speed}
        facing={-1} x={bx} y={gy} impactFx={impactFx}/>
    </svg>
  );
}

// ==========================================================
// <PoseFrame> — single static frame for the sprite library
// ==========================================================
function PoseFrame({ move, t, palette, strokeWidth, label, silhouette }) {
  const track = StickMoves[move].track;
  const pose = useMemo(() => {
    const s = StickRig.sampleTrack(track, t, false);
    return { ...s, facing: 1 };
  }, [track, t]);
  const svg = StickRig.renderFigureSVG(pose, {
    stroke: palette.ink, accent: palette.accent, width: strokeWidth, silhouette,
  });
  return (
    <div className="frame">
      <svg viewBox="-90 -230 180 260" className="frame-svg">
        <g dangerouslySetInnerHTML={{ __html: svg }} />
      </svg>
      <div className="frame-label">{label}</div>
    </div>
  );
}

// ==========================================================
// <SpriteLibrary> — per-move, renders N keyframes as a row
// ==========================================================
function SpriteLibrary({ palette, strokeWidth, silhouette, onExport }) {
  const frameCount = 8;
  return (
    <div className="sprite-lib">
      {MOVE_LIST.map(m => (
        <div key={m.key} className="sprite-row">
          <div className="sprite-row-head">
            <div className="sprite-row-name">{m.label}</div>
            <div className="sprite-row-group">{m.group}</div>
            <button className="btn-tiny" onClick={() => onExport(m.key)}>Export SVG ↓</button>
          </div>
          <div className="sprite-row-frames">
            {Array.from({ length: frameCount }).map((_, i) => {
              const t = i / (frameCount - 1);
              return <PoseFrame key={i} move={m.key} t={t}
                palette={palette} strokeWidth={strokeWidth}
                silhouette={silhouette}
                label={`f${String(i + 1).padStart(2, '0')}`}/>;
            })}
          </div>
        </div>
      ))}
    </div>
  );
}

// ==========================================================
// Build a single SVG-sheet for a move and download it
// ==========================================================
function exportMoveSheet(moveKey, palette, strokeWidth, silhouette, frames = 8) {
  const cellW = 180, cellH = 260;
  const cells = [];
  for (let i = 0; i < frames; i++) {
    const t = i / (frames - 1);
    const pose = StickRig.sampleTrack(StickMoves[moveKey].track, t, false);
    const svgBody = StickRig.renderFigureSVG({ ...pose, facing: 1 }, {
      stroke: palette.ink, accent: palette.accent, width: strokeWidth, silhouette,
    });
    cells.push(`
      <g transform="translate(${i * cellW + cellW/2} ${cellH - 30})">
        ${svgBody}
        <text x="${-cellW/2 + 10}" y="${-cellH + 30}" fill="#666" font-family="ui-monospace, monospace" font-size="12">${moveKey} f${String(i+1).padStart(2,'0')}</text>
      </g>
    `);
  }
  const svg = `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="${cellW * frames}" height="${cellH}" viewBox="0 0 ${cellW * frames} ${cellH}">
  <style>
    .bg { fill: #fafaf7; }
  </style>
  <rect class="bg" width="100%" height="100%"/>
  ${cells.join('')}
</svg>`;
  const blob = new Blob([svg], { type: 'image/svg+xml' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `sff_${moveKey}.svg`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

// ==========================================================
// Tweaks panel (host-controlled)
// ==========================================================
const TWEAK_DEFAULTS = /*EDITMODE-BEGIN*/{
  "strokeWidth": 7,
  "paletteA": "zone",
  "paletteB": "rush",
  "arena": "dojo",
  "silhouette": false,
  "showSkeleton": false,
  "speed": 1,
  "impactFx": "subtle",
  "view": "arena"
}/*EDITMODE-END*/;

// ==========================================================
// <App>
// ==========================================================
function App() {
  const [tweakMode, setTweakMode] = useState(false);
  const [state, setState] = useState(TWEAK_DEFAULTS);

  // Tweaks protocol
  useEffect(() => {
    const onMsg = (e) => {
      if (!e.data || typeof e.data !== 'object') return;
      if (e.data.type === '__activate_edit_mode') setTweakMode(true);
      if (e.data.type === '__deactivate_edit_mode') setTweakMode(false);
    };
    window.addEventListener('message', onMsg);
    window.parent.postMessage({ type: '__edit_mode_available' }, '*');
    return () => window.removeEventListener('message', onMsg);
  }, []);

  const update = useCallback((patch) => {
    setState(s => {
      const next = { ...s, ...patch };
      window.parent.postMessage({ type: '__edit_mode_set_keys', edits: patch }, '*');
      return next;
    });
  }, []);

  const paletteA = PALETTES[state.paletteA] || PALETTES.zone;
  const paletteB = PALETTES[state.paletteB] || PALETTES.rush;

  // Demo move cycling: cycle A's move through attacks, B reacts
  const [demoMoveA, setDemoMoveA] = useState('stance');
  const [demoMoveB, setDemoMoveB] = useState('stance');
  const demoMoves = ['jab', 'hook', 'uppercut', 'kick', 'roundhouse', 'block'];
  useEffect(() => {
    if (state.view !== 'arena') return;
    let i = 0;
    const cycle = () => {
      const m = demoMoves[i % demoMoves.length];
      setDemoMoveA(m);
      setTimeout(() => {
        if (m === 'block') setDemoMoveB('block');
        else setDemoMoveB('hit');
      }, 200);
      setTimeout(() => {
        setDemoMoveA('stance');
        setDemoMoveB('stance');
      }, 1100);
      i++;
    };
    cycle();
    const id = setInterval(cycle, 1800);
    return () => clearInterval(id);
  }, [state.view]);

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">
            <svg viewBox="-20 -40 40 80" width="24" height="48">
              <circle cx="0" cy="-28" r="9" fill="none" stroke="#111" strokeWidth="3"/>
              <line x1="0" y1="-19" x2="0" y2="10" stroke="#111" strokeWidth="3" strokeLinecap="round"/>
              <line x1="-14" y1="-5" x2="14" y2="-5" stroke="#111" strokeWidth="3" strokeLinecap="round"/>
              <line x1="0" y1="10" x2="-10" y2="30" stroke="#111" strokeWidth="3" strokeLinecap="round"/>
              <line x1="0" y1="10" x2="10" y2="30" stroke="#111" strokeWidth="3" strokeLinecap="round"/>
            </svg>
          </div>
          <div>
            <div className="brand-title">Stick Figure Fighter</div>
            <div className="brand-sub">Art Assets · Rig v2</div>
          </div>
        </div>
        <nav className="views">
          {['arena', 'moves', 'library', 'arenas', 'docs'].map(v => (
            <button key={v}
              className={'view-btn' + (state.view === v ? ' active' : '')}
              onClick={() => update({ view: v })}>{v.toUpperCase()}</button>
          ))}
        </nav>
        <div className="right-chips">
          <span className="chip">● online</span>
        </div>
      </header>

      <main className="main">
        {state.view === 'arena' && (
          <ArenaView
            arenaKey={state.arena}
            moveA={demoMoveA} moveB={demoMoveB}
            paletteA={paletteA} paletteB={paletteB}
            strokeWidth={state.strokeWidth}
            silhouette={state.silhouette}
            showSkeleton={state.showSkeleton}
            speed={state.speed}
            impactFx={state.impactFx}
            onChangeArena={(k) => update({ arena: k })}
          />
        )}
        {state.view === 'moves' && (
          <MovesView paletteA={paletteA} paletteB={paletteB}
            strokeWidth={state.strokeWidth}
            silhouette={state.silhouette} showSkeleton={state.showSkeleton}
            speed={state.speed} impactFx={state.impactFx}/>
        )}
        {state.view === 'library' && (
          <div className="lib-pane">
            <div className="lib-head">
              <div>
                <h2>Sprite Library</h2>
                <p className="muted">8 keyframes per move · click Export to download an SVG sheet</p>
              </div>
              <div className="lib-actions">
                <button className="btn" onClick={() => {
                  MOVE_LIST.forEach(m => exportMoveSheet(m.key, paletteA, state.strokeWidth, state.silhouette));
                }}>Export all moves ↓</button>
              </div>
            </div>
            <SpriteLibrary palette={paletteA} strokeWidth={state.strokeWidth}
              silhouette={state.silhouette}
              onExport={(k) => exportMoveSheet(k, paletteA, state.strokeWidth, state.silhouette)}/>
          </div>
        )}
        {state.view === 'arenas' && (
          <ArenasView strokeWidth={state.strokeWidth}
            paletteA={paletteA} paletteB={paletteB}
            silhouette={state.silhouette} showSkeleton={state.showSkeleton}
            speed={state.speed} impactFx={state.impactFx}/>
        )}
        {state.view === 'docs' && <DocsView/>}
      </main>

      {tweakMode && (
        <TweaksPanel state={state} update={update}/>
      )}
    </div>
  );
}

// ==========================================================
// Arena view — the main combat showcase
// ==========================================================
function ArenaView({ arenaKey, moveA, moveB, paletteA, paletteB, strokeWidth, silhouette, showSkeleton, speed, impactFx, onChangeArena }) {
  return (
    <div className="arena-pane">
      <div className="arena-head">
        <div>
          <div className="arena-name">{StickArenas[arenaKey].name}</div>
          <div className="muted">{StickArenas[arenaKey].subtitle}</div>
        </div>
        <div className="arena-switcher">
          {Object.keys(StickArenas).map(k => (
            <button key={k} className={'chip-btn' + (arenaKey === k ? ' on' : '')}
              onClick={() => onChangeArena(k)}>{StickArenas[k].name}</button>
          ))}
        </div>
      </div>
      <div className="arena-hud">
        <FighterHUD palette={paletteA} align="left"/>
        <div className="hud-center">
          <div className="hud-timer">∞</div>
          <div className="hud-round">ROUND 1</div>
        </div>
        <FighterHUD palette={paletteB} align="right"/>
      </div>
      <div className="arena-wrap">
        <ArenaStage arenaKey={arenaKey}
          moveA={moveA} moveB={moveB}
          paletteA={paletteA} paletteB={paletteB}
          strokeWidth={strokeWidth}
          silhouette={silhouette} showSkeleton={showSkeleton}
          speed={speed} impactFx={impactFx}/>
      </div>
      <div className="arena-foot muted">
        Auto-demo: figures cycle through combat moves. Open <b>Tweaks</b> (toolbar) to customize, or use <b>MOVES</b> to browse each animation.
      </div>
    </div>
  );
}

function FighterHUD({ palette, align }) {
  return (
    <div className={'hud ' + align}>
      <div className="hud-row">
        <div className="hud-name" style={{ color: palette.ink }}>{palette.label}</div>
        <div className="hud-stocks">
          <span className="stock" style={{ background: palette.ink }}/>
          <span className="stock" style={{ background: palette.ink }}/>
          <span className="stock" style={{ background: palette.ink }}/>
        </div>
      </div>
      <div className="hud-bar"><div className="hud-fill" style={{ background: palette.ink, width: '84%' }}/></div>
    </div>
  );
}

// ==========================================================
// Moves view — each move on loop, side-by-side
// ==========================================================
function MovesView({ paletteA, strokeWidth, silhouette, showSkeleton, speed, impactFx }) {
  const [selected, setSelected] = useState('jab');
  return (
    <div className="moves-pane">
      <aside className="moves-list">
        {['Stance', 'Locomotion', 'Attack', 'Defense'].map(g => (
          <div key={g}>
            <div className="moves-group">{g}</div>
            {MOVE_LIST.filter(m => m.group === g).map(m => (
              <button key={m.key}
                className={'moves-item' + (selected === m.key ? ' on' : '')}
                onClick={() => setSelected(m.key)}>
                {m.label}
                <span className="moves-dur">{StickMoves[m.key].duration}ms</span>
              </button>
            ))}
          </div>
        ))}
      </aside>
      <section className="moves-stage">
        <div className="moves-stage-head">
          <h2>{MOVE_LIST.find(m => m.key === selected).label}</h2>
          <div className="muted">{StickMoves[selected].loop ? 'Looping' : 'One-shot'} · {StickMoves[selected].duration}ms · {StickMoves[selected].track.length} keyframes</div>
        </div>
        <div className="moves-stage-canvas">
          <svg viewBox="-200 -280 400 320" style={{ width: '100%', height: '100%' }}>
            <line x1="-200" y1="0" x2="200" y2="0" stroke="#ddd" strokeWidth="1"/>
            <line x1="0" y1="-280" x2="0" y2="40" stroke="#eee" strokeWidth="1"/>
            <Figure move={selected} palette={paletteA} strokeWidth={strokeWidth}
              silhouette={silhouette} showSkeleton={showSkeleton}
              speed={speed} facing={1} x={0} y={0}
              loopOverride={true} impactFx={impactFx}/>
          </svg>
        </div>
        <div className="moves-stage-frames">
          {Array.from({ length: 8 }).map((_, i) => (
            <PoseFrame key={i} move={selected} t={i/7} palette={paletteA}
              strokeWidth={strokeWidth} silhouette={silhouette}
              label={`f${String(i+1).padStart(2,'0')}`}/>
          ))}
        </div>
      </section>
    </div>
  );
}

// ==========================================================
// Arenas view — all 3 (or 4) arenas at a glance
// ==========================================================
function ArenasView({ paletteA, paletteB, strokeWidth, silhouette, showSkeleton, speed, impactFx }) {
  return (
    <div className="arenas-grid">
      {Object.keys(StickArenas).map(k => (
        <div key={k} className="arena-card">
          <div className="arena-card-head">
            <div>
              <div className="arena-card-name">{StickArenas[k].name}</div>
              <div className="muted small">{StickArenas[k].subtitle}</div>
            </div>
            <div className="arena-card-stats muted small">
              {StickArenas[k].platforms.length} platforms
            </div>
          </div>
          <div className="arena-card-canvas">
            <ArenaStage arenaKey={k}
              moveA="stance" moveB="stance"
              paletteA={paletteA} paletteB={paletteB}
              strokeWidth={strokeWidth}
              silhouette={silhouette} showSkeleton={showSkeleton}
              speed={speed} impactFx={impactFx}/>
          </div>
        </div>
      ))}
    </div>
  );
}

// ==========================================================
// Docs view — how to plug into Claude Code / the engine
// ==========================================================
function DocsView() {
  return (
    <div className="docs">
      <h2>Integration notes</h2>
      <p className="muted">These are ready to drop into your game engine. The rig is pure math; nothing is hardcoded to the DOM.</p>

      <h3>1. Figure colors</h3>
      <p>Every figure is driven by two colors passed into <code>renderFigureSVG(pose, opts)</code>:</p>
      <pre>{`renderFigureSVG(pose, {
  stroke: "#3aa0ff",   // main ink
  accent: "#1a5aa8",   // back-limb tint for depth
  width:  7,           // base stroke weight
  silhouette: false,   // subtle torso fill
});`}</pre>
      <p>Because colors are parameters (not CSS-scoped), Claude Code can generate a palette per-match per-fighter without touching the rig.</p>

      <h3>2. Keyframe data</h3>
      <p>Animations live in <code>animations.js</code> as pure data — arrays of joint deltas keyed by <code>t ∈ [0, 1]</code>. Adding a move is a matter of adding an entry; no engine changes needed.</p>

      <h3>3. Arenas + hitboxes</h3>
      <p>Each arena in <code>arenas.js</code> declares a <code>platforms</code> array of <code>{'{x, y, w, h, kind}'}</code> rectangles. These are your collision hitboxes — the renderer consumes the same data it draws from, so art and physics stay in sync.</p>

      <h3>4. Export</h3>
      <p>The <b>Library</b> view exports per-move SVG sprite sheets (8 frames) that your engine can either render live or rasterize offline.</p>
    </div>
  );
}

// ==========================================================
// Tweaks panel — floating, bottom-right
// ==========================================================
function TweaksPanel({ state, update }) {
  return (
    <div className="tweaks">
      <div className="tweaks-head">Tweaks</div>
      <div className="tweaks-body">
        <Row label="Stroke weight">
          <input type="range" min="3" max="14" step="0.5"
            value={state.strokeWidth}
            onChange={e => update({ strokeWidth: parseFloat(e.target.value) })}/>
          <span className="val">{state.strokeWidth}</span>
        </Row>
        <Row label="Speed">
          <input type="range" min="0.25" max="2" step="0.05"
            value={state.speed}
            onChange={e => update({ speed: parseFloat(e.target.value) })}/>
          <span className="val">{state.speed}×</span>
        </Row>
        <Row label="Fighter A">
          <select value={state.paletteA}
            onChange={e => update({ paletteA: e.target.value })}>
            {Object.keys(PALETTES).map(k => <option key={k} value={k}>{PALETTES[k].label}</option>)}
          </select>
          <span className="sw" style={{ background: PALETTES[state.paletteA].ink }}/>
        </Row>
        <Row label="Fighter B">
          <select value={state.paletteB}
            onChange={e => update({ paletteB: e.target.value })}>
            {Object.keys(PALETTES).map(k => <option key={k} value={k}>{PALETTES[k].label}</option>)}
          </select>
          <span className="sw" style={{ background: PALETTES[state.paletteB].ink }}/>
        </Row>
        <Row label="Arena">
          <select value={state.arena}
            onChange={e => update({ arena: e.target.value })}>
            {Object.keys(StickArenas).map(k => <option key={k} value={k}>{StickArenas[k].name}</option>)}
          </select>
        </Row>
        <Row label="Impact FX">
          <select value={state.impactFx}
            onChange={e => update({ impactFx: e.target.value })}>
            <option value="none">None</option>
            <option value="subtle">Subtle</option>
            <option value="juicy">Juicy</option>
            <option value="comic">Comic</option>
          </select>
        </Row>
        <Row label="Silhouette fill">
          <input type="checkbox" checked={state.silhouette}
            onChange={e => update({ silhouette: e.target.checked })}/>
        </Row>
        <Row label="Show skeleton">
          <input type="checkbox" checked={state.showSkeleton}
            onChange={e => update({ showSkeleton: e.target.checked })}/>
        </Row>
      </div>
    </div>
  );
}
function Row({ label, children }) {
  return (
    <div className="tweaks-row">
      <div className="tweaks-lab">{label}</div>
      <div className="tweaks-ctl">{children}</div>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById('root')).render(<App/>);
