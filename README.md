# PoseMannequin

A drawing-mannequin posing tool for AI image generation. Pose a mannequin,
export the skeleton as OpenPose / ControlNet data, and use it to guide
image generation (ComfyUI / Stable Diffusion).

デッサン人形のポーズツール。マネキンにポーズを付け、OpenPose / ControlNet
用の骨格データを書き出し、画像生成（ComfyUI / Stable Diffusion）の
ガイドに使います。

![PoseMannequin demo: IK drag, step, lying pose](demo.gif)

## Status

- **v0.1 (working):** single-file HTML posing tool, OpenPose export.
  Open `posemannequin.html` in Chrome — no server, no build step.
- **3D extension (in progress):** a correct-proportion 3D mannequin
  renderer (7.5 heads, Python + trimesh + pyrender) in `3d/`.
  It renders white-background portrait PNGs (832×1216) for use as
  ComfyUI img2img bases.
- **Phase 1 (done):** continuous MPFB2 base mesh (13,380 vertices,
  53 bones incl. clavicles and finger joints), 6 body shape keys,
  Depth / Normal / OpenPose multi-pass output. OpenPose ControlNet
  generation gate: 8/8 across standing and lying poses
  (supine / side / prone).
- **Phase 2 (in progress):** Three.js viewer (`posemannequin-viewer.html`,
  single file with embedded GLB) with body-shape sliders, FK bone
  rotation sliders for 23 major bones, analytic two-bone IK for arms
  and legs (drag the orange target sphere; measured reach error 0 mm
  for reachable targets), per-joint limits (knees/elbows cannot bend
  backwards), ground constraint (soles stay at y >= 0, skipped for
  lying poses), standing/supine/side/prone presets, and pose JSON
  export/import (all 53 bone quaternions, morphs, root position,
  camera; round-trip quaternion error < 5e-8 measured).
- **Phase 2 export (done):** Depth PNG and OpenPose (COCO-18) PNG export
  straight from the viewer at the current pose/camera (512x768 /
  832x1216 / 1024x1024). Depth is linear camera-space depth normalized
  over the body extent (nearest white, background pure black; measured
  max 244 standing / 248 supine at 832x1216). OpenPose draws the
  standard palette skeleton on black, 18/18 points measured, face
  points offset from the head bone. No Blender round-trip needed to
  produce ControlNet inputs.

![Depth and OpenPose export samples](export-sheet.jpg)

- **Phase 2 offline (done):** the viewer is now fully self-contained.
  Three.js r160 (`three.module.js`, `GLTFLoader`, `OrbitControls`, and
  its transitive `BufferGeometryUtils` import) is inlined as base64
  `data:` URIs in an import map, next to the embedded GLB, so
  `posemannequin-viewer.html` (4.0 MB) opens from `file://` with no
  network at all — verified in Chrome with network emulation set to
  offline: 53 bones loaded, zero resource requests, zero console
  errors, and Depth/OpenPose export numbers identical to the CDN
  version (Depth non-black 114,041 px max 244, OpenPose 18/18,
  JSON round-trip error 4.7e-8 at 832x1216). Rebuild with
  `python build_viewer.py` (pinned `vendor/three-0.160.0/` sources,
  sha256-checked; Three.js MIT license text is kept in the generated
  file header and in `vendor/three-0.160.0/LICENSE`).

![Offline viewer, standing pose, network blocked](offline-test-2026-12-11.png)

## v0.1 features

- Forward-kinematics (FK) joint dragging — drag a joint, its children follow.
- Depth layers per limb (front / back) with depth-ordered rendering.
- Three lying-pose presets (on back with knees up, on side, prone).
- OpenPose (COCO-18) skeleton export as PNG, plus ControlNet-ready data.
- Auto-framing so the whole body stays in frame.

## How to use (v0.1)

1. Open `posemannequin.html` in Chrome.
2. Drag the joints to pose the mannequin (or load a preset).
3. Export the skeleton PNG.
4. Feed it to ControlNet OpenPose in ComfyUI / Stable Diffusion.

## 3D extension (`3d/`)

`proportion.py` — 7.5-head proportion definition, FK engine, lying presets.
`render_mannequin.py` — trimesh + pyrender renderer, CLI:

```sh
python render_mannequin.py --pose supine_knee_up --out supine.png
```

Poses: `supine_knee_up`, `side_lying`, `prone`, `standing`.
Output: white-background PNG, 832×1216.

Demo renders are in `demo/` (standing + three lying poses).

## Design

PoseMannequin is designed and code-reviewed in a three-party loop with
Grok (xAI) and Gemini: algorithm choices (e.g. analytic two-bone IK),
joint-limit numbers, and bug hunts go through design consultation and
mutual code review, then get verified by measurement on the actual
mesh before adoption. The implementation is by the author.

Grok（xAI）とGeminiとの三者で設計・コードレビューしながら開発して
います。アルゴリズム選定や可動域の数値、バグ出しは設計相談と相互
レビューを通し、実物で実測検証してから採用します。実装は作者に
よるものです。

## License

MIT License (see `LICENSE`). Proposed — the author confirms the final
license on publication.

- **Phase 2 ControlNet check (measured 2026-12-11):** viewer-exported
  OpenPose PNGs fed to local ComfyUI (OpenPoseXL2, Illustrious-XL-v2.0,
  strength 0.9, 832x1216). Standing pose followed the skeleton (arms
  and legs as exported, no missing/swapped limbs). Supine exported
  from the front camera did not follow: the foreshortened skeleton is
  small (bbox height 15.5% of frame) and 2D-ambiguous, and enlarging
  it did not fix follow-through. Lying poses need a top-down camera
  preset / auto-framed export. No twist breakage was measured, so
  swing-twist work stays on hold. Depth follow-through is unmeasured
  (no Depth ControlNet model installed locally yet).

![ControlNet follow-through check](cn-test-sheet.jpg)

- **Phase 2 lying-pose follow-through (measured 2026-12-11, round 2):**
  five camera/prompt variants compared in local ComfyUI (same model,
  strength 0.9, 832x1216). Overhead camera + auto-frame (skeleton bbox
  66.1% x 77.0%) with a "from above" prompt followed the skeleton:
  2 of 3 seeds matched arm/leg angles, 1 seed matched framing only,
  and a distinctive raised-arm / knee-up pose followed as exported.
  Oblique 45° followed framing with partial limb match. Side camera
  and front-camera auto-frame did not follow position/scale (the
  figure was rotated to fill the portrait frame). The viewer now has
  camera presets (overhead / oblique / side / front) and an
  auto-frame fit (3D dolly + pan to 85% bbox, no 2D scaling, so
  OpenPose and Depth share one camera); choosing a lying pose
  switches to overhead automatically. Depth ControlNet is not needed
  for lying poses; it only becomes relevant for front low-angle
  foreshortened shots.

![Lying-pose camera comparison](cn-test2-sheet.jpg)

- **Phase 2 face points A/B + extra poses (measured 2026-12-11,
  round 3):** the face-point frame now follows the head bone's own
  rotation (rest shoulder frame rotated by the head world-quaternion
  delta). Before the fix a ±40° neck/head turn moved the exported
  face points by exactly zero; after it, a 45° turn moves the nose
  0.076 m sideways, with standing Depth (114,041 px, max 244) and
  supine overhead bbox (73.3% x 85.0%) unchanged. A face-mode
  selector (full 18 / nose only / none) was added for A/B testing.
  Standing and 45° head-turn skeletons in all three modes x 3 seeds
  (plus a "looking to the right" prompt variant x 3 modes x 3 seeds)
  showed no face collapse and no measurable difference between
  modes; head direction is not controlled by the skeleton alone, and
  the prompt tag tends to rotate the whole body. Default stays full
  18. Chair sitting, side-profile standing, and one-arm-raised poses
  all followed the skeleton (3/3 each, no missing/swapped limbs).

![Face points A/B](cn-test3-sheet-face.jpg)

![Extra pose follow-through](cn-test3-sheet-poses.jpg)

- **Phase 2 presets + sole contact points (measured 2026-12-11,
  round 4):** seven practical pose presets (chair sitting, one arm
  raised, both arms up, kneeling, leaning forward, walking, tiptoe)
  as FK delta tables + root height + camera, applied after a full
  reset with auto-frame. All seven followed the skeleton in local
  ComfyUI (same model, strength 0.9, 832x1216, 2 seeds each, no
  missing/swapped limbs). Grounding now uses four sole contact
  points per foot (heel / sole / ball / toe tip, mesh-measured:
  toe tip 0.061 m ahead of the ball bone) rotated by each bone's
  world-quaternion delta, replacing the single fixed offset; on
  tiptoe the ground lift is 74.7 mm vs 54 mm with the old offset,
  a 20.7 mm error removed. Also added: one-click OpenPose + Depth
  + pose JSON export, skeleton line-width selector (thin /
  standard / thick — measured no visible follow-through difference,
  standard stays default), and camera FOV presets (55° / 40° /
  25°, default 40° unchanged; auto-frame keeps the 85% bbox).
  Regression unchanged: standing Depth 114,041 px max 244, supine
  overhead bbox 73.3% x 85.0%, JSON round-trip error 4.7e-8.

![Pose presets follow-through](cn-test4-sheet-presets.jpg)

- **Phase 2 round 5 (2026-12-12, skeleton-math verified, ControlNet
  check pending):** FK simulation of the GLB skeleton (validated
  against round-4 measured values: tiptoe lift 74.7 mm, kneeling knee
  y 0.051 m) found that the `side` pose was a standing yaw, not
  side-lying: the Root local-Z delta maps to world Y under the rest
  -90° X rotation. `side` is now true side-lying (local-Y delta,
  root +0.16 m, overhead camera); the old behaviour is preserved
  verbatim as `side_profile`. Six presets added (13 total): squatting
  (sole error 0.2 mm), one_knee, floor_sitting (grounding now gated
  off below pelvis y 0.25 m so the pelvis is not floated 50 mm),
  look_back (feet planted, face forward vector x 0.975), side_lying,
  prone_propped. Also: undo/redo (Ctrl+Z / Ctrl+Y, 50 snapshots),
  pose JSON now carries export settings (additive, version stays 1;
  import validates quaternions/morphs/camera instead of producing
  NaN), and export filenames are timestamped with the preset name.
  Existing presets and standing/supine/prone are numerically
  unchanged in FK simulation; browser regression (Depth 114,041 px
  max 244, supine bbox 73.3% x 85.0%, JSON round-trip 4.7e-8) and
  ControlNet follow-through for the six new presets are the pending
  final check before the 2026-12-24 milestone.

## How to use (viewer)

1. Open `posemannequin-viewer.html` in Chrome (single file, offline).
2. Pick a pose or preset, or pose manually with FK sliders / IK drag.
3. Export OpenPose + Depth + pose JSON in one click, and feed the
   OpenPose PNG to ControlNet in ComfyUI / Stable Diffusion.
   Lying poses switch to the overhead camera automatically.

- **Phase 2 four-party round (measured 2026-12-12):** bundle export
  (OpenPose PNG + Depth PNG + pose JSON in one click, now sharing one
  filename stem `posemannequin-<pose>-<camera>-<mm>mm-<timestamp>` and
  one metadata object: pose, camera preset, prompt viewpoint hint,
  FOV + 35mm-equivalent focal length, export settings — embedded as a
  PNG tEXt chunk with IDAT untouched, and in the pose JSON settings),
  camera FOV presets retuned to span 28-85mm equivalent (wide 46deg =
  28mm, standard 40deg = ~33mm default unchanged, tele 16deg = 85mm;
  auto-frame re-runs on switch, bbox height 85.0% and no clipping at
  all three, camera distance 2.11 / 2.45 / 6.19 m), and a tiptoe sole
  fix: the toe contact point now carries the toe vertex's lateral
  offset (+-0.055 m, feet splay outward), cutting the tiptoe ground
  error from 9.5 mm mesh penetration to -0.6 mm against the skinned
  mesh minimum (walking 12.7 -> 1.7 mm). Bundle vs individual export
  verified identical (draw ops, depth render conditions, PNG IDAT) for
  standing / supine-overhead / sitting; JSON round-trip error 4.7e-8.
  Browser pixel regression (standing Depth 114,041 px max 244) and
  ControlNet follow-through for wide/tele remain the pending check.

![Bundle export and FOV presets](phase2-4way-sheet-2026-12-12.jpg)
