---
id: ui-ux-mistake-debugger
name: ui-ux-mistake-debugger
version: 2.0.0
category: debugging
description: Machine-generated UI/UX failure catalog debugger with deterministic fixes and banned wrong fixes.
precedence: 11
maturity: L5_VERIFIED
---

# UI/UX Mistake Debugger (`ui-ux-mistake-debugger`)

<!-- GENERATED FROM catalog/errors.json - DO NOT EDIT -->

| ID | Failure | Deterministic Fix | Wrong Fixes (Never Apply) | Auditor |
|---|---|---|---|---|
| `L1` | Horizontal overflow or missing overflow-x: clip | Set html, body { width: 100%; overflow-x: clip; } and padding-inline: var(--gutter). | overflow-x: hidden, min-width: 1200px | `ResponsiveZoomAuditor` |
| `L10` | Sticky header height diverges from --nav-h on narrow widths | Bind .topbar/.site-header to min-height: var(--nav-h) and wrap nav links cleanly below breakpoint. | height: 60px, calc(100dvh - 60px) | `ResponsiveConflictAuditor` |
| `L11` | Hover styles applied unconditionally to touch devices | Wrap pointer hover motion/elevation rules inside @media (hover: hover) { ... }. | pointer-events: none, disable all hover globally | `ResponsiveConflictAuditor` |
| `A1` | Missing <main> landmark or <html lang> | Declare <html lang='en'> and wrap primary content in <main id='main'> with a skip link. | <div role='main'> without <main>, omit lang attribute | `WCAG22Auditor` |
| `A2` | Suppressed focus outline without :focus-visible replacement | Define :focus-visible { outline: 2px solid var(--accent-primary); outline-offset: 2px; }. | outline: none, * { outline: 0; } | `FocusKeyboardAuditor` |
| `A10` | Non-semantic clickable <div>/<span> or interactive flip-card missing button + aria-label | Use native <button type='button' aria-label='...'> or <a href='...'> for all interactive triggers and flip-card controls. | <div onclick='...'>, <span onclick='...'> | `SemanticsAriaAuditor` |
| `A13` | Missing alt on <img> or missing aria-hidden/role=img on <svg> | Add descriptive alt='' on every <img> and aria-hidden='true' or role='img' aria-label='...' + viewBox on every <svg>. | <img src='x.png'> without alt, aria-hidden on parent span only | `SemanticsAriaAuditor` |
| `A14` | Pinch-zoom disabled via user-scalable=no | Set <meta name='viewport' content='width=device-width, initial-scale=1' />. | user-scalable=no, maximum-scale=1 | `ResponsiveZoomAuditor` |
| `A15` | Draggable element without single-pointer Move Up/Down alternative | Provide accessible Move Up / Move Down buttons (>=44px) alongside drag-and-drop. | keyboard-only arrow keys without pointer buttons | `WCAG22Auditor` |
| `A21` | Missing @media (forced-colors: active) high-contrast adaptation | Add @media (forced-colors: active) { .btn, .surface, :focus-visible { border-color: ButtonText; outline-color: Highlight; } }. | forced-color-adjust: none globally | `ForcedColorsAuditor` |
| `A22` | Smooth scrolling or keyframes ignore prefers-reduced-motion | Disable animations, transitions, 3D transforms, and set scroll-behavior: auto inside @media (prefers-reduced-motion: reduce). | remove all animations unconditionally | `MotionSafetyAuditor` |
| `P1` | Missing explicit width/height on <img> or render-blocking <script src> | Set width and height on every <img> and defer/async/module on external <script src>. | remove images, inline large scripts in head | `PerfAuditor` |
| `S1` | Missing loading skeleton or aria-live async status region | Provide .ui-skeleton loading placeholders and <div role='status' aria-live='polite'>. | window.alert() for status updates | `StateCoverageAuditor` |
| `F1` | Form control missing <label for> or aria-label | Associate every form control with <label for='...'> or aria-label='...'. | placeholder-only labeling | `FormsAuditor` |
| `T1` | Theme-flash (FOUC) from missing pre-paint data-theme initialization | Inline a minimal synchronous pre-paint <script> in <head> setting document.documentElement.dataset.theme. | defer theme script, set theme only in window.onload | `StateCoverageAuditor` |
| `T2` | Missing color-scheme declaration for native dark/light controls | Declare color-scheme: dark on dark themes and color-scheme: light on light themes. | appearance: none on all inputs without replacement | `ForcedColorsAuditor` |
| `T3` | Low contrast pair failing WCAG 2.2 (<4.5:1) or APCA (<60 Lc) | Adjust semantic ink/surface tokens in tokens/tokens.dtcg.json until computed ratio >= 4.5:1 and |Lc| >= 60. | lower font-weight to hide contrast issue | `ContrastAPCAAuditor` |
| `I1` | Directional left/right CSS without logical properties | Use CSS logical properties (padding-inline, margin-inline, inset-inline). | duplicate entire stylesheet for [dir='rtl'] | `I18nRtlAuditor` |
| `X1` | Unsafe target='_blank' without rel='noopener noreferrer' or inline secret leak | Add rel='noopener noreferrer' on target='_blank' links and keep secrets server-side. | target='_blank' without rel | `SecurityUIAuditor` |
| `X2` | AI-generated surface missing provenance label or safe markdown sanitization | Sanitize streamed AI HTML/Markdown and label AI/demo outputs explicitly. | el.innerHTML = rawModelOutput | `AIProductUIAuditor` |
| `G1` | Placeholder copy or AI-slop gradients/blur blobs | Replace placeholder copy with authentic domain copy and use semantic surface tokens. | hide placeholder copy with opacity: 0 | `AntiTemplateAuditor` |
| `G2` | Manual keyboard & screen-reader walkthrough required before release | Complete keyboard-only tab walkthrough and NVDA/VoiceOver check per MANUAL checklist. | rely solely on automated linter | `ManualChecklist` |

## Changelog
- `2.0.0`: Generated directly from `catalog/errors.json`.
