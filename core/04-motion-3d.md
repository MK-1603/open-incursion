# Motion & 3D Engineering

- **Compositor-Only Properties:** Animate ONLY `transform`, `opacity`, `clip-path`, and SVG `stroke-dashoffset`. Never animate `width`, `height`, `top`, `left`, or `margin`.
- **Physics & Budgets:** Use `linear()` spring easings or `--ease-spring: cubic-bezier(0.16, 1, 0.3, 1)`. Cap stagger sequences under `350ms` total.
- **Reduced Motion:** `@media (prefers-reduced-motion: reduce)` MUST disable all non-essential animations, transforms, 3D tilts, and view transitions.
- **3D Discipline:** Use CSS 3D (`perspective: 1000px`, `<= 4deg` tilt) for cards/surfaces; reserve WebGL/Three.js/R3F for genuine spatial scenes (`<= 50k` triangles mobile, `60fps`, pause offscreen).
