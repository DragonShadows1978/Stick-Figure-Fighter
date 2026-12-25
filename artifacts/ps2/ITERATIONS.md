# PS2 implementation ledger

Paths below are relative to artifacts/ps2 unless specified. Codex PS2, 2026-12-14 UTC.

## 01 | Preflight and registration

Read the house mirror, orders/PS2_PROCGEN_FIDELITY.md and docs/PLAN_PS2_PROCGEN_FIDELITY.md. The supplied SHA-256 matches. Mechanism inspection covered the two JS sources, app.jsx i/7 exports, SpriteSystem._phase, Pose.tween and draw, main match and presentation, the renderer, game engine, tests, PS1 example tools and the lead receipts. No mismatch. The 44 pairs are 11 tracks in four palettes. KO is R1-only. PS1 blends vectors from two of eight rounded SVGs. Landing can also blend to idle. The rig eases sparse angle keys first. Measure that difference before any product edit.

xdpyinfo -display :2 failed. Probe XOpenDisplay directly and use rule 3 offscreen if needed. Registered in REGISTRATION.md before suite or measurement. Next take the untouched environment, inputs and suite receipts, then implement the new PS2 tools. No repairs.

Prior art. SFF (checkout 2026) Full_Assets/rig.js, animations.js, app.jsx and SpriteSystem supply the joint order, key times, sparse interpolation and game clock. PS1's receipts define the match and trace fields. NIST FIPS 180-4 (2015) SHA-256 for identities. Unverified — lead to check "FIPS 180-4 secure hash standard". PS2 adds the per-draw comparison and the two order-specified replays. No prior art known to me for this exact integration.

## 02 | Untouched suite and census

timeout 20s sha256sum -c artifacts/ps2/lead/inputs_src.sha256 verified all 119 files (baseline/inputs.log). baseline/sources.sha256 binds pre-edit sources. baseline/environment.log records XOpenDisplay(:2) False, Python 3.12.3, NumPy 2.4.2, Node v24.21.0, missing vision_tool and 49 ZIP checkpoints with a common metadata digest. The five strike durations range from 14 to 55 ticks across characters. Use the real totals.

DISPLAY=:2 timeout 180s python3 -m pytest -q -p no:cacheprovider tests test_characters.py test_effects_comprehensive.py test_visual_effects.py returned 1, 71 passed, 9 failed, 46 warnings. All nine RuntimeError: Cannot open display: :99. See baseline/tests.log, baseline/collected.log (80 names with --collect-only). Leave their sources as supplied. Changing the display alone cannot provide the missing capture dependency or a reachable X server. No alternative display selected. Next implement offscreen transport and seeded driver.

Prior art. MIT X11 (1987) XPutImage, XCopyArea, XSync, XGetImage and Cairo (Worth & Packard 2005) image surfaces. PS2 binds the existing game's CPU raster to separate back and front arrays only when XOpenDisplay fails. SFF policy.py, evaluate.py and PS1 match settings (2026), PyTorch (Paszke et al. 2019) ZIP tensor format and NumPy (Harris et al. 2020) arrays for CPU inference. PS2 reads the eight observed tensors and compares ordered records. Hyndman & Fan (1996) type 7 percentiles and NIST (2015) SHA-256 applied per order. Unverified — lead to check "Xlib XSync XPutImage XGetImage", "Cairo image surface PNG", "PyTorch ZIP serialization state_dict", "NumPy Harris array programming", "Hyndman Fan type 7 quantiles", "FIPS 180-4".

## 03 | Match harness before first readings

Built tools/runtime.py and tools/match.py with the methods of entry 02. Engine loop, all visual layers, effects and flags stay in production code. BASE tests were the only suite run so far. During initial static review used a tuple for the XImage handle to support the existing boolean check, and list coordinates for JSON comparison. Count this conservatively as pre-reading repair 1/5. No readings or thresholds changed. Next run all 49 checkpoints and record trace and pacing.

## 04 | Untouched checkpoints, trace and D3

timeout 90s python3 artifacts/ps2/tools/match.py checkpoints artifacts/ps2/baseline loaded and played 49/49, 5880 steps. Same invocation with trace recorded all 3600 ordered digests and rows (baseline/trace.json and trace.jsonl). SHA-256 89f6fd9cd85cc8c86d3b206687ff2db17c822e80cb39f0fc767ff5672f454fdb, matching the earlier PS1 result. Actions c13d277d0e03c2dc843dd70c3f83aa318951ee929430bdcc0084d057152dcb1e. No rematch.

timeout 180s python3 artifacts/ps2/tools/match.py pace artifacts/ps2/baseline measured D3 offscreen PASS, 3600 intervals, 16.663667 ms p50, 16.89257475 ms p99, 0/3600 over 33.3 ms, same actions. See baseline/pacing.log, pacing.json and presents.json. Audio library is unavailable in this environment. No audio change. Next L104 replay and capture the delivered PS1 draw inputs for the Node R1 reference and R2 calibration. Prior art as in entries 01–02.

## 05 | Pacing replay and draw observer

timeout 20s python3 artifacts/ps2/tools/match.py replay artifacts/ps2/baseline altered 37 in-limit intervals. Read-back of baseline/replay37.json gave D3 replay37 RED, p99 34.0 ms and 37/3600 over 33.3 ms, share 0.010277777777777778. Clock unchanged. Baseline trace includes both facings, both ground and air strikes, hit freeze at ticks 547–548 and 1065–1066. Added tools/capture.py for full primary draw inputs, match frames, and counter-driven, dual-facing pair passes (engine-stepped jump to contact). Next acquire the paired BASE scene and match draws, then run the R1 reference and R2 stop check.

Prior art. SFF Full_Assets/rig.js and PS1 Pose.draw (2026) supply bone order. SpriteSystem and game_engine (2026) supply clocks and gravity. PS2 taps actual calls, tracks both facings and records the pre-reflection points. No prior art known to me for this exact read-back. FFmpeg (Bellard et al. 2000) raw video and H.264 (ITU-T 2003) for the D4 pipe. PS2 feeds the front raster at 60 Hz. Unverified — lead to check "FFmpeg rawvideo x264 BT.709". L104 comes from the PS2 order.

## 06 | PS1 capture and reference protocol

timeout 180s python3 artifacts/ps2/tools/capture.py pairs artifacts/ps2/baseline recorded 2094 full-size PNGs and 4016 active body draws (44 pairs × two facings, full timer ranges). timeout 200s python3 artifacts/ps2/tools/capture.py match artifacts/ps2/baseline recorded 3600 presents, 7200 primary body inputs, the same action SHA and 18 named points each. See baseline/{pairs,match}.log and .json, pair_draws.jsonl and draws.jsonl. Built tools/reference.js and tools/gates.py to evaluate JS over the 864 requested times and additional actual phases, then compare the primary draw coordinates and replay the specified mutants. The calibrated reference before the port exists is the Node result. Next run the untouched R1 diagnostic and R2 STOP check.

Prior art. SFF Full_Assets/app.jsx and rig.js (2026) export times and pose solver. Euclid (c. 300 BCE) planar distances. Mutation testing from DeMillo, Lipton & Sayward (1978), PS2 order L41 (2026) supplies the defects. PS2 compares joint and transition arrays while retaining individual samples and frames. Unverified — lead to check "Euclid Elements I.47", "Hints on test data selection 1978".

## 07 | BASE R1 and L16 calibration

timeout 90s python3 artifacts/ps2/tools/gates.py r1 artifacts/ps2/baseline returned 1. Node v24.21.0 ran both actual JS files. BASE has no rig port. Diagnostic PS1 interpolation RED, 108/864 within 0.01, maximum 68.02701496517625 rig units (KO). 851 extra match and pair phases solved. timeout 60s python3 artifacts/ps2/tools/gates.py r2 artifacts/ps2/baseline returned 1. R2 RED, 2425/7200 within, 0 held while moving, 0/44 via rig. P1 1327/3600, worst 59.980185880891526. P2 1098/3600, worst 62.781086448597925. See baseline/r1_parity.json, r1_node.json, r2_fresh.json, r1.log and r2.log. Calibration requires this miss. The smooth bone tween already scores zero repeats, so continuity alone cannot establish fidelity. timeout 20s sha256sum --quiet -c checked both baseline/sources.sha256 and lead/inputs_src.sha256 after acquisition. No stop. Next bind the sheet and reel assembly to matched raw captures and port the original angles. Prior art as in 06.

## 08 | Evidence boundary and implementation start

Added tools/review.py. Sheets use eight phase columns nearest 0, .16, .30, .43, .55, .66, .82, 1 with the terminal tick at 1. R1 and R2 cover the full registered grids and every delivered match frame independently of this review selection. The move reel shows PS1 above PS2. Each character uses its own integer clock and waits in the end pose for the longest in that chapter. Quarter speed repeats each source display four times at 60 fps. Wrote baseline/harness.sha256 for all six tools. Next create fighter_rig.py, check against the existing Node receipt, then connect the painter. This is the first production change.

Prior art. Full_Assets/app.jsx (SFF 2026) SpriteLibrary, Worth & Packard (2005) Cairo and FFmpeg (Bellard et al. 2000) for frame layouts, PNGs and video. PS2 pairs the two actual display paths by phase, direction and integer time. No prior art known to me for these exact layouts. Unverified — lead to check "Cairo image surface PNG", "FFmpeg rawvideo framerate". The Python port follows SFF Full_Assets/rig.js and animations.js (2026) for all transforms, sparse keys, wrap, clamp, ease and proportions. PS2 reads the known literal as data and represents local points with complex coordinates as in PS1.
