#!/usr/bin/env python3
"""PoseMannequin 3D mannequin renderer (trimesh + pyrender).
Renders a correct-proportion wooden-drawing-mannequin-style figure
to a white-background PNG (832x1216) for use as a ComfyUI img2img base.

Stack decision (2026-12-08, AI CG dept): trimesh + pyrender.
Grok reply 15 recommended this over Three.js (Python + Three.js was
reply 13). Reasons: trimesh is already on the PC, pure-Python CLI,
pyrender OffscreenRenderer is built for headless PNG export.

EGL headless rendering in WSL2 needs:
    LIBGL_ALWAYS_SOFTWARE=1 PYOPENGL_PLATFORM=egl
(software rendering via llvmpipe; the WSL user is not in the
video/render groups, so GPU EGL via /dev/dri is denied.)

Usage:
    python render_mannequin.py --pose supine_knee_up --out supine.png
    python render_mannequin.py --pose side_lying --out side.png
    python render_mannequin.py --pose prone --out prone.png
    python render_mannequin.py --pose standing --out standing.png

Root orientation for lying poses (AI CG dept, derived from geometry):
the FK frame builds the body standing (y-up, facing +z). To lay it
flat on the bed (x-z plane, head at -x, feet at +x) the root rotates:
- supine (on back, front up):   [-90, 90, 0]
- side_lying (left side down):  [0, 0, 90]   (matches Grok's preset)
- prone (face down, back up):   [90, -90, 0]
Grok's preset root values ([0,0,0] supine, [0,180,0] prone) do NOT lay
the body down under this convention; they are overridden here. The
limb joint angles are Grok's (tune by eye after rendering).
"""

import argparse
import numpy as np
from PIL import Image
import trimesh
import pyrender
from scipy.spatial.transform import Rotation as Rscipy

from proportion import (
    PROPORTIONS, THICKNESS, JOINT_HIERARCHY,
    MannequinFK, POSE_PRESETS, apply_preset,
)

# Root rotations that lay the standing FK body flat on the bed.
# [rx, ry, rz] degrees, R = Rz @ Ry @ Rx (same convention as FK).
ROOT_LYING = {
    "supine_knee_up": [-90, 90, 0],
    "side_lying": [0, 0, 90],
    "prone": [90, -90, 0],
    "standing": [0, 0, 0],
}

# Segments: (start_joint, end_joint, thickness_key).
# The capsule spans from start to end joint; a joint sphere is added
# at each joint with the radius of the thicker adjacent segment.
SEGMENTS = [
    ("pelvis", "chest", "torso"),
    ("chest", "neck", "neck"),
    ("neck", "head", "neck"),
    # Shoulder bar: connects the two shoulders across the chest.
    # Without it the arms float beside the torso (shoulder width 2.0
    # vs torso radius 0.55 leaves a visible gap).
    ("left_shoulder", "right_shoulder", "upper_arm"),
    ("left_shoulder", "left_elbow", "upper_arm"),
    ("left_elbow", "left_wrist", "forearm"),
    ("left_wrist", "left_hand", "hand"),
    ("right_shoulder", "right_elbow", "upper_arm"),
    ("right_elbow", "right_wrist", "forearm"),
    ("right_wrist", "right_hand", "hand"),
    ("left_hip", "left_knee", "thigh"),
    ("left_knee", "left_ankle", "shin"),
    ("left_ankle", "left_foot", "foot"),
    ("right_hip", "right_knee", "thigh"),
    ("right_knee", "right_ankle", "shin"),
    ("right_ankle", "right_foot", "foot"),
]

# Joints that get a ball-joint sphere (radius = thickest adjacent segment).
JOINT_SPHERES = [
    "left_shoulder", "right_shoulder",
    "left_elbow", "right_elbow",
    "left_wrist", "right_wrist",
    "left_hip", "right_hip",
    "left_knee", "right_knee",
    "left_ankle", "right_ankle",
]


def _capsule_between(p0, p1, radius):
    """Capsule mesh spanning p0 -> p1 (world coordinates).
    trimesh capsule is built along +z; rotate +z onto (p1-p0)."""
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    d = p1 - p0
    length = float(np.linalg.norm(d))
    if length < 1e-9:
        return None, None
    direction = d / length
    # trimesh capsule height includes the two hemispherical caps, so
    # the cylinder part is length - 2*radius; clamp to a small value.
    cyl_len = max(length - 2.0 * radius, 0.01)
    mesh = trimesh.creation.capsule(height=cyl_len + 2.0 * radius,
                                     radius=radius, count=[8, 16])
    # Rotate +z onto direction.
    rot = Rscipy.align_vectors([direction], [[0, 0, 1]])[0]
    pose = np.eye(4)
    pose[:3, :3] = rot.as_matrix()
    pose[:3, 3] = (p0 + p1) / 2.0
    return mesh, pose


class MannequinRenderer:
    def __init__(self, width=832, height=1216):
        self.width = width
        self.height = height
        self.scene = pyrender.Scene(
            bg_color=[1.0, 1.0, 1.0, 1.0],
            ambient_light=[0.6, 0.6, 0.6])
        light = pyrender.DirectionalLight(color=[1.0, 1.0, 1.0],
                                          intensity=2.0)
        self.scene.add(light, pose=np.eye(4))

    def build_meshes(self, fk: MannequinFK):
        """Build capsule/sphere meshes from FK joint positions."""
        pos = fk.world_positions
        # Segments as capsules between joint positions.
        for start, end, thick_key in SEGMENTS:
            if start not in pos or end not in pos:
                continue
            radius = THICKNESS[thick_key]
            mesh, pose = _capsule_between(pos[start], pos[end], radius)
            if mesh is None:
                continue
            self.scene.add(pyrender.Mesh.from_trimesh(mesh, smooth=True),
                           pose=pose)
        # Head: egg-shaped ellipsoid at the head joint (its centre).
        # A sphere looks too ball-like; the wooden mannequin's head is
        # an egg (taller than wide). Scale y by 1.3, z by 0.95.
        if "head" in pos:
            head_mesh = trimesh.creation.icosphere(
                subdivisions=2, radius=THICKNESS["head"])
            # trimesh scale_matrix only takes a uniform scalar; build
            # the non-uniform scale matrix directly.
            head_mesh.apply_transform(
                np.diag([1.0, 1.3, 0.95, 1.0]))
            head_pose = np.eye(4)
            head_pose[:3, 3] = pos["head"]
            self.scene.add(pyrender.Mesh.from_trimesh(head_mesh, smooth=True),
                           pose=head_pose)
        # Joint spheres (ball joints).
        for joint in JOINT_SPHERES:
            if joint not in pos:
                continue
            radius = max(
                THICKNESS[s[2]] for s in SEGMENTS
                if s[0] == joint or s[1] == joint)
            ball = trimesh.creation.icosphere(subdivisions=2, radius=radius)
            ball_pose = np.eye(4)
            ball_pose[:3, 3] = pos[joint]
            self.scene.add(pyrender.Mesh.from_trimesh(ball, smooth=True),
                           pose=ball_pose)

    def render_to_png(self, output_path: str, fk: MannequinFK):
        """Render white-background PNG, camera fitted to the figure."""
        # Frame the figure: bounding box of joint positions, with a
        # margin for mesh extents (head radius, capsule radii) so
        # nothing is cut off at the frame edge.
        pts = np.array(list(fk.world_positions.values()))
        centre = (pts.min(axis=0) + pts.max(axis=0)) / 2.0
        extent = pts.max(axis=0) - pts.min(axis=0)
        # 15% proportional margin plus 1.0 absolute padding: the mesh
        # extents (head radius, capsule radii) extend beyond the joint
        # positions by a fixed amount, not a proportion of the extent.
        # Without the absolute padding a curled pose (small extent)
        # still clips the head.
        extent = extent * 1.15 + 1.0
        # Camera looks along -z at the figure; fit the larger of the
        # horizontal/vertical extent (accounting for portrait aspect).
        yfov = np.pi / 3.0
        half_h = max(extent[1], extent[0] * self.height / self.width) / 2.0
        dist = half_h / np.tan(yfov / 2.0) + 1.0
        camera = pyrender.PerspectiveCamera(yfov=yfov)
        camera_pose = np.eye(4)
        camera_pose[:3, 3] = centre + np.array([0, 0, dist])
        self.scene.add(camera, pose=camera_pose)
        r = pyrender.OffscreenRenderer(self.width, self.height)
        color, _ = r.render(self.scene)
        Image.fromarray(color).save(output_path)
        r.delete()


def render_pose(preset_name: str, output_path: str,
                width=832, height=1216):
    fk = MannequinFK()
    if preset_name in POSE_PRESETS:
        apply_preset(fk, preset_name)
    # Override the root rotation to lay the body flat (see module doc).
    root_rot = ROOT_LYING.get(preset_name, [0, 0, 0])
    fk.set_joint_rotation("root", root_rot)
    fk.compute_fk()
    renderer = MannequinRenderer(width, height)
    renderer.build_meshes(fk)
    renderer.render_to_png(output_path, fk)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pose", required=True,
                    choices=list(POSE_PRESETS.keys()) + ["standing"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--width", type=int, default=832)
    ap.add_argument("--height", type=int, default=1216)
    args = ap.parse_args()
    render_pose(args.pose, args.out, args.width, args.height)
    print(f"rendered {args.pose} -> {args.out}")


if __name__ == "__main__":
    main()
