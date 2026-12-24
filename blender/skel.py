"""Joints of an athlete in the rest pose. Blender axes, metres. L is the athlete's left (+X); the athlete faces -Y.

Model and moves are made side by side, so this file is the one thing both must agree on.
Do not change a number here without rebuilding both.
"""
import numpy as np


def V(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def mx(v):
    """The same point on the other side of the body."""
    return np.asarray(v, float) * V(-1, 1, 1)


HEIGHT = 1.78                                            # crown of the bare head; six heads tall
UPPER, LOWER, PALM = 0.285, 0.255, 0.105                 # upper arm, forearm, wrist to the root of the fingers

HIPS_Z, SPINE_Z, CHEST_Z, NECK_Z, HEAD_Z, CROWN_Z = 0.930, 1.045, 1.200, 1.450, 1.530, 1.780

# arms hang away from the body, elbows a little bent
SL = V(0.195, 0.010, 1.405)
EL = SL + UPPER * unit(V(0.66, 0.06, -0.75))
WL = EL + LOWER * unit(V(0.56, -0.16, -0.81))
SR, ER, WR = mx(SL), mx(EL), mx(WL)

# hands: along the hand, towards the thumb, back of the hand (outwards)
HL_Y = unit(V(0.50, -0.20, -0.84))
_t = V(-0.10, -0.97, 0.20)
HL_T = unit(_t - HL_Y * (_t @ HL_Y))
HL_D = unit(np.cross(HL_T, HL_Y))
HR_Y, HR_T, HR_D = mx(HL_Y), mx(HL_T), mx(HL_D)
PALM_AT = (0.100, -0.050)                                # centre of the palm: along the hand, towards the palm side

HIP_L = V(0.100, 0.000, 0.900)
KNEE_L = V(0.112, -0.022, 0.495)
ANKLE_L = V(0.118, 0.014, 0.095)
TOE_OUT = 0.16                                           # radians
_f = V(np.sin(TOE_OUT), -np.cos(TOE_OUT), 0)
BALL_L = V(ANKLE_L[0], ANKLE_L[1], 0) + _f * 0.135 + V(0, 0, 0.035)
TIP_L = BALL_L + _f * 0.105
THIGH, SHIN = float(np.linalg.norm(KNEE_L - HIP_L)), float(np.linalg.norm(ANKLE_L - KNEE_L))


def hand_axes(side):
    """Columns: thumb side, along the hand, back of the hand. And the wrist."""
    return (np.stack([HL_T, HL_Y, HL_D], 1), WL) if side == "L" else (np.stack([HR_T, HR_Y, HR_D], 1), WR)


def bones():
    """name -> (head, tail, parent, direction of the bone's Z axis)"""
    F, U = V(0, -1, 0), V(0, 0, 1)
    b = {}
    b["Root"] = (V(0, 0, 0), V(0, 0, 0.2), None, F)
    b["Hips"] = (V(0, 0, HIPS_Z), V(0, 0, SPINE_Z), "Root", F)
    b["Spine"] = (V(0, 0, SPINE_Z), V(0, 0, CHEST_Z), "Hips", F)
    b["Chest"] = (V(0, 0, CHEST_Z), V(0, 0, NECK_Z), "Spine", F)
    b["Neck"] = (V(0, 0, NECK_Z), V(0, 0, HEAD_Z), "Chest", F)
    b["Head"] = (V(0, 0, HEAD_Z), V(0, 0, CROWN_Z), "Neck", F)
    for s in "LR":
        k = V(1 if s == "L" else -1, 1, 1)
        M, w = hand_axes(s)
        b["Shoulder" + s] = (V(0.045, 0.005, 1.420) * k, SL * k, "Chest", F)
        b["UpperArm" + s] = (SL * k, EL * k, "Shoulder" + s, F)
        b["LowerArm" + s] = (EL * k, WL * k, "UpperArm" + s, F)
        b["Hand" + s] = (w, w + M[:, 1] * PALM, "LowerArm" + s, M[:, 2])
        b["Fingers" + s] = (w + M[:, 1] * PALM, w + M[:, 1] * (PALM + 0.115), "Hand" + s, M[:, 2])
        th = w + M @ V(0.040, 0.040, -0.012)
        b["Thumb" + s] = (th, th + M @ (unit(V(0.70, 0.68, -0.22)) * 0.100), "Hand" + s, M[:, 2])
        b["Thigh" + s] = (HIP_L * k, KNEE_L * k, "Hips", F)
        b["Shin" + s] = (KNEE_L * k, ANKLE_L * k, "Thigh" + s, F)
        b["Foot" + s] = (ANKLE_L * k, BALL_L * k, "Shin" + s, U)
        b["Toe" + s] = (BALL_L * k, TIP_L * k, "Foot" + s, U)
    # Loose things. No clip moves them, the game swings them.
    p = [V(0.075, 0.105, 1.455), V(0.100, 0.150, 1.330), V(0.112, 0.168, 1.195), V(0.118, 0.172, 1.060), V(0.120, 0.170, 0.925)]
    for i in range(4):
        b[f"Scarf{i + 1}"] = (p[i], p[i + 1], "Chest" if i == 0 else f"Scarf{i}", V(0, 1, 0))
    q = [V(0.0, 0.130, 1.600), V(0.0, 0.165, 1.470), V(0.0, 0.180, 1.330), V(0.0, 0.180, 1.190)]
    for i in range(3):
        b[f"Braid{i + 1}"] = (q[i], q[i + 1], "Head" if i == 0 else f"Braid{i}", V(0, 1, 0))
    return b


KEYED = [n for n in bones() if not n.startswith(("Root", "Scarf", "Braid"))]

if __name__ == "__main__":
    B = bones()
    print(len(B), "bones,", len(KEYED), "of them moved by clips")
    print("thigh %.3f shin %.3f, arm to the palm %.3f" % (THIGH, SHIN, UPPER + LOWER + PALM_AT[0]))
    for n, (h, t, p, z) in B.items():
        assert p is None or p in B, n
        assert np.linalg.norm(t - h) > 0.02, n
        assert abs(unit(t - h) @ unit(z)) < 0.98, n
