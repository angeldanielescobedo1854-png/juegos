// Estudio fotográfico: entorno HDR de cajas de luz, materiales de automóvil y render progresivo.
// En movimiento dibuja una imagen con MSAA; en reposo acumula muestras (subpíxel, luz de área, lente y suelo pulido).
import * as THREE from 'three';

const quadV = 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }';

export function studioEnvironment(renderer, size = 512) {
  const s = new THREE.Scene();
  const room = new THREE.Mesh(new THREE.SphereGeometry(40, 64, 48), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false,
    vertexShader: 'varying vec3 p; void main(){ p = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec3 p; void main(){ vec3 q = normalize(p); float y = q.y;
      float floorL = mix(.46, .13, smoothstep(0., -.40, y));                       // suelo claro que se apaga bajo el coche
      float wall = mix(.62, .34, smoothstep(.0, .75, y));                         // ciclorama: horizonte luminoso, techo oscuro
      float side = .72 + .28 * smoothstep(-.2, .9, abs(q.z));
      gl_FragColor = vec4(vec3(mix(floorL, wall * side, smoothstep(-.012, .012, y))), 1.); }`,
  }));
  s.add(room);
  const box = (w, h, pos, i, look = [0, .6, 0], soft = .12, tint = [1, 1, 1]) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.ShaderMaterial({
      side: THREE.DoubleSide, transparent: true, depthWrite: false, uniforms: { i: { value: new THREE.Color(...tint).multiplyScalar(i) }, s: { value: new THREE.Vector2(soft * Math.min(1, h / w), soft * Math.min(1, w / h)) } },
      vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: `varying vec2 u; uniform vec3 i; uniform vec2 s; void main(){ vec2 e = smoothstep(vec2(0.), s, u)*smoothstep(vec2(0.), s, 1.-u);
        vec2 c = u-.5; float core = 1.-.38*dot(c,c)*2.; gl_FragColor = vec4(i*core, e.x*e.y); }`,
    }));
    m.position.set(...pos); m.lookAt(...look); s.add(m);
  };
  box(3.4, 8.6, [0, 6.2, .2], 5.4, [0, 0, .2], .16);                                  // caja cenital grande
  box(.9, 9.5, [5.4, 5.2, 0], 5.2, [0, .4, 0], .3); box(.9, 9.5, [-5.4, 5.2, 0], 4.2, [0, .4, 0], .3);   // tiras a 45°
  box(15, 1.9, [11, 4.1, .6], 5.2, [0, .8, .6], .42); box(15, 1.9, [-11, 4.1, .6], 5.2, [0, .8, .6], .42);                 // lavado lateral
  box(4.6, 1.3, [4.2, 3.6, 11], 4.6); box(4.6, 1.3, [-5.0, 3.6, 10.5], 3.0);          // frontal
  box(6.5, 1.4, [2.0, 3.8, -11], 3.8);                                               // trasera
  const g = new THREE.PMREMGenerator(renderer), rt = g.fromScene(s, 0, .1, 100, { size }); g.dispose();
  return rt.texture;
}

const lift = { value: 0 };   // dentro del habitáculo se abre la oclusión horneada: el ojo se adapta a la penumbra

// Ajustes que glTF no expresa: oclusión especular horneada, viraje de la pintura metálica y vidrio con reflejo íntegro.
export function tuneMaterials(root, aniso = 8) {
  const seen = new Set();
  root.traverse(o => {
    if (!o.isMesh) return;
    const m = o.material, n = m.name, clear = /^(glass|lens)/.test(n);
    o.castShadow = !clear; o.receiveShadow = !/glass|lens|led/.test(n);
    if (clear) o.renderOrder = /lens/.test(n) ? 3 : 2;
    if (seen.has(m)) return; seen.add(m);
    for (const t of [m.normalMap, m.clearcoatNormalMap, m.map, m.roughnessMap]) if (t) t.anisotropy = aniso;
    const paint = /^paint/.test(n), hasAO = !!o.geometry.attributes.color;
    if (clear) { m.depthWrite = false; m.transparent = true; m.blending = THREE.CustomBlending; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor; m.blendSrcAlpha = THREE.OneFactor; m.blendDstAlpha = THREE.OneMinusSrcAlphaFactor; }
    m.onBeforeCompile = sh => {
      let f = sh.fragmentShader;
      if (hasAO && !paint) { sh.uniforms.lift = lift; f = 'uniform float lift;\n' + f.replace('#include <color_fragment>', 'diffuseColor.rgb *= mix(vColor.rgb, vec3(1.), lift);'); }
      if (paint) f = f.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        { float nv = saturate(dot(normalize(vNormal) * faceDirection, normalize(vViewPosition))); diffuseColor.rgb *= mix(.50, 1.16, pow(nv, 1.25)); }`);
      if (hasAO) f = f.replace('#include <aomap_fragment>', `#include <aomap_fragment>
        { float o = vColor.r; float so = saturate(o * 1.25 - .12); reflectedLight.indirectSpecular *= so;
        #ifdef USE_CLEARCOAT
          clearcoatSpecularIndirect *= so;
        #endif
        }`);
      if (clear) f = f.replace('#include <opaque_fragment>', `#include <opaque_fragment>
        gl_FragColor = vec4(totalDiffuse * diffuseColor.a + totalSpecular + totalEmissiveRadiance, diffuseColor.a);
        gl_FragColor.a = min(1., diffuseColor.a + dot(totalSpecular, vec3(.12)));`);
      sh.fragmentShader = f;
    };
    m.customProgramCacheKey = () => [paint, clear, hasAO].join();
    m.needsUpdate = true;
  });
}

const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };

export class Stage {
  constructor(canvas, { lite = false, samples = 48 } = {}) {
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.shadowMap.autoUpdate = false; r.autoClear = false;
    this.lite = lite; this.max = samples; this.n = 0; this.scene = new THREE.Scene(); this.scene.environment = studioEnvironment(r, lite ? 256 : 512);
    this.bg = new THREE.Color('#e3e4e6');
    const key = this.key = new THREE.DirectionalLight(0xffffff, 1.15); this.keyPos = new THREE.Vector3(3.2, 8.2, 3.6); key.position.copy(this.keyPos); key.castShadow = true;
    key.shadow.mapSize.setScalar(lite ? 1024 : 2048); const c = key.shadow.camera; c.left = c.bottom = -3.7; c.right = c.top = 3.7; c.near = 1; c.far = 18; key.shadow.bias = -.0003; key.shadow.normalBias = .012; key.shadow.radius = 4;
    this.scene.add(key, key.target);
    this.fill = new THREE.HemisphereLight(0xffffff, 0x8c8a88, 0); this.scene.add(this.fill);   // relleno solo para la vista del conductor
    // suelo: ciclorama con viñeta, sombra horneada y reflejo pulido
    this.floor = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: { sh: { value: null }, on: { value: 0 }, ext: { value: new THREE.Vector4(1, 1, 0, 0) }, mir: { value: 0 }, bg: { value: this.bg } },
      vertexShader: 'varying vec3 w; void main(){ vec4 p = modelMatrix*vec4(position,1.); w = p.xyz; gl_Position = projectionMatrix*viewMatrix*p; }',
      fragmentShader: `varying vec3 w; uniform sampler2D sh; uniform float on, mir; uniform vec4 ext; uniform vec3 bg;
        void main(){ vec2 q = vec2((w.x - ext.z)/ext.x, (w.z - ext.w)/ext.y); float s = 0.;
          if (on > .5 && abs(q.x) < .5 && abs(q.y) < .5) s = texture2D(sh, vec2(.5 - q.x, .5 - q.y)).r;
          float d = length(w.xz * vec2(1., .72)); vec3 c = bg * mix(1.03, 1., smoothstep(1.5, 9., d));
          c *= 1. - .93 * pow(s, 1.12);
          vec3 V = normalize(cameraPosition - w); float fr = .018 + .14 * pow(1. - saturate(V.y), 5.);
          gl_FragColor = vec4(c, 1. - mir * fr * (1. - .6 * s)); }`.replace('void main', 'float saturate(float x){ return clamp(x,0.,1.); }\nvoid main'),
    }));
    this.floor.rotation.x = -Math.PI / 2; this.floor.renderOrder = -5; this.scene.add(this.floor);
    this.mirror = new THREE.Group(); this.mirror.scale.y = -1; this.scene.add(this.mirror); this.car = null; this.levels = []; this.level = -1;
    // composición
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.qs = new THREE.Scene(); this.q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.q.frustumCulled = false; this.qs.add(this.q);
    this.mix = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { t: { value: null }, a: { value: 1 } }, vertexShader: quadV, fragmentShader: 'varying vec2 u; uniform sampler2D t; uniform float a; void main(){ gl_FragColor = vec4(min(texture2D(t,u).rgb, vec3(7.)), a); }' });
    this.out = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { t: { value: null }, px: { value: new THREE.Vector2() } }, vertexShader: quadV, toneMapped: true, fragmentShader: `varying vec2 u; uniform sampler2D t; uniform vec2 px;
      void main(){ vec3 c = texture2D(t,u).rgb; vec3 g = vec3(0.); for (int i=0;i<12;i++){ float a = float(i)*2.39996, r = sqrt(float(i)+.5)*3.2; g += max(texture2D(t, u + vec2(cos(a),sin(a))*r*px).rgb - 1.6, 0.); } c += min(g/12., vec3(2.))*.10;
        vec2 v = u - .5; c *= 1. - .16*dot(v,v); gl_FragColor = vec4(c,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
    r.toneMapping = THREE.NeutralToneMapping; r.toneMappingExposure = 1.0; this._v = new THREE.Vector3(); this._c = null;
  }
  resize(w, h, dpr) {
    const r = this.renderer; r.setPixelRatio(dpr); r.setSize(w, h, false); const W = Math.round(w * dpr), H = Math.round(h * dpr); this.w = W; this.h = H; this.rt?.dispose(); this.acc?.dispose();
    this.rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4, depthBuffer: true }); this.acc = new THREE.WebGLRenderTarget(W, H, { type: r.extensions.has('EXT_color_buffer_float') && r.extensions.has('EXT_float_blend') ? THREE.FloatType : THREE.HalfFloatType, depthBuffer: false });
    this.out.uniforms.px.value.set(1 / W, 1 / H); this.reset();
  }
  // niveles de detalle: levels[0] = completo; se muestra uno cada vez
  setCar(root, shadowTex, ext) {
    if (this.car) this.scene.remove(this.car); this.mirror.clear(); this.levels = []; this.car = null;
    if (root) { this.car = new THREE.Group(); this.scene.add(this.car); this.addLevel(0, root); this.show(0); }
    const u = this.floor.material.uniforms; u.sh.value = shadowTex; u.on.value = shadowTex ? 1 : 0; if (ext) u.ext.value.set(...ext); u.mir.value = this.lite || !root ? 0 : 1;
  }
  setCabin(on) { this.cabin = on; this.mirror.visible = !on; this.renderer.toneMappingExposure = on ? 1.25 : 1; this.fill.intensity = on ? 2.2 : 0; lift.value = on ? .75 : 0; this.bg.set(on ? '#c3c8ce' : '#e3e4e6'); this.shadows(); this.reset(); }
  addLevel(i, root) {   // el vidrio reflejado se dibuja antes que el suelo

    let m = null; this.car.add(root); if (!this.lite) { m = root.clone(true); m.traverse(o => { if (!o.isMesh) return; o.castShadow = o.receiveShadow = false; if (o.material.transparent) o.renderOrder -= 12; }); this.mirror.add(m); }
    this.levels[i] = { root, m }; root.visible = false; if (m) m.visible = false;
  }
  show(i) {
    if (this.level === i && this.levels[i]?.root.visible) return; this.level = i; this.levels.forEach((l, k) => { l.root.visible = k === i; if (l.m) l.m.visible = k === i; }); this.shadows(); this.reset();
  }
  shadows() { this.renderer.shadowMap.needsUpdate = true; }
  reset() { this.n = 0; }
  get done() { return this.n >= this.max; }
  // moving: una sola muestra; en reposo, sigue refinando
  render(camera, focus, moving) {
    const r = this.renderer, i = this.n; if (moving) this.n = 0; if (this.n >= this.max) return false;
    const k = this.n, jx = k ? halton(k, 2) - .5 : 0, jy = k ? halton(k, 3) - .5 : 0, a = 2 * Math.PI * halton(k + 1, 5), q = Math.sqrt(halton(k + 1, 7));
    camera.setViewOffset(this.w, this.h, jx, jy, this.w, this.h); const p0 = camera.position.clone(), q0 = camera.quaternion.clone();
    if (k) {   // lente: apertura pequeña, enfocada en el vehículo
      const R = .0045 * p0.distanceTo(focus) / 6, e = camera.matrixWorld.elements; camera.position.addScaledVector(this._v.set(e[0], e[1], e[2]), Math.cos(a) * q * R).addScaledVector(this._v.set(e[4], e[5], e[6]), Math.sin(a) * q * R);
      const f = camera.position.clone().sub(p0), dir = this._v.set(0, 0, -1).applyQuaternion(q0).multiplyScalar(p0.distanceTo(focus) * .86); camera.quaternion.copy(q0); const u = Math.atan2(f.dot(new THREE.Vector3(e[0], e[1], e[2])), dir.length()), v = Math.atan2(f.dot(new THREE.Vector3(e[4], e[5], e[6])), dir.length()); camera.rotateY(u); camera.rotateX(-v);
      this.key.position.copy(this.keyPos).add(this._v.set((halton(k, 5) - .5) * 5.2, 0, (halton(k, 7) - .5) * 7.0)); r.shadowMap.needsUpdate = true;
      this.mirror.rotation.set((halton(k, 11) - .5) * .05, 0, (halton(k, 13) - .5) * .05);
    } else { this.key.position.copy(this.keyPos); this.mirror.rotation.set(0, 0, 0); if (i) r.shadowMap.needsUpdate = true; }
    { const e = this.cabin ? 0 : Math.max(0, (p0.y - focus.y) / p0.distanceTo(focus) - .55) / .45; this.scene.environmentIntensity = 1 - .50 * e * e * (3 - 2 * e); this.key.intensity = 1.15 * (1 - .45 * e); }   // desde arriba la caja cenital se refleja de lleno: se cierra el diafragma
    camera.updateMatrixWorld(); r.setRenderTarget(this.rt); r.setClearColor(this.bg, 1); r.clear(); 
    r.toneMapping = THREE.NoToneMapping; r.render(this.scene, camera);
    camera.position.copy(p0); camera.quaternion.copy(q0); camera.clearViewOffset(); camera.updateMatrixWorld();
    this.q.material = this.mix; this.mix.uniforms.t.value = this.rt.texture; this.mix.uniforms.a.value = 1 / (k + 1); r.setRenderTarget(this.acc); r.render(this.qs, this.cam);
    r.toneMapping = THREE.NeutralToneMapping; this.q.material = this.out; this.out.uniforms.t.value = this.acc.texture; r.setRenderTarget(null); r.render(this.qs, this.cam); this.n = k + 1; return true;
  }
}

export const VIEWS = {           // posición relativa (x = izquierda del vehículo, y arriba, z = frente)
  'tres-cuartos-delantera': [.66, .19, .84], frontal: [0, .11, 1], lateral: [1, .07, 0], 'tres-cuartos-trasera': [.66, .21, -.84], trasera: [0, .13, -1], superior: [.0001, 1, 0],
};
