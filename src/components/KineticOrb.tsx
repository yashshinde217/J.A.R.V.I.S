// src/components/KineticOrb.tsx
// The 3D Volumetric Plasma Orb — GPU-rendered via GLSL shaders

import { useRef, useMemo } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import { orbVertexShader, orbFragmentShader } from "../lib/shaders";
import type { OrbState } from "../hooks/useJarvisAPI";

interface KineticOrbProps {
  state: OrbState;
  radius?: number;
}

const STATE_INDEX: Record<OrbState, number> = {
  idle: 0,
  listening: 1,
  thinking: 2,
  executing: 3,
  alert: 4,
};

// Pulse speeds per state
const PULSE_SPEED: Record<OrbState, number> = {
  idle: 0.8,
  listening: 8.0,
  thinking: 2.5,
  executing: 1.8,
  alert: 5.0,
};

// Jitter amplitude per state
const JITTER: Record<OrbState, number> = {
  idle: 0.0,
  listening: 1.0,
  thinking: 0.3,
  executing: 0.1,
  alert: 0.7,
};

export function KineticOrb({ state, radius = 1 }: KineticOrbProps) {
  const meshRef = useRef<THREE.Mesh>(null!);
  const glowRef = useRef<THREE.Mesh>(null!);

  const uniforms = useMemo(
    () => ({
      u_time:      { value: 0 },
      u_state:     { value: 0 },
      u_intensity: { value: 0 },
      u_jitter:    { value: 0 },
      u_pulse:     { value: 0 },
      u_glow:      { value: 0.5 },
    }),
    []
  );

  useFrame(({ clock, camera }) => {
    const t = clock.getElapsedTime();
    const targetState = STATE_INDEX[state];
    const targetJitter = JITTER[state];
    const pulseSpeed = PULSE_SPEED[state];

    // Smooth state transitions
    uniforms.u_time.value = t;
    uniforms.u_state.value += (targetState - uniforms.u_state.value) * 0.06;
    uniforms.u_intensity.value += (targetState - uniforms.u_intensity.value) * 0.04;
    uniforms.u_jitter.value += (targetJitter - uniforms.u_jitter.value) * 0.08;
    uniforms.u_pulse.value = Math.sin(t * pulseSpeed) * 0.5 + 0.5;
    uniforms.u_glow.value = 0.4 + uniforms.u_pulse.value * 0.4;

    // Subtle idle rotation — pauses when busy
    if (meshRef.current) {
      const rotSpeed = state === "idle" ? 0.12 : 0.04;
      meshRef.current.rotation.y += rotSpeed * 0.016;
      meshRef.current.rotation.z += rotSpeed * 0.008;
    }

    // Glow sphere always faces camera (billboard)
    if (glowRef.current) {
      glowRef.current.quaternion.copy(camera.quaternion);
    }
  });

  return (
    <group>
      {/* Outer atmospheric glow — additive blend */}
      <mesh ref={glowRef} scale={[radius * 1.55, radius * 1.55, radius * 1.55]}>
        <planeGeometry args={[2, 2]} />
        <shaderMaterial
          transparent
          depthWrite={false}
          blending={THREE.AdditiveBlending}
          uniforms={uniforms}
          vertexShader={/* glsl */`
            varying vec2 v_uv;
            void main() {
              v_uv = uv;
              gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
            }
          `}
          fragmentShader={/* glsl */`
            uniform float u_state;
            uniform float u_pulse;
            varying vec2 v_uv;

            vec3 glowColor(float s) {
              if (s < 0.5)  return vec3(0.0, 0.898, 1.0);
              if (s < 1.5)  return vec3(0.8, 1.0,   1.0);
              if (s < 2.5)  return vec3(1.0, 0.769, 0.0);
              if (s < 3.5)  return vec3(0.0, 0.902, 0.463);
              return vec3(1.0, 0.09, 0.267);
            }

            void main() {
              float dist = length(v_uv - 0.5) * 2.0;
              float glow = pow(max(1.0 - dist, 0.0), 2.8);
              vec3 color = glowColor(u_state);
              float alpha = glow * (0.18 + u_pulse * 0.12);
              gl_FragColor = vec4(color, alpha);
            }
          `}
        />
      </mesh>

      {/* Core plasma sphere */}
      <mesh ref={meshRef}>
        <icosahedronGeometry args={[radius, 64]} />
        <shaderMaterial
          transparent
          depthWrite={false}
          side={THREE.FrontSide}
          uniforms={uniforms}
          vertexShader={orbVertexShader}
          fragmentShader={orbFragmentShader}
        />
      </mesh>

      {/* Inner hot core — additive */}
      <mesh>
        <icosahedronGeometry args={[radius * 0.55, 16]} />
        <shaderMaterial
          transparent
          depthWrite={false}
          blending={THREE.AdditiveBlending}
          uniforms={uniforms}
          vertexShader={/* glsl */`
            uniform float u_time;
            uniform float u_intensity;
            varying float v_n;
            void main() {
              float wobble = sin(position.x * 8.0 + u_time * 2.0)
                           * cos(position.y * 6.0 + u_time * 1.5) * 0.04;
              v_n = wobble + 0.5;
              gl_Position = projectionMatrix * modelViewMatrix
                          * vec4(position + normal * wobble, 1.0);
            }
          `}
          fragmentShader={/* glsl */`
            uniform float u_state;
            uniform float u_pulse;
            varying float v_n;

            vec3 coreColor(float s) {
              if (s < 0.5)  return vec3(0.4, 0.95, 1.0);
              if (s < 1.5)  return vec3(1.0, 1.0,  1.0);
              if (s < 2.5)  return vec3(1.0, 0.95, 0.5);
              if (s < 3.5)  return vec3(0.5, 1.0,  0.7);
              return vec3(1.0, 0.5, 0.3);
            }

            void main() {
              vec3 c = coreColor(u_state);
              float a = (0.25 + u_pulse * 0.15) * smoothstep(0.0, 1.0, v_n);
              gl_FragColor = vec4(c, a);
            }
          `}
        />
      </mesh>
    </group>
  );
}
