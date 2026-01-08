# Validator Pseudocode (v0.1)
Only gating / refusal. No proofs, no explanations beyond codes.

---

## 0) Helpers

- H(x): cryptographic hash
- verify_anchor_proof(anchor): returns bool
- verify_merkle_proof(leaf, proof, root): returns bool
- recompute_receipt_hash(receipt): returns bytes

---

## 1) Block-level validation: hard gates first

Pseudo:

1) Check pt_id exists
   - if missing -> REJECT_PT_MISSING

2) Check solar_anchor exists
   - if missing -> REJECT_ANCHOR_MISSING
   - if t_low > t_high -> REJECT_ANCHOR_INTERVAL
   - if not verify_anchor_proof -> REJECT_ANCHOR_INVALID

3) Check monotonic counter policy
   - if counter <= previous_counter_for_producer -> REJECT_COUNTER_ROLLBACK

4) Check PoD fields
   - if missing pod_commitment or receipt_count==0 -> REJECT_POD_MISSING

5) Derive sampling seed
   - seed = H(prev_hash || anchor_id || pt_id)
   - if fail -> REJECT_SAMPLE_SEED_INVALID

6) Sample k indices deterministically
   - idx_i = U64(H(seed || i)) mod receipt_count

7) For each sampled receipt:
   - fetch (receipt, merkle_proof)
     - if missing -> REJECT_POD_SAMPLE_FAIL
   - binding checks:
     - receipt.pt_id == header.pt_id else REJECT_PT_MISMATCH or REJECT_POD_SAMPLE_FAIL
     - if bind_anchor: receipt.anchor_id == anchor.anchor_id else REJECT_POD_SAMPLE_FAIL
     - if bind_prev: receipt.prev_hash == header.prev_hash else REJECT_POD_SAMPLE_FAIL
     - receipt.work_id == pod_params.work_id else REJECT_POD_SAMPLE_FAIL
   - hash check:
     - recompute_receipt_hash == receipt.receipt_hash else REJECT_POD_SAMPLE_FAIL
   - merkle check:
     - verify_merkle_proof(receipt_hash, proof, pod_commitment) else REJECT_POD_SAMPLE_FAIL

8) If all pass -> proceed to diagnostic layers (optional)
   - If you only need admission: ACCEPT here.

---

## 2) Optional: Diagnostic layers (return UNDECIDABLE rather than REJECT)

If protocol admission passes, you may compute L1-L4 diagnostic outputs.
These outputs MUST NOT change the ACCEPT/REJECT decision.

L1:
- if cannot compute any irreversibility proxy -> UNDECIDABLE_L1_NO_PROXY_DATA
- else produce B,R

L2:
- if R empty -> UNDECIDABLE_L2_NO_RESIDUAL
- if no stable reversible signature -> UNDECIDABLE_L2_NO_REV_SIGNATURE
- else produce S_rev, J_hat, C_cap

L3:
- if OmegaSpec missing -> UNDECIDABLE_L3_NO_OMEGA_SPEC
- if nonfinite -> UNDECIDABLE_L3_NONFINITE
- else omega_star

L4:
- if thresholds missing -> UNDECIDABLE_L4_THRESHOLDS_MISSING
- else regime

Return payload:
- verdict: ACCEPT
- diagnostics: {optional L1-L4 outputs or UNDECIDABLE codes}
