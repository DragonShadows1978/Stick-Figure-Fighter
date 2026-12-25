"""Forward kinematics for the Full_Assets tracks."""
import json
from math import cos, fmod, pi, sin
from pathlib import Path
import re


# Prior art — SFF Full_Assets/animations.js, rig.js and PS1 Pose (2026).
# PS2 reads the authored literals as data and uses complex points for the JS transforms.
def _moves():
    source = (Path(__file__).parent / 'Full_Assets' / 'animations.js').read_text(encoding='utf-8')
    literal = source.split('const MOVES =', 1)[1].split(';', 1)[0]
    literal = re.sub(r'//[^\n]*', '', literal)
    literal = re.sub(r'\b(\w+)\s*:', r'"\1":', literal)
    return json.loads(re.sub(r',\s*([}\]])', r'\1', literal))


MOVES = _moves()
DEFAULT_POSE = dict(x=0, y=0, facing=1, torso_tilt=0, head_tilt=0, neck_len=1,
                    l_shoulder=8, l_elbow=10, r_shoulder=-8, r_elbow=10,
                    l_hip=4, l_knee=0, l_foot=0, r_hip=-4, r_knee=0, r_foot=0, squash=1)
HEAD_R = 14


# Prior art — SFF rig.js lerpPose and sampleTrack (2026), including sparse poses and quadratic easing.
def lerp_pose(a, b, t):
    pose = a.copy()
    for name, end in b.items():
        start = a.get(name)
        if type(start) in (float, int) and type(end) in (float, int):
            pose[name] = start + (end - start) * t
        else:
            pose[name] = end
    return pose


def sample_track(track, u, loop=True):
    if not track:
        return DEFAULT_POSE.copy()
    if len(track) == 1:
        return track[0]['pose'].copy()
    t = (fmod(u, 1) + 1) % 1 if loop else max(0, min(1, u))
    i = 0
    while i+1 < len(track) and track[i+1]['t'] <= t:
        i += 1
    a, b = track[i], track[(i+1) % len(track)]
    span = b['t'] - a['t'] + (b['t'] <= a['t'])
    local = (t - a['t'] + (t < a['t'])) / (span or 1)
    eased = 2*local*local if local < .5 else 1 - (-2*local + 2)**2 / 2
    return lerp_pose(a['pose'], b['pose'], eased)


def _rad(deg):
    return deg * pi / 180


def _offset(angle, length):
    return complex(cos(angle)*length, sin(angle)*length)


# Prior art — SFF rig.js solvePose and PROP (2026). PS2 shares the two side chains in Python.
def solve_pose(pose):
    p = DEFAULT_POSE | pose
    face = p['facing']
    angle = _rad(-90 + p['torso_tilt'] * face)
    root = complex(p['x'], p['y'])
    shoulders = root + _offset(angle, 48) * p['squash']
    neck = shoulders + _offset(angle, 10) * p['neck_len']
    head = neck + _offset(angle + _rad(p['head_tilt']*face), HEAD_R)
    joints = dict(pelvis=root, shoulderMid=shoulders, neckEnd=neck, headCenter=head, headR=HEAD_R)
    for side, direction in (('l', -face), ('r', face)):
        shoulder = shoulders + _offset(angle + pi/2, 28) * direction
        hip = root + _offset(angle + pi/2, 20) * direction
        arm = angle + pi + _rad(p[side+'_shoulder'] * face)
        elbow = shoulder + _offset(arm, 32)
        wrist = elbow + _offset(arm + _rad(p[side+'_elbow'] * face), 30)
        thigh = pi/2 + _rad(p[side+'_hip'] * face)
        knee = hip + _offset(thigh, 38)
        shin = thigh + _rad(p[side+'_knee'] * face)
        ankle = knee + _offset(shin, 36)
        foot = _offset(shin + _rad((90 + p[side+'_foot']) * face), 12)
        joints[side+'Shoulder'] = shoulder
        joints[side+'Elbow'] = elbow
        joints[side+'Wrist'] = wrist
        joints[side+'Hip'] = hip
        joints[side+'Knee'] = knee
        joints[side+'Ankle'] = ankle
        joints[side+'Toe'] = ankle + complex(foot.real*face, foot.imag)
    return joints


def pose_at(move, u, loop=None):
    data = MOVES[move]
    return solve_pose(sample_track(data['track'], u, data['loop'] if loop is None else loop))
