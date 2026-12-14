"""PS4 observation of the original PS1 effects test."""
import json
import runpy
import sys

from common import PIN, ROOT, digest, folder, save
from match import SOURCE, ge, sources
from trace_writer import row

sys.path.insert(1, str(ROOT))
import main
from renderer import EffectType


# Prior art — SFF test_ps1 (2026) event set, McKeeman (1998) differential testing.
# PS4 observes the original case at native start and on the pinned y=510 control.
# Unverified — lead to check "McKeeman Differential Testing for Software".
def report(out, arm):
    assert (SOURCE == PIN) == (arm in ('base', 'control'))
    source = ROOT / 'tests/test_ps1.py'
    assert digest(source.read_bytes()) == 'ec1d09c7da09303c244bd2b48217f521180027f0d63992af127a3a22efb38b04'
    case = runpy.run_path(str(source))['test_hit_flash_dodge_and_projectile_paths']
    original_start = ge.GameState.__init__
    original_render = main.StickFighterGame._on_render
    events = set()
    marks = []
    rows = []

    def begin(state, *a, **kw):
        original_start(state, *a, **kw)
        if arm == 'control':
            for f in state.fighters:
                f.position.y = 510.0
        rows.append(row(state, 0))

    def observe(game, state, **kw):
        original_render(game, state, **kw)
        f = state.fighters[1]
        r = game.renderer
        i = len(rows) - 1
        rows.append(row(state, i + 1))
        if any(e.effect_type == EffectType.HIT_SPARK for e in r.effects):
            events.add('spark')
        if getattr(f, '_damage_flash_frames', 0):
            events.add('flash')
        if f.state == ge.FighterState.DODGING and f.invincible_frames and r.fighter_afterimages.get(1):
            events.add('dodge')
        if len(r.knockback_trails.get(1, ())) > 1:
            events.add('knockback')
        if state.projectiles and r.projectile_trails:
            events.add('projectile')
        marks.append(dict(i=i, tick=i+1, p2_state=f.state.name, p2_x=f.position.x, p2_y=f.position.y,
                          vy=f.velocity.y, grounded=f.grounded, shield=f.input.shield,
                          invincible=f.invincible_frames, dodge=f.dodge_type.name if f.dodge_type else None,
                          pictures=len(r.fighter_afterimages.get(1, [])), events=sorted(events)))

    ge.GameState.__init__ = begin
    main.StickFighterGame._on_render = observe
    status = 'PASS'
    try:
        case()
    except AssertionError as error:
        tb = error.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        assert tb.tb_frame.f_code is case.__code__ and tb.tb_lineno == 255
        assert events == tb.tb_frame.f_locals['events']
        status = 'RED at tests/test_ps1.py:255'
    finally:
        ge.GameState.__init__ = original_start
        main.StickFighterGame._on_render = original_render
    assert len(rows) == 116
    data = b'\n'.join(rows) + b'\n'
    with (out / (arm + '.jsonl')).open('xb') as dest:
        dest.write(data)
    info = dict(sources=sources(), test_hash=digest(source.read_bytes()), trace_file=digest(data),
                initial_y=[f['position']['y'] for f in json.loads(rows[0])['fighters']],
                result=status, events=sorted(events))
    print(arm, info)
    save(out / (arm + '.json'), dict(info, observations=marks))
    for i, m in enumerate(marks):
        if i == 0 or 58 <= i <= 66 or i in (83, 84, 92) or m['p2_state'] != marks[i-1]['p2_state']:
            print(i, 'x', m['p2_x'], 'y', m['p2_y'], 'vy', m['vy'], 'grounded', m['grounded'],
                  'shield', m['shield'], m['p2_state'], m['dodge'], m['invincible'], m['pictures'])


if __name__ == '__main__':
    report(folder(sys.argv[1]), sys.argv[2])
