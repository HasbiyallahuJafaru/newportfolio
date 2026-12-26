import * as THREE from "three";

// A photographed sky over a pale studio table. The strip only covers the
// horizon to 40 degrees up, which is all the camera ever sees; the rest is
// filled in for reflections.

const FRAG = /* glsl */ `
varying vec3 vDir;
uniform sampler2D uMap; uniform float uTurn, uDusk, uLinear;
void main(){
  vec3 d = normalize(vDir);
  float el = asin(clamp(d.y, -1.0, 1.0)), az = atan(d.z, d.x) / 6.2831853 + uTurn;
  vec2 uv = vec2(fract(az), clamp(el / 0.698, 0.004, 0.996));
  vec3 c = texture2D(uMap, uv).rgb;
  c = pow(c, vec3(0.72));
  // lift it: a dry-season sky is paler than the camera's polarised one
  c = mix(c, vec3(0.80, 0.90, 0.97), 0.34 + 0.4 * smoothstep(0.16, 0.0, el));
  c = mix(c, vec3(0.42, 0.63, 0.86), smoothstep(0.6, 1.1, el));
  vec3 table = mix(vec3(0.885, 0.93, 0.95), vec3(0.79, 0.868, 0.91), smoothstep(0.0, -0.75, d.y));
  c = mix(table, c, smoothstep(-0.015, 0.05, el));
  vec3 night = mix(vec3(0.16, 0.19, 0.34), vec3(0.93, 0.55, 0.42), smoothstep(0.42, -0.02, el));
  night = mix(vec3(0.27, 0.29, 0.43), night, smoothstep(-0.12, 0.06, el));
  float lum = dot(c, vec3(0.3, 0.59, 0.11));
  c = mix(c, night * (0.55 + 0.6 * lum), uDusk);
  if (uLinear > 0.5) {
    c = pow(c, vec3(2.2)) * 1.25;
    c += vec3(9.0, 7.6, 5.6) * smoothstep(0.985, 0.998, dot(d, normalize(vec3(-0.62, 0.86, 0.5))));
  }
  gl_FragColor = vec4(c, 1.0);
}`;

export function createSky(map: THREE.Texture) {
  map.wrapS = THREE.RepeatWrapping;
  map.minFilter = map.magFilter = THREE.LinearFilter;
  map.generateMipmaps = false;
  const make = (linear: number) => new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, depthTest: false, toneMapped: false,
    uniforms: { uMap: { value: map }, uTurn: { value: 0 }, uDusk: { value: 0 }, uLinear: { value: linear } },
    vertexShader: "varying vec3 vDir;void main(){vDir=position;gl_Position=projectionMatrix*vec4(mat3(modelViewMatrix)*position,1.);}",
    fragmentShader: FRAG,
  });
  const geo = new THREE.SphereGeometry(20, 48, 32);
  const mat = make(0), envMat = make(1);
  const dome = new THREE.Mesh(geo, mat);
  dome.frustumCulled = false;
  dome.renderOrder = -10;
  return {
    dome,
    /** What glass and polished things mirror. */
    reflection(renderer: THREE.WebGLRenderer) {
      const pm = new THREE.PMREMGenerator(renderer), s = new THREE.Scene();
      s.add(new THREE.Mesh(geo, envMat));
      const rt = pm.fromScene(s, 0.01);
      pm.dispose();
      return rt;
    },
    set(turn: number, dusk: number) { mat.uniforms.uTurn.value = turn; mat.uniforms.uDusk.value = dusk; },
    dispose() { geo.dispose(); mat.dispose(); envMat.dispose(); map.dispose(); },
  };
}
