# Implementation Stack Standards

- **Package Manager:** Use `npm` only (`npm install`, `npm run lint`, `npm run build`). Never emit `pnpm` commands.
- **Styling:** Semantic CSS custom properties (`tokens/tokens.css`) or Tailwind CSS bound to `--gutter`, `--nav-h`, and `[data-theme]` tokens.
- **Motion:** Native CSS `linear()` / `@supports (animation-timeline: view())` or Framer Motion (`motion/react`) wrapped in `<MotionConfig reducedMotion="user">`.
- **Icons:** Lucide icons or clean inline SVGs with explicit `viewBox` and `aria-hidden="true"` / `role="img"`.
- **3D:** React Three Fiber (`@react-three/fiber` + `@react-three/drei`) ONLY when genuine 3D spatial interaction adds user value; otherwise use CSS 3D or 2D SVG.
