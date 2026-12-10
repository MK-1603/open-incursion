---
id: typography-standards
name: typography-standards
description: Typographic scales, optical hierarchy, vertical rhythm, readability, line-height, and font pairing.
version: 1.1.0
precedence: 7
maturity: L5_VERIFIED
---

# Typography Standards Skill

## Overview

# Human-Crafted Design System

## Foundational Token Architecture & Visual Invariants

This document establishes the canonical token architecture, spacing rhythm, and interaction contracts for user interfaces engineered within Open Incursion.

---

## 1. Spatial Grid & Spacing Rhythm

Open Incursion adopts a strict **8-point spatial grid** (with a 4-point half-step for micro-adjustments). Arbitrary pixel values (e.g., `margin-top: 13px`) are strictly prohibited.

```css
:root {
  --space-0: 0px;
  --space-1: 4px;   /* Micro-gap (icon + label, border-radius) */
  --space-2: 8px;   /* Tight padding (button inline padding, tag spacing) */
  --space-3: 12px;  /* Compact spacing (input padding, card internal gap) */
  --space-4: 16px;  /* Standard base unit (card padding, list item gaps) */
  --space-6: 24px;  /* Medium layout gap (grid columns, section sub-headers) */
  --space-8: 32px;  /* Large layout gap (card grid gaps, module separation) */
  --space-12: 48px; /* Section spacing on tablet/mobile */
  --gutter: clamp(16px, 3vw, 48px);
  --nav-h: 64px;
}
```

*Canonical source of truth: `src/open_incursion/uiux/tokens.py` (`CANONICAL_SPACING_SCALE`, `CANONICAL_TYPOGRAPHY_SCALE`, `LAYOUT_EDGE_TOKENS`).*

## 2. Type Scale, Measure & Modern Wrapping

- **Fluid Display & Headings:** Scale headings with `clamp()` and apply `text-wrap: balance` (Baseline) to prevent orphan words; tighten display tracking (`-0.025em` to `-0.035em`).
- **Body Readability:** Enforce `55ch–72ch` prose measure, `1.5–1.6` line-height, and `text-wrap: pretty` (progressive enhancement) for clean paragraph rags.
- **Numeric Precision:** Apply `font-variant-numeric: tabular-nums` on KPIs, pricing, tables, and timestamps.

## 3. Typography Auditing & Color Contrast Gate

- **Auditing Gate:** Verify fluid `clamp()` display/body scales, `tabular-nums` on numeric tables/KPIs, `55ch–72ch` prose measure, and heading hierarchy (`h1` -> `h2` -> `h3`) with zero skipped levels.
- **Color Contrast:** Validate all text/background token pairs via `ColorIntelligenceSystem.validate_pair()` (`>= 4.5:1` normal text, `>= 3.0:1` large text) across every user-selected theme.

## 4. Changelog

- `1.1.0`: Completed truncated spacing block, added `id`/`precedence`/`maturity`, Baseline `text-wrap: balance|pretty`, `--gutter`, and `--nav-h`.
