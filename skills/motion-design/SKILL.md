---
id: motion-design
name: motion-design
description: Purposeful microinteractions, view transitions, physics easing, and reduced-motion compliance.
version: 2.0.0
precedence: 7
maturity: L5_VERIFIED
---

# Motion & Animation Skill

## Overview

# Motion & Animation Engineering Guide

**Physics Easing, Microinteractions, View Transitions, and Accessibility Standards**  
*Open Incursion Global Design Intelligence | Engineering Purposeful Continuity*

---

## 1. Principles of Purposeful Motion

Motion in software interfaces serves three vital functions:

1. **Spatial Continuity**: Orienting users as contexts change (e.g., expanding a card into a detail view).
2. **Immediate Feedback**: Confirming physical touch, clicks, and state changes (<150ms).
3. **Hierarchy & Attention**: Guiding the user's eye to primary updates without jarring disruption.

> 🚫 **Anti-Slop Rule**: Never add continuous spinning badges, random floating background blobs, or unprompted entrance wobbles. If an animation does not explain a state change or provide feedback, remove it.

---

## 2. Timing, Easing & Performance Budgets

### Standard Timing Tokens

- **Micro-Interactions** (Button hover, checkbox toggle, chip press): `100ms – 150ms`
- **Component Expansions** (Accordions, drawers, modal surfaces): `200ms – 300ms` with `--ease-spring: cubic-bezier(0.16, 1, 0.3, 1)` or `linear()` spring curves.
- **Page / View Transitions** (Cross-document & shared-element): `250ms – 400ms` via `document.startViewTransition` / `view-transition-name`.
- **Canonical Reference:** See `src/open_incursion/motion/tokens.py` (`DURATION_TOKENS`, `EASING_TOKENS`, `SPRING_CONFIGS`, `ANIMATION_PRESETS`) and `docs/design-engineering/INTERACTIVE_PATTERNS_AND_BASELINE.md`.

---

## Advanced Framer Motion, 3D Choreography & Loading Animations (`v2.0.0`)

1. **Framer Motion (`motion/react`) Patterns:**
   - Wrap app roots in `<MotionConfig reducedMotion="user">`.
   - Use spring physics (`{ type: "spring", stiffness: 320, damping: 28, mass: 0.9 }`) for layout transitions, `layoutId` shared tabs/pills, and `AnimatePresence` for mount/exit states.
   - Use `useScroll` + `useTransform` on compositor-only properties (`transform`, `opacity`).
2. **GPU-Accelerated 3D Perspective & Depth:**
   - Apply `perspective: 1000px` on stage wrappers and `transform-style: preserve-3d` on interactive product cards/diagrams.
   - Clamp pointer-tracked `rotateX` / `rotateY` to subtle optical bounds (`<= 4deg`) via CSS custom properties (`--rx`, `--ry`) with spring return on mouseleave.
3. **Multi-Stage Loading Animation System:**
   - **Shimmer Skeletons (`.ui-skeleton`):** Layout-preserving gradient sweeps (`background-position`) matching final card/text geometry.
   - **Staggered Entrance:** Sequential reveal (`animation-delay: calc(var(--i) * 55ms)`) capped under `350ms` total.
   - **Progressive SVG Draw:** Animate `stroke-dashoffset` on architecture paths and sparklines.
4. **Performance & Accessibility Gate:**
   - Never animate `width`, `height`, `top`, `left`, or `margin`.
   - Every keyframe and 3D transform MUST have an explicit `@media (prefers-reduced-motion: reduce)` override.
5. **Smooth 3D Flip Cards & Animated Checkmarks:**
   - **3D Flip Cards:** Use `perspective: 1000px`, `transform-style: preserve-3d`, and `backface-visibility: hidden` on front/back faces; toggle `.is-flipped` to transition `transform: rotateY(180deg)` over `600ms cubic-bezier(0.22, 1, 0.36, 1)`.
   - **Animated Checkmark Draw:** Use an inline SVG `<path>` with `stroke-dasharray` / `stroke-dashoffset` animating to `0` on completion/verification states, with `stroke-dashoffset: 0` fallback in `prefers-reduced-motion`.

## 3. Changelog

- `2.0.0`: Completed truncated timing section, unified version to `2.0.0`, added `id`, `precedence`, `maturity`, and Baseline motion references.
