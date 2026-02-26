# React Bits Documentation

A comprehensive library of **120+ animated React components** built with TypeScript and Tailwind CSS.

---

## Categories

| Category | Components | Description |
|----------|------------|-------------|
| [**Animations**](./Animations.md) | 27 | Cursor effects, transitions, magnetic elements, and interactive animations |
| [**Backgrounds**](./Backgrounds.md) | 35 | Animated backgrounds, particles, gradients, and visual effects |
| [**Components**](./Components.md) | 35 | Interactive UI components, cards, navigation, and layouts |
| [**Text Animations**](./TextAnimations.md) | 23 | Text effects, typing animations, and typography enhancements |

---

## Quick Start

### Installation

All components can be installed using the shadcn CLI:

```bash
# Using pnpm
pnpm dlx shadcn@latest add "https://reactbits.dev/r/ComponentName-TS-TW"

# Using npm
npx shadcn@latest add "https://reactbits.dev/r/ComponentName-TS-TW"

# Using yarn
yarn dlx shadcn@latest add "https://reactbits.dev/r/ComponentName-TS-TW"

# Using bun
bunx shadcn@latest add "https://reactbits.dev/r/ComponentName-TS-TW"
```

Replace `ComponentName` with the name of the component you want to install.

---

## Component Overview

### Animations (27 components)

| Component | Description | Dependencies |
|-----------|-------------|--------------|
| AnimatedContent | Scroll-triggered content animation | gsap |
| Antigravity | 3D physics simulation | three, @react-three/fiber, @react-three/rapier |
| BlobCursor | Fluid blob cursor effect | ogl |
| ClickSpark | Click spark/particle effects | - |
| Crosshair | Custom crosshair cursor | - |
| Cubes | 3D animated cube grid | three |
| ElectricBorder | Electric lightning border | - |
| FadeContent | Scroll-triggered fade animation | gsap |
| GhostCursor | Ghost-like cursor trail | three |
| GlareHover | Glare effect on hover | - |
| GradualBlur | Gradual blur edge effect | mathjs |
| ImageTrail | Mouse-following image trail | gsap |
| LaserFlow | Animated laser beam effect | three |
| LogoLoop | Infinite logo marquee | - |
| Magnet | Magnetic hover effect | - |
| MagnetLines | Grid of magnetic lines | - |
| MetaBalls | Organic metaball animation | ogl |
| MetallicPaint | Liquid metallic effect | - |
| Noise | Film grain noise overlay | - |
| PixelTrail | Pixelated cursor trail | three |
| PixelTransition | Pixel-based transitions | gsap |
| Ribbons | Animated ribbon trails | ogl |
| ShapeBlur | Mouse-reactive shape blur | three |
| SplashCursor | Fluid simulation cursor | - |
| StarBorder | Animated star border | - |
| StickerPeel | Draggable sticker effect | gsap |
| TargetCursor | Targeting cursor animation | gsap |

### Backgrounds (35 components)

| Component | Description | Dependencies |
|-----------|-------------|--------------|
| Aurora | Aurora borealis effect | ogl |
| Balatro | Retro psychedelic patterns | - |
| Ballpit | 3D ball physics | three, gsap |
| Beams | Light beam effects | - |
| ColorBends | Gradient color bending | - |
| DarkVeil | Dark vignette overlay | - |
| Dither | Retro dithering pattern | - |
| DotGrid | Interactive dot grid | - |
| FaultyTerminal | CRT/glitch terminal effect | - |
| FloatingLines | Floating line particles | - |
| Galaxy | Starfield/galaxy parallax | - |
| GradientBlinds | Gradient blinds/stripes | - |
| GridDistortion | Interactive grid distortion | - |
| GridMotion | Animated grid motion | - |
| GridScan | Scanning line grid | - |
| Hyperspeed | Retro highway effect | three, postprocessing |
| Iridescence | Holographic color effect | ogl |
| LetterGlitch | Glitchy letter animation | - |
| LightPillar | Vertical light beams | - |
| LightRays | Animated light rays | - |
| Lightning | Electric lightning effect | - |
| LiquidChrome | Liquid chrome reflection | - |
| LiquidEther | Ethereal liquid animation | - |
| Orb | Glowing orb effect | - |
| Particles | 3D particle field | ogl |
| PixelBlast | Pixelated explosion | - |
| PixelSnow | Pixelated falling snow | - |
| Plasma | Classic plasma effect | - |
| Prism | Light refraction effect | - |
| PrismaticBurst | Prismatic color burst | - |
| RippleGrid | Ripple wave grid | - |
| Silk | Silk fabric animation | three, @react-three/fiber |
| Squares | Scrolling square grid | - |
| Threads | Flowing thread lines | ogl |
| Waves | Interactive wave lines | - |

### Components (35 components)

| Component | Description | Dependencies |
|-----------|-------------|--------------|
| AnimatedList | Staggered list animation | motion |
| BounceCards | Bouncy card stack | motion |
| BubbleMenu | Circular bubble menu | - |
| CardNav | Card-based navigation | - |
| CardSwap | Swappable card gestures | motion |
| Carousel | Smooth carousel/slider | - |
| ChromaGrid | Color-shifting grid | - |
| CircularGallery | 3D circular gallery | - |
| Counter | Animated number counter | motion |
| DecayCard | Decay/distortion card | - |
| Dock | macOS-style dock | motion |
| DomeGallery | 3D dome gallery | - |
| ElasticSlider | Elastic physics slider | - |
| FlowingMenu | Morphing menu animation | - |
| FluidGlass | Glassmorphism component | - |
| FlyingPosters | 3D flying poster gallery | - |
| Folder | macOS folder icon | - |
| GlassIcons | Glassmorphism icons | - |
| GlassSurface | Glass surface container | - |
| GooeyNav | Gooey blob navigation | - |
| InfiniteMenu | Infinite scrolling menu | - |
| Lanyard | Discord-style status card | - |
| MagicBento | Animated bento grid | - |
| Masonry | Masonry grid layout | gsap |
| ModelViewer | 3D model viewer | three, @react-three/fiber |
| PillNav | Pill-shaped navigation | - |
| PixelCard | Pixelated retro card | - |
| ProfileCard | Animated profile card | - |
| ReflectiveCard | Reflective/mirror card | - |
| ScrollStack | Scroll-triggered card stack | - |
| SpotlightCard | Cursor spotlight card | - |
| Stack | Draggable card stack | motion |
| StaggeredMenu | Staggered menu animation | - |
| Stepper | Step indicator/progress | - |
| TiltedCard | 3D perspective tilt card | motion |

### Text Animations (23 components)

| Component | Description | Dependencies |
|-----------|-------------|--------------|
| ASCIIText | ASCII art text rendering | - |
| BlurText | Blur-to-focus text reveal | motion |
| CircularText | Circular path text | - |
| CountUp | Animated counting number | motion |
| CurvedLoop | Curved/wavy path text | - |
| DecryptedText | Matrix decryption effect | motion |
| FallingText | Physics falling text | - |
| FuzzyText | Fuzzy/vibrating text | - |
| GlitchText | Cyberpunk glitch effect | - |
| GradientText | Animated gradient text | - |
| RotatingText | Text rotation carousel | motion |
| ScrambledText | Random character scramble | - |
| ScrollFloat | Scroll parallax text | - |
| ScrollReveal | Scroll-triggered reveal | - |
| ScrollVelocity | Velocity-based text | - |
| ShinyText | Shimmering shine effect | - |
| Shuffle | Text shuffle animation | - |
| SplitText | Advanced text splitting | gsap, @gsap/react |
| TextCursor | Custom text cursor | - |
| TextPressure | Pressure variation text | - |
| TextType | Typewriter animation | - |
| TrueFocus | Reading focus highlight | - |
| VariableProximity | Proximity font weight | - |

---

## Common Dependencies

| Package | Description | Install |
|---------|-------------|---------|
| `motion` | Animation library | `npm install motion` |
| `gsap` | Animation platform | `npm install gsap` |
| `@gsap/react` | GSAP React hooks | `npm install @gsap/react` |
| `three` | 3D graphics library | `npm install three` |
| `@react-three/fiber` | React Three.js renderer | `npm install @react-three/fiber` |
| `@react-three/drei` | R3F helpers | `npm install @react-three/drei` |
| `@react-three/rapier` | Physics engine | `npm install @react-three/rapier` |
| `ogl` | WebGL library | `npm install ogl` |
| `postprocessing` | Three.js post-processing | `npm install postprocessing` |

---

## Tech Stack

- **React 18+** with TypeScript
- **Tailwind CSS** for styling
- **Motion** (Framer Motion) for animations
- **GSAP** for advanced animations
- **Three.js** for 3D graphics
- **OGL** for WebGL effects
- **WebGL/GLSL** shaders

---

## Browser Support

All components support modern browsers:
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

Some WebGL components may require hardware acceleration.

---

## License

MIT License - See [LICENSE](../LICENSE) for details.

---

## Links

- **Website:** [reactbits.dev](https://reactbits.dev)
- **GitHub:** [github.com/DavidHDev/react-bits](https://github.com/DavidHDev/react-bits)
- **Documentation:** [reactbits.dev/docs](https://reactbits.dev/docs)
