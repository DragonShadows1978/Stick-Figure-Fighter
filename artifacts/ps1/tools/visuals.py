"""PS1 game-frame, reference and motion receipts."""
import argparse
import ctypes as ct
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

import numpy as np

from measure import PS1, ROOT, digest, launch, prepare, save
import sprite_system as sprites
from game_engine import AttackType as Attack, FighterState as State, GameLoop, InputState, Vector2, create_game
from screen import P, Screen, Surface, canvas, close_game, dirty

PALETTES = {'ivy': 'FLEX', 'pyre': 'GRAB', 'rush': 'RUSH', 'zone': 'ZONE'}
MOVES = {'idle': State.IDLE, 'run': State.WALKING, 'jump': State.JUMPING,
         'stance': State.CROUCH, 'block': State.SHIELDING, 'hit': State.HITSTUN,
         'jab': State.ATTACKING, 'roundhouse': State.SPECIAL, 'hook': State.ATTACKING,
         'kick': State.ATTACKING, 'uppercut': State.ATTACKING}
ATTACKS = {'jab': Attack.JAB, 'roundhouse': Attack.SIDE_SPECIAL, 'hook': Attack.FORWARD_TILT,
           'kick': Attack.DOWN_TILT, 'uppercut': Attack.UP_TILT}
W, H, GROUND = 172, 172, 550
Y0 = GROUND - H + 15
X = (430, 850)
FACING = ('right', 'left')
R = ct.CDLL('librsvg-2.so.2')
G = ct.CDLL('libgobject-2.0.so.0')
R.rsvg_handle_new_from_data.argtypes = [ct.c_char_p, ct.c_size_t, P]
R.rsvg_handle_new_from_data.restype = P
R.rsvg_handle_render_cairo.argtypes = [P, P]
R.rsvg_handle_render_cairo.restype = ct.c_int
G.g_object_unref.argtypes = [P]
G.g_object_unref.restype = None


# Prior art: SFF Full_Assets/rig.js (2026), SVG 1.1 (W3C 2011), librsvg. PS1 changes the viewport only.
# Unverified — lead to check: "SVG 1.1 viewBox transformation", "librsvg render_cairo".
def reference(path):
    root = ET.parse(path).getroot()
    bones = root.findall('{http://www.w3.org/2000/svg}line')
    assert len(bones) == 14
    sole = max(float(bones[i].get(y)) + float(bones[i].get('stroke-width'))/2
               for i in (2, 10) for y in ('y1', 'y2'))
    root.set('width', str(W))
    root.set('height', str(H))
    root.set('viewBox', f'{-W/1.5} {sole-(GROUND-Y0)/.75} {W/.75} {H/.75}')
    svg = ET.tostring(root)
    ref = canvas(W, H, 0x151C29)
    pixels = ref.read()
    pixels[GROUND-Y0, :, :3] = (90, 108, 114)
    dirty(ref.surface)
    handle = R.rsvg_handle_new_from_data(svg, len(svg), None)
    assert handle
    try:
        assert R.rsvg_handle_render_cairo(handle, ref.ctx)
    finally:
        G.g_object_unref(handle)
    return ref.read().copy()


def sheets(palette, before):
    sheets = []
    for side in FACING:
        sheet = canvas(142 + 8 * (2*W+18), 100 + (H+8)*len(MOVES), 0x0B101B)
        title = 'BASE    /    PROCEDURAL' if before else 'PS1    /    FULL ASSETS'
        sheet.text(22, 36, f'{title}     •     {PALETTES[palette]}    /    {palette.upper()}     •     FACING {side.upper()}', 0xE9F3FC, 21, True)
        sheet.text(914, 35, 'GAME   |   SVG       ·       KEYFRAMES   01 – 08       ·       1 : 1   GAME PIXELS', 0xA5B9D4, 15, True)
        for frame in range(8):
            col = 138 + (W*2+18)*frame
            sheet.text(col, 72, f'{frame+1:02}    GAME', 0x6AE7C3, 14, True)
            sheet.text(col+W+2, 72, 'SVG', 0xB0BFD3, 14, True)
        for i, move in enumerate(MOVES):
            sheet.text(15, 88+i*(H+8)+H//2, move.upper(), 0xD7E4F8, 14, True)
        sheets.append(sheet)
    return sheets


def place(sheet, image, x, y):
    h, w, _ = image.shape
    sheet.read()[y:y+h, x:x+w] = image
    dirty(sheet.surface)


def scene(game, stage, p1, p2):
    state = create_game(stage, p1, p2)
    game.game_state = game.game_loop.state = state
    r = game.renderer
    r.effects.clear()
    r.projectile_trails.clear()
    r.fighter_afterimages.clear()
    r.knockback_trails.clear()
    r.screen_shake.magnitude = 0
    return state


def set_pose(f, loop, move, idx):
    f.state = MOVES[move]
    f.state_frame = idx * sprites.STATE_TO_MOVE[f.state][2]
    f.position = Vector2(X[f.player_id], GROUND-40)
    if move in ATTACKS:
        kind = ATTACKS[move]
        f.current_attack = f.get_attack_data(kind) or loop._get_attack_data(kind)
        frames = f.current_attack.total_frames
        f.attack_frame = round(idx * (frames-1) / 7)
        if hasattr(sprites, 'attack_key_ticks'):
            f.attack_frame = sprites.attack_key_ticks(f.current_attack)[idx]


# Prior art: SFF Full_Assets/app.jsx SpriteLibrary and rig.js (2026), Porter & Duff (1984).
# PS1 pairs actual presented RGB crops with independent SVGs and checks their delta vs a fighter-free render.
# Unverified — lead to check: "Porter Duff compositing digital images". No prior art known to me for this census.
def g2(out, display, game):
    r = game.renderer
    base = not r.use_sprites
    assert sorted(sprites.CHARACTER_TO_PALETTE.values()) == sorted(PALETTES)
    mapped = {entry[0] for entry in sprites.STATE_TO_MOVE.values()}
    mapped.update(getattr(sprites, 'ATTACK_TO_MOVE', {}).values())
    assert set(list(MOVES)[:8]) <= mapped <= set(MOVES)
    expected = {(palette, move) for palette in PALETTES for move in mapped}
    seen = set()
    rows = []
    folder = out / 'g2_frames'
    folder.mkdir()
    for palette, char in PALETTES.items():
        outputs = sheets(palette, base)
        for row, move in enumerate(MOVES):
            for idx in range(8):
                state = scene(game, 'battlefield', char, char)
                for f in state.fighters:
                    set_pose(f, game.game_loop, move, idx)
                render_fighter = r.draw_stick_figure
                try:
                    r.draw_stick_figure = lambda *args, **kwargs: None
                    game._on_render(state)
                    without = display.read(r)
                finally:
                    r.draw_stick_figure = render_fighter
                r.knockback_trails.clear()
                game._on_render(state)
                actual = display.read(r)
                name = f'{palette}_{move}_f{idx+1:02}.png'
                Surface(actual).save(folder / name)
                source = Path('Full_Assets/sprites') / palette / 'frames' / f'{move}_f{idx+1:02}.svg'
                ref = reference(source)
                assert np.any(ref[:GROUND-Y0, :, :3] != (41, 28, 21))
                for player, sheet in enumerate(outputs):
                    f = state.fighters[player]
                    left = X[player]-W//2
                    rect = np.s_[Y0:Y0+H, left:left+W]
                    crop = actual[rect]
                    changed = (crop[..., :3] != without[rect][..., :3]).any(axis=2)
                    ys, xs = np.where(changed)
                    count = int(ys.size)
                    assert count, (name, player, 'blank')
                    resolved = None
                    if r.use_sprites:
                        ss = r.sprite_system
                        resolved = ss._resolve_state(f)[0]
                        assert ss._resolve_palette(f) == palette and resolved == move and ss.has_sprite(f)
                        assert ss._resolve_frame_index(f, move) == idx, (palette, move, idx, f.attack_frame)
                    if move in mapped:
                        seen.add((palette, move, idx, FACING[player]))
                    col = 138 + (W*2+18)*idx
                    y = 82 + row*(H+8)
                    place(sheet, crop, col, y)
                    place(sheet, ref if player == 0 else ref[:, ::-1], col+W+2, y)
                    rows.append(dict(palette=palette, move=move, mapped=move in mapped, resolved=resolved,
                                     key=idx+1, facing=FACING[player], state=f.state.name, state_frame=f.state_frame,
                                     attack_frame=f.attack_frame, game='g2_frames/'+name, reference=str(source),
                                     sheet=f'g2_{palette}_{FACING[player]}.png', sheet_xy=[col, y],
                                     game_xywh=[left, Y0, W, H], changed_pixels=count,
                                     bounds_xyxy=[int(xs.min())+left, int(ys.min())+Y0, int(xs.max())+left, int(ys.max())+Y0],
                                     game_bgr_sha256=digest(crop[..., :3].tobytes())))
        for side, sheet in zip(FACING, outputs):
            sheet.save(out / f'g2_{palette}_{side}.png')
        print('G2 sheets', palette, 'saved')
    assert seen == {(p, m, i, side) for p, m in expected for i in range(8) for side in FACING}
    save(out / 'g2.json', dict(transport=display.kind, sprites=r.use_sprites, pairs=sorted(expected),
                               cells=rows, mapped_cells=len(seen)))
    print('G2 mapped pairs', len(expected), 'nonblank mapped cells', len(seen), 'all comparisons', len(rows))


def snapshot(out, display, game, state, name):
    game._on_render(state)
    image = display.read(game.renderer)
    Surface(image).save(out / name)
    return image


def motion(out, display, game):
    folder = out / 'motion_frames'
    folder.mkdir()
    records = []
    for action, n, x, y, w, h in [('run', 28, 399, 390, 258, 188), ('jump', 56, 551, 190, 178, 385)]:
        state = scene(game, 'battlefield', 'RUSH', 'ZONE')
        f, other = state.fighters
        f.position = Vector2(472 if action == 'run' else 640, 510)
        other.position = Vector2(975, 510)
        sheet = canvas(32 + (w+5)*7, 64+(n//7)*(h+28), 0x0C111C)
        sheet.text(16, 32, f'{action.upper()}     /     RUSH    •    60 Hz    /    EVERY TICK    /    FIXED CROP', 0xCDE7FF, 17, True)
        for i in range(n):
            f.input = InputState(right=action == 'run', jump=action == 'jump' and i == 2)
            assert game.game_loop.step()
            name = f'{action}_{i+1:03}.png'
            image = snapshot(folder, display, game, state, name)
            crop = image[y:y+h, x:x+w]
            col, row = 16 + (i%7)*(w+5), 67 + (i//7)*(h+28)
            place(sheet, crop, col, row)
            sheet.text(col, row-6, f'{i+1:02}    x {f.position.x:.0f}   y {f.position.y:.1f}', 0x93C8DA, 12)
            records.append(dict(game='motion_frames/'+name, action=action, tick=i+1, xywh=[x, y, w, h],
                                position=f.position.to_tuple(), velocity=f.velocity.to_tuple(), state=f.state.name,
                                grounded=f.grounded, crop_bgr_sha256=digest(crop[..., :3].tobytes())))
        sheet.save(out / ('s3_'+action+'.png'))
    save(out / 'motion.json', records)
    print('S3', len(records), 'consecutive motion frames')


def capture(out, display, game):
    folder = out / 'capture'
    folder.mkdir()
    for stage in ('battlefield', 'final_destination'):
        state = scene(game, stage, 'RUSH', 'ZONE')
        snapshot(out, display, game, state, 'arena_'+stage+'.png')
    state = scene(game, 'battlefield', 'RUSH', 'ZONE')
    p1, p2 = state.fighters
    rows = []
    for i in range(132):
        p1.input = InputState(right=i < 40, attack=i in (41, 69), jump=i == 88)
        p2.input = InputState(left=i < 40, special=i == 92, shield=63 <= i <= 83)
        assert game.game_loop.step()
        path = f'{i+1:03}.png'
        snapshot(folder, display, game, state, path)
        rows.append(dict(game='capture/'+path, tick=i+1, frame=state.frame, freeze=state.hit_freeze_frames,
                         damage=[f.damage_percent for f in state.fighters], states=[f.state.name for f in state.fighters],
                         effects=[e.effect_type.name for e in game.renderer.effects], projectiles=len(state.projectiles)))
    save(out / 'capture.json', rows)
    print('capture', len(rows), 'hit spark frames', sum('HIT_SPARK' in r['effects'] for r in rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('path', type=Path)
    parser.add_argument('tasks', nargs='*')
    args = parser.parse_args()
    prepare()
    out = args.path.resolve()
    assert out.is_relative_to(PS1)
    out.mkdir(exist_ok=True, parents=True)
    display = Screen()
    game = launch()
    try:
        for task in args.tasks or ['g2', 'motion', 'capture']:
            {'g2': g2, 'motion': motion, 'capture': capture}[task](out, display, game)
    finally:
        close_game(game)
        display.close()
