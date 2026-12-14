# Changelog

- 2026-12-14 | PS1 (David, 2026-12-13: "I want to make the gameplay smoother, and I want to make it better in graphics.";
  plan docs/PLAN_PS1_SMOOTH_GRAPHICS.md) | Input is sampled before each tick; one composed frame is paced at 60 Hz
  (time.sleep(1/60) per frame replaced); fighters are drawn from the `Full_Assets` sprites (now also hook, kick,
  uppercut), with two arena backgrounds, a new HUD and impact effects; dodge rendering fixed (BASE capture crashed at
  frame 64); the procedural renderer stays behind `--procedural`. Codex gpt-6.3-astra persistent mode, run
  20261214T013518Z-1327426. Lead recheck on X11 :2: S1 p50 16.66 ms / p99 18.20 ms / 0 of 3600 over 33.3 ms (BASE
  offscreen 11.67 / 28.34, RED); S2 3600/3600 ticks equal; S4 8/8 keys on the next tick; 49 checkpoints play; tests
  71 passed, 9 failed (the same 9 as BASE: they hard-code display :99 and import the absent `vision_tool`).
