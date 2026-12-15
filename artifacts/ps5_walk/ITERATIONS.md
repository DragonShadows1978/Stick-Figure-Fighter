# PS5_G iterations

## 0. Harness and readings, registered before the baseline (2026-12-14)

Harness: `artifacts/ps5_walk/tools/` (copies of PS3 `stagekit.py` and `match.py`, roots moved to
`artifacts/ps5_walk`; new `gaitkit.py`). The same tools read baseline and final.

Readings, fixed before the first run:
- Drawn joints: the points `FighterArt.draw` passes to `Figure` (the strokes on screen), minus the camera shake
  offset, per fighter per present. Afterimage draws are skipped.
- Ground line: `foot_line(f, stage)` on grounded ticks (the supporting platform top). No contacts on airborne ticks.
- Foot touches the ground: `max(ankle.y, toe.y) + SOLE` within 0.5 px of the ground line (SOLE = 5 px, the boot
  radius `FighterArt` paints). A contact is a maximal run of consecutive touching ticks of one foot.
- Foot world position: the drawn ankle. Drift of a contact: max Euclidean distance of the ankle from its first
  frame in the contact. W2 bar: every contact <= 1 px.
- Planted share: over consecutive grounded tick pairs (same match, step <= 60 px; larger steps are respawn
  teleports, counted and excluded), pelvis x distance; a step counts as planted when one contact holds on both
  ticks. Unplanted travel is reported by state.
- W1: signed bend at each knee (hip-knee-ankle) and elbow (shoulder-elbow-wrist), turn of the second segment
  against the first, times the sign of the drawn facing. Natural = >= 0 (the rig's flexion sign: every authored
  elbow is >= 0 and every authored knee but one kick key, -5 deg, is >= 0). Violation = < 0.
- W5: attack ticks (ATTACKING, SPECIAL) with blend 0: drawn upper joints (shoulderMid, neckEnd, headCenter,
  shoulders, elbows, wrists) minus the drawn pelvis, x divided by SCALE*facing and y by SCALE, against
  `pose_at(move, clock_phase)` from the game's clock; max error <= 0.01 rig units.
- Natural family (L15): contacts inside WALKING/RUNNING ticks on the seeded match (all frames, and the unblended
  frames, where PS3 M5 ties the stride).
- W3: steady segments (>= 16 grounded WALKING/RUNNING ticks on the match; scripted segments in the reel).
  Bob = median per-step peak-to-peak pelvis y between touchdowns; stance knee range = median (max-min) knee
  flexion within a contact; arm-leg phase = cross-spectrum phase of same-side wrist-shoulder x against
  ankle-hip x at the leg's dominant frequency (180 = counter-swing); lean = torso angle from vertical toward
  the facing side, regressed on pelvis acceleration (non-attack grounded ticks).

Harness repair 1 (before any gate reading): `record_match` asserted the PS1 action hash; PS4 changed the
physics, so this branch's seeded match has actions sha256 `c882c0dc...` (PS1 `c13d277d...`). The baseline run had
already written all 3600 presents and 7200 rows before the assert; the assert now binds final runs to the
baseline's hash instead. No gate line changed.

Harness repair 2 (before any W6 reading): `match.py pace` asserted the PS1 action hash (same PS4 cause as
repair 1); it now binds to the baseline match's hash, takes the launch options (for the pose-source flag) and
records `os.getloadavg()` before and after the run. Bars and timing code unchanged.

Harness repair 3 (before any gate reading of the new gait; W4 baseline re-read after it): the W4 start test
measured the lean change toward the facing side times facing times direction, which double-counts the sign
when a start begins mid-turn. It now measures the world lean (toward +x) times the travel direction. The
baseline reel readings were re-run with the repaired tool (`baseline/reel_v2/reel_readings.json`).

Harness repair 4 (before any gate reading of the new gait): contacts and travel steps now break where the game
frame counter goes back (a rematch builds new fighters at the spawn points; PS3 rematch semantics). Before the
repair, the three rematch ticks of the seeded match read as single-frame "drifts" (25.6, 149.1, 106.0 px in the
development reading). Baseline readings re-run with the repaired tool (`baseline/readings.json`; the pre-repair
file is kept as `baseline/readings_pre_repair4.json`).

## Baseline (current default renderer, PS3 Animator), before any renderer edit
- Seeded match (`baseline/readings.json`, after repair 4): W2 max drift 162.04 px (RUSH) / 121.79 px (ZONE);
  238/250 and 193/200 contacts over 1 px; planted share 0.991 / 0.998 (the lowest foot always touches, so the
  share is high while every foot skates). Baseline misses W2: the diagnosis holds, no STOP.
- Natural family (L15): PS3 WALKING/RUNNING contacts drift 6.82 px (RUSH) / 4.53 px (ZONE) over all their
  frames; 0.0 px over their unblended frames, where M5 ties the stride to distance. The STOP condition names
  "the frames where M5 ties the stride"; those read 0.0 px, so no STOP. Both numbers are reported.
- W1 64 + 62 knee violations (the rig's kick key, -4.05 deg); W5 0 over 0.01 (max 6.4e-13).
- Reel (`baseline/reel_v2`): W4 starts 0/5, stops 3-4/5, turns 0/5 per character; W3 table in REPORT.md.
- W6 control (`w6_pacing/baseline_control`, load average 57): p50 16.76 ms, p99 56.18 ms, 143 over 33.3 ms: RED
  under load.

## 1. First gait (fighter_gait.py), development harness `tools/look.py` (reel, headless) and `tools/devmatch.py`
- Changed: new pose source `Gait` layered on PS3's `Animator` (upper body, blends, facing, tint, shake from the
  Animator; legs from planted-foot stepping and two-bone IK; toes point the way the fighter faces).
- L43 probe, first working gait, reel walk and run segments: planted-foot drift 0.0 px on all contacts (RUSH,
  GRAB), so the 1 px bar sits above the new gait's own natural family.
- Look (iter01-05 strips): stride too short and shuffly at first (24 px steps, 4 frames of double support);
  arms read stiff with the rig's positive elbow (forearm hangs back). Next: longer stride, near-straight
  walking elbows, explicit pendulum bob.
## 2. Stride, bob, arms, stops, turns (iter05-13)
- Stride 18 + 7*speed px (max 50); pendulum bob (5 px virtual-leg term) plus a stance give; arm swing driven
  by the same-side foot (counter-phase); a closing step when the body decelerates below 1.1 px/tick; the pivot
  foot is held through a turn; reversals land the swing early; the drawn body follows the game x with bounded
  acceleration (1.2 px/tick^2, max 9 px lag, snaps on knockback) so starts, stops and reversals have momentum.
- Readings (dev reel): W4 all pass (5/5/5 per character); reel drift 0.0 px.
## 3. Attacks on the seeded match (devmatch m01..)
- First match reading: planted share 0.922 / 0.952; hops in forward tilts: the swing (8 ticks) outlasted the
  stance foot's reach. Fix: swing span capped by the stance foot's remaining reach (32 px), trailing foot
  leaves earlier at speed, homes move from the authored stance toward the hips with speed, start hold only in
  locomotion. Kick leg: authored ankle blended in over 4 ticks with clearance (it touched the ground while
  moving: 4-8 px drifts), knee by IK (fixes negative kick knees).
- Readings: W1 0, drift 0.0, planted share 0.985 (RUSH) / 0.990 (ZONE); residual in kicks (87 / 54 px).
## 4. Look pass on the full product (iter15-20, match stills, run, forward tilt, stop, landing)
- Seen: the run's far arm swung straight back too far (48 deg); attack steps lifted the knee to hip height (a
  march); arm-leg phase 143-164 deg (arms lagged a frame because they read the previous tick's feet); bob 1.6-3
  px. Changed: arm swing max 36 deg, 8 deg per px/tick; attack steps lift 0.55 of a walking step; lift 4 + 1.1
  per px/tick (max 11); arms now solved after the legs from the same tick's feet; pendulum term 8 px, stance
  give 4% of leg, pelvis height follows at 0.8 per tick.
- Readings (dev): arm-leg phase 174-177 deg; bob 2.5-3.6 px at walk; match drift 0.0 px, planted share 0.985 /
  0.990; reel W4 all pass.
- A first gate pass (`dev/final_stale_before_iter4`, `dev/flags_r6_stale_before_iter4`) was taken before this
  pass; it is superseded. Final readings are re-run from scratch on this code.
- Slips: the shared Xvfb :2 refuses about 1 in 4 connections that follow a close under this load (51 of 200 in
  a probe); the harness's `display()` now retries XOpenDisplay (`stagekit.Patient`, 50 x 0.1 s). The flag
  check also reseeds numpy before each CLI run (the screen shake draws from `np.random`; without the reseed the
  second run differed from the baseline in 3 of 600 presents), and the clip tool keeps one numpy state per game.
  The first clip run was stopped when the code changed; its partial files are in `dev/aborted_clips/`.

## 5. Final readings on the iteration-4 code (sources sha256 in REPORT.md)
- Seeded match on :2 (`final/`): W1 0/14400 + 0/14400; W2 drift 0.0 px on 243 + 199 contacts, planted share
  0.9851 (RUSH) / 0.9903 (ZONE); unplanted travel 109.2 px ATTACKING + 5.5 IDLE (RUSH), 53.6 + 1.2 (ZONE), mostly
  hops on the stance foot during traveling kicks; W5 2783 + 2907 attack frames, max 6.4e-13 rig units.
- Reel on :2 (`final/reel`): W4 starts 20/20, stops 20/20, turns 20/20; reel drift 0.0 px.
- FLAGS (`flags/`): CLI default = Gait, 600/600 presents equal to `final/match.json`; `--ps3-animator` = PS3
  Animator, 600/600 equal to the baseline match; `--sprites` and `--procedural` select their painters.
- Clips: Current side equal to the baseline presents 3600/3600 (match) and 2624/2624 (reel); Proposed side
  equal to the final presents 3600/3600 and 2624/2624.
- W6 at load ~37: control p99 55.99 ms (154 over 33.3), proposed p99 59.00 ms (194 over): both miss, so
  "loaded, deferred".
- Look, last pass: weight now reads (pelvis dips 2.5-4 px at double support, knees give, arms counter-swing at
  ~175 deg, the body takes 3-4 frames to reach walking speed and leans into it). Known weak spots for David's
  eye: arms stay near straight (the rig's own elbow sign bends the forearm backward for a figure walking
  forward, so I kept walking elbows at 3-20 deg); the run is a fast low jog with no flight phase; in attacks the
  hips keep the rig's 3/4-view spread, so attack steps are wide; the rig's punches point behind the visor
  (authored that way; W5 locks it).
