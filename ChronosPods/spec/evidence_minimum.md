# Evidence Minimum (v0.1)
This document defines *minimal* evidence required to run each layer.
It does not claim physical truth; it specifies operational proxies and computation mouth.

---

## 0) General rule
A proxy is valid only under the declared `pt_id` (projection protocol).
If a proxy cannot be computed from available data in window W, return UNDECIDABLE.

---

## 1) L1 — Irreversibility proxies (choose any 1 for PoC)

All proxies must be computed on the same declared window W.

### L1-P1: Monotone dissipation proxy (scalar trend)
Input: a nonnegative observable stream d(t) (proxy for dissipation cost)
Compute: ΔD = D(t_end) - D(t_start) where D is cumulative sum/integral of d(t)
Rule:
- If ΔD is consistently increasing across subwindows → mark as irreversible background candidate
Minimum:
- >= 2 subwindows (W split) with consistent sign

Output evidence:
- proxy_id = "L1-P1"
- ΔD per subwindow

### L1-P2: Non-recurrence / low return rate
Input: state embedding x(t) under pt_id
Compute:
- return_rate = fraction of points returning within ε-neighborhood after lag τ
Rule:
- return_rate < r_min → mark as irreversible background candidate
Minimum:
- enough samples to estimate return_rate (e.g., N >= 200)

Output evidence:
- proxy_id = "L1-P2"
- return_rate, ε, τ

### L1-P3: Time-reversal asymmetry (null test)
Input: a time series y(t)
Compute:
- asymmetry score between forward and reversed statistics (e.g., KL between ordinal patterns)
Rule:
- asymmetry_score > a_min → mark irreversible component (under pt_id)
Minimum:
- N >= 300 recommended for ordinal pattern stability

Output evidence:
- proxy_id = "L1-P3"
- asymmetry_score and test params

---

## 2) L2 — Reversible signatures (choose any 1 for PoC)

### L2-S1: Cycle / recurrence detection
Input: residual stream R after removing B
Compute:
- detect dominant period or closed orbit evidence (autocorr peak, recurrence plot loop)
Rule:
- stable period peak across subwindows → S_rev exists
Minimum:
- >= 3 cycles in window W (rough guideline)

Outputs:
- signature_id = "L2-S1"
- period_estimate, stability_score
- S_rev = channels contributing to recurrence

### L2-S2: Phase-lock / coherence
Input: two or more oscillatory components in R
Compute:
- phase locking value (PLV) or coherence within band
Rule:
- PLV > p_min consistently → S_rev exists
Minimum:
- bandpass defined by pt_id
- >= 2 subwindows with PLV stable

Outputs:
- signature_id = "L2-S2"
- PLV, band, stability

### L2-S3: Symmetry / near-reversibility test (operational)
Input: R(t) under pt_id
Compute:
- fit a reversible surrogate model and measure residual error stability
Rule:
- if residual bounded and stable across subwindows → S_rev exists
Minimum:
- model class fixed by pt_id policy (keep PoC simple)

Outputs:
- signature_id = "L2-S3"
- residual bound, stability

---

## 3) L2 — Minimal estimators

### J_hat (flow/circulation proxy)
Choose one:

- J1: net cycle strength from recurrence loop area (scalar)
- J2: directed transition imbalance in discretized states (scalar)
- J3: cross-component quadrature proxy (orthogonal coupling strength) (scalar)

Minimum output format:
- J_hat.value (float)
- J_hat.method_id (string)
- J_hat.window_W (spec)

### C_cap (capacity proxy)
Choose one:

- C1: effective connectivity / spectral gap proxy (if graph is available)
- C2: boundedness proxy: max allowable amplitude before signature breaks
- C3: stability margin proxy computed from estimator residuals

Minimum output format:
- C_cap.value (float)
- C_cap.method_id (string)
- C_cap.window_W (spec)

---

## 4) L3 — Ω* computation mouth (must be declared by pt_id)

Minimal OmegaSpec schema:
- omega_spec_id
- J_norm: how to normalize J_hat (e.g., divide by median |J_hat| across baseline)
- C_norm: how to normalize C_cap
- omega_formula: `omega_star = J_norm / C_norm`
- finite_check: reject if NaN/Inf or denominator <= 0

If OmegaSpec missing → UNDECIDABLE_L3_NO_OMEGA_SPEC

---

## 5) L4 — Threshold mouth

Minimal threshold schema:
- omega_min
- omega_max
Mapping:
- omega < omega_min → FREEZE
- omega_min <= omega <= omega_max → VIABLE
- omega > omega_max → BLOWUP

If thresholds missing → UNDECIDABLE_L4_THRESHOLDS_MISSING
