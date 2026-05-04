// src/lib/shaders.ts
// Liquid plasma / volumetric gas shaders for the Kinetic Core Orb

export const orbVertexShader = /* glsl */ `
  uniform float u_time;
  uniform float u_intensity;   // 0=idle, 1=listening, 2=thinking, 3=executing, 4=alert
  uniform float u_jitter;      // surface jitter amount

  varying vec3 v_normal;
  varying vec3 v_position;
  varying float v_noise;

  // Simplex-style 3D noise
  vec3 mod289(vec3 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
  vec4 mod289(vec4 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
  vec4 permute(vec4 x) { return mod289(((x*34.0)+1.0)*x); }
  vec4 taylorInvSqrt(vec4 r) { return 1.79284291400159 - 0.85373472095314 * r; }

  float snoise(vec3 v) {
    const vec2 C = vec2(1.0/6.0, 1.0/3.0);
    const vec4 D = vec4(0.0, 0.5, 1.0, 2.0);
    vec3 i  = floor(v + dot(v, C.yyy));
    vec3 x0 = v - i + dot(i, C.xxx);
    vec3 g = step(x0.yzx, x0.xyz);
    vec3 l = 1.0 - g;
    vec3 i1 = min(g.xyz, l.zxy);
    vec3 i2 = max(g.xyz, l.zxy);
    vec3 x1 = x0 - i1 + C.xxx;
    vec3 x2 = x0 - i2 + C.yyy;
    vec3 x3 = x0 - D.yyy;
    i = mod289(i);
    vec4 p = permute(permute(permute(
      i.z + vec4(0.0, i1.z, i2.z, 1.0))
      + i.y + vec4(0.0, i1.y, i2.y, 1.0))
      + i.x + vec4(0.0, i1.x, i2.x, 1.0));
    float n_ = 0.142857142857;
    vec3 ns = n_ * D.wyz - D.xzx;
    vec4 j = p - 49.0 * floor(p * ns.z * ns.z);
    vec4 x_ = floor(j * ns.z);
    vec4 y_ = floor(j - 7.0 * x_);
    vec4 x = x_ *ns.x + ns.yyyy;
    vec4 y = y_ *ns.x + ns.yyyy;
    vec4 h = 1.0 - abs(x) - abs(y);
    vec4 b0 = vec4(x.xy, y.xy);
    vec4 b1 = vec4(x.zw, y.zw);
    vec4 s0 = floor(b0)*2.0 + 1.0;
    vec4 s1 = floor(b1)*2.0 + 1.0;
    vec4 sh = -step(h, vec4(0.0));
    vec4 a0 = b0.xzyw + s0.xzyw*sh.xxyy;
    vec4 a1 = b1.xzyw + s1.xzyw*sh.zzww;
    vec3 p0 = vec3(a0.xy, h.x);
    vec3 p1 = vec3(a0.zw, h.y);
    vec3 p2 = vec3(a1.xy, h.z);
    vec3 p3 = vec3(a1.zw, h.w);
    vec4 norm = taylorInvSqrt(vec4(dot(p0,p0), dot(p1,p1), dot(p2,p2), dot(p3,p3)));
    p0 *= norm.x; p1 *= norm.y; p2 *= norm.z; p3 *= norm.w;
    vec4 m = max(0.6 - vec4(dot(x0,x0), dot(x1,x1), dot(x2,x2), dot(x3,x3)), 0.0);
    m = m * m;
    return 42.0 * dot(m*m, vec4(dot(p0,x0), dot(p1,x1), dot(p2,x2), dot(p3,x3)));
  }

  void main() {
    v_normal = normal;
    v_position = position;

    // Speed varies by state: idle=0.4, listening=3.0, thinking=1.8, executing=1.0
    float speed = 0.4 + u_intensity * 0.8;
    float t = u_time * speed;

    // Multi-octave noise for organic displacement
    float noise1 = snoise(position * 1.8 + vec3(t * 0.7, t * 0.5, t * 0.3));
    float noise2 = snoise(position * 3.5 + vec3(-t * 0.4, t * 0.6, -t * 0.5)) * 0.5;
    float noise3 = snoise(position * 6.0 + vec3(t * 0.3, -t * 0.8, t * 0.2)) * 0.25;

    float combined = noise1 + noise2 + noise3;
    v_noise = combined;

    // Displacement — higher in listening state (jitter)
    float displacement = combined * (0.06 + u_jitter * 0.18);
    vec3 newPos = position + normal * displacement;

    gl_Position = projectionMatrix * modelViewMatrix * vec4(newPos, 1.0);
  }
`;

export const orbFragmentShader = /* glsl */ `
  uniform float u_time;
  uniform float u_state;       // 0=idle, 1=listening, 2=thinking, 3=executing, 4=alert
  uniform float u_pulse;       // breathing 0→1 oscillation
  uniform float u_glow;        // outer glow intensity

  varying vec3 v_normal;
  varying vec3 v_position;
  varying float v_noise;

  // State color palettes
  // 0 idle:      cyan #00e5ff / deep blue #001aff
  // 1 listening: white #ffffff / electric cyan #00ffff
  // 2 thinking:  gold #ffc400 / amber #ff6d00
  // 3 executing: emerald #00e676 / teal #1de9b6
  // 4 alert:     red #ff1744 / orange #ff6d00

  vec3 stateColorA(float s) {
    if (s < 0.5)  return vec3(0.0,  0.898, 1.0);    // idle: cyan
    if (s < 1.5)  return vec3(1.0,  1.0,   1.0);    // listening: white
    if (s < 2.5)  return vec3(1.0,  0.769, 0.0);    // thinking: gold
    if (s < 3.5)  return vec3(0.0,  0.902, 0.463);  // executing: emerald
    return vec3(1.0, 0.09, 0.267);                   // alert: red
  }
  vec3 stateColorB(float s) {
    if (s < 0.5)  return vec3(0.0,  0.102, 1.0);    // idle: deep blue
    if (s < 1.5)  return vec3(0.0,  1.0,   1.0);    // listening: electric cyan
    if (s < 2.5)  return vec3(1.0,  0.427, 0.0);    // thinking: amber
    if (s < 3.5)  return vec3(0.114,0.914, 0.714);  // executing: teal
    return vec3(1.0, 0.427, 0.0);                    // alert: orange
  }

  void main() {
    vec3 colorA = stateColorA(u_state);
    vec3 colorB = stateColorB(u_state);

    // Swirl mix driven by noise + time
    float swirlSpeed = 0.3 + u_state * 0.4;
    float mixer = v_noise * 0.5 + 0.5
      + sin(u_time * swirlSpeed + v_position.y * 3.0) * 0.2;
    mixer = clamp(mixer, 0.0, 1.0);
    vec3 baseColor = mix(colorA, colorB, mixer);

    // Fresnel rim — stronger glow on edges
    vec3 viewDir = normalize(cameraPosition - v_position);
    float fresnel = pow(1.0 - max(dot(v_normal, viewDir), 0.0), 3.0);
    vec3 rimColor = colorA * (1.2 + u_glow * 0.8);

    vec3 finalColor = mix(baseColor, rimColor, fresnel * (0.5 + u_glow * 0.5));

    // Brightness pulse (breathing for idle, rapid flash for listening)
    float brightness = 0.85 + u_pulse * 0.15;
    finalColor *= brightness;

    // Inner luminosity from noise
    float luminosity = smoothstep(-0.3, 0.8, v_noise);
    finalColor += colorA * luminosity * 0.15;

    // Alpha: solid core, semi-transparent edges
    float alpha = mix(0.92, 0.65, fresnel);

    gl_FragColor = vec4(finalColor, alpha);
  }
`;
