# Spatial Floorplan & Pre-Build A–D Gate

Before generating any HTML, CSS, or component code, output:
- **Design Brief:** One sentence stating target user, primary outcome, and visual direction.
- **3 Reference Sites:** Analyze 3 real sites and extract concrete layout, hierarchy, or interaction patterns.
- **(A) Personas & User Plan:** Primary/secondary personas, core tasks, and happy/error/empty flows.
- **(B) 12 / 8 / 4-Column ASCII Floorplan:**
  - Desktop (`1440px`, 12 cols, `--gutter`)
  - Tablet (`768px`, 8 cols, `--gutter`)
  - Mobile (`390px`, 4 cols, `--gutter`)
- **(C) Computed Token & Contrast Table:** Semantic `--bg-*`, `--text-*`, `--accent-*`, `--terminal-*` pairs with mathematically computed WCAG 2.2 contrast `>= 4.5:1` (never assumed).
- **(D) Per-Project Verification Checklist:** Explicit testable checks for landmarks, targets `>= 44px`, states, reduced motion, and breakpoints (`320, 375, 768, 1024, 1440, 1920`).
