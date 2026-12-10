# Pre-Release UI/UX Audit Checklist

- [ ] `<html lang="...">` declared and zoom enabled (`no user-scalable=no`).
- [ ] Single `<h1>`, sequential heading levels, `<main>`, `<nav>`, `<footer>`, skip link.
- [ ] All `<img>` have `alt`, `width`, and `height`; `<svg>` has `aria-hidden="true"` or `role="img" aria-label="..."` + `viewBox`.
- [ ] All form controls have `<label for>` or `aria-label`.
- [ ] `:focus-visible` ring visible; zero clickable `<div onclick>`/`<span onclick>`.
- [ ] `--gutter` and `--nav-h` used; `overflow-x: clip`; `min-height: calc(100dvh - var(--nav-h))` on landing heroes.
- [ ] `>= 4.5:1` WCAG 2.2 contrast and `|Lc| >= 60` APCA body contrast.
- [ ] `prefers-reduced-motion: reduce` disables non-essential motion; compositor-only keyframes.
