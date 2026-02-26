# Animation Components Library
# Curated from ReactBits - ready-to-use animation components for the builder

REACTBITS_TEXT_ANIMATIONS = """
## Text Animation Components (use with motion library)

### 1. BlurText - Scroll-triggered blur reveal
```jsx
import { useRef, useEffect, useState } from 'react';
import { motion, useInView } from 'framer-motion';

const BlurText = ({ text, delay = 100, className = "" }) => {
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });
  const words = text.split(" ");
  
  return (
    <p ref={ref} className={className}>
      {words.map((word, i) => (
        <motion.span
          key={i}
          initial={{ opacity: 0, filter: "blur(10px)", y: 20 }}
          animate={isInView ? { opacity: 1, filter: "blur(0px)", y: 0 } : {}}
          transition={{ duration: 0.5, delay: i * (delay / 1000) }}
          className="inline-block mr-2"
        >
          {word}
        </motion.span>
      ))}
    </p>
  );
};
```

### 2. GradientText - Animated gradient text
```jsx
const GradientText = ({ children, className = "", colors = ["#8B5CF6", "#EC4899", "#8B5CF6"] }) => (
  <span 
    className={`bg-clip-text text-transparent bg-gradient-to-r animate-gradient-x ${className}`}
    style={{ backgroundImage: `linear-gradient(90deg, ${colors.join(', ')})`, backgroundSize: '200% 100%' }}
  >
    {children}
  </span>
);
// Add to tailwind.config.js:
// animation: { 'gradient-x': 'gradient-x 3s ease infinite' }
// keyframes: { 'gradient-x': { '0%, 100%': { 'background-position': '0% 50%' }, '50%': { 'background-position': '100% 50%' } } }
```

### 3. TypewriterText - Typewriter effect
```jsx
import { useState, useEffect } from 'react';

const TypewriterText = ({ text, speed = 50, className = "" }) => {
  const [displayText, setDisplayText] = useState("");
  
  useEffect(() => {
    let i = 0;
    const timer = setInterval(() => {
      if (i < text.length) {
        setDisplayText(text.slice(0, i + 1));
        i++;
      } else clearInterval(timer);
    }, speed);
    return () => clearInterval(timer);
  }, [text, speed]);
  
  return <span className={className}>{displayText}<span className="animate-pulse">|</span></span>;
};
```

### 4. CountUp - Animated number counter
```jsx
import { useEffect, useState, useRef } from 'react';
import { useInView } from 'framer-motion';

const CountUp = ({ to, duration = 2, className = "" }) => {
  const [count, setCount] = useState(0);
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true });
  
  useEffect(() => {
    if (!isInView) return;
    let start = 0;
    const end = parseInt(to);
    const increment = end / (duration * 60);
    const timer = setInterval(() => {
      start += increment;
      if (start >= end) { setCount(end); clearInterval(timer); }
      else setCount(Math.floor(start));
    }, 1000 / 60);
    return () => clearInterval(timer);
  }, [to, duration, isInView]);
  
  return <span ref={ref} className={className}>{count.toLocaleString()}</span>;
};
```
"""

REACTBITS_BACKGROUNDS = """
## Background Animation Components

### 1. Particles Background (CSS-only, performant)
```jsx
const ParticlesBackground = ({ count = 50, className = "" }) => (
  <div className={`absolute inset-0 overflow-hidden pointer-events-none ${className}`}>
    {[...Array(count)].map((_, i) => (
      <div
        key={i}
        className="absolute w-1 h-1 bg-purple-500/30 rounded-full animate-float"
        style={{
          left: `${Math.random() * 100}%`,
          top: `${Math.random() * 100}%`,
          animationDelay: `${Math.random() * 5}s`,
          animationDuration: `${3 + Math.random() * 4}s`
        }}
      />
    ))}
  </div>
);
// Add to tailwind.config.js:
// animation: { 'float': 'float 6s ease-in-out infinite' }
// keyframes: { 'float': { '0%, 100%': { transform: 'translateY(0) scale(1)', opacity: '0.3' }, '50%': { transform: 'translateY(-20px) scale(1.5)', opacity: '0.8' } } }
```

### 2. Aurora Background (CSS gradient animation)
```jsx
const AuroraBackground = ({ className = "" }) => (
  <div className={`absolute inset-0 overflow-hidden ${className}`}>
    <div className="absolute inset-0 bg-gradient-to-r from-purple-900/20 via-violet-900/20 to-pink-900/20 animate-aurora" />
    <div className="absolute inset-0 bg-gradient-to-t from-black via-transparent to-transparent" />
  </div>
);
// Add to tailwind.config.js:
// animation: { 'aurora': 'aurora 15s ease infinite' }
// keyframes: { 'aurora': { '0%, 100%': { 'background-position': '0% 50%' }, '50%': { 'background-position': '100% 50%' } } }
```

### 3. Grid Background with Glow
```jsx
const GridBackground = ({ className = "" }) => (
  <div className={`absolute inset-0 ${className}`}>
    <div className="absolute inset-0 bg-[linear-gradient(rgba(139,92,246,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(139,92,246,0.03)_1px,transparent_1px)] bg-[size:50px_50px]" />
    <div className="absolute inset-0 bg-gradient-to-t from-black via-transparent to-black" />
  </div>
);
```

### 4. Gradient Orbs
```jsx
const GradientOrbs = ({ className = "" }) => (
  <div className={`absolute inset-0 overflow-hidden pointer-events-none ${className}`}>
    <div className="absolute top-1/4 -left-20 w-72 h-72 bg-purple-500/30 rounded-full blur-3xl animate-pulse" />
    <div className="absolute top-1/2 -right-20 w-96 h-96 bg-pink-500/20 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '1s' }} />
    <div className="absolute -bottom-20 left-1/3 w-80 h-80 bg-violet-500/25 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '2s' }} />
  </div>
);
```
"""

REACTBITS_CARD_ANIMATIONS = """
## Card & Container Animations

### 1. GlassCard with Hover Effects
```jsx
import { motion } from 'framer-motion';

const GlassCard = ({ children, className = "" }) => (
  <motion.div
    className={`relative bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6 overflow-hidden ${className}`}
    whileHover={{ y: -5, boxShadow: "0 25px 50px -12px rgba(139, 92, 246, 0.25)" }}
    transition={{ duration: 0.3 }}
  >
    <div className="absolute inset-0 bg-gradient-to-br from-purple-500/10 to-pink-500/10 opacity-0 group-hover:opacity-100 transition-opacity" />
    {children}
  </motion.div>
);
```

### 2. StarBorder - Animated border effect
```jsx
const StarBorder = ({ children, className = "", color = "#8B5CF6", speed = "6s" }) => (
  <div className={`relative inline-block overflow-hidden rounded-2xl p-[1px] ${className}`}>
    <div
      className="absolute w-[300%] h-[50%] opacity-70 bottom-[-11px] right-[-250%] rounded-full animate-star-movement"
      style={{ background: `radial-gradient(circle, ${color}, transparent 10%)`, animationDuration: speed }}
    />
    <div className="relative bg-gradient-to-b from-slate-900 to-slate-950 rounded-2xl p-4">
      {children}
    </div>
  </div>
);
// Add to tailwind.config.js:
// animation: { 'star-movement': 'star-movement linear infinite alternate' }
// keyframes: { 'star-movement': { '0%': { transform: 'translateX(0%)', opacity: '1' }, '100%': { transform: 'translateX(-100%)', opacity: '0' } } }
```

### 3. FadeInOnScroll - Scroll reveal animation
```jsx
import { motion, useInView } from 'framer-motion';
import { useRef } from 'react';

const FadeInOnScroll = ({ children, delay = 0, className = "" }) => {
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });
  
  return (
    <motion.div
      ref={ref}
      initial={{ opacity: 0, y: 50 }}
      animate={isInView ? { opacity: 1, y: 0 } : {}}
      transition={{ duration: 0.6, delay, ease: "easeOut" }}
      className={className}
    >
      {children}
    </motion.div>
  );
};
```

### 4. StaggerContainer - Stagger children animations
```jsx
import { motion } from 'framer-motion';

const StaggerContainer = ({ children, className = "", staggerDelay = 0.1 }) => (
  <motion.div
    className={className}
    initial="hidden"
    whileInView="visible"
    viewport={{ once: true, margin: "-100px" }}
    variants={{
      hidden: {},
      visible: { transition: { staggerChildren: staggerDelay } }
    }}
  >
    {children}
  </motion.div>
);

const StaggerItem = ({ children, className = "" }) => (
  <motion.div
    className={className}
    variants={{
      hidden: { opacity: 0, y: 30 },
      visible: { opacity: 1, y: 0, transition: { duration: 0.5 } }
    }}
  >
    {children}
  </motion.div>
);
```
"""

TAILWIND_ANIMATION_CONFIG = """
## Tailwind Animation Config (add to tailwind.config.js)

```js
module.exports = {
  theme: {
    extend: {
      animation: {
        'float': 'float 6s ease-in-out infinite',
        'gradient-x': 'gradient-x 3s ease infinite',
        'aurora': 'aurora 15s ease infinite',
        'star-movement': 'star-movement 6s linear infinite alternate',
        'pulse-slow': 'pulse 4s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'glow': 'glow 2s ease-in-out infinite alternate',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0) scale(1)', opacity: '0.3' },
          '50%': { transform: 'translateY(-20px) scale(1.5)', opacity: '0.8' },
        },
        'gradient-x': {
          '0%, 100%': { 'background-position': '0% 50%' },
          '50%': { 'background-position': '100% 50%' },
        },
        aurora: {
          '0%, 100%': { 'background-position': '0% 50%' },
          '50%': { 'background-position': '100% 50%' },
        },
        'star-movement': {
          '0%': { transform: 'translateX(0%)', opacity: '1' },
          '100%': { transform: 'translateX(-100%)', opacity: '0' },
        },
        glow: {
          '0%': { boxShadow: '0 0 20px rgba(139, 92, 246, 0.3)' },
          '100%': { boxShadow: '0 0 40px rgba(139, 92, 246, 0.6)' },
        },
      },
    },
  },
}
```
"""

# Combined animation guide for the builder prompt
ANIMATION_COMPONENTS_GUIDE = f"""
# ReactBits Animation Components Guide

Use these pre-built animation components to create stunning, interactive websites.
Always install 'framer-motion' as a dependency when using these animations.

{REACTBITS_TEXT_ANIMATIONS}

{REACTBITS_BACKGROUNDS}

{REACTBITS_CARD_ANIMATIONS}

{TAILWIND_ANIMATION_CONFIG}

## Required Dependencies
```bash
npm install framer-motion
```

## Best Practices
1. Use FadeInOnScroll for all section reveals
2. Use BlurText for hero headlines
3. Use GradientText for accent text
4. Use ParticlesBackground or GradientOrbs for hero sections
5. Use GlassCard for all card components
6. Use StaggerContainer for lists and grids
7. Add the animation config to tailwind.config.js
"""
