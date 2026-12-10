# Core UI/UX Engineering Principles

1. **Pre-Build Gate Mandatory:** Never write UI code before completing the A–D Design Generation Gate (`01-floorplan.md`), one-sentence design brief, and 3 real reference site pattern analyses.
2. **User-Choice Theme & Morphism:** Never force one palette. Support Light, Dark, Swiss, Obsidian, Glass, Neu, Brutal, and custom themes via semantic CSS variables (`data-theme`, `data-morphism`) initialized pre-paint without FOUC.
3. **Layout & Viewport Invariants:**
   - `html, body { width: 100%; overflow-x: clip; }`
   - Symmetric gutters: `padding-inline: var(--gutter);`
   - Full-viewport landing hero: `min-height: calc(100dvh - var(--nav-h));` (next section reveals only on scroll).
4. **Anti-AI-Slop Ban:** Zero unmotivated purple-to-pink gradients, zero floating blur blobs, zero decorative filler pills, zero placeholder copy (`Lorem ipsum`, `Click here`), zero fake metrics.
5. **Post-Build Audit Loop:** Run `python tools/run_audit.py` (or MCP `audit_page`), fix findings, and re-audit up to 5 iterations until score `>= 90` with `0` critical accessibility issues. If running in an environment without command execution (e.g., web chatbots), output the verification checklist and state plainly that the automated audit was NOT executed.
