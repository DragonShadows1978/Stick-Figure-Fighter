"""Capture all three command-line modes on the registered seeded match."""
import sys
from unittest.mock import patch

from stagekit import BASE, PS3, ROSTER, TICKS, digest, display, load, main, mode, png, save, setup
from match import Driver, PS1_MATCH


# Prior art — SFF PS1/PS2 match and raster probes (2026), PSF unittest.mock (2023),
# SHA-256 (NIST 2015). PS3 compares the full presented CLI sequence to the measured arms.
# Unverified — lead to check "unittest.mock patch.object", "FIPS 180-4 SHA-256".
def check(folder, option):
    out = setup(folder)
    expected = option[2:] if option else 'rig'
    args = ['main.py', '--display', ':2', '--quick', '--p1', *ROSTER[:1], '--p2', ROSTER[1],
            '--stage', 'battlefield', '--max-frames', str(TICKS)]
    if option:
        args.append(option)
    entry = main.StickFighterGame
    run = entry.run
    hashes = []
    metadata = {}
    example = out/f'flag_{expected}.png'

    def seeded(game, max_frames):
        game.mode = main.GameMode.MATCH
        r = game.renderer
        driver = Driver(game.game_loop)
        driver.attach(game)
        flip = r.flip
        assert mode(r) == expected and max_frames == TICKS

        def present():
            flip()
            image = screen.front(r)
            hashes.append(digest(image))
            if len(hashes) == 105:
                png(example,image)

        r.flip = present
        result = run(game, max_frames)
        metadata.update(driver.record())
        metadata.update(mode=mode(r), transport=screen.kind, argv=args, shot=example.name, shot_tick=105)
        return result

    with display() as screen, patch.object(entry, 'run', seeded), patch.object(sys, 'argv', args):
        main.main()
    assert len(hashes) == TICKS and metadata['actions_sha256'] == PS1_MATCH['actions_sha256']
    if expected != 'procedural':
        arm = BASE if expected == 'sprites' else PS3/'final'
        sequence = load(arm/'match.json')['frame_bgrx_sha256']
        metadata.update(reference=arm.name, identical=sum(a == b for a,b in zip(hashes, sequence, strict=True)))
    print('CLI', expected, 'frames', len(hashes), 'reference', metadata.get('reference'),
          'equal', metadata.get('identical'), 'still', hashes[104], flush=True)
    return dict(metadata, frame_bgrx_sha256=hashes)


if __name__ == '__main__':
    trials = [check(sys.argv[1], flag) for flag in ('', '--sprites', '--procedural')]
    save(setup(sys.argv[1])/'flags.json', trials)
    assert len(set(row['frame_bgrx_sha256'][104] for row in trials)) == 3
