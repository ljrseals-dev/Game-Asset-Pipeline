"""Interactive viewers: desktop SimpleGui, Jupyter, or browser (three.js)."""
from __future__ import annotations

import os


def view_desktop(shape):
    from OCC.Display.SimpleGui import init_display
    display, start_display, _, _ = init_display()
    display.DisplayShape(shape, update=True)
    display.FitAll()
    start_display()


def view_jupyter(shape):
    from OCC.Display.WebGl.jupyter_renderer import JupyterRenderer
    r = JupyterRenderer(size=(800, 600))
    r.DisplayShape(shape)
    return r


_VIEWER_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>body{margin:0;overflow:hidden}</style></head>
<body>
<script type="importmap">
{"imports":{
  "three":"https://unpkg.com/three@0.160.0/build/three.module.js",
  "three/addons/":"https://unpkg.com/three@0.160.0/examples/jsm/"
}}
</script>
<script type="module">
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x111318);
const cam = new THREE.PerspectiveCamera(45, innerWidth/innerHeight, 0.1, 5000);
cam.position.set(180, 140, 180);

const renderer = new THREE.WebGLRenderer({antialias:true});
renderer.setSize(innerWidth, innerHeight);
renderer.setPixelRatio(devicePixelRatio);
document.body.appendChild(renderer.domElement);

scene.add(new THREE.AmbientLight(0xffffff, 0.6));
const d = new THREE.DirectionalLight(0xffffff, 1.2);
d.position.set(200, 300, 150); scene.add(d);

new GLTFLoader().load('__MODEL__', g => {
  const mat = new THREE.MeshStandardMaterial({
    color:0x66ccff, metalness:0.3, roughness:0.4,
    wireframe:false, flatShading:false });
  g.scene.traverse(o => { if (o.isMesh) o.material = mat; });
  scene.add(g.scene);
});

const controls = new OrbitControls(cam, renderer.domElement);
controls.enableDamping = true;

addEventListener('resize', () => {
  cam.aspect = innerWidth/innerHeight;
  cam.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});

(function loop(){
  requestAnimationFrame(loop);
  controls.update();
  renderer.render(scene, cam);
})();
</script></body></html>"""


def view_browser(shape, html_path="viewer.html", gltf_name="housing.glb"):
    """
    Write a self-contained three.js viewer that loads ``gltf_name`` from the
    same directory as ``html_path``.
    """
    os.makedirs(os.path.dirname(html_path) or ".", exist_ok=True)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(_VIEWER_HTML.replace("__MODEL__", gltf_name))
    return html_path
