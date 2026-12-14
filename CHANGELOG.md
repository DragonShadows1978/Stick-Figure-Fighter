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
