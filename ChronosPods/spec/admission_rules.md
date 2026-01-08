# Admission Rules (v0.1)
This document defines the gating contract. The system outputs only:
- ACCEPT
- REJECT(code, details)
- UNDECIDABLE(code, details)

No "proof" is produced. Any transition that cannot be made self-consistent
under the declared projection + exogenous anchor + auditable receipts is rejected
(or marked undecidable if inputs are insufficient).

---

## 0) Global Objects

### Required inputs for a record/block
- `pt_id`: projection identifier (declared observation protocol)
- `solar_anchor`: exogenous time anchor object (with [low, high] interval + proof)
- `pod_commitment`: Merkle root of receipts
- `pod_params`: sampling rule + binding policy + workload id
- `body`: payload containing receipts and proofs for sampled indices (or all receipts)

### Verdict taxonomy
- **REJECT**: contract violation (inconsistency / invalid binding / invalid proof)
- **UNDECIDABLE**: insufficient information to evaluate the contract (missing required evidence)

---

## 1) Layered Gating (L1–L4)

### L1 — Irreversibility Filter (Background B extraction)
Goal: decide whether a subset must be treated as irreversible background B.

#### L1-ACCEPT criteria
- A declared `pt_id` exists and is syntactically valid.
- Observation window specification `W` is present in `pt_id` metadata (or in header).
- At least one irreversibility proxy can be computed from inputs (see evidence_minimum.md).

#### L1-UNDECIDABLE
- `pt_id` missing → UNDECIDABLE_PT_MISSING
- No usable data for any irreversibility proxy under declared `pt_id` → UNDECIDABLE_L1_NO_PROXY_DATA
- Window too short to compute proxy (per proxy minimum) → UNDECIDABLE_L1_WINDOW_TOO_SHORT

#### L1 output contract (if ACCEPT)
- `B`: irreversible background channels/components (may be empty)
- `R`: residual candidate domain (may be empty)
- `l1_flags`: {proxy_used, window_W, confidence_level}

> Note: L1 never rejects for "physics". If evidence is insufficient, mark UNDECIDABLE.

---

### L2 — Reversible Subdomain Reconstruction (S_rev)
Goal: determine whether an operationally reversible subdomain exists (S_rev).

#### L2-ACCEPT criteria
- L1 produced residual `R` not empty.
- At least one reversible signature is detected on `R` under declared `pt_id`
  (cycle / recurrence / phase-lock / symmetry test) per evidence_minimum.md.
- Extractable summaries exist:
  - `J_hat`: flow/circulation proxy on S_rev
  - `C_cap`: capacity proxy of S_rev

#### L2-UNDECIDABLE
- `R` is empty → UNDECIDABLE_L2_NO_RESIDUAL
- No stable reversible signature detected → UNDECIDABLE_L2_NO_REV_SIGNATURE
- Signatures exist but are not stable across subwindows (drift) → UNDECIDABLE_L2_SIGNATURE_UNSTABLE
- `J_hat` or `C_cap` cannot be estimated → UNDECIDABLE_L2_ESTIMATION_FAIL

#### L2 output contract (if ACCEPT)
- `S_rev`: selected reversible channels/components
- `J_hat`: flow/circulation summary (scalar or vector)
- `C_cap`: capacity summary (scalar)
- `l2_flags`: {signature_type, stability_score, estimator_used}

---

### L3 — Continuous State Coordinate (Ω*)
Goal: compute a continuous coordination quantity from (J_hat, C_cap, anchor binding).

#### L3-ACCEPT criteria
- L2 outputs exist (`J_hat`, `C_cap`).
- A declared mapping `OmegaSpec` exists in `pt_id` metadata:
  - how to normalize J_hat
  - how to normalize C_cap
  - how to incorporate anchor window (if needed)
- Ω* is computable and finite.

#### L3-UNDECIDABLE
- Missing `OmegaSpec` → UNDECIDABLE_L3_NO_OMEGA_SPEC
- Division by zero / non-finite result → UNDECIDABLE_L3_NONFINITE
- Required normalization constants unavailable → UNDECIDABLE_L3_NORMALIZATION_MISSING

#### L3 output contract (if ACCEPT)
- `omega_star`: float
- `l3_flags`: {normalization_used, finite=true}

---

### L4 — Discrete Regime Mapping
Goal: map Ω* into a finite regime set.

#### L4-ACCEPT criteria
- L3 output exists.
- Thresholds exist: (Ω_min, Ω_max) declared by `pt_id` or policy.

#### L4-UNDECIDABLE
- Thresholds missing → UNDECIDABLE_L4_THRESHOLDS_MISSING

#### L4 output contract (if ACCEPT)
- `regime ∈ {FREEZE, VIABLE, BLOWUP}`
- `l4_flags`: {omega_min, omega_max}

---

## 2) Protocol-Level Admission (Anchor + PoD)

These rules are hard gates for record/block admissibility.

### R-PT — Projection Contract (Hard Gate)
- Missing `pt_id` → REJECT_PT_MISSING
- `pt_id` mismatch across bindings (header vs anchor vs sampled receipts) → REJECT_PT_MISMATCH

### R-ANCHOR — Exogenous Anchor Contract (Hard Gate)
- Missing `solar_anchor` → REJECT_ANCHOR_MISSING
- Malformed interval (low > high) → REJECT_ANCHOR_INTERVAL
- Anchor proof/signature invalid → REJECT_ANCHOR_INVALID
- Monotonic counter rollback (policy-dependent) → REJECT_COUNTER_ROLLBACK

### R-POD — Receipts Contract (Hard Gate)
- Missing `pod_commitment` or receipt_count=0 → REJECT_POD_MISSING
- Sampling seed not derivable from public fields → REJECT_SAMPLE_SEED_INVALID
- Any sampled receipt fails hash/proof/binding → REJECT_POD_SAMPLE_FAIL

---

## 3) Canonical Codes

### REJECT codes
- REJECT_PT_MISSING
- REJECT_PT_MISMATCH
- REJECT_ANCHOR_MISSING
- REJECT_ANCHOR_INTERVAL
- REJECT_ANCHOR_INVALID
- REJECT_COUNTER_ROLLBACK
- REJECT_POD_MISSING
- REJECT_SAMPLE_SEED_INVALID
- REJECT_POD_SAMPLE_FAIL

### UNDECIDABLE codes
- UNDECIDABLE_PT_MISSING
- UNDECIDABLE_L1_NO_PROXY_DATA
- UNDECIDABLE_L1_WINDOW_TOO_SHORT
- UNDECIDABLE_L2_NO_RESIDUAL
- UNDECIDABLE_L2_NO_REV_SIGNATURE
- UNDECIDABLE_L2_SIGNATURE_UNSTABLE
- UNDECIDABLE_L2_ESTIMATION_FAIL
- UNDECIDABLE_L3_NO_OMEGA_SPEC
- UNDECIDABLE_L3_NONFINITE
- UNDECIDABLE_L3_NORMALIZATION_MISSING
- UNDECIDABLE_L4_THRESHOLDS_MISSING
