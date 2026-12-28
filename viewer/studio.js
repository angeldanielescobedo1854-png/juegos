// Estudio fotográfico: entorno de cajas de luz generado por geometría (sin archivos HDR externos).
import * as THREE from 'three';

export function studioEnvironment(renderer) {
  const s = new THREE.Scene();
  const room = new THREE.Mesh(new THREE.SphereGeometry(40, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false,
    vertexShader: 'varying vec3 p; void main(){ p = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec3 p; void main(){ float y = p.y;
      vec3 lo = vec3(.205), hz = vec3(.177), wall = vec3(.452), top = vec3(.212);
      vec3 c = mix(hz, lo, smoothstep(.0,-.45,y)); c = mix(c, wall, smoothstep(.0,.24,y)); c = mix(c, top, smoothstep(.28,.85,y)); gl_FragColor = vec4(c,1.); }`,
  }));
  s.add(room);
  const box = (w, h, x, y, z, i, tx = 0, ty = .6, tz = 0) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.ShaderMaterial({
      side: THREE.DoubleSide, transparent: true, uniforms: { i: { value: i } },
      vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: 'varying vec2 u; uniform float i; void main(){ vec2 d = smoothstep(vec2(0.),vec2(.10),u)*smoothstep(vec2(0.),vec2(.10),1.-u); float a=d.x*d.y; gl_FragColor = vec4(vec3(i)*mix(.82,1.,u.y),a); }',
    }));
    m.position.set(x, y, z); m.lookAt(tx, ty, tz); s.add(m);
  };
  box(2.6, 15, 0, 11, 0, 5.2, 0, 0, 0);             // techo: tira central y dos laterales
  box(1.3, 15, 6.2, 9.5, 0, 4.6, 0, 0, 0);
  box(1.3, 15, -6.2, 9.5, 0, 4.0, 0, 0, 0);
  box(17, 2.2, 14, 5.4, 1, 4.6);                    // laterales
  box(17, 2.2, -14, 5.4, 1, 4.0);
  box(8, 2.4, 5, 5.0, 16, 4.6);                      // frontal
  box(8, 2.4, -4, 5.0, -16, 4.2);                    // trasera
  const g = new THREE.PMREMGenerator(renderer);
  const rt = g.fromScene(s, .012, .1, 100); g.dispose();
  return rt.texture;
}

export function studioLights(scene) {
  const key = new THREE.DirectionalLight(0xffffff, 1.0); key.position.set(3.5, 7.5, 4.5); key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048); const c = key.shadow.camera; c.left = c.bottom = -3.6; c.right = c.top = 3.6; c.near = 1; c.far = 18; key.shadow.bias = -.0004; key.shadow.normalBias = .02; key.shadow.radius = 6;
  const rim = new THREE.DirectionalLight(0xffffff, .35); rim.position.set(-5, 5, -5);
  scene.add(key, rim); return key;
}

// Sombra de contacto suave, dibujada analíticamente bajo el vehículo.
export function contactShadow(len, wid) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(wid * 2.2, len * 1.5), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { h: { value: new THREE.Vector2(wid / 2 * .94, len / 2 * .965) } },
    vertexShader: 'varying vec2 p; void main(){ p=position.xy; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec2 p; uniform vec2 h; float b(vec2 q, vec2 e, float r){ vec2 d=abs(q)-e+r; return length(max(d,0.))+min(max(d.x,d.y),0.)-r; }
      void main(){ float d=b(p,h,.35); float a=.80*(1.-smoothstep(-.34,.14,d))+.22*(1.-smoothstep(-.1,.75,d)); gl_FragColor=vec4(.03,.032,.036,a*.92); }`,
  }));
  m.rotation.x = -Math.PI / 2; m.position.y = .002; m.renderOrder = -1; return m;
}

export function tuneMaterials(root, maxAniso = 4) {
  root.traverse(o => {
    if (!o.isMesh) return;
    const m = o.material, n = m.name;
    o.castShadow = !/glass|lens/.test(n); o.receiveShadow = !/glass|lens|led/.test(n);
    if (m.normalMap) m.normalMap.anisotropy = maxAniso;
    if (/glass|lens/.test(n)) { m.depthWrite = false; m.envMapIntensity = 1.25; o.renderOrder = /lens/.test(n) ? 3 : 2; }
  });
}

export const VIEWS = {           // posición relativa (x = izquierda del vehículo, y arriba, z = frente)
  'tres-cuartos-delantera': [.62, .26, .86], frontal: [0, .13, 1], lateral: [1, .10, 0], 'tres-cuartos-trasera': [.62, .28, -.86], trasera: [0, .15, -1], superior: [.0001, 1, 0],
};
