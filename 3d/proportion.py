#!/usr/bin/env python3
"""PoseMannequin 3D mannequin: proportion definition + FK skeleton.
Source: Grok reply 14 (grok_reply14_full.txt, 2026-12-08).
Grok designed this to reuse PoseMannequin's FK structure.
Unit: head height = 1.0 (7.5 heads total).

Verified numbers (2026-12-08, AI CG dept):
- Vertical sum: 1.0 + 0.3 + 2.45 + 1.75 + 1.70 + 0.3 = 7.5 exactly.
- Upper arm / forearm = 1.40 / 1.15 = 1.217 (~22% longer).
- Thigh / shin = 1.75 / 1.70 = 1.029 (nearly equal).
- Shoulder width 2.0 heads. Arms total 3.45. Legs (thigh+shin) 3.45.
- Knee at 1.75/3.45 = 50.7% of the leg (nearly central).
Caveats (not blockers, eye-check at render time):
- Head + neck + torso = 3.75 heads (reply 13 said head+torso = 4.0).
  Torso was shortened 2.7 -> 2.45 to fit 7.5. Grok's explicit adjustment.
- Leg:torso = 3.75 / 2.45 = 1.53 (target ~1.6, ~4% short). Within
  tolerance; eye-check at render time.
- Coordinate system is ASSUMED y-up, z-forward (from JOINT_OFFSETS:
  vertical offsets use y, foot forward uses z). Grok did not state it
  explicitly; confirm at implementation.
- compute_fk implemented 2026-12-08 by AI CG dept (PoseMannequin FK
  ported to 3D rotation matrices). Grok offered FK detail as a next
  deliverable, but the user's policy is to proceed toward the goal
  without order confirmations.
- Euler convention: R = Rz @ Ry @ Rx (extrinsic XYZ). Coordinate
  system: y-up, z-forward.
"""

import numpy as np

PROPORTIONS = {
    "head_height": 1.0,
    "neck_length": 0.30,
    "torso_length": 2.45,          # neck-to-hip (adjusted from 2.7)
    "shoulder_width": 2.0,
    "upper_arm_length": 1.40,      # ~20% longer than forearm
    "forearm_length": 1.15,
    "hand_length": 0.90,
    "thigh_length": 1.75,          # adjusted from 1.9
    "shin_length": 1.70,           # adjusted from 1.85 (nearly = thigh)
    "foot_length": 1.0,            # foot length (horizontal)
    "foot_height": 0.30,           # vertical contribution when standing
    "hip_width": 1.4,
    "total_height": 7.5,
}

# Capsule radius guidelines
THICKNESS = {
    "head": 0.45,
    "neck": 0.18,
    "torso": 0.55,
    "upper_arm": 0.16,
    "forearm": 0.14,
    "thigh": 0.22,
    "shin": 0.16,
    "hand": 0.12,
    "foot": 0.14,
}

# Joint hierarchy (parent/children). Structured to reuse PoseMannequin FK.
JOINT_HIERARCHY = {
    "root": {"parent": None, "children": ["pelvis"]},
    "pelvis": {"parent": "root", "children": ["spine", "left_hip", "right_hip"]},
    "spine": {"parent": "pelvis", "children": ["chest"]},
    "chest": {"parent": "spine", "children": ["neck", "left_shoulder", "right_shoulder"]},
    "neck": {"parent": "chest", "children": ["head"]},
    "head": {"parent": "neck", "children": []},
    "left_shoulder": {"parent": "chest", "children": ["left_elbow"]},
    "left_elbow": {"parent": "left_shoulder", "children": ["left_wrist"]},
    "left_wrist": {"parent": "left_elbow", "children": ["left_hand"]},
    "left_hand": {"parent": "left_wrist", "children": []},
    "right_shoulder": {"parent": "chest", "children": ["right_elbow"]},
    "right_elbow": {"parent": "right_shoulder", "children": ["right_wrist"]},
    "right_wrist": {"parent": "right_elbow", "children": ["right_hand"]},
    "right_hand": {"parent": "right_wrist", "children": []},
    "left_hip": {"parent": "pelvis", "children": ["left_knee"]},
    "left_knee": {"parent": "left_hip", "children": ["left_ankle"]},
    "left_ankle": {"parent": "left_knee", "children": ["left_foot"]},
    "left_foot": {"parent": "left_ankle", "children": []},
    "right_hip": {"parent": "pelvis", "children": ["right_knee"]},
    "right_knee": {"parent": "right_hip", "children": ["right_ankle"]},
    "right_ankle": {"parent": "right_knee", "children": ["right_foot"]},
    "right_foot": {"parent": "right_ankle", "children": []},
}

# Per-joint offsets (relative position from parent, head units).
# PoseMannequin-FK-friendly form.
JOINT_OFFSETS = {
    "root": [0, 0, 0],
    "pelvis": [0, 0, 0],
    "spine": [0, PROPORTIONS["torso_length"] * 0.5, 0],
    "chest": [0, PROPORTIONS["torso_length"] * 0.5, 0],
    "neck": [0, PROPORTIONS["neck_length"], 0],
    "head": [0, PROPORTIONS["head_height"] * 0.5, 0],
    "left_shoulder": [-PROPORTIONS["shoulder_width"] / 2, 0.2, 0],
    "right_shoulder": [PROPORTIONS["shoulder_width"] / 2, 0.2, 0],
    "left_elbow": [0, -PROPORTIONS["upper_arm_length"], 0],
    "right_elbow": [0, -PROPORTIONS["upper_arm_length"], 0],
    "left_wrist": [0, -PROPORTIONS["forearm_length"], 0],
    "right_wrist": [0, -PROPORTIONS["forearm_length"], 0],
    "left_hand": [0, -PROPORTIONS["hand_length"] * 0.5, 0],
    "right_hand": [0, -PROPORTIONS["hand_length"] * 0.5, 0],
    "left_hip": [-PROPORTIONS["hip_width"] / 2, 0, 0],
    "right_hip": [PROPORTIONS["hip_width"] / 2, 0, 0],
    "left_knee": [0, -PROPORTIONS["thigh_length"], 0],
    "right_knee": [0, -PROPORTIONS["thigh_length"], 0],
    "left_ankle": [0, -PROPORTIONS["shin_length"], 0],
    "right_ankle": [0, -PROPORTIONS["shin_length"], 0],
    "left_foot": [0, -PROPORTIONS["foot_height"], PROPORTIONS["foot_length"] * 0.3],
    "right_foot": [0, -PROPORTIONS["foot_height"], PROPORTIONS["foot_length"] * 0.3],
}


def _rot_x(a_deg):
    r = np.radians(a_deg)
    c, s = np.cos(r), np.sin(r)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=float)


def _rot_y(a_deg):
    r = np.radians(a_deg)
    c, s = np.cos(r), np.sin(r)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=float)


def _rot_z(a_deg):
    r = np.radians(a_deg)
    c, s = np.cos(r), np.sin(r)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=float)


def euler_to_matrix(rot):
    """[rx, ry, rz] degrees -> 3x3 rotation matrix.
    Convention: R = Rz @ Ry @ Rx (extrinsic XYZ: rotate about fixed X,
    then fixed Y, then fixed Z). Coordinate system: y-up, z-forward
    (from JOINT_OFFSETS: vertical offsets use y, foot forward uses z)."""
    rx, ry, rz = rot
    return _rot_z(rz) @ _rot_y(ry) @ _rot_x(rx)


class MannequinFK:
    """FK engine (PoseMannequin FK ported to 3D).
    Ported from PoseMannequin's chain() logic (parent rotation
    propagates to children) into 3D rotation matrices.
    Implemented by AI CG dept 2026-12-08."""

    def __init__(self):
        self.joint_rotations = {name: [0, 0, 0] for name in JOINT_HIERARCHY}
        self.world_positions = {}
        self.world_rotations = {}

    def set_joint_rotation(self, joint_name: str, rotation: list):
        """Set a joint's local rotation (degrees, [rx, ry, rz])."""
        if joint_name in self.joint_rotations:
            self.joint_rotations[joint_name] = rotation

    def compute_fk(self):
        """Walk the hierarchy (parents first) to compute world
        positions and world rotation matrices.
        JOINT_HIERARCHY is defined in topological order (a parent
        always appears before its children), so a single pass works.
        world_rotation[child] = world_rotation[parent] @ local_R[child]
        world_position[child] = world_position[parent]
            + world_rotation[parent] @ offset[child]
        where offset is JOINT_OFFSETS[child] in the parent's frame."""
        self.world_positions = {}
        self.world_rotations = {}
        for name in JOINT_HIERARCHY:
            parent = JOINT_HIERARCHY[name]["parent"]
            local_R = euler_to_matrix(self.joint_rotations[name])
            offset = np.array(JOINT_OFFSETS[name], dtype=float)
            if parent is None:
                self.world_rotations[name] = local_R
                self.world_positions[name] = np.zeros(3)
            else:
                self.world_rotations[name] = (
                    self.world_rotations[parent] @ local_R)
                self.world_positions[name] = (
                    self.world_positions[parent]
                    + self.world_rotations[parent] @ offset)

    def get_joint_world_position(self, joint_name: str):
        return self.world_positions.get(joint_name)

    def get_world_matrix(self, joint_name: str):
        """4x4 world transform matrix for a joint (for pyrender pose)."""
        R = self.world_rotations.get(joint_name)
        p = self.world_positions.get(joint_name)
        if R is None or p is None:
            return None
        M = np.eye(4)
        M[:3, :3] = R
        M[:3, 3] = p
        return M


# Lying-pose presets (skeleton angles in degrees; fine-tune at render time).
POSE_PRESETS = {
    "supine_knee_up": {  # on back, knees up
        "root": [0, 0, 0],
        "pelvis": [0, 0, 0],
        "left_hip": [70, 5, 0],
        "right_hip": [65, -5, 0],
        "left_knee": [80, 0, 0],
        "right_knee": [75, 0, 0],
        "left_shoulder": [10, 0, 15],
        "right_shoulder": [10, 0, -15],
        "left_elbow": [20, 0, 0],
        "right_elbow": [20, 0, 0],
    },
    "side_lying": {  # side-lying, relaxed (Blender B is the target shape)
        # Moderate bend, rz=0: the limbs stay in the body's sagittal
        # plane (no sideways splay). Grok's rz spread (+-20/+-10)
        # splayed the limbs (starfish); the deeper bend (70/80) bunched
        # them up. Tune by eye after rendering.
        "root": [0, 0, 90],
        "pelvis": [0, 0, 0],
        "left_hip": [40, 0, 0],
        "right_hip": [30, 0, 0],
        "left_knee": [50, 0, 0],
        "right_knee": [40, 0, 0],
        "left_shoulder": [10, 0, 0],
        "right_shoulder": [10, 0, 0],
        "left_elbow": [20, 0, 0],
        "right_elbow": [20, 0, 0],
    },
    "prone": {  # prone
        "root": [0, 180, 0],
        "pelvis": [0, 0, 0],
        "left_hip": [10, 0, 5],
        "right_hip": [10, 0, -5],
        "left_knee": [15, 0, 0],
        "right_knee": [15, 0, 0],
        # Arms at the sides, pointing toward the feet. Grok's rx=30
        # made the arms stick straight up (away from the bed) under
        # the prone root rotation [90,-90,0]; rx=0 lies them flat.
        "left_shoulder": [0, 0, 15],
        "right_shoulder": [0, 0, -15],
        "left_elbow": [15, 0, 0],
        "right_elbow": [15, 0, 0],
    },
}


def apply_preset(fk: MannequinFK, preset_name: str):
    """Apply a pose preset to the FK engine."""
    if preset_name not in POSE_PRESETS:
        return
    for joint, rot in POSE_PRESETS[preset_name].items():
        fk.set_joint_rotation(joint, rot)
    fk.compute_fk()


def verify_proportions():
    """Check the proportion numbers against the 7.5-head target."""
    p = PROPORTIONS
    vertical = (p["head_height"] + p["neck_length"] + p["torso_length"]
                + p["thigh_length"] + p["shin_length"] + p["foot_height"])
    return {
        "vertical_sum": vertical,
        "total_height": p["total_height"],
        "vertical_ok": abs(vertical - p["total_height"]) < 1e-9,
        "upper_forearm": p["upper_arm_length"] / p["forearm_length"],
        "thigh_shin": p["thigh_length"] / p["shin_length"],
        # leg:torso, two definitions (foot height in or out).
        # thigh+shin (same definition as the Blender-mannequin measurement):
        "leg_torso": ((p["thigh_length"] + p["shin_length"])
                      / p["torso_length"]),
        # thigh+shin+foot_height (the definition used in the HQ handoff):
        "leg_torso_incl_foot": ((p["thigh_length"] + p["shin_length"]
                                 + p["foot_height"]) / p["torso_length"]),
        "head_neck_torso": (p["head_height"] + p["neck_length"]
                            + p["torso_length"]),
        "knee_position": p["thigh_length"] / (p["thigh_length"] + p["shin_length"]),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(verify_proportions(), indent=2))
