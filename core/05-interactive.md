# Interactive Patterns (12 Verified Contracts)

1. **Command Palette (`⌘K`):** Native `<dialog>.showModal()`, `role="combobox"`, `aria-activedescendant`, `Esc` focus restore.
2. **Live Product Surfaces:** Interactive `tablist`/`tab`/`tabpanel` previews above the fold instead of static mockups.
3. **Optimistic UI:** Immediate `aria-pressed` update with rollback + `aria-live="assertive"` on failure.
4. **Accessible Reorder:** Drag-and-drop paired with SC 2.5.7 Move Up/Down buttons.
5. **Thumb-Zone Mobile:** Sticky bottom action bars with `env(safe-area-inset-bottom)` and `>= 44px` hitboxes.
6. **Scroll-Driven + Fallback:** `@supports (animation-timeline: view())` paired with `IntersectionObserver` fallback.
7. **View Transitions:** Feature-detect `document.startViewTransition` and disable under `prefers-reduced-motion`.
8. **Springs:** Native `linear()` springs or Framer Motion `<MotionConfig reducedMotion="user">`.
9. **3D Budgets:** Static 2D fallback when reduced motion is active.
10. **Skeletons & SVG Draw:** `.ui-skeleton` with `aria-busy="true"` + `stroke-dashoffset` checkmark draw.
11. **FOUC-Free Theme Switch:** Inline pre-paint `<script>` setting `data-theme` on `<html>`.
12. **`aria-live` Toasts:** Non-blocking `role="status"` / `role="alert"` notifications.
