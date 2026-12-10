# Accessibility (WCAG 2.2 AA)

- **Document & Landmarks:** Declare `<html lang="...">`, single `<h1>` with sequential headings, skip-to-content link targeting `#main`, `<header>`, `<nav>`, `<main>`, and `<footer>`.
- **Targets & Focus:** Every interactive control `min-height: 44px; min-width: 44px` (WCAG 2.2 SC 2.5.8). Always render a high-contrast `:focus-visible` ring; never suppress outline without replacement.
- **Semantic Controls:** Never attach `onclick` to `<div>` or `<span>`; use `<button type="button">` or `<a href>`.
- **SVGs & Images:** Decorative `<svg>` must carry `aria-hidden="true"`; informative `<svg>` must carry `role="img" aria-label="..."` and `viewBox`. Every `<img>` requires `alt`, `width`, and `height`.
- **Forms & Live Regions:** Every input/select/textarea needs `<label for>` or `aria-label`, plus `aria-invalid`/`aria-describedby` on errors. Async updates use `aria-live="polite"` / `role="status"`.
- **Non-Drag Alternative (SC 2.5.7):** Any `draggable="true"` item must provide single-pointer Move Up / Move Down buttons.
- **High Contrast:** Support `prefers-color-scheme`, `forced-colors: active`, and `prefers-contrast: more`.
