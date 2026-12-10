# Rule Precedence and Conflict Resolution Standard
**Version:** 0.1.0 | **Status:** RATIFIED | **Canonical Identity:** Open Incursion

---

## 1. Core Hierarchy

In any Open Incursion execution context, configuration directives, constraints, and instructions are resolved according to the following strict 4-tier precedence:

```
+---------------------------------------------------------------+
| 1. Project Rule (AGENTS.md, host-specific project rules)      |  (HIGHEST)
+---------------------------------------------------------------+
                             |
                             v
+---------------------------------------------------------------+
| 2. Project State (.open-incursion/config.yaml, active plans)  |
+---------------------------------------------------------------+
                             |
                             v
+---------------------------------------------------------------+
| 3. Global Installation (~/.open-incursion/config.yaml)        |
+---------------------------------------------------------------+
                             |
                             v
+---------------------------------------------------------------+
| 4. Built-in Rules (rules/*, built-in specifications)          |  (LOWEST)
+---------------------------------------------------------------+
```

Formula:
`project rule > project .open-incursion > ~/.open-incursion global > built-in rules`

---

## 2. Conflict Resolution Invariants

1. **Local Trumps Global:** A repository-specific `AGENTS.md` or project rule always overrides global defaults.
2. **Deterministic Over LLM:** Programmatic rules and schema validations strictly override LLM assertions.
3. **Safety Non-Negotiables:** Higher-privilege rules (e.g. security policies) cannot be weakened by lower-tier preferences.
