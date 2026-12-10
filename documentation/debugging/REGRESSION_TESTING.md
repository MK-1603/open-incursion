# Regression Testing & Verification

`src/debugger/regression.py` (`RegressionVerificationEngine`) enforces the final verification gate before any debugging session or patch proposal is marked resolved.

## Verification Rules

1. **Post-Edit Execution:** Tests must run *after* the final edit — prior test runs do not count as proof.
2. **No Relaxed Assertions:** Passing by skipping tests or weakening assertions is treated as a verification failure.
3. **Structured Evidence:** `RegressionVerificationEngine` records command/suite executed, pass/fail counts, duration, and exact failure output if any test fails.
4. **Core Suites:**
   - `python -m pytest tests/test_open_incursion_platform.py -v` (or `tests/test_platform_integration.py`)
   - `python -m pytest tests/test_security_and_debugger.py -v`
   - `python tools/scan_secrets.py --mode all`
