# spec/block_header_v0.md (Admission Edition)

# BlockHeader v0 — Admission Rules

目标：定义“可比性准入闸门”。系统不证明真时间、不输出解释；
只要在声明投影 + 外生锚 + 可抽样收据的契约下无法自洽，则 REJECT。

## 0. Verdict Model

Validator 输出：
- ACCEPT
- REJECT(reason_code, details)

不提供“报警”，报警是上层监控的事；底层只负责拒绝。

## 1. Header Schema (canonical)

(字段不变，省略；沿用你仓库内 v0 定义)

## 2. Admission Rules (MVP)

### R-PT (Projection Contract)
- R-PT-1: pt_id MUST exist.
  - missing -> REJECT_PT_MISSING
- R-PT-2: pt_id MUST match across bindings:
  - header.pt_id == solar_anchor.pt_id (若anchor里带pt_id) or anchor attestation covers header.pt_id
  - header.pt_id == receipt.pt_id for any sampled receipt
  - mismatch -> REJECT_PT_MISMATCH

### R-ANCHOR (Exogenous Time Fiber Contract)
- R-A-1: solar_anchor MUST exist.
  - missing -> REJECT_ANCHOR_MISSING
- R-A-2: anchor interval MUST be well-formed:
  - t_low <= t_high
  - else -> REJECT_ANCHOR_INTERVAL
- R-A-3: anchor attestation MUST verify (sig / proof).
  - fail -> REJECT_ANCHOR_INVALID
- R-A-4: monotonic_counter MUST be strictly increasing vs previous block from same producer (or chain policy).
  - rollback / non-increase -> REJECT_COUNTER_ROLLBACK

> 注：本协议不要求 local_time 接近 t_anchor；
> 只要求 anchor 自身可验证且不可回滚、不可缺失。

### R-POD (Proof-of-Dissipation Receipts Contract)
- R-POD-1: pod_commitment MUST exist, receipt_count > 0.
  - missing/zero -> REJECT_POD_MISSING
- R-POD-2: sample seed MUST be derivable from public fields.
  - not derivable -> REJECT_SAMPLE_SEED_INVALID
- R-POD-3: For each sampled receipt:
  - receipt_hash recomputes
  - merkle proof verifies to pod_commitment
  - binding checks pass (anchor_id/prev_hash/pt_id/work_id) according to pod_params
  - any fail -> REJECT_POD_SAMPLE_FAIL

### R-CHAIN (Basic Chain Consistency)
- R-C-1: prev_hash MUST match current chain tip when doing online validation.
  - mismatch -> REJECT_PREV_HASH
- R-C-2: merkle_root MUST match body.
  - mismatch -> REJECT_MERKLE_ROOT

## 3. Reason Codes (canonical)

- REJECT_PT_MISSING
- REJECT_PT_MISMATCH
- REJECT_ANCHOR_MISSING
- REJECT_ANCHOR_INTERVAL
- REJECT_ANCHOR_INVALID
- REJECT_COUNTER_ROLLBACK
- REJECT_POD_MISSING
- REJECT_SAMPLE_SEED_INVALID
- REJECT_POD_SAMPLE_FAIL
- REJECT_PREV_HASH
- REJECT_MERKLE_ROOT

## 4. Non-Goals (explicit)
- 不证明“真实时间”
- 不解释“为何如此”（只拒绝）
- 不保证攻击不可能
- 只保证：任何隐式重标定/投影滑移若无法满足契约，将无法通过准入
