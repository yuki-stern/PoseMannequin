# PoseMannequin

A drawing-mannequin posing tool for AI image generation. Pose a mannequin,
export the skeleton as OpenPose / ControlNet data, and use it to guide
image generation (ComfyUI / Stable Diffusion).

デッサン人形のポーズツール。マネキンにポーズを付け、OpenPose / ControlNet
用の骨格データを書き出し、画像生成（ComfyUI / Stable Diffusion）の
ガイドに使います。

## Preview

![3D standing](demo/pm3d-standing.png)
*3D mannequin (correct 7.5-head proportions) — standing*

![3D lying poses](demo/pm3d-supine_knee_up.png)
*3D mannequin — supine with knees up (one of the three lying presets)*

## Status

- **v0.1 (working):** single-file HTML posing tool, OpenPose export.
  Open `posemannequin.html` in Chrome — no server, no build step.
- **3D extension (in progress):** a correct-proportion 3D mannequin
  renderer (7.5 heads, Python + trimesh + pyrender) in `3d/`.
  It renders white-background portrait PNGs (832×1216) for use as
  ComfyUI img2img bases.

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

### Demo images

- [Standing](demo/pm3d-standing.png)
- [Supine (knees up)](demo/pm3d-supine_knee_up.png)
- [Side lying](demo/pm3d-side_lying.png)
- [Prone](demo/pm3d-prone.png)

All outputs are white-background PNGs (832×1216) intended as ComfyUI img2img bases.

## Design

PoseMannequin was designed jointly with Grok (xAI) through design
consultation: the posing model, the FK structure, the proportion system
(7.5 heads), and the mesh generation approach were worked out together
with Grok. The implementation is by the author.

Grok（xAI）との設計相談を通じて共同で設計しています。ポージングの
仕組み、FK構造、プロポーション体系（7.5頭身）、メッシュ生成の方針は
Grokと一緒に固めました。実装は作者によるものです。

## License

MIT License (see `LICENSE`). Proposed — the author confirms the final
license on publication.
