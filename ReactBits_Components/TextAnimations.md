# Text Animation Components

A comprehensive collection of 23 text animation components for React with TypeScript and Tailwind CSS.

---

## Table of Contents

1. [ASCIIText](#asciitext)
2. [BlurText](#blurtext)
3. [CircularText](#circulartext)
4. [CountUp](#countup)
5. [CurvedLoop](#curvedloop)
6. [DecryptedText](#decryptedtext)
7. [FallingText](#fallingtext)
8. [FuzzyText](#fuzzytext)
9. [GlitchText](#glitchtext)
10. [GradientText](#gradienttext)
11. [RotatingText](#rotatingtext)
12. [ScrambledText](#scrambledtext)
13. [ScrollFloat](#scrollfloat)
14. [ScrollReveal](#scrollreveal)
15. [ScrollVelocity](#scrollvelocity)
16. [ShinyText](#shinytext)
17. [Shuffle](#shuffle)
18. [SplitText](#splittext)
19. [TextCursor](#textcursor)
20. [TextPressure](#textpressure)
21. [TextType](#texttype)
22. [TrueFocus](#truefocus)
23. [VariableProximity](#variableproximity)

---

## ASCIIText

Converts text to ASCII art style rendering.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ASCIIText-TS-TW"
```

### Usage

```tsx
import ASCIIText from './ASCIIText'

<ASCIIText text="Hello" />
```

---

## BlurText

Scroll-triggered blur-to-focus text reveal animation using Motion.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/BlurText-TS-TW"
```

### Dependencies

```bash
npm install motion
```

### Usage

```tsx
import BlurText from './BlurText'

<BlurText
  text="Your animated text here"
  delay={200}
  animateBy="words"
  direction="top"
  className="text-4xl font-bold"
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `text` | `string` | `''` | Text to animate |
| `delay` | `number` | `200` | Delay between elements (ms) |
| `animateBy` | `'words' \| 'letters'` | `'words'` | Split text by |
| `direction` | `'top' \| 'bottom'` | `'top'` | Animation direction |
| `threshold` | `number` | `0.1` | Intersection threshold |
| `rootMargin` | `string` | `'0px'` | Observer root margin |
| `stepDuration` | `number` | `0.35` | Animation step duration |
| `easing` | `Easing` | `(t) => t` | Easing function |
| `onAnimationComplete` | `() => void` | - | Completion callback |
| `animationFrom` | `object` | - | Custom initial state |
| `animationTo` | `object[]` | - | Custom animation keyframes |

---

## CircularText

Text arranged in a circular path with rotation animation.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/CircularText-TS-TW"
```

### Usage

```tsx
import CircularText from './CircularText'

<CircularText text="Spinning Text • " />
```

---

## CountUp

Animated counting number with spring physics using Motion.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/CountUp-TS-TW"
```

### Dependencies

```bash
npm install motion
```

### Usage

```tsx
import CountUp from './CountUp'

<CountUp
  to={1000}
  from={0}
  direction="up"
  duration={2}
  separator=","
  className="text-6xl font-bold"
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `to` | `number` | - | Target number |
| `from` | `number` | `0` | Starting number |
| `direction` | `'up' \| 'down'` | `'up'` | Count direction |
| `delay` | `number` | `0` | Start delay (s) |
| `duration` | `number` | `2` | Animation duration (s) |
| `separator` | `string` | `''` | Thousands separator |
| `startWhen` | `boolean` | `true` | Conditional start |
| `onStart` | `() => void` | - | Start callback |
| `onEnd` | `() => void` | - | End callback |

---

## CurvedLoop

Text that follows a curved/wavy path animation.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/CurvedLoop-TS-TW"
```

### Usage

```tsx
import CurvedLoop from './CurvedLoop'

<CurvedLoop text="Curved Text Animation" />
```

---

## DecryptedText

Matrix-style text decryption/scrambling effect using Motion.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/DecryptedText-TS-TW"
```

### Dependencies

```bash
npm install motion
```

### Usage

```tsx
import DecryptedText from './DecryptedText'

<DecryptedText
  text="Secret Message"
  speed={50}
  maxIterations={10}
  sequential
  revealDirection="start"
  animateOn="hover"
  className="text-white"
  encryptedClassName="text-gray-500"
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `text` | `string` | - | Text to animate |
| `speed` | `number` | `50` | Scramble speed (ms) |
| `maxIterations` | `number` | `10` | Max scramble iterations |
| `sequential` | `boolean` | `false` | Reveal sequentially |
| `revealDirection` | `'start' \| 'end' \| 'center'` | `'start'` | Reveal direction |
| `useOriginalCharsOnly` | `boolean` | `false` | Only use original chars |
| `characters` | `string` | `'ABC...xyz!@#...'` | Scramble character set |
| `animateOn` | `'view' \| 'hover' \| 'both'` | `'hover'` | Trigger type |
| `encryptedClassName` | `string` | `''` | Encrypted char class |

---

## FallingText

Text with physics-based falling/gravity animation.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/FallingText-TS-TW"
```

### Usage

```tsx
import FallingText from './FallingText'

<FallingText text="Falling Letters" />
```

---

## FuzzyText

Text with fuzzy/vibrating effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/FuzzyText-TS-TW"
```

### Usage

```tsx
import FuzzyText from './FuzzyText'

<FuzzyText text="Fuzzy Text" />
```

---

## GlitchText

Cyberpunk-style glitch text effect with CSS animations.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/GlitchText-TS-TW"
```

### Tailwind Config

Add these animations to your `tailwind.config.js`:

```js
module.exports = {
  theme: {
    extend: {
      keyframes: {
        glitch: {
          "0%": { "clip-path": "inset(20% 0 50% 0)" },
          "5%": { "clip-path": "inset(10% 0 60% 0)" },
          "10%": { "clip-path": "inset(15% 0 55% 0)" },
          "15%": { "clip-path": "inset(25% 0 35% 0)" },
          "20%": { "clip-path": "inset(30% 0 40% 0)" },
          "25%": { "clip-path": "inset(40% 0 20% 0)" },
          "30%": { "clip-path": "inset(10% 0 60% 0)" },
          "35%": { "clip-path": "inset(15% 0 55% 0)" },
          "40%": { "clip-path": "inset(25% 0 35% 0)" },
          "45%": { "clip-path": "inset(30% 0 40% 0)" },
          "50%": { "clip-path": "inset(20% 0 50% 0)" },
          "55%": { "clip-path": "inset(10% 0 60% 0)" },
          "60%": { "clip-path": "inset(15% 0 55% 0)" },
          "65%": { "clip-path": "inset(25% 0 35% 0)" },
          "70%": { "clip-path": "inset(30% 0 40% 0)" },
          "75%": { "clip-path": "inset(40% 0 20% 0)" },
          "80%": { "clip-path": "inset(20% 0 50% 0)" },
          "85%": { "clip-path": "inset(10% 0 60% 0)" },
          "90%": { "clip-path": "inset(15% 0 55% 0)" },
          "95%": { "clip-path": "inset(25% 0 35% 0)" },
          "100%": { "clip-path": "inset(30% 0 40% 0)" },
        },
      },
      animation: {
        "glitch-after": "glitch var(--after-duration) infinite linear alternate-reverse",
        "glitch-before": "glitch var(--before-duration) infinite linear alternate-reverse",
      },
    },
  },
}
```

### Usage

```tsx
import GlitchText from './GlitchText'

<GlitchText
  speed={0.5}
  enableShadows
  enableOnHover={false}
>
  Glitch Effect
</GlitchText>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `children` | `string` | - | Text content |
| `speed` | `number` | `0.5` | Animation speed |
| `enableShadows` | `boolean` | `true` | Enable color shadows |
| `enableOnHover` | `boolean` | `false` | Only glitch on hover |
| `className` | `string` | `''` | Additional classes |

---

## GradientText

Animated gradient color text effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/GradientText-TS-TW"
```

### Usage

```tsx
import GradientText from './GradientText'

<GradientText>Gradient Text</GradientText>
```

---

## RotatingText

Text rotation/carousel with customizable animations using Motion.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/RotatingText-TS-TW"
```

### Dependencies

```bash
npm install motion
```

### Usage

```tsx
import RotatingText from './RotatingText'

<RotatingText
  texts={['First', 'Second', 'Third']}
  rotationInterval={2000}
  splitBy="characters"
  staggerDuration={0.025}
  staggerFrom="first"
  loop
  auto
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `texts` | `string[]` | - | Array of texts to rotate |
| `rotationInterval` | `number` | `2000` | Rotation interval (ms) |
| `splitBy` | `string` | `'characters'` | Split mode |
| `staggerDuration` | `number` | `0` | Stagger delay per element |
| `staggerFrom` | `string \| number` | `'first'` | Stagger origin |
| `loop` | `boolean` | `true` | Loop rotation |
| `auto` | `boolean` | `true` | Auto-rotate |
| `transition` | `Transition` | spring | Motion transition |
| `initial` | `Target` | `{ y: '100%', opacity: 0 }` | Initial state |
| `animate` | `Target` | `{ y: 0, opacity: 1 }` | Animate state |
| `exit` | `Target` | `{ y: '-120%', opacity: 0 }` | Exit state |
| `onNext` | `(index: number) => void` | - | Index change callback |

### Ref Methods

```tsx
const ref = useRef<RotatingTextRef>(null);

ref.current?.next();      // Go to next text
ref.current?.previous();  // Go to previous text
ref.current?.jumpTo(2);   // Jump to specific index
ref.current?.reset();     // Reset to first text
```

---

## ScrambledText

Random character scrambling text effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ScrambledText-TS-TW"
```

### Usage

```tsx
import ScrambledText from './ScrambledText'

<ScrambledText text="Scrambled" />
```

---

## ScrollFloat

Text that floats/parallax on scroll.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ScrollFloat-TS-TW"
```

### Usage

```tsx
import ScrollFloat from './ScrollFloat'

<ScrollFloat>Floating Text</ScrollFloat>
```

---

## ScrollReveal

Scroll-triggered text reveal animation.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ScrollReveal-TS-TW"
```

### Usage

```tsx
import ScrollReveal from './ScrollReveal'

<ScrollReveal>Revealed on Scroll</ScrollReveal>
```

---

## ScrollVelocity

Text that changes based on scroll velocity/speed.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ScrollVelocity-TS-TW"
```

### Usage

```tsx
import ScrollVelocity from './ScrollVelocity'

<ScrollVelocity text="Velocity Text" />
```

---

## ShinyText

Shimmering/shiny text highlight effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/ShinyText-TS-TW"
```

### Usage

```tsx
import ShinyText from './ShinyText'

<ShinyText>Shiny Text</ShinyText>
```

---

## Shuffle

Text shuffle/randomize animation.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/Shuffle-TS-TW"
```

### Usage

```tsx
import Shuffle from './Shuffle'

<Shuffle text="Shuffle Me" />
```

---

## SplitText

Advanced text splitting animation with GSAP SplitText plugin.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/SplitText-TS-TW"
```

### Dependencies

```bash
npm install gsap @gsap/react
```

**Note:** Requires GSAP Club membership for SplitText plugin.

### Usage

```tsx
import SplitText from './SplitText'

<SplitText
  text="Split animated text"
  className="text-4xl font-bold"
  delay={50}
  duration={1.25}
  ease="power3.out"
  splitType="chars"
  from={{ opacity: 0, y: 40 }}
  to={{ opacity: 1, y: 0 }}
  tag="h1"
/>
```

### Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `text` | `string` | - | Text to animate |
| `delay` | `number` | `50` | Stagger delay (ms) |
| `duration` | `number` | `1.25` | Animation duration |
| `ease` | `string` | `'power3.out'` | GSAP easing |
| `splitType` | `string` | `'chars'` | Split type: chars, words, lines |
| `from` | `gsap.TweenVars` | `{ opacity: 0, y: 40 }` | Initial state |
| `to` | `gsap.TweenVars` | `{ opacity: 1, y: 0 }` | Final state |
| `threshold` | `number` | `0.1` | Scroll threshold |
| `rootMargin` | `string` | `'-100px'` | Observer margin |
| `tag` | `string` | `'p'` | HTML element tag |
| `textAlign` | `string` | `'center'` | Text alignment |
| `onLetterAnimationComplete` | `() => void` | - | Completion callback |

---

## TextCursor

Custom text cursor/caret animation.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/TextCursor-TS-TW"
```

### Usage

```tsx
import TextCursor from './TextCursor'

<TextCursor text="Typing..." />
```

---

## TextPressure

Text with pressure/weight variation effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/TextPressure-TS-TW"
```

### Usage

```tsx
import TextPressure from './TextPressure'

<TextPressure text="Pressure Text" />
```

---

## TextType

Typewriter text animation effect.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/TextType-TS-TW"
```

### Usage

```tsx
import TextType from './TextType'

<TextType text="Typewriter effect..." />
```

---

## TrueFocus

Focus/highlight effect that follows reading position.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/TrueFocus-TS-TW"
```

### Usage

```tsx
import TrueFocus from './TrueFocus'

<TrueFocus text="Focus follows your reading" />
```

---

## VariableProximity

Text with variable font weight based on cursor proximity.

### Install

```bash
npx shadcn@latest add "https://reactbits.dev/r/VariableProximity-TS-TW"
```

### Usage

```tsx
import VariableProximity from './VariableProximity'

<VariableProximity text="Hover near me" />
```

---

## Common Dependencies

Many text animation components use these libraries:

| Library | Components |
|---------|-----------|
| `motion` | BlurText, CountUp, DecryptedText, RotatingText |
| `gsap` | SplitText |
| `@gsap/react` | SplitText |

---

## License

MIT License - See [LICENSE](../LICENSE) for details.

## Documentation

For more examples and live demos, visit [reactbits.dev/text-animations](https://reactbits.dev/text-animations)
