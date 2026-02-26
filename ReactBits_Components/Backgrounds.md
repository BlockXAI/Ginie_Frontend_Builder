# Background Components

A comprehensive collection of 35 animated background components for React with TypeScript and Tailwind CSS.

---

## Table of Contents

1. [Aurora](#aurora)
2. [Balatro](#balatro)
3. [Ballpit](#ballpit)
4. [Beams](#beams)
5. [ColorBends](#colorbends)
6. [DarkVeil](#darkveil)
7. [Dither](#dither)
8. [DotGrid](#dotgrid)
9. [FaultyTerminal](#faultyterminal)
10. [FloatingLines](#floatinglines)
11. [Galaxy](#galaxy)
12. [GradientBlinds](#gradientblinds)
13. [GridDistortion](#griddistortion)
14. [GridMotion](#gridmotion)
15. [GridScan](#gridscan)
16. [Hyperspeed](#hyperspeed)
17. [Iridescence](#iridescence)
18. [LetterGlitch](#letterglitch)
19. [LightPillar](#lightpillar)
20. [LightRays](#lightrays)
21. [Lightning](#lightning)
22. [LiquidChrome](#liquidchrome)
23. [LiquidEther](#liquidether)
24. [Orb](#orb)
25. [Particles](#particles)
26. [PixelBlast](#pixelblast)
27. [PixelSnow](#pixelsnow)
28. [Plasma](#plasma)
29. [Prism](#prism)
30. [PrismaticBurst](#prismaticburst)
31. [RippleGrid](#ripplegrid)
32. [Silk](#silk)
33. [Squares](#squares)
34. [Threads](#threads)
35. [Waves](#waves)

---

## Aurora

Animated aurora borealis effect using WebGL shaders with OGL.

### Install

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/Aurora-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/Aurora-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/Aurora-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/Aurora-TS-TW"
```

### Dependencies

```bash
npm install ogl
```

### Usage

```tsx
import Aurora from './Aurora'

<Aurora
  colorStops={['#5227FF', '#7cff67', '#5227FF']}
  amplitude={1.0}
  blend={0.5}
  speed={1.0}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `colorStops` | `string[]` | `['#5227FF', '#7cff67', '#5227FF']` | Array of hex color stops |
| `amplitude` | `number` | `1.0` | Wave amplitude |
| `blend` | `number` | `0.5` | Color blending amount |
| `speed` | `number` | `1.0` | Animation speed |
| `time` | `number` | - | Manual time override |

---

## Balatro

Retro-style animated card game background effect with psychedelic patterns.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Balatro-TS-TW"
```

### Usage

```tsx
import Balatro from './Balatro'

<Balatro />
```

---

## Ballpit

Interactive 3D ball physics simulation using Three.js with realistic collisions and cursor interaction.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Ballpit-TS-TW"
```

### Dependencies

```bash
npm install three gsap
```

### Usage

```tsx
import Ballpit from './Ballpit'

<Ballpit
  count={200}
  gravity={0.5}
  followCursor
  colors={[0xff4060, 0xffcc00, 0x20ffa0]}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `count` | `number` | `200` | Number of balls |
| `gravity` | `number` | `0.5` | Gravity strength |
| `followCursor` | `boolean` | `true` | Enable cursor interaction |
| `colors` | `number[]` | `[0, 0, 0]` | Ball colors (hex) |
| `minSize` | `number` | `0.5` | Minimum ball size |
| `maxSize` | `number` | `1` | Maximum ball size |
| `friction` | `number` | `0.9975` | Physics friction |
| `wallBounce` | `number` | `0.95` | Wall bounce factor |
| `maxVelocity` | `number` | `0.15` | Maximum ball velocity |

---

## Beams

Animated light beam effects radiating from a source.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Beams-TS-TW"
```

### Usage

```tsx
import Beams from './Beams'

<Beams />
```

---

## ColorBends

Gradient color bending animation with smooth transitions.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ColorBends-TS-TW"
```

### Usage

```tsx
import ColorBends from './ColorBends'

<ColorBends />
```

---

## DarkVeil

Dark overlay effect with animated vignette.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/DarkVeil-TS-TW"
```

### Usage

```tsx
import DarkVeil from './DarkVeil'

<DarkVeil />
```

---

## Dither

Retro dithering pattern effect using canvas.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Dither-TS-TW"
```

### Usage

```tsx
import Dither from './Dither'

<Dither />
```

---

## DotGrid

Interactive dot grid pattern with hover effects.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/DotGrid-TS-TW"
```

### Usage

```tsx
import DotGrid from './DotGrid'

<DotGrid />
```

---

## FaultyTerminal

Glitchy terminal/CRT effect with scan lines and distortion.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/FaultyTerminal-TS-TW"
```

### Usage

```tsx
import FaultyTerminal from './FaultyTerminal'

<FaultyTerminal />
```

---

## FloatingLines

Animated floating line particles background.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/FloatingLines-TS-TW"
```

### Usage

```tsx
import FloatingLines from './FloatingLines'

<FloatingLines />
```

---

## Galaxy

Starfield/galaxy animation with parallax effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Galaxy-TS-TW"
```

### Usage

```tsx
import Galaxy from './Galaxy'

<Galaxy />
```

---

## GradientBlinds

Animated gradient blinds/stripes effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/GradientBlinds-TS-TW"
```

### Usage

```tsx
import GradientBlinds from './GradientBlinds'

<GradientBlinds />
```

---

## GridDistortion

Interactive grid that distorts based on cursor position.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/GridDistortion-TS-TW"
```

### Usage

```tsx
import GridDistortion from './GridDistortion'

<GridDistortion />
```

---

## GridMotion

Animated grid with motion effects and transitions.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/GridMotion-TS-TW"
```

### Usage

```tsx
import GridMotion from './GridMotion'

<GridMotion />
```

---

## GridScan

Scanning line effect over a grid pattern.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/GridScan-TS-TW"
```

### Usage

```tsx
import GridScan from './GridScan'

<GridScan />
```

---

## Hyperspeed

Retro-futuristic highway/hyperspeed animation using Three.js with postprocessing bloom effects.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Hyperspeed-TS-TW"
```

### Dependencies

```bash
npm install three postprocessing
```

### Usage

```tsx
import Hyperspeed from './Hyperspeed'

<Hyperspeed
  effectOptions={{
    distortion: 'turbulentDistortion',
    length: 400,
    roadWidth: 10,
    fov: 90,
    speedUp: 2,
    colors: {
      roadColor: 0x080808,
      background: 0x000000,
      leftCars: [0xd856bf, 0x6750a2],
      rightCars: [0x03b3c3, 0x0e5ea5],
      sticks: 0x03b3c3
    }
  }}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `effectOptions.distortion` | `string` | `'turbulentDistortion'` | Distortion type |
| `effectOptions.length` | `number` | `400` | Road length |
| `effectOptions.roadWidth` | `number` | `10` | Road width |
| `effectOptions.fov` | `number` | `90` | Camera field of view |
| `effectOptions.speedUp` | `number` | `2` | Speed multiplier |
| `effectOptions.colors` | `object` | - | Color configuration |

---

## Iridescence

Iridescent/holographic color effect with mouse interaction using OGL.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Iridescence-TS-TW"
```

### Dependencies

```bash
npm install ogl
```

### Usage

```tsx
import Iridescence from './Iridescence'

<Iridescence
  color={[1, 1, 1]}
  speed={1.0}
  amplitude={0.1}
  mouseReact
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `color` | `[number, number, number]` | `[1, 1, 1]` | RGB color (0-1 range) |
| `speed` | `number` | `1.0` | Animation speed |
| `amplitude` | `number` | `0.1` | Mouse effect amplitude |
| `mouseReact` | `boolean` | `true` | Enable mouse interaction |

---

## LetterGlitch

Glitchy text/letter animation effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/LetterGlitch-TS-TW"
```

### Usage

```tsx
import LetterGlitch from './LetterGlitch'

<LetterGlitch />
```

---

## LightPillar

Vertical light pillar/beam effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/LightPillar-TS-TW"
```

### Usage

```tsx
import LightPillar from './LightPillar'

<LightPillar />
```

---

## LightRays

Animated light rays emanating from a point.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/LightRays-TS-TW"
```

### Usage

```tsx
import LightRays from './LightRays'

<LightRays />
```

---

## Lightning

Electric lightning bolt effect using WebGL shaders with fbm noise.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Lightning-TS-TW"
```

### Usage

```tsx
import Lightning from './Lightning'

<Lightning
  hue={230}
  xOffset={0}
  speed={1}
  intensity={1}
  size={1}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `hue` | `number` | `230` | Lightning color hue (0-360) |
| `xOffset` | `number` | `0` | Horizontal position offset |
| `speed` | `number` | `1` | Animation speed |
| `intensity` | `number` | `1` | Lightning brightness |
| `size` | `number` | `1` | Lightning scale |

---

## LiquidChrome

Liquid chrome/metallic effect with reflections.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/LiquidChrome-TS-TW"
```

### Usage

```tsx
import LiquidChrome from './LiquidChrome'

<LiquidChrome />
```

---

## LiquidEther

Ethereal liquid animation effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/LiquidEther-TS-TW"
```

### Usage

```tsx
import LiquidEther from './LiquidEther'

<LiquidEther />
```

---

## Orb

Animated glowing orb/sphere effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Orb-TS-TW"
```

### Usage

```tsx
import Orb from './Orb'

<Orb />
```

---

## Particles

3D particle field with customizable colors, movement, and mouse interaction using OGL.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Particles-TS-TW"
```

### Dependencies

```bash
npm install ogl
```

### Usage

```tsx
import Particles from './Particles'

<Particles
  particleCount={200}
  particleSpread={10}
  speed={0.1}
  particleColors={['#ffffff', '#ffffff', '#ffffff']}
  moveParticlesOnHover
  particleHoverFactor={1}
  alphaParticles
  particleBaseSize={100}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `particleCount` | `number` | `200` | Number of particles |
| `particleSpread` | `number` | `10` | Spread distance |
| `speed` | `number` | `0.1` | Animation speed |
| `particleColors` | `string[]` | `['#ffffff', '#ffffff', '#ffffff']` | Particle colors |
| `moveParticlesOnHover` | `boolean` | `false` | Move on mouse hover |
| `particleHoverFactor` | `number` | `1` | Hover movement strength |
| `alphaParticles` | `boolean` | `false` | Transparent particles |
| `particleBaseSize` | `number` | `100` | Base particle size |
| `sizeRandomness` | `number` | `1` | Size variation |
| `cameraDistance` | `number` | `20` | Camera distance |
| `disableRotation` | `boolean` | `false` | Disable rotation |

---

## PixelBlast

Pixelated explosion/blast effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/PixelBlast-TS-TW"
```

### Usage

```tsx
import PixelBlast from './PixelBlast'

<PixelBlast />
```

---

## PixelSnow

Pixelated falling snow animation.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/PixelSnow-TS-TW"
```

### Usage

```tsx
import PixelSnow from './PixelSnow'

<PixelSnow />
```

---

## Plasma

Classic plasma effect with color cycling.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Plasma-TS-TW"
```

### Usage

```tsx
import Plasma from './Plasma'

<Plasma />
```

---

## Prism

Prismatic light refraction effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Prism-TS-TW"
```

### Usage

```tsx
import Prism from './Prism'

<Prism />
```

---

## PrismaticBurst

Burst of prismatic colors animation.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/PrismaticBurst-TS-TW"
```

### Usage

```tsx
import PrismaticBurst from './PrismaticBurst'

<PrismaticBurst />
```

---

## RippleGrid

Grid with ripple wave effects.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/RippleGrid-TS-TW"
```

### Usage

```tsx
import RippleGrid from './RippleGrid'

<RippleGrid />
```

---

## Silk

Animated silk fabric effect using React Three Fiber with custom shaders.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Silk-TS-TW"
```

### Dependencies

```bash
npm install three @react-three/fiber
```

### Usage

```tsx
import Silk from './Silk'

<Silk
  speed={5}
  scale={1}
  color="#7B7481"
  noiseIntensity={1.5}
  rotation={0}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `speed` | `number` | `5` | Animation speed |
| `scale` | `number` | `1` | Pattern scale |
| `color` | `string` | `'#7B7481'` | Base color (hex) |
| `noiseIntensity` | `number` | `1.5` | Noise grain intensity |
| `rotation` | `number` | `0` | Pattern rotation |

---

## Squares

Animated scrolling grid of squares with hover highlighting.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Squares-TS-TW"
```

### Usage

```tsx
import Squares from './Squares'

<Squares
  direction="diagonal"
  speed={1}
  borderColor="#999"
  squareSize={40}
  hoverFillColor="#222"
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `direction` | `'diagonal' \| 'up' \| 'right' \| 'down' \| 'left'` | `'right'` | Movement direction |
| `speed` | `number` | `1` | Animation speed |
| `borderColor` | `string` | `'#999'` | Square border color |
| `squareSize` | `number` | `40` | Square size in pixels |
| `hoverFillColor` | `string` | `'#222'` | Fill color on hover |

---

## Threads

Animated flowing threads/lines with Perlin noise using OGL.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Threads-TS-TW"
```

### Dependencies

```bash
npm install ogl
```

### Usage

```tsx
import Threads from './Threads'

<Threads
  color={[1, 1, 1]}
  amplitude={1}
  distance={0}
  enableMouseInteraction
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `color` | `[number, number, number]` | `[1, 1, 1]` | RGB color (0-1 range) |
| `amplitude` | `number` | `1` | Wave amplitude |
| `distance` | `number` | `0` | Line spread distance |
| `enableMouseInteraction` | `boolean` | `false` | Enable mouse effects |

---

## Waves

Interactive wave lines that respond to cursor movement with Perlin noise.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Waves-TS-TW"
```

### Usage

```tsx
import Waves from './Waves'

<Waves
  lineColor="black"
  backgroundColor="transparent"
  waveSpeedX={0.0125}
  waveSpeedY={0.005}
  waveAmpX={32}
  waveAmpY={16}
  xGap={10}
  yGap={32}
  friction={0.925}
  tension={0.005}
  maxCursorMove={100}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `lineColor` | `string` | `'black'` | Line color |
| `backgroundColor` | `string` | `'transparent'` | Background color |
| `waveSpeedX` | `number` | `0.0125` | Horizontal wave speed |
| `waveSpeedY` | `number` | `0.005` | Vertical wave speed |
| `waveAmpX` | `number` | `32` | Horizontal wave amplitude |
| `waveAmpY` | `number` | `16` | Vertical wave amplitude |
| `xGap` | `number` | `10` | Horizontal gap between lines |
| `yGap` | `number` | `32` | Vertical gap between points |
| `friction` | `number` | `0.925` | Cursor movement friction |
| `tension` | `number` | `0.005` | Line tension |
| `maxCursorMove` | `number` | `100` | Max cursor displacement |

---

## Common Dependencies

Many background components use these libraries:

| Library | Components |
|---------|-----------|
| `ogl` | Aurora, Iridescence, Particles, Threads |
| `three` | Ballpit, Hyperspeed, Silk |
| `@react-three/fiber` | Silk |
| `gsap` | Ballpit |
| `postprocessing` | Hyperspeed |

---

## License

MIT License - See [LICENSE](../LICENSE) for details.

## Documentation

For more examples and live demos, visit [reactbits.dev/backgrounds](https://reactbits.dev/backgrounds)
