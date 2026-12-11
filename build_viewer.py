#!/usr/bin/env python3
"""Build posemannequin-viewer.html: single-file, offline.

Inlines Three.js r160 (vendor/three-0.160.0/, MIT, see LICENSE there and in
the generated file header) as base64 data: URIs in an import map, plus the
mannequin GLB as base64. No network access is needed to open the result.

One source rewrite is applied to GLTFLoader.js: its relative import
'../utils/BufferGeometryUtils.js' cannot resolve from a data: URI base, so
it is rewritten to the bare specifier 'three/addons/utils/BufferGeometryUtils.js',
which the import map points at the inlined module. Vendor files stay pristine.
"""
import base64
import hashlib
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
VENDOR = HERE / "vendor" / "three-0.160.0"
TEMPLATE = HERE / "viewer-template.html"
GLB = HERE / "mpfb" / "pm-female-shapekeys.glb"
OUT = HERE / "posemannequin-viewer.html"

# sha256 of the pinned three@0.160.0 files as fetched from unpkg.
PINNED = {
    "three.module.js": "76dea8151bc9352aef3528b4262e249b2604f62543828328db978d060d61a495",
    "GLTFLoader.js": "d073b438e6a07e1359741dd5d6c76c953420cc0d4fd84eb1bdde94315540e6a3",
    "OrbitControls.js": "5a44a9e86a2a0fb11933eed69bc2cd33c76a496854c1aed6ed776efa87d7b064",
    "BufferGeometryUtils.js": "9be041e96308775d00e2695cc607645b9a9b64fd7c0e759dd8f7c00a8d92becb",
    "LICENSE": "852e0e8699169bf9f6fdc6bda3e682d078dcbc738b5d33e74df594721bff271d",
}


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def main() -> int:
    html = TEMPLATE.read_text(encoding="utf-8")
    for name, want in PINNED.items():
        data = (VENDOR / name).read_bytes()
        got = hashlib.sha256(data).hexdigest()
        if got != want:
            print(f"hash mismatch {name}: {got} != {want}", file=sys.stderr)
            return 1
    gltf = (VENDOR / "GLTFLoader.js").read_text(encoding="utf-8")
    needle = "from '../utils/BufferGeometryUtils.js'"
    if gltf.count(needle) != 1:
        print("GLTFLoader relative import not found exactly once", file=sys.stderr)
        return 1
    gltf = gltf.replace(
        needle, "from 'three/addons/utils/BufferGeometryUtils.js'")
    repl = {
        "__THREE_B64__": b64((VENDOR / "three.module.js").read_bytes()),
        "__GLTFLOADER_B64__": b64(gltf.encode("utf-8")),
        "__ORBITCONTROLS_B64__": b64((VENDOR / "OrbitControls.js").read_bytes()),
        "__BUFFERGEOMETRYUTILS_B64__": b64(
            (VENDOR / "BufferGeometryUtils.js").read_bytes()),
        "__GLB_B64__": b64(GLB.read_bytes()),
    }
    for key, val in repl.items():
        if html.count(key) != 1:
            print(f"placeholder {key} count != 1", file=sys.stderr)
            return 1
        html = html.replace(key, val)
    for bad in ("http://", "https://", "unpkg", "__THREE_B64__", "__GLB_B64__"):
        if bad in html:
            print(f"forbidden string remains: {bad}", file=sys.stderr)
            return 1
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT} {OUT.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
