# PS5_G: a walk with a skeleton's weight, drawn in sticks

Plan `docs/PLAN_PS5_WALK.md` (sha256 8b0f1bcb...ace9, unchanged). Order `orders/PS5_G_STICK_SKELETON_WALK.md`.
Seat: Claude Opus 5.5 (Agent-tool subagent). Display `:2` only. Ledger: `ITERATIONS.md`.

## What changed
- New pose source `fighter_gait.py` (`Gait`), knobs in `gait_tuning.py`. It wraps PS3's `Animator` (unchanged)
  for the upper body, attack poses, blend windows, facing turn, tint, shake and smear, and draws the legs itself:
  planted feet fixed in world space, swing feet predicted from the body's velocity, two-bone IK knees that bend
  forward, a pendulum pelvis over the stance foot with knee give on contact, arms counter-swinging from the
  same-side foot, a torso that leans with speed and acceleration, hips and shoulders that turn toward profile
  while walking, a drawn body that follows the game x with bounded acceleration (at most 9 px behind), a
  weight shift before the first step, a closing step on a stop, a pivot foot held through a turn, kicks that
  lift the striking leg from its plant. Toes point the way the fighter faces.
- `fighter_art.py`: `FighterArt(sprites, source='gait')` picks `Gait` (default) or `Animator`.
- `renderer.py`, `main.py`: `pose_source` plumbing and the flag `--ps3-animator`.
- `tests/test_ps5_walk.py`: 22 new tests.

## Gate lines (baseline -> final)
See the final message of the seat (verbatim gate lines); the receipts:
- W1/W2/W5: `baseline/readings.json`, `final/readings.json`, `w2_contacts.json`, `w5_upper_body.json`.
- W3: `w3_weight.json`; W4: `w4_events.json`; W6: `w6_pacing/`; W7: `clips/` and `clips/*_clip.json`.
- FLAGS: `flags/flags.json`. TESTS: `final/tests_full.txt`, `final/tests_rerun_alone.txt`,
  `final/tests_headless_match_extra.txt`.

## Deviations and slips
- Harness repairs before the first gate reading (ITERATIONS.md): (1) and (2) the PS1 action hash no longer
  holds after PS4's physics; runs bind to this branch's baseline hash. (3) W4 start lean sign. (4) contacts
  break at rematches.
- After the first gate reading: `stagekit.display()` retries XOpenDisplay (the shared :2 refused about 1 in 4
  connections that follow a close: 51/200 in a probe); `flagcheck.py` reseeds numpy before each CLI run;
  `clips.py` keeps one numpy state per game and raises each game's window before its present (two overlapping
  1280x720 windows on a 1920x1080 Xvfb made the first clip's Current side black; that file is in
  `dev/aborted_clips/occluded/`). None changes a gate line.
- A first full gate pass was taken before the last look pass and is superseded (`dev/final_stale_before_iter4`,
  `dev/flags_r6_stale_before_iter4`). Aborted or superseded files that should go (no deletes; for the lead):
  `dev/aborted_clips/` (partial and occluded mp4s), `dev/flag_attempts/` (display-refusal and unseeded runs),
  `baseline/reel/` (first reel script, superseded by `baseline/reel_v2/`), `dev/iter*`, `dev/m01`,
  `dev/match_try1` (development strips), `tests/__pycache__/` (created by a scratch import), and the copied
  `match.py` constant `PS1_MATCH` (unused after repair 2).
- L40 grep of my tool copies for `artifacts/ps3`: no hits; `match.py:16` reads `artifacts/ps1/final/trace.json`
  (read only, unused).

## Observations for the lead (outside this order)
- The rig's authored arms and toes face -x while its knees, torso lean, run and visor face +x: in PS3 and here
  the jab and hook extend behind the visor, and every authored elbow bends the forearm backward. W5 locks the
  attack arms to the rig; W1's elbow check uses the rig's own sign (registered in ITERATIONS.md section 0).
- `test_characters.py::test_headless_match` (headless engine FPS > 50,000) fails under load 37 (37,976-47,647
  FPS) and touches none of the changed files.
