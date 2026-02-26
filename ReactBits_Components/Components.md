# UI Components

A comprehensive collection of 35 interactive UI components for React with TypeScript and Tailwind CSS.

---

## Table of Contents

1. [AnimatedList](#animatedlist)
2. [BounceCards](#bouncecards)
3. [BubbleMenu](#bubblemenu)
4. [CardNav](#cardnav)
5. [CardSwap](#cardswap)
6. [Carousel](#carousel)
7. [ChromaGrid](#chromagrid)
8. [CircularGallery](#circulargallery)
9. [Counter](#counter)
10. [DecayCard](#decaycard)
11. [Dock](#dock)
12. [DomeGallery](#domegallery)
13. [ElasticSlider](#elasticslider)
14. [FlowingMenu](#flowingmenu)
15. [FluidGlass](#fluidglass)
16. [FlyingPosters](#flyingposters)
17. [Folder](#folder)
18. [GlassIcons](#glassicons)
19. [GlassSurface](#glasssurface)
20. [GooeyNav](#gooeynav)
21. [InfiniteMenu](#infinitemenu)
22. [Lanyard](#lanyard)
23. [MagicBento](#magicbento)
24. [Masonry](#masonry)
25. [ModelViewer](#modelviewer)
26. [PillNav](#pillnav)
27. [PixelCard](#pixelcard)
28. [ProfileCard](#profilecard)
29. [ReflectiveCard](#reflectivecard)
30. [ScrollStack](#scrollstack)
31. [SpotlightCard](#spotlightcard)
32. [Stack](#stack)
33. [StaggeredMenu](#staggeredmenu)
34. [Stepper](#stepper)
35. [TiltedCard](#tiltedcard)

---

## AnimatedList

Animated list component with staggered entrance animations.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/AnimatedList-TS-TW"
```

### Dependencies

```bash
npm install motion
```

### Usage

```tsx
import AnimatedList from './AnimatedList'

<AnimatedList>
  <div>Item 1</div>
  <div>Item 2</div>
  <div>Item 3</div>
</AnimatedList>
```

---

## BounceCards

Card stack with bouncy spring physics animations.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/BounceCards-TS-TW"
```

### Dependencies

```bash
npm install motion
```

### Usage

```tsx
import BounceCards from './BounceCards'

<BounceCards />
```

---

## BubbleMenu

Circular bubble-style navigation menu.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/BubbleMenu-TS-TW"
```

### Usage

```tsx
import BubbleMenu from './BubbleMenu'

<BubbleMenu />
```

---

## CardNav

Animated card-based navigation component.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/CardNav-TS-TW"
```

### Usage

```tsx
import CardNav from './CardNav'

<CardNav />
```

---

## CardSwap

Swappable card component with drag gestures.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/CardSwap-TS-TW"
```

### Dependencies

```bash
npm install motion
```

### Usage

```tsx
import CardSwap from './CardSwap'

<CardSwap />
```

---

## Carousel

Smooth carousel/slider component with navigation.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Carousel-TS-TW"
```

### Usage

```tsx
import Carousel from './Carousel'

<Carousel />
```

---

## ChromaGrid

Color-shifting grid component with hover effects.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ChromaGrid-TS-TW"
```

### Usage

```tsx
import ChromaGrid from './ChromaGrid'

<ChromaGrid />
```

---

## CircularGallery

3D circular image gallery with rotation.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/CircularGallery-TS-TW"
```

### Usage

```tsx
import CircularGallery from './CircularGallery'

<CircularGallery />
```

---

## Counter

Animated number counter with rolling digit animation using Motion.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Counter-TS-TW"
```

### Dependencies

```bash
npm install motion
```

### Usage

```tsx
import Counter from './Counter'

<Counter
  value={1234.56}
  fontSize={100}
  padding={0}
  gap={8}
  textColor="white"
  fontWeight="bold"
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `value` | `number` | - | The number to display |
| `fontSize` | `number` | `100` | Font size in pixels |
| `padding` | `number` | `0` | Vertical padding |
| `places` | `PlaceValue[]` | auto | Digit place values |
| `gap` | `number` | `8` | Gap between digits |
| `borderRadius` | `number` | `4` | Border radius |
| `horizontalPadding` | `number` | `8` | Horizontal padding |
| `textColor` | `string` | `'inherit'` | Text color |
| `fontWeight` | `string` | `'inherit'` | Font weight |
| `gradientHeight` | `number` | `16` | Gradient overlay height |
| `gradientFrom` | `string` | `'black'` | Gradient start color |
| `gradientTo` | `string` | `'transparent'` | Gradient end color |

---

## DecayCard

Card with decay/distortion effect on interaction.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/DecayCard-TS-TW"
```

### Usage

```tsx
import DecayCard from './DecayCard'

<DecayCard />
```

---

## Dock

macOS-style dock with magnification effect using Motion.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Dock-TS-TW"
```

### Dependencies

```bash
npm install motion
```

### Usage

```tsx
import Dock from './Dock'

const items = [
  { icon: <HomeIcon />, label: 'Home', onClick: () => {} },
  { icon: <SearchIcon />, label: 'Search', onClick: () => {} },
  { icon: <SettingsIcon />, label: 'Settings', onClick: () => {} }
];

<Dock
  items={items}
  magnification={70}
  distance={200}
  panelHeight={64}
  baseItemSize={50}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `items` | `DockItemData[]` | - | Dock items array |
| `magnification` | `number` | `70` | Max magnified size |
| `distance` | `number` | `200` | Magnification distance |
| `panelHeight` | `number` | `64` | Dock panel height |
| `baseItemSize` | `number` | `50` | Base icon size |
| `dockHeight` | `number` | `256` | Dock container height |
| `spring` | `SpringOptions` | `{ mass: 0.1, stiffness: 150, damping: 12 }` | Spring config |

---

## DomeGallery

3D dome-shaped image gallery.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/DomeGallery-TS-TW"
```

### Usage

```tsx
import DomeGallery from './DomeGallery'

<DomeGallery />
```

---

## ElasticSlider

Slider with elastic/rubber band physics.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ElasticSlider-TS-TW"
```

### Usage

```tsx
import ElasticSlider from './ElasticSlider'

<ElasticSlider />
```

---

## FlowingMenu

Animated flowing/morphing menu.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/FlowingMenu-TS-TW"
```

### Usage

```tsx
import FlowingMenu from './FlowingMenu'

<FlowingMenu />
```

---

## FluidGlass

Glassmorphism component with fluid animations.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/FluidGlass-TS-TW"
```

### Usage

```tsx
import FluidGlass from './FluidGlass'

<FluidGlass />
```

---

## FlyingPosters

3D flying poster gallery effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/FlyingPosters-TS-TW"
```

### Usage

```tsx
import FlyingPosters from './FlyingPosters'

<FlyingPosters />
```

---

## Folder

macOS-style folder icon component.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Folder-TS-TW"
```

### Usage

```tsx
import Folder from './Folder'

<Folder />
```

---

## GlassIcons

Glassmorphism icon set component.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/GlassIcons-TS-TW"
```

### Usage

```tsx
import GlassIcons from './GlassIcons'

<GlassIcons />
```

---

## GlassSurface

Glassmorphism surface/container component.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/GlassSurface-TS-TW"
```

### Usage

```tsx
import GlassSurface from './GlassSurface'

<GlassSurface />
```

---

## GooeyNav

Gooey/blob-style navigation with SVG filters.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/GooeyNav-TS-TW"
```

### Usage

```tsx
import GooeyNav from './GooeyNav'

<GooeyNav />
```

---

## InfiniteMenu

Infinite scrolling menu component.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/InfiniteMenu-TS-TW"
```

### Usage

```tsx
import InfiniteMenu from './InfiniteMenu'

<InfiniteMenu />
```

---

## Lanyard

Discord-style lanyard/status card component.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Lanyard-TS-TW"
```

### Usage

```tsx
import Lanyard from './Lanyard'

<Lanyard />
```

---

## MagicBento

Animated bento grid layout component.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/MagicBento-TS-TW"
```

### Usage

```tsx
import MagicBento from './MagicBento'

<MagicBento />
```

---

## Masonry

Animated masonry grid layout with GSAP animations.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Masonry-TS-TW"
```

### Dependencies

```bash
npm install gsap
```

### Usage

```tsx
import Masonry from './Masonry'

const items = [
  { id: '1', img: '/image1.jpg', url: '#', height: 400 },
  { id: '2', img: '/image2.jpg', url: '#', height: 300 },
  { id: '3', img: '/image3.jpg', url: '#', height: 500 }
];

<Masonry
  items={items}
  animateFrom="bottom"
  stagger={0.05}
  scaleOnHover
  hoverScale={0.95}
  blurToFocus
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `items` | `Item[]` | - | Array of masonry items |
| `ease` | `string` | `'power3.out'` | GSAP easing |
| `duration` | `number` | `0.6` | Animation duration |
| `stagger` | `number` | `0.05` | Stagger delay |
| `animateFrom` | `string` | `'bottom'` | Animation direction |
| `scaleOnHover` | `boolean` | `true` | Scale on hover |
| `hoverScale` | `number` | `0.95` | Hover scale factor |
| `blurToFocus` | `boolean` | `true` | Blur to focus effect |
| `colorShiftOnHover` | `boolean` | `false` | Color shift on hover |

---

## ModelViewer

3D model viewer component.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ModelViewer-TS-TW"
```

### Dependencies

```bash
npm install three @react-three/fiber @react-three/drei
```

### Usage

```tsx
import ModelViewer from './ModelViewer'

<ModelViewer />
```

---

## PillNav

Pill-shaped navigation component.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/PillNav-TS-TW"
```

### Usage

```tsx
import PillNav from './PillNav'

<PillNav />
```

---

## PixelCard

Pixelated card component with retro effects.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/PixelCard-TS-TW"
```

### Usage

```tsx
import PixelCard from './PixelCard'

<PixelCard />
```

---

## ProfileCard

Animated profile/user card component.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ProfileCard-TS-TW"
```

### Usage

```tsx
import ProfileCard from './ProfileCard'

<ProfileCard />
```

---

## ReflectiveCard

Card with reflective/mirror effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ReflectiveCard-TS-TW"
```

### Usage

```tsx
import ReflectiveCard from './ReflectiveCard'

<ReflectiveCard />
```

---

## ScrollStack

Scroll-triggered stacking card animation.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ScrollStack-TS-TW"
```

### Usage

```tsx
import ScrollStack from './ScrollStack'

<ScrollStack />
```

---

## SpotlightCard

Card with cursor-following spotlight effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/SpotlightCard-TS-TW"
```

### Usage

```tsx
import SpotlightCard from './SpotlightCard'

<SpotlightCard
  spotlightColor="rgba(255, 255, 255, 0.25)"
  className="w-96 h-64"
>
  <h2>Card Title</h2>
  <p>Card content goes here</p>
</SpotlightCard>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `children` | `ReactNode` | - | Card content |
| `className` | `string` | `''` | Additional classes |
| `spotlightColor` | `string` | `'rgba(255, 255, 255, 0.25)'` | Spotlight color |

---

## Stack

Draggable card stack with 3D rotation using Motion.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Stack-TS-TW"
```

### Dependencies

```bash
npm install motion
```

### Usage

```tsx
import Stack from './Stack'

const cards = [
  <img src="/card1.jpg" alt="Card 1" />,
  <img src="/card2.jpg" alt="Card 2" />,
  <img src="/card3.jpg" alt="Card 3" />
];

<Stack
  cards={cards}
  randomRotation
  sensitivity={200}
  sendToBackOnClick
  autoplay
  autoplayDelay={3000}
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `cards` | `ReactNode[]` | `[]` | Array of card content |
| `randomRotation` | `boolean` | `false` | Random card rotation |
| `sensitivity` | `number` | `200` | Drag sensitivity |
| `sendToBackOnClick` | `boolean` | `false` | Click to send to back |
| `autoplay` | `boolean` | `false` | Auto-rotate cards |
| `autoplayDelay` | `number` | `3000` | Autoplay interval (ms) |
| `pauseOnHover` | `boolean` | `false` | Pause on hover |
| `mobileClickOnly` | `boolean` | `false` | Click-only on mobile |
| `mobileBreakpoint` | `number` | `768` | Mobile breakpoint |
| `animationConfig` | `object` | `{ stiffness: 260, damping: 20 }` | Spring config |

---

## StaggeredMenu

Menu with staggered animation entries.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/StaggeredMenu-TS-TW"
```

### Usage

```tsx
import StaggeredMenu from './StaggeredMenu'

<StaggeredMenu />
```

---

## Stepper

Step indicator/progress component.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Stepper-TS-TW"
```

### Usage

```tsx
import Stepper from './Stepper'

<Stepper />
```

---

## TiltedCard

3D perspective tilt card with hover effects using Motion.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/TiltedCard-TS-TW"
```

### Dependencies

```bash
npm install motion
```

### Usage

```tsx
import TiltedCard from './TiltedCard'

<TiltedCard
  imageSrc="/your-image.jpg"
  altText="Card image"
  captionText="Hover caption"
  containerHeight="300px"
  containerWidth="100%"
  imageHeight="300px"
  imageWidth="300px"
  scaleOnHover={1.1}
  rotateAmplitude={14}
  showTooltip
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `imageSrc` | `string` | - | Image source URL |
| `altText` | `string` | `'Tilted card image'` | Image alt text |
| `captionText` | `string` | `''` | Tooltip caption |
| `containerHeight` | `string` | `'300px'` | Container height |
| `containerWidth` | `string` | `'100%'` | Container width |
| `imageHeight` | `string` | `'300px'` | Image height |
| `imageWidth` | `string` | `'300px'` | Image width |
| `scaleOnHover` | `number` | `1.1` | Scale factor on hover |
| `rotateAmplitude` | `number` | `14` | Max rotation degrees |
| `showMobileWarning` | `boolean` | `true` | Show mobile warning |
| `showTooltip` | `boolean` | `true` | Show tooltip |
| `overlayContent` | `ReactNode` | `null` | Overlay content |
| `displayOverlayContent` | `boolean` | `false` | Show overlay |

---

## Common Dependencies

Many components use these libraries:

| Library | Components |
|---------|-----------|
| `motion` | Dock, Counter, Stack, TiltedCard, AnimatedList, BounceCards, CardSwap |
| `gsap` | Masonry |
| `three` | ModelViewer |
| `@react-three/fiber` | ModelViewer |
| `@react-three/drei` | ModelViewer |

---

## License

MIT License - See [LICENSE](../LICENSE) for details.

## Documentation

For more examples and live demos, visit [reactbits.dev/components](https://reactbits.dev/components)
