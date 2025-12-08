"use client"

import { useRef, useMemo } from "react"
import { useFrame, extend } from "@react-three/fiber"
import { shaderMaterial } from "@react-three/drei"
import * as THREE from "three"
import { useControls } from "leva"

const OceanMaterial = shaderMaterial(
  {
    uTime: 0,
    uDepthColor: new THREE.Color("#002b3d"),
    uSurfaceColor: new THREE.Color("#66a6ff"),
    uColorOffset: 0.08,
    uColorMultiplier: 5.0,
    uBigWavesElevation: 0.2,
    uBigWavesFrequency: new THREE.Vector2(4.0, 1.5),
    uBigWavesSpeed: 0.75,
    uSmallWavesElevation: 0.15,
    uSmallWavesFrequency: 3.0,
    uSmallWavesSpeed: 0.2,
    uSmallIterations: 4.0,
    uFresnelStrength: 0.4,
    uFoamThreshold: 0.15,
    uFoamIntensity: 0.8,
    uSparkleIntensity: 0.3,
    opacity: 0.9,
  },
  `
    uniform float uTime;
    uniform float uBigWavesElevation;
    uniform vec2 uBigWavesFrequency;
    uniform float uBigWavesSpeed;
    uniform float uSmallWavesElevation;
    uniform float uSmallWavesFrequency;
    uniform float uSmallWavesSpeed;
    uniform float uSmallIterations;
    uniform float uFresnelStrength;
    uniform float uFoamThreshold;
    uniform float uFoamIntensity;
    uniform float uSparkleIntensity;

    varying float vElevation;
    varying vec3 vPosition;
    varying vec3 vNormal;

    // Classic Perlin 3D Noise by Stefan Gustavson
    vec4 permute(vec4 x) {
        return mod(((x*34.0)+1.0)*x, 289.0);
    }
    
    vec4 taylorInvSqrt(vec4 r) {
        return 1.79284291400159 - 0.85373472095314 * r;
    }
    
    vec3 fade(vec3 t) {
        return t*t*t*(t*(t*6.0-15.0)+10.0);
    }

    float cnoise(vec3 P) {
        vec3 Pi0 = floor(P);
        vec3 Pi1 = Pi0 + vec3(1.0);
        Pi0 = mod(Pi0, 289.0);
        Pi1 = mod(Pi1, 289.0);
        vec3 Pf0 = fract(P);
        vec3 Pf1 = Pf0 - vec3(1.0);
        vec4 ix = vec4(Pi0.x, Pi1.x, Pi0.x, Pi1.x);
        vec4 iy = vec4(Pi0.yy, Pi1.yy);
        vec4 iz0 = Pi0.zzzz;
        vec4 iz1 = Pi1.zzzz;

        vec4 ixy = permute(permute(ix) + iy);
        vec4 ixy0 = permute(ixy + iz0);
        vec4 ixy1 = permute(ixy + iz1);

        vec4 gx0 = ixy0 / 7.0;
        vec4 gy0 = fract(floor(gx0) / 7.0) - 0.5;
        gx0 = fract(gx0);
        vec4 gz0 = vec4(0.5) - abs(gx0) - abs(gy0);
        vec4 sz0 = step(gz0, vec4(0.0));
        gx0 -= sz0 * (step(0.0, gx0) - 0.5);
        gy0 -= sz0 * (step(0.0, gy0) - 0.5);

        vec4 gx1 = ixy1 / 7.0;
        vec4 gy1 = fract(floor(gx1) / 7.0) - 0.5;
        gx1 = fract(gx1);
        vec4 gz1 = vec4(0.5) - abs(gx1) - abs(gy1);
        vec4 sz1 = step(gz1, vec4(0.0));
        gx1 -= sz1 * (step(0.0, gx1) - 0.5);
        gy1 -= sz1 * (step(0.0, gy1) - 0.5);

        vec3 g000 = vec3(gx0.x,gy0.x,gz0.x);
        vec3 g100 = vec3(gx0.y,gy0.y,gz0.y);
        vec3 g010 = vec3(gx0.z,gy0.z,gz0.z);
        vec3 g110 = vec3(gx0.w,gy0.w,gz0.w);
        vec3 g001 = vec3(gx1.x,gy1.x,gz1.x);
        vec3 g101 = vec3(gx1.y,gy1.y,gz1.y);
        vec3 g011 = vec3(gx1.z,gy1.z,gz1.z);
        vec3 g111 = vec3(gx1.w,gy1.w,gz1.w);

        vec4 norm0 = taylorInvSqrt(vec4(dot(g000, g000), dot(g010, g010), dot(g100, g100), dot(g110, g110)));
        g000 *= norm0.x;
        g010 *= norm0.y;
        g100 *= norm0.z;
        g110 *= norm0.w;
        vec4 norm1 = taylorInvSqrt(vec4(dot(g001, g001), dot(g011, g011), dot(g101, g101), dot(g111, g111)));
        g001 *= norm1.x;
        g011 *= norm1.y;
        g101 *= norm1.z;
        g111 *= norm1.w;

        float n000 = dot(g000, Pf0);
        float n100 = dot(g100, vec3(Pf1.x, Pf0.yz));
        float n010 = dot(g010, vec3(Pf0.x, Pf1.y, Pf0.z));
        float n110 = dot(g110, vec3(Pf1.xy, Pf0.z));
        float n001 = dot(g001, vec3(Pf0.xy, Pf1.z));
        float n101 = dot(g101, vec3(Pf1.x, Pf0.y, Pf1.z));
        float n011 = dot(g011, vec3(Pf0.x, Pf1.yz));
        float n111 = dot(g111, Pf1);

        vec3 fade_xyz = fade(Pf0);
        vec4 n_z = mix(vec4(n000, n100, n010, n110), vec4(n001, n101, n011, n111), fade_xyz.z);
        vec2 n_yz = mix(n_z.xy, n_z.zw, fade_xyz.y);
        float n_xyz = mix(n_yz.x, n_yz.y, fade_xyz.x); 
        return 2.2 * n_xyz;
    }

    void main() {
        vec4 modelPosition = modelMatrix * vec4(position, 1.0);
        vPosition = modelPosition.xyz;

        // Big waves elevation
        float elevation = sin(modelPosition.x * uBigWavesFrequency.x + uTime * uBigWavesSpeed) *
                          sin(modelPosition.z * uBigWavesFrequency.y + uTime * uBigWavesSpeed) *
                          uBigWavesElevation;

        // Small waves with Perlin noise
        for(float i = 1.0; i <= uSmallIterations; i++) {
            elevation -= abs(cnoise(vec3(modelPosition.xz * uSmallWavesFrequency * i, uTime * uSmallWavesSpeed)) * uSmallWavesElevation / i);
        }
        
        modelPosition.y += elevation;

        // Calculate normal for lighting
        float delta = 0.1;
        vec3 positionA = vec3(modelPosition.x + delta, 0.0, modelPosition.z);
        vec3 positionB = vec3(modelPosition.x, 0.0, modelPosition.z + delta);
        
        float elevationA = sin(positionA.x * uBigWavesFrequency.x + uTime * uBigWavesSpeed) *
                          sin(positionA.z * uBigWavesFrequency.y + uTime * uBigWavesSpeed) *
                          uBigWavesElevation;
        float elevationB = sin(positionB.x * uBigWavesFrequency.x + uTime * uBigWavesSpeed) *
                          sin(positionB.z * uBigWavesFrequency.y + uTime * uBigWavesSpeed) *
                          uBigWavesElevation;
        
        positionA.y += elevationA;
        positionB.y += elevationB;
        
        vec3 toA = normalize(positionA - modelPosition.xyz);
        vec3 toB = normalize(positionB - modelPosition.xyz);
        vNormal = normalize(cross(toA, toB));

        vec4 viewPosition = viewMatrix * modelPosition;
        vec4 projectedPosition = projectionMatrix * viewPosition;
        gl_Position = projectedPosition;

        vElevation = elevation;
    }
  `,
  `
    uniform vec3 uDepthColor;
    uniform vec3 uSurfaceColor;
    uniform float uColorOffset;
    uniform float uColorMultiplier;
    uniform float uTime;
    uniform float uFresnelStrength;
    uniform float uFoamThreshold;
    uniform float uFoamIntensity;
    uniform float uSparkleIntensity;

    varying float vElevation;
    varying vec3 vPosition;
    varying vec3 vNormal;

    void main() {
        float mixStrength = (vElevation + uColorOffset) * uColorMultiplier;
        vec3 color = mix(uDepthColor, uSurfaceColor, mixStrength);
        
        // Add fresnel effect for realistic water appearance
        vec3 viewDirection = normalize(cameraPosition - vPosition);
        float fresnel = pow(1.0 - max(dot(vNormal, viewDirection), 0.0), 3.0);
        color = mix(color, vec3(0.8, 0.95, 1.0), fresnel * uFresnelStrength);
        
        // Add foam on wave peaks
        float foam = smoothstep(uFoamThreshold, uFoamThreshold + 0.1, vElevation);
        color = mix(color, vec3(1.0, 1.0, 1.0), foam * uFoamIntensity);
        
        // Add subtle sparkles
        float sparkle = sin(vPosition.x * 50.0 + uTime * 2.0) * sin(vPosition.z * 50.0 + uTime * 2.0);
        sparkle = smoothstep(0.98, 1.0, sparkle);
        color += sparkle * uSparkleIntensity;
        
        gl_FragColor = vec4(color, 0.9);
    }
  `,
)

extend({ OceanMaterial })

interface OceanWithControlsProps {
  bounds: {
    minLat: number
    maxLat: number
    minLon: number
    maxLon: number
  }
}

export function OceanWithControls({ bounds }: OceanWithControlsProps) {
  const meshRef = useRef<THREE.Mesh>(null)
  const materialRef = useRef<any>(null)

  const {
    depthColor,
    surfaceColor,
    colorOffset,
    colorMultiplier,
    bigWavesElevation,
    bigWavesFrequencyX,
    bigWavesFrequencyY,
    bigWavesSpeed,
    smallWavesElevation,
    smallWavesFrequency,
    smallWavesSpeed,
    smallIterations,
    fresnelStrength,
    foamThreshold,
    foamIntensity,
    sparkleIntensity,
    transparency,
  } = useControls("Ocean Shader", {
    // Color Controls
    depthColor: { value: "#002b3d", label: "Deep Water Color" },
    surfaceColor: { value: "#66a6ff", label: "Surface Color" },
    colorOffset: { value: 0.08, min: -0.5, max: 0.5, step: 0.01, label: "Color Offset" },
    colorMultiplier: { value: 5.0, min: 0, max: 10, step: 0.1, label: "Color Intensity" },

    // Big Waves Controls
    bigWavesElevation: { value: 0.2, min: 0, max: 1, step: 0.01, label: "Wave Height" },
    bigWavesFrequencyX: { value: 4.0, min: 0.1, max: 10, step: 0.1, label: "Wave Frequency X" },
    bigWavesFrequencyY: { value: 1.5, min: 0.1, max: 10, step: 0.1, label: "Wave Frequency Y" },
    bigWavesSpeed: { value: 0.75, min: 0, max: 3, step: 0.05, label: "Wave Speed" },

    // Small Waves Controls
    smallWavesElevation: { value: 0.15, min: 0, max: 0.5, step: 0.01, label: "Detail Wave Height" },
    smallWavesFrequency: { value: 3.0, min: 0.1, max: 10, step: 0.1, label: "Detail Frequency" },
    smallWavesSpeed: { value: 0.2, min: 0, max: 2, step: 0.05, label: "Detail Speed" },
    smallIterations: { value: 4.0, min: 1, max: 8, step: 1, label: "Detail Iterations" },

    // Visual Effects
    fresnelStrength: { value: 0.4, min: 0, max: 1, step: 0.01, label: "Fresnel Effect" },
    foamThreshold: { value: 0.15, min: 0, max: 0.5, step: 0.01, label: "Foam Threshold" },
    foamIntensity: { value: 0.8, min: 0, max: 2, step: 0.05, label: "Foam Intensity" },
    sparkleIntensity: { value: 0.3, min: 0, max: 1, step: 0.01, label: "Sparkle Intensity" },
    transparency: { value: 0.9, min: 0.1, max: 1, step: 0.01, label: "Water Transparency" },
  })

  const oceanSize = useMemo(() => {
    const width = (bounds.maxLon - bounds.minLon) * 2
    const height = (bounds.maxLat - bounds.minLat) * 2
    return { width, height }
  }, [bounds])

  useFrame((state) => {
    if (materialRef.current) {
      materialRef.current.uTime = state.clock.elapsedTime
      materialRef.current.uDepthColor = new THREE.Color(depthColor)
      materialRef.current.uSurfaceColor = new THREE.Color(surfaceColor)
      materialRef.current.uColorOffset = colorOffset
      materialRef.current.uColorMultiplier = colorMultiplier
      materialRef.current.uBigWavesElevation = bigWavesElevation
      materialRef.current.uBigWavesFrequency = new THREE.Vector2(bigWavesFrequencyX, bigWavesFrequencyY)
      materialRef.current.uBigWavesSpeed = bigWavesSpeed
      materialRef.current.uSmallWavesElevation = smallWavesElevation
      materialRef.current.uSmallWavesFrequency = smallWavesFrequency
      materialRef.current.uSmallWavesSpeed = smallWavesSpeed
      materialRef.current.uSmallIterations = smallIterations
      materialRef.current.uFresnelStrength = fresnelStrength
      materialRef.current.uFoamThreshold = foamThreshold
      materialRef.current.uFoamIntensity = foamIntensity
      materialRef.current.uSparkleIntensity = sparkleIntensity
      materialRef.current.transparent = true
      materialRef.current.opacity = transparency
    }
  })

  return (
    <mesh ref={meshRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
      <planeGeometry args={[oceanSize.width, oceanSize.height, 512, 512]} />
      <oceanMaterial ref={materialRef} transparent side={THREE.DoubleSide} />
    </mesh>
  )
}
