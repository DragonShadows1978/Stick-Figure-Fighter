// ============================================================
// ANIMATION KEYFRAMES
// ============================================================
// Each move is an array of {t, pose} keyframes where t in [0,1].
// Pose deltas from DEFAULT_POSE — unspecified joints stay at default.
// Loopable moves set loop:true; one-shots set loop:false.
// ============================================================

const MOVES = {
  // -------------------- IDLE --------------------
  // Subtle breathing + weight shift
  idle: {
    loop: true,
    duration: 2400,
    track: [
      { t: 0.00, pose: { torso_tilt: 1, neck_len: 1.00, squash: 1.00,
        l_shoulder: 8, l_elbow: 12, r_shoulder: -8, r_elbow: 12,
        l_hip: 3, l_knee: 2, r_hip: -3, r_knee: 2 } },
      { t: 0.50, pose: { torso_tilt: -1, neck_len: 1.02, squash: 0.99,
        l_shoulder: 10, l_elbow: 14, r_shoulder: -10, r_elbow: 14,
        l_hip: 3, l_knee: 3, r_hip: -3, r_knee: 3 } },
      { t: 1.00, pose: { torso_tilt: 1, neck_len: 1.00, squash: 1.00,
        l_shoulder: 8, l_elbow: 12, r_shoulder: -8, r_elbow: 12,
        l_hip: 3, l_knee: 2, r_hip: -3, r_knee: 2 } },
    ],
  },

  // -------------------- FIGHTING STANCE --------------------
  stance: {
    loop: true,
    duration: 1800,
    track: [
      { t: 0.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15,
        r_hip: 14, r_knee: 18, squash: 0.97 } },
      { t: 0.50, pose: { torso_tilt: 7, l_shoulder: 55, l_elbow: 100,
        r_shoulder: 32, r_elbow: 115, l_hip: -8, l_knee: 18,
        r_hip: 14, r_knee: 22, squash: 0.95 } },
      { t: 1.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15,
        r_hip: 14, r_knee: 18, squash: 0.97 } },
    ],
  },

  // -------------------- RUN --------------------
  run: {
    loop: true,
    duration: 600,
    track: [
      { t: 0.00, pose: { torso_tilt: 14, neck_len: 0.9,
        l_shoulder: -40, l_elbow: 80, r_shoulder: 40, r_elbow: 90,
        l_hip: 45, l_knee: 10, r_hip: -30, r_knee: 80,
        squash: 0.96 } },
      { t: 0.25, pose: { torso_tilt: 12,
        l_shoulder: -10, l_elbow: 60, r_shoulder: 10, r_elbow: 60,
        l_hip: 20, l_knee: 40, r_hip: -5, r_knee: 30,
        squash: 1.02 } },
      { t: 0.50, pose: { torso_tilt: 14,
        l_shoulder: 40, l_elbow: 90, r_shoulder: -40, r_elbow: 80,
        l_hip: -30, l_knee: 80, r_hip: 45, r_knee: 10,
        squash: 0.96 } },
      { t: 0.75, pose: { torso_tilt: 12,
        l_shoulder: 10, l_elbow: 60, r_shoulder: -10, r_elbow: 60,
        l_hip: -5, l_knee: 30, r_hip: 20, r_knee: 40,
        squash: 1.02 } },
      { t: 1.00, pose: { torso_tilt: 14,
        l_shoulder: -40, l_elbow: 80, r_shoulder: 40, r_elbow: 90,
        l_hip: 45, l_knee: 10, r_hip: -30, r_knee: 80,
        squash: 0.96 } },
    ],
  },

  // -------------------- JUMP --------------------
  jump: {
    loop: false,
    duration: 900,
    track: [
      { t: 0.00, pose: { torso_tilt: 20, l_hip: -20, l_knee: 70,
        r_hip: -20, r_knee: 70, l_shoulder: -30, l_elbow: 30,
        r_shoulder: -30, r_elbow: 30, squash: 0.75 } },
      { t: 0.30, pose: { torso_tilt: 5, l_hip: -10, l_knee: 10,
        r_hip: -10, r_knee: 10, l_shoulder: -60, l_elbow: 20,
        r_shoulder: -60, r_elbow: 20, squash: 1.08 } },
      { t: 0.55, pose: { torso_tilt: -2, l_hip: -25, l_knee: 40,
        r_hip: 25, r_knee: 40, l_shoulder: -80, l_elbow: 40,
        r_shoulder: 80, r_elbow: 40, squash: 1.05 } },
      { t: 0.85, pose: { torso_tilt: 10, l_hip: -15, l_knee: 45,
        r_hip: -15, r_knee: 45, l_shoulder: -20, l_elbow: 20,
        r_shoulder: -20, r_elbow: 20, squash: 1.00 } },
      { t: 1.00, pose: { torso_tilt: 15, l_hip: -18, l_knee: 55,
        r_hip: -18, r_knee: 55, l_shoulder: -15, l_elbow: 15,
        r_shoulder: -15, r_elbow: 15, squash: 0.92 } },
    ],
  },

  // -------------------- JAB (quick front-hand punch) --------------------
  jab: {
    loop: false,
    duration: 380,
    track: [
      { t: 0.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 18 } },
      { t: 0.30, pose: { torso_tilt: 8, l_shoulder: 70, l_elbow: 130,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 18 } },
      { t: 0.55, pose: { torso_tilt: 14, l_shoulder: 95, l_elbow: 5,
        r_shoulder: 25, r_elbow: 115, l_hip: -10, l_knee: 12, r_hip: 16, r_knee: 22 } },
      { t: 0.80, pose: { torso_tilt: 10, l_shoulder: 75, l_elbow: 60,
        r_shoulder: 28, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 20 } },
      { t: 1.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 18 } },
    ],
  },

  // -------------------- HOOK (heavy swinging hook) --------------------
  hook: {
    loop: false,
    duration: 620,
    track: [
      { t: 0.00, pose: { torso_tilt: 4, l_shoulder: 45, l_elbow: 95,
        r_shoulder: -50, r_elbow: 130, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 20 } },
      { t: 0.25, pose: { torso_tilt: -8, l_shoulder: 40, l_elbow: 100,
        r_shoulder: -95, r_elbow: 120, l_hip: -6, l_knee: 14, r_hip: 16, r_knee: 30 } },
      { t: 0.55, pose: { torso_tilt: 18, l_shoulder: 40, l_elbow: 100,
        r_shoulder: 80, r_elbow: 30, l_hip: -12, l_knee: 10, r_hip: 18, r_knee: 25 } },
      { t: 0.80, pose: { torso_tilt: 12, l_shoulder: 45, l_elbow: 95,
        r_shoulder: 20, r_elbow: 90, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 20 } },
      { t: 1.00, pose: { torso_tilt: 4, l_shoulder: 45, l_elbow: 95,
        r_shoulder: -50, r_elbow: 130, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 20 } },
    ],
  },

  // -------------------- UPPERCUT --------------------
  uppercut: {
    loop: false,
    duration: 560,
    track: [
      { t: 0.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 40, r_elbow: 120, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 20 } },
      { t: 0.30, pose: { torso_tilt: 22, l_shoulder: 55, l_elbow: 100,
        r_shoulder: 80, r_elbow: 140, l_hip: -12, l_knee: 45, r_hip: 10, r_knee: 50, squash: 0.88 } },
      { t: 0.60, pose: { torso_tilt: -8, l_shoulder: 50, l_elbow: 95,
        r_shoulder: -160, r_elbow: 15, l_hip: -10, l_knee: 10, r_hip: 10, r_knee: 10, squash: 1.06 } },
      { t: 0.85, pose: { torso_tilt: 0, l_shoulder: 50, l_elbow: 95,
        r_shoulder: -80, r_elbow: 60, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 20 } },
      { t: 1.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 40, r_elbow: 120, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 20 } },
    ],
  },

  // -------------------- KICK (front kick) --------------------
  kick: {
    loop: false,
    duration: 680,
    track: [
      { t: 0.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 18 } },
      { t: 0.25, pose: { torso_tilt: -10, l_shoulder: 20, l_elbow: 80,
        r_shoulder: 0, r_elbow: 90, l_hip: -5, l_knee: 12, r_hip: -40, r_knee: 110 } },
      { t: 0.55, pose: { torso_tilt: -18, l_shoulder: 10, l_elbow: 70,
        r_shoulder: -10, r_elbow: 80, l_hip: -10, l_knee: 5, r_hip: -85, r_knee: -5, r_foot: 15 } },
      { t: 0.80, pose: { torso_tilt: -8, l_shoulder: 20, l_elbow: 85,
        r_shoulder: 10, r_elbow: 95, l_hip: -8, l_knee: 10, r_hip: -30, r_knee: 60 } },
      { t: 1.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 18 } },
    ],
  },

  // -------------------- ROUNDHOUSE --------------------
  roundhouse: {
    loop: false,
    duration: 760,
    track: [
      { t: 0.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 18 } },
      { t: 0.25, pose: { torso_tilt: -12, l_shoulder: 70, l_elbow: 80,
        r_shoulder: -60, r_elbow: 70, l_hip: 5, l_knee: 10, r_hip: -20, r_knee: 100 } },
      { t: 0.55, pose: { torso_tilt: -22, l_shoulder: 110, l_elbow: 60,
        r_shoulder: -110, r_elbow: 60, l_hip: 10, l_knee: 5, r_hip: -100, r_knee: 30 } },
      { t: 0.80, pose: { torso_tilt: -5, l_shoulder: 60, l_elbow: 90,
        r_shoulder: -30, r_elbow: 90, l_hip: -5, l_knee: 10, r_hip: -30, r_knee: 70 } },
      { t: 1.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 18 } },
    ],
  },

  // -------------------- BLOCK --------------------
  block: {
    loop: false,
    duration: 500,
    track: [
      { t: 0.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 18 } },
      { t: 0.30, pose: { torso_tilt: 10, l_shoulder: 95, l_elbow: 130,
        r_shoulder: 85, r_elbow: 130, l_hip: -10, l_knee: 25, r_hip: 16, r_knee: 28, squash: 0.95 } },
      { t: 0.70, pose: { torso_tilt: 10, l_shoulder: 95, l_elbow: 130,
        r_shoulder: 85, r_elbow: 130, l_hip: -10, l_knee: 25, r_hip: 16, r_knee: 28, squash: 0.95 } },
      { t: 1.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 18 } },
    ],
  },

  // -------------------- HIT REACT --------------------
  hit: {
    loop: false,
    duration: 520,
    track: [
      { t: 0.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 18 } },
      { t: 0.20, pose: { torso_tilt: -20, head_tilt: 25, l_shoulder: -30, l_elbow: 40,
        r_shoulder: -40, r_elbow: 40, l_hip: -10, l_knee: 30, r_hip: 20, r_knee: 35 } },
      { t: 0.50, pose: { torso_tilt: -30, head_tilt: 30, l_shoulder: -50, l_elbow: 60,
        r_shoulder: -60, r_elbow: 60, l_hip: -15, l_knee: 40, r_hip: 25, r_knee: 45 } },
      { t: 0.80, pose: { torso_tilt: -10, head_tilt: 10, l_shoulder: 20, l_elbow: 80,
        r_shoulder: 10, r_elbow: 90, l_hip: -10, l_knee: 20, r_hip: 18, r_knee: 25 } },
      { t: 1.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 18 } },
    ],
  },

  // -------------------- KNOCKOUT --------------------
  ko: {
    loop: false,
    duration: 1000,
    track: [
      { t: 0.00, pose: { torso_tilt: 6, l_shoulder: 50, l_elbow: 95,
        r_shoulder: 30, r_elbow: 110, l_hip: -8, l_knee: 15, r_hip: 14, r_knee: 18 } },
      { t: 0.20, pose: { torso_tilt: -35, head_tilt: 40, l_shoulder: -80, l_elbow: 30,
        r_shoulder: -90, r_elbow: 40, l_hip: -5, l_knee: 5, r_hip: 10, r_knee: 10, squash: 1.05 } },
      { t: 0.55, pose: { torso_tilt: -55, head_tilt: 60, l_shoulder: -120, l_elbow: 20,
        r_shoulder: -130, r_elbow: 30, l_hip: 0, l_knee: 25, r_hip: 5, r_knee: 30, squash: 1.08 } },
      { t: 0.85, pose: { torso_tilt: -78, head_tilt: 80, l_shoulder: -140, l_elbow: 15,
        r_shoulder: -150, r_elbow: 20, l_hip: 5, l_knee: 60, r_hip: 10, r_knee: 60, squash: 0.9 } },
      { t: 1.00, pose: { torso_tilt: -82, head_tilt: 85, l_shoulder: -140, l_elbow: 15,
        r_shoulder: -150, r_elbow: 20, l_hip: 8, l_knee: 75, r_hip: 12, r_knee: 75, squash: 0.88 } },
    ],
  },
};

window.StickMoves = MOVES;
