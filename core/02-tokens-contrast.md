# Tokens & Contrast Standard

- **Single Source of Truth:** `tokens/tokens.dtcg.json` generates `tokens/tokens.css`, defining ONE `--gutter` (`clamp(16px, 3vw, 48px)`) and ONE `--nav-h` (`64px`).
- **Paired Semantic Surfaces:** Always pair `--bg-primary`/`--text-primary`, `--bg-surface`/`--text-secondary`, `--accent-primary`/`--accent-ink`, `--accent-hover`/`--accent-ink`, and `--terminal-bg`/`--terminal-text`.
- **Zero Hardcoded Hexes:** Never hardcode hex colors on `pre`, `code`, `svg`, or `:hover` rules outside `:root` / `[data-theme]` token blocks.
- **Contrast:** Every normal text pair `>= 4.5:1` WCAG 2.2 AA (`>= 3.0:1` large text) and APCA `|Lc| >= 60` for body copy.
- **Theme-Aware Logos:** Bind inline brand SVGs to `--logo-primary` and `--logo-accent`.
