// ============================================================
// STICK FIGURE RIG
// ============================================================
// Forward-kinematic skeleton: each joint has an angle in degrees,
// bones connect parent->child and inherit rotation. All visuals
// are SVG — colors/weights are driven by CSS vars so the figure
// can be re-skinned from outside (Claude Code friendly).
// ============================================================

// Canonical proportions (in abstract units; scaled by `scale`).
// Roughly 8-head tall, slightly heroic proportions.
const PROP = {
  head_r: 14,
  neck: 10,
  torso: 48,           // shoulders -> pelvis
  shoulder_w: 28,      // shoulder half-width
  pelvis_w: 20,        // pelvis half-width
  upper_arm: 32,
  forearm: 30,
  hand: 6,
  thigh: 38,
  shin: 36,
  foot: 12,
};

// Default (A-pose) joint angles in degrees. Angles are measured
// from the parent bone's direction; 0 == extend parent direction.
// We use world-oriented angles for top-level bones (torso, head)
// and relative angles for limbs.
const DEFAULT_POSE = {
  // Root position & facing
  x: 0, y: 0, facing: 1,        // facing: 1 right, -1 left

  // Spine
  torso_tilt: 0,                 // degrees from vertical
  head_tilt: 0,                  // relative to torso
  neck_len: 1.0,                 // multiplier

  // Arms (shoulder -> elbow -> wrist)
  // Angle is relative to torso "down" direction (so 0 = arm hanging).
  l_shoulder: 8,   l_elbow: 10,
  r_shoulder: -8,  r_elbow: 10,

  // Legs (hip -> knee -> ankle)
  l_hip: 4,   l_knee: 0,   l_foot: 0,
  r_hip: -4,  r_knee: 0,   r_foot: 0,

  // Squash/stretch
  squash: 1.0,                    // y-scale of whole body
};

// ------------------------------------------------------------
// Pose -> Point solver
// Returns a dict of named 2D points we can draw lines between.
// ------------------------------------------------------------
function solvePose(pose) {
  const p = { ...DEFAULT_POSE, ...pose };
  const f = p.facing;
  const sq = p.squash;
  const rad = d => (d * Math.PI) / 180;

  // Root = pelvis center
  const pelvis = { x: p.x, y: p.y };

  // Torso goes up from pelvis at `torso_tilt` (negative tilt leans forward for facing=1)
  const torsoAngle = rad(-90 + p.torso_tilt * f);
  const shoulderMid = {
    x: pelvis.x + Math.cos(torsoAngle) * PROP.torso * sq,
    y: pelvis.y + Math.sin(torsoAngle) * PROP.torso * sq,
  };

  // Shoulder line is perpendicular to torso
  const perp = torsoAngle + Math.PI / 2;
  const lShoulder = {
    x: shoulderMid.x + Math.cos(perp) * PROP.shoulder_w * -f,
    y: shoulderMid.y + Math.sin(perp) * PROP.shoulder_w * -f,
  };
  const rShoulder = {
    x: shoulderMid.x + Math.cos(perp) * PROP.shoulder_w * f,
    y: shoulderMid.y + Math.sin(perp) * PROP.shoulder_w * f,
  };

  // Hips
  const lHip = {
    x: pelvis.x + Math.cos(perp) * PROP.pelvis_w * -f,
    y: pelvis.y + Math.sin(perp) * PROP.pelvis_w * -f,
  };
  const rHip = {
    x: pelvis.x + Math.cos(perp) * PROP.pelvis_w * f,
    y: pelvis.y + Math.sin(perp) * PROP.pelvis_w * f,
  };

  // Neck + head
  const neckEnd = {
    x: shoulderMid.x + Math.cos(torsoAngle) * PROP.neck * p.neck_len,
    y: shoulderMid.y + Math.sin(torsoAngle) * PROP.neck * p.neck_len,
  };
  const headAngle = torsoAngle + rad(p.head_tilt * f);
  const headCenter = {
    x: neckEnd.x + Math.cos(headAngle) * PROP.head_r,
    y: neckEnd.y + Math.sin(headAngle) * PROP.head_r,
  };

  // Arm solver: shoulder angle is relative to torso-down (= torsoAngle + 180)
  const armRoot = torsoAngle + Math.PI;
  function solveArm(shoulder, shoulderAng, elbowAng) {
    const sa = armRoot + rad(shoulderAng * f);
    const elbow = {
      x: shoulder.x + Math.cos(sa) * PROP.upper_arm,
      y: shoulder.y + Math.sin(sa) * PROP.upper_arm,
    };
    const ea = sa + rad(elbowAng * f);
    const wrist = {
      x: elbow.x + Math.cos(ea) * PROP.forearm,
      y: elbow.y + Math.sin(ea) * PROP.forearm,
    };
    return { elbow, wrist };
  }

  const lArm = solveArm(lShoulder, p.l_shoulder, p.l_elbow);
  const rArm = solveArm(rShoulder, p.r_shoulder, p.r_elbow);

  // Leg solver: hip angle is relative to "down" (= pelvis -> ground)
  const legRoot = Math.PI / 2; // straight down in SVG y-down coords
  function solveLeg(hip, hipAng, kneeAng, footAng) {
    const ha = legRoot + rad(hipAng * f);
    const knee = {
      x: hip.x + Math.cos(ha) * PROP.thigh,
      y: hip.y + Math.sin(ha) * PROP.thigh,
    };
    const ka = ha + rad(kneeAng * f);
    const ankle = {
      x: knee.x + Math.cos(ka) * PROP.shin,
      y: knee.y + Math.sin(ka) * PROP.shin,
    };
    const fa = ka + rad((90 + footAng) * f);
    const toe = {
      x: ankle.x + Math.cos(fa) * PROP.foot * f,
      y: ankle.y + Math.sin(fa) * PROP.foot,
    };
    return { knee, ankle, toe };
  }

  const lLeg = solveLeg(lHip, p.l_hip, p.l_knee, p.l_foot);
  const rLeg = solveLeg(rHip, p.r_hip, p.r_knee, p.r_foot);

  return {
    pelvis, shoulderMid, lShoulder, rShoulder, lHip, rHip,
    neckEnd, headCenter, headR: PROP.head_r,
    lElbow: lArm.elbow, lWrist: lArm.wrist,
    rElbow: rArm.elbow, rWrist: rArm.wrist,
    lKnee: lLeg.knee, lAnkle: lLeg.ankle, lToe: lLeg.toe,
    rKnee: rLeg.knee, rAnkle: rLeg.ankle, rToe: rLeg.toe,
  };
}

// ------------------------------------------------------------
// Render a pose to an SVG <g> string.
// opts:
//   stroke      — main ink color (CSS color / var)
//   accent      — accent color (used for front-side limbs to give depth)
//   width       — base stroke width in px
//   showSkeleton — overlay joint dots
//   silhouette  — draw a subtle fill behind lines
// ------------------------------------------------------------
function renderFigureSVG(pose, opts = {}) {
  const {
    stroke = 'var(--ink, #111)',
    accent = 'var(--accent, #111)',
    width = 6,
    showSkeleton = false,
    silhouette = false,
  } = opts;

  const j = solvePose(pose);
  const line = (a, b, w = width, col = stroke) =>
    `<line x1="${a.x.toFixed(2)}" y1="${a.y.toFixed(2)}" x2="${b.x.toFixed(2)}" y2="${b.y.toFixed(2)}" stroke="${col}" stroke-width="${w}" stroke-linecap="round"/>`;

  // Bones, ordered back-to-front (far leg/arm first for subtle depth).
  const facing = pose.facing ?? 1;
  const backArm = facing > 0 ? 'l' : 'r';
  const frontArm = facing > 0 ? 'r' : 'l';
  const backLeg = facing > 0 ? 'l' : 'r';
  const frontLeg = facing > 0 ? 'r' : 'l';

  const A = (k) => j[k + 'Shoulder'] || j[k + 'Elbow'] || j[k + 'Wrist'] || j[k + 'Hip'] || j[k + 'Knee'] || j[k + 'Ankle'] || j[k + 'Toe'];

  const bones = [];

  // Back leg (slightly thinner + accent-tinted for depth)
  bones.push(line(j[backLeg + 'Hip'], j[backLeg + 'Knee'], width * 0.9, accent));
  bones.push(line(j[backLeg + 'Knee'], j[backLeg + 'Ankle'], width * 0.9, accent));
  bones.push(line(j[backLeg + 'Ankle'], j[backLeg + 'Toe'], width * 0.9, accent));

  // Back arm
  bones.push(line(j[backArm + 'Shoulder'], j[backArm + 'Elbow'], width * 0.85, accent));
  bones.push(line(j[backArm + 'Elbow'], j[backArm + 'Wrist'], width * 0.85, accent));

  // Torso (thicker)
  bones.push(line(j.pelvis, j.shoulderMid, width * 1.15));

  // Optional silhouette fill (very subtle chest/pelvis triangle)
  if (silhouette) {
    const sil = `<path d="M ${j.lShoulder.x} ${j.lShoulder.y} L ${j.rShoulder.x} ${j.rShoulder.y} L ${j.rHip.x} ${j.rHip.y} L ${j.lHip.x} ${j.lHip.y} Z" fill="${stroke}" fill-opacity="0.12"/>`;
    bones.unshift(sil);
  }

  // Shoulder + hip crossbars
  bones.push(line(j.lShoulder, j.rShoulder, width * 0.9));
  bones.push(line(j.lHip, j.rHip, width * 0.9));

  // Front leg
  bones.push(line(j[frontLeg + 'Hip'], j[frontLeg + 'Knee']));
  bones.push(line(j[frontLeg + 'Knee'], j[frontLeg + 'Ankle']));
  bones.push(line(j[frontLeg + 'Ankle'], j[frontLeg + 'Toe']));

  // Front arm
  bones.push(line(j[frontArm + 'Shoulder'], j[frontArm + 'Elbow']));
  bones.push(line(j[frontArm + 'Elbow'], j[frontArm + 'Wrist']));

  // Neck
  bones.push(line(j.shoulderMid, j.neckEnd, width * 0.8));

  // Head (circle, hollow with thicker stroke)
  bones.push(
    `<circle cx="${j.headCenter.x.toFixed(2)}" cy="${j.headCenter.y.toFixed(2)}" r="${j.headR}" fill="none" stroke="${stroke}" stroke-width="${(width * 1.1).toFixed(2)}"/>`
  );

  // Facing dot (small eye hint on the head, in facing direction)
  const eyeX = j.headCenter.x + (facing * j.headR * 0.45);
  const eyeY = j.headCenter.y - j.headR * 0.1;
  bones.push(`<circle cx="${eyeX.toFixed(2)}" cy="${eyeY.toFixed(2)}" r="${(width * 0.4).toFixed(2)}" fill="${stroke}"/>`);

  // Skeleton overlay
  if (showSkeleton) {
    const dots = ['pelvis', 'shoulderMid', 'lShoulder', 'rShoulder', 'lElbow', 'rElbow', 'lWrist', 'rWrist', 'lHip', 'rHip', 'lKnee', 'rKnee', 'lAnkle', 'rAnkle'];
    dots.forEach(d => {
      const pt = j[d];
      bones.push(`<circle cx="${pt.x.toFixed(2)}" cy="${pt.y.toFixed(2)}" r="2.5" fill="#ff3366"/>`);
    });
  }

  return bones.join('');
}

// ------------------------------------------------------------
// Pose interpolation — tween two poses by t in [0,1]
// Uses linear interp for numerics; passes through facing.
// ------------------------------------------------------------
function lerpPose(a, b, t) {
  const out = { ...a };
  for (const k in b) {
    if (typeof b[k] === 'number' && typeof a[k] === 'number') {
      out[k] = a[k] + (b[k] - a[k]) * t;
    } else {
      out[k] = b[k];
    }
  }
  return out;
}

// Sample a keyframe track [{t, pose}, ...] at time u in [0,1]
function sampleTrack(track, u, loop = true) {
  if (!track.length) return DEFAULT_POSE;
  if (track.length === 1) return track[0].pose;
  // clamp or wrap
  const t = loop ? ((u % 1) + 1) % 1 : Math.max(0, Math.min(1, u));
  let i = 0;
  while (i < track.length - 1 && track[i + 1].t <= t) i++;
  const a = track[i];
  const b = track[i + 1] || track[0];
  const span = (b.t - a.t + (b.t <= a.t ? 1 : 0)) || 1;
  const local = (t - a.t + (t < a.t ? 1 : 0)) / span;
  // ease in/out for smoother motion
  const eased = local < 0.5
    ? 2 * local * local
    : 1 - Math.pow(-2 * local + 2, 2) / 2;
  return lerpPose(a.pose, b.pose, eased);
}

window.StickRig = {
  PROP, DEFAULT_POSE, solvePose, renderFigureSVG, lerpPose, sampleTrack,
};
