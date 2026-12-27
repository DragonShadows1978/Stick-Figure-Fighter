# Changelog

- 2026-12-14 | PS1 (David, 2026-12-13: "I want to make the gameplay smoother, and I want to make it better in graphics.";
  plan docs/PLAN_PS1_SMOOTH_GRAPHICS.md) | Input is sampled before each tick; one composed frame is paced at 60 Hz
  (time.sleep(1/60) per frame replaced); fighters are drawn from the `Full_Assets` sprites (now also hook, kick,
  uppercut), with two arena backgrounds, a new HUD and impact effects; dodge rendering fixed (BASE capture crashed at
  frame 64); the procedural renderer stays behind `--procedural`. Codex gpt-6.3-astra persistent mode, run
  20261214T013518Z-1327426. Lead recheck on X11 :2: S1 p50 16.66 ms / p99 18.20 ms / 0 of 3600 over 33.3 ms (BASE
  offscreen 11.67 / 28.34, RED); S2 3600/3600 ticks equal; S4 8/8 keys on the next tick; 49 checkpoints play; tests
  71 passed, 9 failed (the same 9 as BASE: they hard-code display :99 and import the absent `vision_tool`).
- 2026-12-14 | PS3 (David, 2026-12-13: "the framerate is good... But the animation looks like total garbage."; plan
  docs/PLAN_PS3_ANIMATION.md 7ea0c9c). The fighters are drawn from the live rig (fighter_rig.py port of rig.js) by
  fighter_animation.py and fighter_art.py, on by default; `--sprites` gives PS1's eight-frame art, `--procedural` the
  line art. State changes blend over at most 8 frames with quintic easing, and one- or two-tick states keep the
  current move. Turns scale through facing over 6 or more frames. Damage flashes fade by at most 0.25 per frame, and
  the hit-freeze shake moves at most 3 px per frame. Walk/run phase follows ground distance. Tapered limbs, joint caps,
  outlines, contact shadow, squash and stretch, strike smears. Codex Astra 6.3 persistent, run
  20261214T041211Z-1696000. Lead recheck on X11 :2: M1 864/864; M2 0/7198 over T; M3 0 instant of 91 turns; M4 tint
  0.25, shake 3 px; M6 trace 89f6fd9c… equal to PS1; clips byte-identical to the seat's offscreen encodes; tests 96
  passed, 9 failed (the same :99 nine). D3 under machine load (load average 8): p99 21.77 ms RED, with sprites also
  RED under the same load (20.18 and 21.03 ms); a quiet-machine reading is pending.
- 2026-12-14 | PS4 + A1 (David, 2026-12-14: "The floor is inconsistent LOL... They walk off the edge, but don't fall
  until they get hit... Or just randomly fall. LOL"; plan docs/PLAN_PS4_FLOOR.md c56ca21). Fighters start on the main
  platform at y = 510 (was 500, hovering) and stop being grounded on the first tick their hurtbox loses support; idle,
  walking, running and landing fighters enter FALLING, moves in progress continue under the existing gravity, KO
  respawns are unchanged. Before, grounded was cleared only by a hit, a jump or a respawn, so fighters stood on air past
  edges. tests/test_ps1.py shield press moved from input 63 to 62 (assertions unchanged; the untouched game started
  at y = 510 fails it the same way). Codex Astra 6.3 persistent, runs 20261214T054004Z-2099052 (STOP: lead probe
  hurtbox width) and 20261214T060648Z-2261779. Lead recheck on X11 :2: probe v2 0 unsupported ticks; clip
  byte-identical to the offscreen encode; tests 127 passed plus test_headless_match (> 50,000 FPS bar), which fails and
  passes on both old and new code at load average ~12. AI walk-offs rose from 2 to 70 of 106 stock losses over 21
  seeds: the policies were trained with the bug.
- 2026-12-25 | Stick figures (David: "I want actual stick figures with fluid movement. Right now it's less stick figure
  like.") The fighters are redrawn as stick figures in every look and in the menus (new `stick/` package): one line
  weight, solid or ring heads, curved limbs of fixed length. Each character has its own build, stance, walk and 13 move
  clips; feet stay planted, turns go through edge-on, hits tumble, and rolls touch the floor. The PS5 robots stay behind
  `--robots`. The simulation and AI interface are unchanged. tests/test_stick.py holds the motion rules: a foot planted
  (within 1 px) on at least 95% of walking frames, turns over 3 or more frames, hit-freeze shake at most 3 px per frame,
  damage flash at most 0.25 per frame, nothing below the floor. New tools: motion_sheet.py, record_clip.py.
- 2026-12-27 | Back-airs and legs (David: "Fix both bugs"). Back-air can now be done: in the air left and right move
  you without turning you round, so holding back plus attack is a back-air (you still turn on the ground, as you jump,
  and with a side special). Its hitboxes sat on the attacker's own body; they now reach behind, over the drawn kick.
  Hurtboxes run from head to feet (they stopped 40 px above the floor), and the low attacks (down tilts, down smashes,
  GRAB's ground pound, ZONE's trap) rest on the floor so they can still be jumped. Over 192 bot matches, hits 4258 ->
  4271 and match length 43 -> 42 s; back-airs used 0 -> 933; 698 hits land only on legs. Golden traces re-recorded.
  Replays saved before this play out differently, and policies trained before it saw the old rules.
  tests/test_backair_and_legs.py covers both.
