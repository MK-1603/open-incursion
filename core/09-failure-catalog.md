# UI Failure Catalog (Generated from `catalog/errors.json`)

| ID | Sev | Auditor | Check | Fix | Wrong Fixes (Banned) |
|---|---|---|---|---|---|
| `L1` | serious | `ResponsiveZoomAuditor` | `missing-overflow-x-guard` | Set html, body { width: 100%; overflow-x: clip; } and padding-inline: var(--gutter). | overflow-x: hidden, min-width: 1200px |
| `L10` | moderate | `ResponsiveConflictAuditor` | `header-nav-h-mismatch` | Bind .topbar/.site-header to min-height: var(--nav-h) and wrap nav links cleanly below breakpoint. | height: 60px, calc(100dvh - 60px) |
| `L11` | minor | `ResponsiveConflictAuditor` | `unguarded-hover-media` | Wrap pointer hover motion/elevation rules inside @media (hover: hover) { ... }. | pointer-events: none, disable all hover globally |
| `A1` | critical | `WCAG22Auditor` | `wcag-main-landmark` | Declare <html lang='en'> and wrap primary content in <main id='main'> with a skip link. | <div role='main'> without <main>, omit lang attribute |
| `A2` | critical | `FocusKeyboardAuditor` | `outline-suppressed` | Define :focus-visible { outline: 2px solid var(--accent-primary); outline-offset: 2px; }. | outline: none, * { outline: 0; } |
| `A10` | critical | `SemanticsAriaAuditor` | `clickable-div-span` | Use native <button type='button' aria-label='...'> or <a href='...'> for all interactive triggers and flip-card controls. | <div onclick='...'>, <span onclick='...'> |
| `A13` | critical | `SemanticsAriaAuditor` | `img-missing-alt` | Add descriptive alt='' on every <img> and aria-hidden='true' or role='img' aria-label='...' + viewBox on every <svg>. | <img src='x.png'> without alt, aria-hidden on parent span only |
| `A14` | critical | `ResponsiveZoomAuditor` | `zoom-disabled-meta` | Set <meta name='viewport' content='width=device-width, initial-scale=1' />. | user-scalable=no, maximum-scale=1 |
| `A15` | serious | `WCAG22Auditor` | `wcag-257-dragging` | Provide accessible Move Up / Move Down buttons (>=44px) alongside drag-and-drop. | keyboard-only arrow keys without pointer buttons |
| `A21` | moderate | `ForcedColorsAuditor` | `missing-forced-colors` | Add @media (forced-colors: active) { .btn, .surface, :focus-visible { border-color: ButtonText; outline-color: Highlight; } }. | forced-color-adjust: none globally |
| `A22` | serious | `MotionSafetyAuditor` | `missing-reduced-motion` | Disable animations, transitions, 3D transforms, and set scroll-behavior: auto inside @media (prefers-reduced-motion: reduce). | remove all animations unconditionally |
| `P1` | serious | `PerfAuditor` | `img-missing-dimensions` | Set width and height on every <img> and defer/async/module on external <script src>. | remove images, inline large scripts in head |
| `S1` | moderate | `StateCoverageAuditor` | `missing-aria-live` | Provide .ui-skeleton loading placeholders and <div role='status' aria-live='polite'>. | window.alert() for status updates |
| `F1` | critical | `FormsAuditor` | `unlabeled-form-control` | Associate every form control with <label for='...'> or aria-label='...'. | placeholder-only labeling |
| `T1` | moderate | `StateCoverageAuditor` | `missing-prepaint-theme-init` | Inline a minimal synchronous pre-paint <script> in <head> setting document.documentElement.dataset.theme. | defer theme script, set theme only in window.onload |
| `T2` | moderate | `ForcedColorsAuditor` | `missing-color-scheme` | Declare color-scheme: dark on dark themes and color-scheme: light on light themes. | appearance: none on all inputs without replacement |
| `T3` | serious | `ContrastAPCAAuditor` | `apca-body-contrast` | Adjust semantic ink/surface tokens in tokens/tokens.dtcg.json until computed ratio >= 4.5:1 and |Lc| >= 60. | lower font-weight to hide contrast issue |
| `I1` | minor | `I18nRtlAuditor` | `directional-css-only` | Use CSS logical properties (padding-inline, margin-inline, inset-inline). | duplicate entire stylesheet for [dir='rtl'] |
| `X1` | serious | `SecurityUIAuditor` | `unsafe-target-blank` | Add rel='noopener noreferrer' on target='_blank' links and keep secrets server-side. | target='_blank' without rel |
| `X2` | moderate | `AIProductUIAuditor` | `ai-ui-unsanitized-html` | Sanitize streamed AI HTML/Markdown and label AI/demo outputs explicitly. | el.innerHTML = rawModelOutput |
| `G1` | serious | `AntiTemplateAuditor` | `ai-slop-purple-gradient` | Replace placeholder copy with authentic domain copy and use semantic surface tokens. | hide placeholder copy with opacity: 0 |
| `G2` | moderate | `ManualChecklist` | `manual-keyboard-sr-walkthrough` | Complete keyboard-only tab walkthrough and NVDA/VoiceOver check per MANUAL checklist. | rely solely on automated linter |
