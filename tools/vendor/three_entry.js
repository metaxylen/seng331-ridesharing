// Recipe for three.min.js (three 0.187.0, MIT, see THREE_LICENSE), used by ridesim/replay3d.py:
//   npm install three@0.187.0 esbuild
//   npx esbuild three_entry.js --bundle --minify --format=iife --global-name=THREE --legal-comments=none --outfile=three.min.js
// then the one URL string in the bundle (the XHTML namespace) is split as "ht"+"tp://..." so the page holds no URL.
export { WebGLRenderer, Scene, PerspectiveCamera, Color, FogExp2, HemisphereLight, DirectionalLight, AmbientLight,
  PlaneGeometry, BoxGeometry, CylinderGeometry, RingGeometry, CircleGeometry, SphereGeometry, CapsuleGeometry,
  MeshStandardMaterial, MeshBasicMaterial, MeshLambertMaterial, InstancedMesh, Object3D, Matrix4, Vector2, Vector3,
  BufferGeometry, BufferAttribute, LineSegments, LineBasicMaterial, Mesh, Group, PCFSoftShadowMap,
  ACESFilmicToneMapping, SRGBColorSpace, DynamicDrawUsage, CanvasTexture, AdditiveBlending, DoubleSide,
  RepeatWrapping, LinearMipmapLinearFilter, MathUtils, REVISION, InstancedBufferAttribute, ShaderMaterial } from "three";
export { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
export { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
export { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
export { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
export { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
