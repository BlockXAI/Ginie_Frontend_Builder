# Animations Components

A comprehensive collection of 27 animation components for React with TypeScript and Tailwind CSS.

---

## Table of Contents

1. [AnimatedContent](#animatedcontent)
2. [Antigravity](#antigravity)
3. [BlobCursor](#blobcursor)
4. [ClickSpark](#clickspark)
5. [Crosshair](#crosshair)
6. [Cubes](#cubes)
7. [ElectricBorder](#electricborder)
8. [FadeContent](#fadecontent)
9. [GhostCursor](#ghostcursor)
10. [GlareHover](#glarehover)
11. [GradualBlur](#gradualblur)
12. [ImageTrail](#imagetrail)
13. [LaserFlow](#laserflow)
14. [LogoLoop](#logoloop)
15. [Magnet](#magnet)
16. [MagnetLines](#magnetlines)
17. [MetaBalls](#metaballs)
18. [MetallicPaint](#metallicpaint)
19. [Noise](#noise)
20. [PixelTrail](#pixeltrail)
21. [PixelTransition](#pixeltransition)
22. [Ribbons](#ribbons)
23. [ShapeBlur](#shapeblur)
24. [SplashCursor](#splashcursor)
25. [StarBorder](#starborder)
26. [StickerPeel](#stickerpeel)
27. [TargetCursor](#targetcursor)

---

## AnimatedContent

Scroll-triggered content animation component using GSAP and ScrollTrigger. Animates children into view with customizable direction, opacity, scale, and timing.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/AnimatedContent-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/AnimatedContent-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/AnimatedContent-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/AnimatedContent-TS-TW"
```

### Dependencies

```bash
npm install gsap
```

### Usage

```tsx
import AnimatedContent from './AnimatedContent'

<AnimatedContent
  distance={150}
  direction="horizontal"
  reverse={false}
  duration={1.2}
  ease="bounce.out"
  initialOpacity={0.2}
  animateOpacity
  scale={1.1}
  threshold={0.2}
  delay={0.3}
>
  <div>Content to Animate</div>
</AnimatedContent>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `children` | `ReactNode` | - | Content to animate |
| `distance` | `number` | `100` | Animation distance in pixels |
| `direction` | `'vertical' \| 'horizontal'` | `'vertical'` | Animation direction |
| `reverse` | `boolean` | `false` | Reverse animation direction |
| `duration` | `number` | `0.8` | Animation duration in seconds |
| `ease` | `string` | `'power3.out'` | GSAP easing function |
| `initialOpacity` | `number` | `0` | Starting opacity |
| `animateOpacity` | `boolean` | `true` | Whether to animate opacity |
| `scale` | `number` | `1` | Scale factor |
| `threshold` | `number` | `0.1` | Scroll threshold to trigger |
| `delay` | `number` | `0` | Animation delay |
| `disappearAfter` | `number` | `0` | Time before disappearing |
| `className` | `string` | `''` | Additional CSS classes |

### Code

```tsx
import React, { useRef, useEffect } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

gsap.registerPlugin(ScrollTrigger);

interface AnimatedContentProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  distance?: number;
  direction?: 'vertical' | 'horizontal';
  reverse?: boolean;
  duration?: number;
  ease?: string;
  initialOpacity?: number;
  animateOpacity?: boolean;
  scale?: number;
  threshold?: number;
  delay?: number;
  disappearAfter?: number;
  disappearDuration?: number;
  disappearEase?: string;
  onComplete?: () => void;
  onDisappearanceComplete?: () => void;
}

const AnimatedContent: React.FC<AnimatedContentProps> = ({
  children,
  distance = 100,
  direction = 'vertical',
  reverse = false,
  duration = 0.8,
  ease = 'power3.out',
  initialOpacity = 0,
  animateOpacity = true,
  scale = 1,
  threshold = 0.1,
  delay = 0,
  disappearAfter = 0,
  disappearDuration = 0.5,
  disappearEase = 'power3.in',
  onComplete,
  onDisappearanceComplete,
  className = '',
  ...props
}) => {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    const axis = direction === 'vertical' ? 'y' : 'x';
    const sign = reverse ? -1 : 1;

    gsap.set(el, {
      [axis]: sign * distance,
      opacity: animateOpacity ? initialOpacity : 1,
      scale: scale !== 1 ? 1 / scale : 1,
      willChange: 'opacity, transform'
    });

    const tl = gsap.timeline({
      paused: true,
      delay,
      onComplete: () => {
        if (onComplete) onComplete();
        if (disappearAfter > 0) {
          gsap.to(el, {
            [axis]: sign * distance,
            opacity: animateOpacity ? initialOpacity : 1,
            scale: scale !== 1 ? 1 / scale : 1,
            delay: disappearAfter,
            duration: disappearDuration,
            ease: disappearEase,
            onComplete: () => onDisappearanceComplete?.()
          });
        }
      }
    });

    tl.to(el, {
      [axis]: 0,
      opacity: 1,
      scale: 1,
      duration,
      ease,
      autoAlpha: 1
    });

    const startPct = (1 - threshold) * 100;
    const st = ScrollTrigger.create({
      trigger: el,
      start: `top ${startPct}%`,
      once: true,
      onEnter: () => tl.play()
    });

    return () => {
      st.kill();
      tl.kill();
      gsap.killTweensOf(el);
    };
  }, [
    distance,
    direction,
    reverse,
    duration,
    ease,
    initialOpacity,
    animateOpacity,
    scale,
    threshold,
    delay,
    disappearAfter,
    disappearDuration,
    disappearEase,
    onComplete,
    onDisappearanceComplete
  ]);

  return (
    <div ref={ref} className={`invisible ${className}`} {...props}>
      {children}
    </div>
  );
};

export default AnimatedContent;
```

---

## Antigravity

Interactive 3D physics simulation using Three.js and Rapier. Creates floating objects that respond to mouse interaction with realistic physics.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/Antigravity-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/Antigravity-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/Antigravity-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/Antigravity-TS-TW"
```

### Dependencies

```bash
npm install three @react-three/fiber @react-three/rapier @react-three/drei
```

### Usage

```tsx
import Antigravity from './Antigravity'

<Antigravity />
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `className` | `string` | `''` | Additional CSS classes |

### Code

```tsx
import React, { useRef, useMemo, useEffect, useState, JSX } from 'react';
import { Canvas, useFrame, useThree, ThreeEvent } from '@react-three/fiber';
import { Physics, RigidBody, BallCollider, RapierRigidBody } from '@react-three/rapier';
import { Environment, Lightformer } from '@react-three/drei';
import * as THREE from 'three';

interface AntigravityProps {
  className?: string;
}

const Antigravity: React.FC<AntigravityProps> = ({ className = '' }) => {
  return (
    <div className={`w-full h-full ${className}`}>
      <Canvas
        shadows
        dpr={[1, 1.5]}
        gl={{ antialias: true }}
        camera={{ position: [0, 0, 20], fov: 35, near: 1, far: 40 }}
      >
        <Physics gravity={[0, 0, 0]}>
          <Pointer />
          {Array.from({ length: 50 }, (_, i) => (
            <Ball key={i} />
          ))}
        </Physics>
        <Environment resolution={256}>
          <group rotation={[-Math.PI / 3, 0, 1]}>
            <Lightformer form="circle" intensity={100} rotation-x={Math.PI / 2} position={[0, 5, -9]} scale={2} />
            <Lightformer form="circle" intensity={2} rotation-y={Math.PI / 2} position={[-5, 1, -1]} scale={2} />
            <Lightformer form="circle" intensity={2} rotation-y={Math.PI / 2} position={[-5, -1, -1]} scale={2} />
            <Lightformer form="circle" intensity={2} rotation-y={-Math.PI / 2} position={[10, 1, 0]} scale={8} />
          </group>
        </Environment>
      </Canvas>
    </div>
  );
};

function Pointer() {
  const ref = useRef<RapierRigidBody>(null);
  const { viewport } = useThree();

  useFrame(({ pointer }) => {
    ref.current?.setNextKinematicTranslation({
      x: (pointer.x * viewport.width) / 2,
      y: (pointer.y * viewport.height) / 2,
      z: 0
    });
  });

  return (
    <RigidBody ref={ref} type="kinematicPosition" colliders={false}>
      <BallCollider args={[2]} />
    </RigidBody>
  );
}

function Ball() {
  const ref = useRef<RapierRigidBody>(null);
  const [color] = useState(() => {
    const colors = ['#ff4060', '#ffcc00', '#20ffa0', '#4060ff'];
    return colors[Math.floor(Math.random() * colors.length)];
  });
  const [position] = useState<[number, number, number]>(() => [
    (Math.random() - 0.5) * 10,
    (Math.random() - 0.5) * 10,
    (Math.random() - 0.5) * 10
  ]);

  return (
    <RigidBody
      ref={ref}
      colliders={false}
      position={position}
      linearDamping={4}
      angularDamping={1}
    >
      <BallCollider args={[0.5]} />
      <mesh castShadow receiveShadow>
        <sphereGeometry args={[0.5, 32, 32]} />
        <meshStandardMaterial color={color} roughness={0.1} metalness={0.2} />
      </mesh>
    </RigidBody>
  );
}

export default Antigravity;
```

---

## BlobCursor

Fluid blob cursor effect that follows mouse movement with smooth, organic motion using OGL.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/BlobCursor-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/BlobCursor-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/BlobCursor-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/BlobCursor-TS-TW"
```

### Dependencies

```bash
npm install ogl
```

### Usage

```tsx
import BlobCursor from './BlobCursor'

<BlobCursor blobType="circle" />
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `blobType` | `'circle' \| 'gooey'` | `'circle'` | Shape of the blob cursor |

---

## ClickSpark

Creates spark/particle effects on click events with customizable colors and animations.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/ClickSpark-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/ClickSpark-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/ClickSpark-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/ClickSpark-TS-TW"
```

### Usage

```tsx
import ClickSpark from './ClickSpark'

<ClickSpark
  sparkColor="#fff"
  sparkSize={10}
  sparkRadius={15}
  sparkCount={8}
  duration={400}
>
  <button>Click Me</button>
</ClickSpark>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `sparkColor` | `string` | `'#fff'` | Color of the sparks |
| `sparkSize` | `number` | `10` | Size of each spark |
| `sparkRadius` | `number` | `15` | Spread radius |
| `sparkCount` | `number` | `8` | Number of sparks |
| `duration` | `number` | `400` | Animation duration (ms) |
| `easing` | `string` | `'ease-out'` | CSS easing function |
| `extraScale` | `number` | `1` | Extra scaling factor |

### Code

```tsx
import React, { useRef, useCallback, ReactNode, MouseEvent, CSSProperties } from 'react';

interface ClickSparkProps {
  sparkColor?: string;
  sparkSize?: number;
  sparkRadius?: number;
  sparkCount?: number;
  duration?: number;
  easing?: string;
  extraScale?: number;
  children?: ReactNode;
}

const ClickSpark: React.FC<ClickSparkProps> = ({
  sparkColor = '#fff',
  sparkSize = 10,
  sparkRadius = 15,
  sparkCount = 8,
  duration = 400,
  easing = 'ease-out',
  extraScale = 1.0,
  children
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);

  const createSpark = useCallback(
    (e: MouseEvent<HTMLDivElement>) => {
      const svg = svgRef.current;
      const container = containerRef.current;
      if (!svg || !container) return;

      const rect = container.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;

      for (let i = 0; i < sparkCount; i++) {
        const spark = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        spark.setAttribute('cx', String(x));
        spark.setAttribute('cy', String(y));
        spark.setAttribute('r', String(sparkSize / 2));
        spark.setAttribute('fill', sparkColor);

        const angle = (360 / sparkCount) * i * (Math.PI / 180);
        const tx = Math.cos(angle) * sparkRadius * extraScale;
        const ty = Math.sin(angle) * sparkRadius * extraScale;

        spark.style.transition = `transform ${duration}ms ${easing}, opacity ${duration}ms ${easing}`;
        spark.style.opacity = '1';

        svg.appendChild(spark);

        requestAnimationFrame(() => {
          spark.style.transform = `translate(${tx}px, ${ty}px)`;
          spark.style.opacity = '0';
        });

        setTimeout(() => spark.remove(), duration);
      }
    },
    [sparkColor, sparkSize, sparkRadius, sparkCount, duration, easing, extraScale]
  );

  const containerStyle: CSSProperties = {
    position: 'relative',
    display: 'inline-block'
  };

  const svgStyle: CSSProperties = {
    position: 'absolute',
    top: 0,
    left: 0,
    width: '100%',
    height: '100%',
    pointerEvents: 'none',
    overflow: 'visible'
  };

  return (
    <div ref={containerRef} style={containerStyle} onClick={createSpark}>
      <svg ref={svgRef} style={svgStyle} />
      {children}
    </div>
  );
};

export default ClickSpark;
```

---

## Crosshair

Custom crosshair cursor that replaces the default cursor and follows mouse movement.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/Crosshair-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/Crosshair-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/Crosshair-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/Crosshair-TS-TW"
```

### Usage

```tsx
import Crosshair from './Crosshair'

<Crosshair
  color="#ffffff"
  size={40}
  strokeWidth={2}
  containerRef={containerRef}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `color` | `string` | `'#ffffff'` | Crosshair color |
| `size` | `number` | `40` | Crosshair size |
| `strokeWidth` | `number` | `2` | Line thickness |
| `containerRef` | `RefObject<HTMLElement>` | - | Container to attach to |

---

## Cubes

3D animated cube grid using Three.js with interactive rotation and wave effects.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/Cubes-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/Cubes-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/Cubes-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/Cubes-TS-TW"
```

### Dependencies

```bash
npm install three @react-three/fiber @react-three/drei
```

### Usage

```tsx
import Cubes from './Cubes'

<Cubes />
```

---

## ElectricBorder

Animated electric/lightning border effect using canvas with customizable colors and chaos levels.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/ElectricBorder-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/ElectricBorder-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/ElectricBorder-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/ElectricBorder-TS-TW"
```

### Usage

```tsx
import ElectricBorder from './ElectricBorder'

<ElectricBorder color="#5227FF" speed={1} chaos={0.12} borderRadius={24}>
  <div className="p-8">Content with electric border</div>
</ElectricBorder>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `children` | `ReactNode` | - | Content to wrap |
| `color` | `string` | `'#5227FF'` | Border color |
| `speed` | `number` | `1` | Animation speed |
| `chaos` | `number` | `0.12` | Chaos/randomness level |
| `borderRadius` | `number` | `24` | Border radius |
| `className` | `string` | - | Additional classes |
| `style` | `CSSProperties` | - | Additional styles |

---

## FadeContent

Scroll-triggered fade animation with optional blur effect using GSAP.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/FadeContent-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/FadeContent-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/FadeContent-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/FadeContent-TS-TW"
```

### Dependencies

```bash
npm install gsap
```

### Usage

```tsx
import FadeContent from './FadeContent'

<FadeContent blur={true} duration={1000} delay={200}>
  <p>This content fades in on scroll</p>
</FadeContent>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `children` | `ReactNode` | - | Content to animate |
| `blur` | `boolean` | `false` | Enable blur effect |
| `duration` | `number` | `1000` | Animation duration (ms) |
| `ease` | `string` | `'power2.out'` | GSAP easing |
| `delay` | `number` | `0` | Animation delay |
| `threshold` | `number` | `0.1` | Scroll threshold |
| `initialOpacity` | `number` | `0` | Starting opacity |

---

## GhostCursor

Ethereal ghost-like cursor trail effect using Three.js with bloom and grain effects.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/GhostCursor-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/GhostCursor-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/GhostCursor-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/GhostCursor-TS-TW"
```

### Dependencies

```bash
npm install three
```

### Usage

```tsx
import GhostCursor from './GhostCursor'

<GhostCursor
  trailLength={50}
  color="#B19EEF"
  brightness={1}
  bloomStrength={0.1}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `trailLength` | `number` | `50` | Trail length |
| `inertia` | `number` | `0.5` | Movement inertia |
| `grainIntensity` | `number` | `0.05` | Film grain intensity |
| `bloomStrength` | `number` | `0.1` | Bloom effect strength |
| `color` | `string` | `'#B19EEF'` | Cursor color |
| `brightness` | `number` | `1` | Overall brightness |
| `mixBlendMode` | `string` | `'screen'` | CSS blend mode |

---

## GlareHover

Hover effect that creates a glare/shine animation across elements.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/GlareHover-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/GlareHover-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/GlareHover-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/GlareHover-TS-TW"
```

### Usage

```tsx
import GlareHover from './GlareHover'

<GlareHover
  width="500px"
  height="500px"
  background="#000"
  glareColor="#ffffff"
  glareOpacity={0.5}
  glareAngle={-45}
>
  <p>Hover me!</p>
</GlareHover>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `width` | `string` | `'500px'` | Container width |
| `height` | `string` | `'500px'` | Container height |
| `background` | `string` | `'#000'` | Background color |
| `glareColor` | `string` | `'#ffffff'` | Glare color |
| `glareOpacity` | `number` | `0.5` | Glare opacity |
| `glareAngle` | `number` | `-45` | Glare angle (degrees) |
| `glareSize` | `number` | `250` | Glare size (%) |
| `transitionDuration` | `number` | `650` | Animation duration (ms) |
| `playOnce` | `boolean` | `false` | Play animation once |

---

## GradualBlur

Creates a gradual blur effect at edges, perfect for headers/footers with fading content.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/GradualBlur-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/GradualBlur-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/GradualBlur-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/GradualBlur-TS-TW"
```

### Dependencies

```bash
npm install mathjs
```

### Usage

```tsx
import GradualBlur from './GradualBlur'

<GradualBlur
  position="bottom"
  strength={2}
  height="6rem"
  preset="footer"
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `position` | `'top' \| 'bottom' \| 'left' \| 'right'` | `'bottom'` | Blur position |
| `strength` | `number` | `2` | Blur strength |
| `height` | `string` | `'6rem'` | Blur area height |
| `divCount` | `number` | `5` | Number of blur layers |
| `exponential` | `boolean` | `false` | Use exponential blur |
| `preset` | `string` | - | Preset configuration |
| `animated` | `boolean \| 'scroll'` | `false` | Enable animation |

---

## ImageTrail

Mouse-following image trail effect with multiple animation variants using GSAP.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/ImageTrail-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/ImageTrail-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/ImageTrail-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/ImageTrail-TS-TW"
```

### Dependencies

```bash
npm install gsap
```

### Usage

```tsx
import ImageTrail from './ImageTrail'

const images = [
  '/image1.jpg',
  '/image2.jpg',
  '/image3.jpg'
];

<ImageTrail images={images} variant={1} />
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `images` | `string[]` | - | Array of image URLs |
| `variant` | `1-7` | `1` | Animation variant |

---

## LaserFlow

Animated laser beam effect with fog and wisps using WebGL shaders.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/LaserFlow-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/LaserFlow-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/LaserFlow-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/LaserFlow-TS-TW"
```

### Dependencies

```bash
npm install three
```

### Usage

```tsx
import LaserFlow from './LaserFlow'

<LaserFlow
  color="#FF79C6"
  wispDensity={1}
  flowSpeed={0.35}
  fogIntensity={0.45}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `color` | `string` | `'#FF79C6'` | Beam color |
| `wispDensity` | `number` | `1` | Wisp density |
| `flowSpeed` | `number` | `0.35` | Flow animation speed |
| `fogIntensity` | `number` | `0.45` | Fog intensity |
| `verticalSizing` | `number` | `2.0` | Vertical beam size |
| `horizontalSizing` | `number` | `0.5` | Horizontal beam size |

---

## LogoLoop

Infinite scrolling logo marquee with pause on hover and fade effects.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/LogoLoop-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/LogoLoop-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/LogoLoop-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/LogoLoop-TS-TW"
```

### Usage

```tsx
import LogoLoop from './LogoLoop'

const logos = [
  { src: '/logo1.png', alt: 'Company 1' },
  { src: '/logo2.png', alt: 'Company 2' },
  { src: '/logo3.png', alt: 'Company 3' }
];

<LogoLoop
  logos={logos}
  speed={120}
  direction="left"
  pauseOnHover
  fadeOut
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `logos` | `LogoItem[]` | - | Array of logo items |
| `speed` | `number` | `120` | Scroll speed (px/s) |
| `direction` | `'left' \| 'right' \| 'up' \| 'down'` | `'left'` | Scroll direction |
| `pauseOnHover` | `boolean` | `false` | Pause on hover |
| `fadeOut` | `boolean` | `false` | Show fade edges |
| `fadeOutColor` | `string` | - | Fade color |
| `scaleOnHover` | `boolean` | `false` | Scale logos on hover |
| `logoHeight` | `number` | `28` | Logo height |
| `gap` | `number` | `32` | Gap between logos |

---

## Magnet

Magnetic hover effect that makes elements follow the cursor within a padding area.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/Magnet-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/Magnet-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/Magnet-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/Magnet-TS-TW"
```

### Usage

```tsx
import Magnet from './Magnet'

<Magnet padding={100} magnetStrength={2}>
  <button>Magnetic Button</button>
</Magnet>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `children` | `ReactNode` | - | Content to make magnetic |
| `padding` | `number` | `100` | Activation area padding |
| `disabled` | `boolean` | `false` | Disable effect |
| `magnetStrength` | `number` | `2` | Magnetic pull strength |
| `activeTransition` | `string` | `'transform 0.3s ease-out'` | Active transition |
| `inactiveTransition` | `string` | `'transform 0.5s ease-in-out'` | Inactive transition |

---

## MagnetLines

Grid of lines that rotate to point toward the cursor position.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/MagnetLines-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/MagnetLines-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/MagnetLines-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/MagnetLines-TS-TW"
```

### Usage

```tsx
import MagnetLines from './MagnetLines'

<MagnetLines
  rows={9}
  columns={9}
  containerSize="80vmin"
  lineColor="#efefef"
  lineWidth="1vmin"
  lineHeight="6vmin"
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `rows` | `number` | `9` | Number of rows |
| `columns` | `number` | `9` | Number of columns |
| `containerSize` | `string` | `'80vmin'` | Container size |
| `lineColor` | `string` | `'#efefef'` | Line color |
| `lineWidth` | `string` | `'1vmin'` | Line width |
| `lineHeight` | `string` | `'6vmin'` | Line height |
| `baseAngle` | `number` | `-10` | Initial rotation angle |

---

## MetaBalls

Organic metaball animation with mouse interaction using OGL.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/MetaBalls-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/MetaBalls-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/MetaBalls-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/MetaBalls-TS-TW"
```

### Dependencies

```bash
npm install ogl
```

### Usage

```tsx
import MetaBalls from './MetaBalls'

<MetaBalls
  color="#ffffff"
  speed={0.3}
  ballCount={15}
  enableMouseInteraction
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `color` | `string` | `'#ffffff'` | Ball color |
| `speed` | `number` | `0.3` | Animation speed |
| `ballCount` | `number` | `15` | Number of balls |
| `enableMouseInteraction` | `boolean` | `true` | Enable mouse interaction |
| `hoverSmoothness` | `number` | `0.05` | Mouse smoothing |
| `animationSize` | `number` | `30` | Animation scale |
| `clumpFactor` | `number` | `1` | Clumping factor |
| `cursorBallSize` | `number` | `3` | Cursor ball size |
| `enableTransparency` | `boolean` | `false` | Enable transparency |

---

## MetallicPaint

Liquid metallic paint effect on images using WebGL shaders.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/MetallicPaint-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/MetallicPaint-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/MetallicPaint-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/MetallicPaint-TS-TW"
```

### Usage

```tsx
import MetallicPaint from './MetallicPaint'

<MetallicPaint
  imageSrc="/your-image.png"
  speed={0.3}
  brightness={2}
  liquid={0.75}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `imageSrc` | `string` | - | Image source URL |
| `seed` | `number` | `42` | Random seed |
| `scale` | `number` | `4` | Pattern scale |
| `refraction` | `number` | `0.01` | Refraction amount |
| `blur` | `number` | `0.015` | Blur amount |
| `liquid` | `number` | `0.75` | Liquid effect strength |
| `speed` | `number` | `0.3` | Animation speed |
| `brightness` | `number` | `2` | Brightness |
| `contrast` | `number` | `0.5` | Contrast |
| `lightColor` | `string` | `'#ffffff'` | Light color |
| `darkColor` | `string` | `'#000000'` | Dark color |

---

## Noise

Animated film grain/noise overlay effect using canvas.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/Noise-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/Noise-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/Noise-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/Noise-TS-TW"
```

### Usage

```tsx
import Noise from './Noise'

<Noise
  patternSize={250}
  patternAlpha={15}
  patternRefreshInterval={2}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `patternSize` | `number` | `250` | Noise pattern size |
| `patternScaleX` | `number` | `1` | Horizontal scale |
| `patternScaleY` | `number` | `1` | Vertical scale |
| `patternRefreshInterval` | `number` | `2` | Refresh interval (frames) |
| `patternAlpha` | `number` | `15` | Noise opacity (0-255) |

---

## PixelTrail

Pixelated cursor trail effect using React Three Fiber.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/PixelTrail-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/PixelTrail-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/PixelTrail-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/PixelTrail-TS-TW"
```

### Dependencies

```bash
npm install three @react-three/fiber @react-three/drei
```

### Usage

```tsx
import PixelTrail from './PixelTrail'

<PixelTrail
  gridSize={40}
  trailSize={0.1}
  maxAge={250}
  color="#ffffff"
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `gridSize` | `number` | `40` | Pixel grid size |
| `trailSize` | `number` | `0.1` | Trail brush size |
| `maxAge` | `number` | `250` | Trail fade time (ms) |
| `interpolate` | `number` | `5` | Interpolation amount |
| `color` | `string` | `'#ffffff'` | Trail color |
| `gooeyFilter` | `object` | - | Optional gooey filter config |

---

## PixelTransition

Pixel-based reveal transition between two content states using GSAP.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/PixelTransition-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/PixelTransition-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/PixelTransition-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/PixelTransition-TS-TW"
```

### Dependencies

```bash
npm install gsap
```

### Usage

```tsx
import PixelTransition from './PixelTransition'

<PixelTransition
  firstContent={<img src="/image1.jpg" alt="First" />}
  secondContent={<img src="/image2.jpg" alt="Second" />}
  gridSize={7}
  pixelColor="currentColor"
  animationStepDuration={0.3}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `firstContent` | `ReactNode` | - | Initial content |
| `secondContent` | `ReactNode` | - | Revealed content |
| `gridSize` | `number` | `7` | Pixel grid size |
| `pixelColor` | `string` | `'currentColor'` | Transition pixel color |
| `animationStepDuration` | `number` | `0.3` | Animation duration |
| `once` | `boolean` | `false` | Play transition once |
| `aspectRatio` | `string` | `'100%'` | Container aspect ratio |

---

## Ribbons

Animated ribbon trails that follow mouse movement using OGL.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/Ribbons-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/Ribbons-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/Ribbons-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/Ribbons-TS-TW"
```

### Dependencies

```bash
npm install ogl
```

### Usage

```tsx
import Ribbons from './Ribbons'

<Ribbons
  colors={['#ff9346', '#7cff67', '#ffee51', '#5227FF']}
  baseThickness={30}
  speedMultiplier={0.6}
  enableFade={false}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `colors` | `string[]` | `['#ff9346', '#7cff67', '#ffee51', '#5227FF']` | Ribbon colors |
| `baseSpring` | `number` | `0.03` | Spring physics |
| `baseFriction` | `number` | `0.9` | Friction physics |
| `baseThickness` | `number` | `30` | Ribbon thickness |
| `maxAge` | `number` | `500` | Trail max age (ms) |
| `pointCount` | `number` | `50` | Points per ribbon |
| `speedMultiplier` | `number` | `0.6` | Speed multiplier |
| `enableFade` | `boolean` | `false` | Enable fade effect |
| `enableShaderEffect` | `boolean` | `false` | Enable shader effect |

---

## ShapeBlur

Mouse-reactive blur effect on geometric shapes using Three.js shaders.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/ShapeBlur-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/ShapeBlur-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/ShapeBlur-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/ShapeBlur-TS-TW"
```

### Dependencies

```bash
npm install three
```

### Usage

```tsx
import ShapeBlur from './ShapeBlur'

<ShapeBlur
  variation={0}
  shapeSize={1.2}
  roundness={0.4}
  borderSize={0.05}
  circleSize={0.3}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `variation` | `0 \| 1 \| 2 \| 3` | `0` | Shape variation |
| `shapeSize` | `number` | `1.2` | Shape size |
| `roundness` | `number` | `0.4` | Corner roundness |
| `borderSize` | `number` | `0.05` | Border thickness |
| `circleSize` | `number` | `0.3` | Mouse circle size |
| `circleEdge` | `number` | `0.5` | Circle edge softness |

---

## SplashCursor

Fluid simulation cursor effect creating colorful splash trails using WebGL.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/SplashCursor-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/SplashCursor-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/SplashCursor-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/SplashCursor-TS-TW"
```

### Usage

```tsx
import SplashCursor from './SplashCursor'

<SplashCursor
  SPLAT_RADIUS={0.2}
  SPLAT_FORCE={6000}
  CURL={3}
  TRANSPARENT
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `SIM_RESOLUTION` | `number` | `128` | Simulation resolution |
| `DYE_RESOLUTION` | `number` | `1440` | Dye resolution |
| `DENSITY_DISSIPATION` | `number` | `3.5` | Density decay rate |
| `VELOCITY_DISSIPATION` | `number` | `2` | Velocity decay rate |
| `PRESSURE` | `number` | `0.1` | Pressure amount |
| `CURL` | `number` | `3` | Vorticity/curl |
| `SPLAT_RADIUS` | `number` | `0.2` | Splash radius |
| `SPLAT_FORCE` | `number` | `6000` | Splash force |
| `SHADING` | `boolean` | `true` | Enable shading |
| `TRANSPARENT` | `boolean` | `true` | Transparent background |

---

## StarBorder

Animated star/particle border effect with moving light points.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/StarBorder-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/StarBorder-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/StarBorder-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/StarBorder-TS-TW"
```

### Tailwind Config

Add these animations to your `tailwind.config.js`:

```js
module.exports = {
  theme: {
    extend: {
      animation: {
        'star-movement-bottom': 'star-movement-bottom linear infinite alternate',
        'star-movement-top': 'star-movement-top linear infinite alternate',
      },
      keyframes: {
        'star-movement-bottom': {
          '0%': { transform: 'translate(0%, 0%)', opacity: '1' },
          '100%': { transform: 'translate(-100%, 0%)', opacity: '0' },
        },
        'star-movement-top': {
          '0%': { transform: 'translate(0%, 0%)', opacity: '1' },
          '100%': { transform: 'translate(100%, 0%)', opacity: '0' },
        },
      },
    },
  }
}
```

### Usage

```tsx
import StarBorder from './StarBorder'

<StarBorder
  as="button"
  color="white"
  speed="6s"
  thickness={1}
>
  Star Border Button
</StarBorder>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `as` | `ElementType` | `'button'` | HTML element to render |
| `color` | `string` | `'white'` | Star color |
| `speed` | `string` | `'6s'` | Animation duration |
| `thickness` | `number` | `1` | Border thickness |
| `children` | `ReactNode` | - | Button content |

---

## StickerPeel

Interactive sticker peel effect with drag, lighting, and shadow using GSAP.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/StickerPeel-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/StickerPeel-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/StickerPeel-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/StickerPeel-TS-TW"
```

### Dependencies

```bash
npm install gsap
```

### Usage

```tsx
import StickerPeel from './StickerPeel'

<StickerPeel
  imageSrc="/sticker.png"
  width={200}
  rotate={30}
  peelBackHoverPct={30}
  shadowIntensity={0.6}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `imageSrc` | `string` | - | Sticker image URL |
| `rotate` | `number` | `30` | Initial rotation |
| `peelBackHoverPct` | `number` | `30` | Peel amount on hover (%) |
| `peelBackActivePct` | `number` | `40` | Peel amount when active (%) |
| `width` | `number` | `200` | Sticker width |
| `shadowIntensity` | `number` | `0.6` | Shadow opacity |
| `lightingIntensity` | `number` | `0.1` | Lighting intensity |
| `peelDirection` | `number` | `0` | Peel direction (degrees) |
| `initialPosition` | `'center' \| 'random' \| {x, y}` | `'center'` | Initial position |

---

## TargetCursor

Targeting cursor with animated corner brackets that snap to target elements using GSAP.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/TargetCursor-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/TargetCursor-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/TargetCursor-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/TargetCursor-TS-TW"
```

### Dependencies

```bash
npm install gsap
```

### Usage

```tsx
import TargetCursor from './TargetCursor'

// Add the cursor component
<TargetCursor
  targetSelector=".cursor-target"
  spinDuration={2}
  hideDefaultCursor
  parallaxOn
/>

// Mark elements as targets
<button className="cursor-target">Target Me</button>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `targetSelector` | `string` | `'.cursor-target'` | CSS selector for targets |
| `spinDuration` | `number` | `2` | Spin animation duration (s) |
| `hideDefaultCursor` | `boolean` | `true` | Hide default cursor |
| `hoverDuration` | `number` | `0.2` | Hover transition duration |
| `parallaxOn` | `boolean` | `true` | Enable parallax effect |

---

## License

MIT License - See [LICENSE](../LICENSE) for details.

## Documentation

For more examples and live demos, visit [reactbits.dev/animations](https://reactbits.dev/animations)
