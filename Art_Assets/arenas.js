// ============================================================
// ARENAS — 3 static battleground backgrounds
// ============================================================
// Each arena is a function (w, h) => SVG string, plus a
// `platforms` array describing static collision rectangles
// in world-space (x, y, w, h) for future hitbox work.
// ============================================================

const ARENAS = {

  // ---------- 1. THE VOID (matches current game) ----------
  void: {
    name: 'The Void',
    subtitle: 'Platforms in black',
    bg: '#000000',
    fg: '#f5f5f5',
    accent: '#8b5a2b',
    platforms: [
      { x: 120, y: 520, w: 720, h: 28, kind: 'ground' },
      { x: 140, y: 380, w: 180, h: 8,  kind: 'platform' },
      { x: 380, y: 300, w: 220, h: 8,  kind: 'platform' },
      { x: 640, y: 380, w: 180, h: 8,  kind: 'platform' },
    ],
    render(w, h) {
      return `
        <rect x="0" y="0" width="${w}" height="${h}" fill="#000"/>
        ${this.platforms.map(p => p.kind === 'ground'
          ? `<rect x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" fill="#8b5a2b" stroke="#5a3a1a" stroke-width="2"/>`
          : `<line x1="${p.x}" y1="${p.y}" x2="${p.x + p.w}" y2="${p.y}" stroke="#7a8a6a" stroke-width="3" stroke-linecap="round"/>`
        ).join('')}
      `;
    },
  },

  // ---------- 2. DOJO ROOFTOP — warm paper lanterns, tile rooftops ----------
  dojo: {
    name: 'Dojo Rooftop',
    subtitle: 'Paper sun, tiled eaves',
    bg: '#1a1210',
    fg: '#ffe8c4',
    accent: '#d94f3a',
    platforms: [
      { x: 80,  y: 540, w: 840, h: 32, kind: 'ground' },
      { x: 170, y: 400, w: 200, h: 14, kind: 'platform' },
      { x: 420, y: 320, w: 180, h: 14, kind: 'platform' },
      { x: 660, y: 400, w: 200, h: 14, kind: 'platform' },
    ],
    render(w, h) {
      // Gradient sky (dusk), paper sun, distant mountain silhouette, tile platforms
      return `
        <defs>
          <linearGradient id="dojoSky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="#2b1a1a"/>
            <stop offset="0.6" stop-color="#5a2418"/>
            <stop offset="1" stop-color="#1a0f0a"/>
          </linearGradient>
          <pattern id="tile" x="0" y="0" width="24" height="14" patternUnits="userSpaceOnUse">
            <path d="M0,14 Q12,0 24,14" fill="none" stroke="#3a1a12" stroke-width="1.5"/>
          </pattern>
        </defs>
        <rect x="0" y="0" width="${w}" height="${h}" fill="url(#dojoSky)"/>
        <!-- Paper sun -->
        <circle cx="${w * 0.78}" cy="${h * 0.28}" r="68" fill="#e8c28a" opacity="0.85"/>
        <circle cx="${w * 0.78}" cy="${h * 0.28}" r="90" fill="#e8c28a" opacity="0.2"/>
        <!-- Distant mountains -->
        <path d="M0 ${h * 0.65} L${w * 0.15} ${h * 0.55} L${w * 0.3} ${h * 0.62} L${w * 0.5} ${h * 0.5} L${w * 0.7} ${h * 0.6} L${w * 0.9} ${h * 0.52} L${w} ${h * 0.6} L${w} ${h} L0 ${h} Z"
              fill="#2a1a16" opacity="0.85"/>
        <!-- Torii gate (far) -->
        <g transform="translate(${w * 0.15} ${h * 0.62})" opacity="0.8">
          <rect x="-2" y="-60" width="4" height="60" fill="#8a2b1e"/>
          <rect x="38" y="-60" width="4" height="60" fill="#8a2b1e"/>
          <rect x="-14" y="-68" width="68" height="6" fill="#8a2b1e"/>
          <rect x="-10" y="-58" width="60" height="3" fill="#8a2b1e"/>
        </g>
        <!-- Platforms as tiled rooftops -->
        ${this.platforms.map(p => {
          const slope = 6;
          return `
            <g>
              <path d="M${p.x - slope} ${p.y + p.h} L${p.x} ${p.y} L${p.x + p.w} ${p.y} L${p.x + p.w + slope} ${p.y + p.h} Z"
                    fill="url(#tile)" stroke="#3a1a12" stroke-width="2"/>
              <line x1="${p.x - slope}" y1="${p.y + p.h}" x2="${p.x + p.w + slope}" y2="${p.y + p.h}"
                    stroke="#d94f3a" stroke-width="2" opacity="0.6"/>
            </g>
          `;
        }).join('')}
      `;
    },
  },

  // ---------- 3. NEON ROOFTOP — cyber city, glowing signs ----------
  neon: {
    name: 'Neon Rooftop',
    subtitle: 'Rain-slick cyber night',
    bg: '#0a0f1f',
    fg: '#e0f7ff',
    accent: '#ff3d7f',
    platforms: [
      { x: 100, y: 540, w: 800, h: 30, kind: 'ground' },
      { x: 200, y: 420, w: 180, h: 10, kind: 'platform' },
      { x: 430, y: 340, w: 140, h: 10, kind: 'platform' },
      { x: 620, y: 420, w: 180, h: 10, kind: 'platform' },
    ],
    render(w, h) {
      return `
        <defs>
          <linearGradient id="neonSky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="#0a0614"/>
            <stop offset="0.5" stop-color="#1a0a2a"/>
            <stop offset="1" stop-color="#0a0f1f"/>
          </linearGradient>
          <filter id="neonGlow">
            <feGaussianBlur stdDeviation="3"/>
            <feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>
          </filter>
        </defs>
        <rect x="0" y="0" width="${w}" height="${h}" fill="url(#neonSky)"/>
        <!-- Distant skyline -->
        ${Array.from({ length: 18 }, (_, i) => {
          const bx = i * (w / 18);
          const bh = 80 + (i * 37 % 120);
          return `<rect x="${bx}" y="${h * 0.55 - bh}" width="${w / 18 - 2}" height="${bh + h * 0.2}" fill="#0d1428" stroke="#1a2040" stroke-width="1"/>`;
        }).join('')}
        <!-- Window lights -->
        ${Array.from({ length: 60 }, (_, i) => {
          const x = (i * 73) % w;
          const y = h * 0.3 + (i * 29) % (h * 0.3);
          const c = i % 5 === 0 ? '#ff3d7f' : (i % 3 === 0 ? '#3dd8ff' : '#ffd43d');
          return `<rect x="${x}" y="${y}" width="3" height="3" fill="${c}" opacity="0.85"/>`;
        }).join('')}
        <!-- Vertical neon sign -->
        <g transform="translate(${w * 0.08} ${h * 0.15})" filter="url(#neonGlow)">
          <rect x="0" y="0" width="6" height="${h * 0.35}" fill="#ff3d7f" opacity="0.7"/>
          <circle cx="3" cy="${h * 0.08}" r="10" fill="none" stroke="#3dd8ff" stroke-width="2"/>
          <circle cx="3" cy="${h * 0.18}" r="10" fill="none" stroke="#3dd8ff" stroke-width="2"/>
          <circle cx="3" cy="${h * 0.28}" r="10" fill="none" stroke="#3dd8ff" stroke-width="2"/>
        </g>
        <!-- Moon -->
        <circle cx="${w * 0.82}" cy="${h * 0.22}" r="42" fill="#e0f7ff" opacity="0.25"/>
        <!-- Platforms - glowing neon bars -->
        ${this.platforms.map(p => p.kind === 'ground'
          ? `<g>
              <rect x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" fill="#12192e" stroke="#3dd8ff" stroke-width="2"/>
              <line x1="${p.x}" y1="${p.y + 2}" x2="${p.x + p.w}" y2="${p.y + 2}" stroke="#3dd8ff" stroke-width="2" filter="url(#neonGlow)"/>
             </g>`
          : `<g filter="url(#neonGlow)">
              <line x1="${p.x}" y1="${p.y}" x2="${p.x + p.w}" y2="${p.y}" stroke="#ff3d7f" stroke-width="3"/>
             </g>`
        ).join('')}
      `;
    },
  },

  // ---------- 4. ANCIENT TEMPLE — stone ruins, overgrown ----------
  temple: {
    name: 'Ancient Temple',
    subtitle: 'Mossy ruin, shafts of light',
    bg: '#1a1f1a',
    fg: '#e8e4d0',
    accent: '#6ea84f',
    platforms: [
      { x: 100, y: 540, w: 800, h: 34, kind: 'ground' },
      { x: 180, y: 410, w: 200, h: 20, kind: 'platform' },
      { x: 420, y: 320, w: 160, h: 20, kind: 'platform' },
      { x: 620, y: 410, w: 200, h: 20, kind: 'platform' },
    ],
    render(w, h) {
      return `
        <defs>
          <linearGradient id="templeSky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="#2a3528"/>
            <stop offset="0.5" stop-color="#1e241c"/>
            <stop offset="1" stop-color="#0f120e"/>
          </linearGradient>
          <pattern id="stone" x="0" y="0" width="32" height="20" patternUnits="userSpaceOnUse">
            <rect width="32" height="20" fill="#5a5a50"/>
            <path d="M0 10 L32 10 M10 0 L10 10 M22 10 L22 20" stroke="#3e3e36" stroke-width="1"/>
          </pattern>
        </defs>
        <rect x="0" y="0" width="${w}" height="${h}" fill="url(#templeSky)"/>
        <!-- Light shafts -->
        ${Array.from({ length: 4 }, (_, i) => {
          const x = w * (0.2 + i * 0.2);
          return `<polygon points="${x},0 ${x + 40},0 ${x + 80},${h} ${x - 40},${h}" fill="#e8e4d0" opacity="0.05"/>`;
        }).join('')}
        <!-- Crumbling columns (background) -->
        ${[0.12, 0.35, 0.6, 0.88].map(f => {
          const cx = w * f;
          const ch = h * (0.45 + (f * 7 % 0.2));
          return `
            <g opacity="0.7">
              <rect x="${cx - 22}" y="${h - ch}" width="44" height="${ch}" fill="url(#stone)"/>
              <rect x="${cx - 28}" y="${h - ch - 8}" width="56" height="10" fill="#6a6a60"/>
              <rect x="${cx - 26}" y="${h - ch + 4}" width="52" height="6" fill="#6a6a60"/>
              <!-- crack -->
              <path d="M${cx - 10} ${h - ch * 0.6} L${cx - 4} ${h - ch * 0.3} L${cx + 6} ${h - ch * 0.1}" stroke="#2a2a22" stroke-width="1.5" fill="none"/>
            </g>
          `;
        }).join('')}
        <!-- Platforms as stone blocks with moss -->
        ${this.platforms.map(p => `
          <g>
            <rect x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" fill="url(#stone)" stroke="#2e2e26" stroke-width="2"/>
            <rect x="${p.x}" y="${p.y}" width="${p.w}" height="4" fill="#6ea84f" opacity="0.85"/>
            ${Array.from({ length: Math.floor(p.w / 40) }, (_, i) =>
              `<circle cx="${p.x + 20 + i * 40}" cy="${p.y + 1}" r="3" fill="#8ec25f" opacity="0.9"/>`
            ).join('')}
          </g>
        `).join('')}
      `;
    },
  },
};

window.StickArenas = ARENAS;
