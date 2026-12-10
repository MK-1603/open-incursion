# Modern CSS Platform (2026 Baseline)

- **Cascade & Layout:** `@layer reset, tokens, base, components, utilities;`, CSS Nesting, `@container`, `:has()`, `subgrid`, `100dvh`/`svh`/`lvh`, `content-visibility: auto`.
- **Color & Contrast:** `oklch()`, `color-mix()`, `light-dark()` with `color-scheme: light dark`.
- **Internationalization:** Logical properties (`padding-inline`, `margin-inline`, `inset-inline`) instead of physical left/right.
- **Top Layer & Forms:** Native `[popover]`, `<dialog>`, `@starting-style`, `field-sizing: content` (Baseline June 2026), CSS Anchor Positioning (`position-anchor`, `anchor()` — Baseline early 2026).
- **Guarded Non-Baseline:** `interpolate-size: allow-keywords` is Chromium-only (Limited Availability); MUST guard with `@supports (interpolate-size: allow-keywords)` and keep `grid-template-rows: 0fr -> 1fr` fallback.
- **Typography:** `text-wrap: balance` on headings, `text-wrap: pretty` on prose, `tabular-nums` on numeric data.
