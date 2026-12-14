"""Full_Assets stage artwork at game platform coordinates."""
from art_surface import svg_surface


# Prior art — SFF Full_Assets/arenas.js (2026) for both SVG scenes and SFF renderer.py for parallax.
# PS1 separates the cached layers and fits each roof to a live platform. No prior art known to me for this pairing.
def _sky(w, h, stops):
    colors = ''.join(f'<stop offset="{at}" stop-color="{color}"/>' for at, color in stops)
    return svg_surface(w, h, f'''
        <defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">{colors}</linearGradient></defs>
        <rect width="{w}" height="{h}" fill="url(#sky)"/>''')


def _dojo(w, h):
    sky = _sky(w, h, [(0, '#2b1a1a'), (.6, '#5a2418'), (1, '#1a0f0a')])
    sun = svg_surface(184, 184, '''
        <circle cx="92" cy="92" r="68" fill="#e8c28a" opacity=".85"/>
        <circle cx="92" cy="92" r="90" fill="#e8c28a" opacity=".2"/>''')
    horizon = int(h*.5)
    peaks = svg_surface(w+160, h-horizon+80, f'''
        <path d="M-80 {h*.65} H0 L{w*.15} {h*.55} L{w*.3} {h*.62} L{w*.5} {h*.5}
                 L{w*.7} {h*.6} L{w*.9} {h*.52} L{w} {h*.6} H{w+80} V{h+80} H-80 Z"
              fill="#2a1a16" opacity=".85"/>''', -80, horizon)
    gate = svg_surface(72, 72, '''
        <g fill="#8a2b1e" opacity=".8">
          <rect x="-2" y="-60" width="4" height="60"/>
          <rect x="38" y="-60" width="4" height="60"/>
          <rect x="-14" y="-68" width="68" height="6"/>
          <rect x="-10" y="-58" width="60" height="3"/>
        </g>''', -16, -70)
    return sky, [(sun, w*.78-92, h*.28-92), (peaks, -80, horizon), (gate, w*.15-16, h*.62-70)]


def _tile_roof(p):
    x, y, w, h = map(int, (p.x, p.y, p.width, p.height))
    layer = svg_surface(w+18, h+6, f'''
        <defs>
          <pattern id="tile" width="24" height="14" patternUnits="userSpaceOnUse">
            <rect width="24" height="14" fill="#50241b"/>
            <path d="M0 14 Q12 0 24 14" fill="none" stroke="#3a1a12" stroke-width="1.5"/>
          </pattern>
        </defs>
        <path d="M-6 {h} L0 0 H{w} L{w+6} {h} Z" fill="url(#tile)" stroke="#3a1a12" stroke-width="2"/>
        <path d="M0 0 H{w}" stroke="#e8c28a" stroke-width="2" opacity=".78"/>
        <path d="M-6 {h} H{w+6}" stroke="#d94f3a" stroke-width="2" opacity=".6"/>''', -9, -3)
    return layer, x-9, y-3


_GLOW = '''
    <defs><filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
        <feGaussianBlur stdDeviation="3"/>
        <feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter></defs>'''


def _neon(w, h):
    sky = _sky(w, h, [(0, '#0a0614'), (.5, '#1a0a2a'), (1, '#0a0f1f')])
    moon = svg_surface(88, 88, '<circle cx="44" cy="44" r="42" fill="#e0f7ff" opacity=".25"/>')
    city = []
    for i in range(-1, 19):
        height = 80 + i * 37 % 120
        city.append(f'<rect x="{i*w/18}" y="{h*.55-height}" width="{w/18-2}" height="{height+h*.2}" '
                    'fill="#0d1428" stroke="#1a2040" stroke-width="1"/>')
    for i in range(60):
        x, y = (i*73) % w, h*.3 + (i*29) % (h*.3)
        color = '#ff3d7f' if i % 5 == 0 else '#3dd8ff' if i % 3 == 0 else '#ffd43d'
        city.append(f'<rect x="{x}" y="{y}" width="3" height="3" fill="{color}" opacity=".85"/>')
    skyline = svg_surface(w+160, h, ''.join(city), -80, 0)
    circles = ''.join(f'<circle cx="3" cy="{h*f}" r="10" fill="none" stroke="#3dd8ff" stroke-width="2"/>'
                      for f in (.08, .18, .28))
    sign = svg_surface(52, int(h*.35)+26, _GLOW + f'''
        <g filter="url(#glow)">
          <rect x="0" y="0" width="6" height="{h*.35}" fill="#ff3d7f" opacity=".7"/>
          {circles}
        </g>''', -23, -13)
    return sky, [(moon, w*.82-44, h*.22-44), (skyline, -80, 0), (sign, w*.08-23, h*.15-13)]


def _neon_roof(p):
    x, y, w, h = map(int, (p.x, p.y, p.width, p.height))
    color = '#ff3d7f' if p.passthrough else '#3dd8ff'
    deck = '' if p.passthrough else (
        f'<rect width="{w}" height="{h}" fill="#12192e" stroke="{color}" stroke-width="2"/>')
    layer = svg_surface(w+26, h+26, _GLOW + deck + f'''
        <g filter="url(#glow)">
          <rect x="0" y="-10" width="{w}" height="22" fill="none"/>
          <rect width="{w}" height="2" fill="{color}"/>
        </g>''', -13, -13)
    return layer, x-13, y-13


class Arena:
    def __init__(self, stage, width, height):
        self.stage = stage
        self.width = width
        self.height = height
        neon = stage.name == 'Final Destination'
        self.sky, self.layers = (_neon if neon else _dojo)(width, height)
        roof = _neon_roof if neon else _tile_roof
        self.roofs = [roof(p) for p in (stage.main_platform, *stage.platforms)]
        self.depths = tuple(1-layer.depth for layer in stage.parallax_layers)

    def draw(self, target, fighters, shake):
        cx = sum(f.position.x for f in fighters) / len(fighters)
        cy = sum(f.position.y for f in fighters) / len(fighters)
        sx, sy = shake
        dx = sx - (cx - self.width / 2) * .1
        dy = sy - (cy - self.height / 2) * .05
        target.image(self.sky)
        for (layer, x, y), depth in zip(self.layers, self.depths):
            target.image(layer, round(x + dx*depth), round(y + dy*depth))
        for layer, x, y in self.roofs:
            target.image(layer, x+sx, y+sy)
