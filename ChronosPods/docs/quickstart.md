好，那就只补 docs/。我给你一套直接可复制进仓库的最小交付包：
	•	docs/quickstart.md（三条命令 + 预期输出）
	•	docs/examples/accept_block.json
	•	docs/examples/reject_pt_mismatch.json
	•	docs/examples/reject_pod_sample_fail.json

说明：这里假设你 PoC 用 Python（最轻量、工程师通用）。如果你们代码是 TS/Go，也没关系——quickstart.md 的结构不变，只换命令即可。

⸻

docs/quickstart.md

# Quickstart (PoC)

This repo provides an admission-gate validator that returns:
- ACCEPT
- REJECT(<code>)
- UNDECIDABLE(<code>)  (optional diagnostics only)

This PoC focuses on **refusal conditions** (no proofs).

---

## Prerequisites
- Python 3.10+
- (optional) `jq` for pretty printing

---

## 1) Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r proto/requirements.txt

If you don’t have requirements.txt, you can run PoC with stdlib only.

⸻

2) Run 3 demo validations (one ACCEPT, two REJECT)

Command A: ACCEPT

python proto/core/validator/validate.py docs/examples/accept_block.json

Expected output:

{"verdict":"ACCEPT"}


⸻

Command B: REJECT (PT mismatch)

python proto/core/validator/validate.py docs/examples/reject_pt_mismatch.json

Expected output:

{"verdict":"REJECT","code":"REJECT_PT_MISMATCH"}


⸻

Command C: REJECT (PoD sample fail)

python proto/core/validator/validate.py docs/examples/reject_pod_sample_fail.json

Expected output:

{"verdict":"REJECT","code":"REJECT_POD_SAMPLE_FAIL"}


⸻

3) What this PoC proves (operationally)
	•	If pt_id is inconsistent across header/receipts → reject
	•	If anchor is missing/invalid → reject
	•	If sampled receipt cannot pass hash+merkle+binding → reject

No claims are made beyond admission correctness under the declared spec.

⸻

Optional: Extend with adapters
	•	Adapter A (audit log): proto/adapters/audit_log/
	•	Adapter B (anti-replay): proto/adapters/anti_replay/
	•	Adapter C (release gate): proto/adapters/release_gate/

Adapters only populate bindings; they do not change validator rules.
