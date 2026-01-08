#!/usr/bin/env bash
set -euo pipefail

# 1) examples must be valid JSON
python -m json.tool docs/examples/accept_block.json >/dev/null
python -m json.tool docs/examples/reject_pt_mismatch.json >/dev/null
python -m json.tool docs/examples/reject_pod_sample_fail.json >/dev/null

# 2) validator behavior must match
python -m proto.core.validator.validate docs/examples/accept_block.json | grep -q '"verdict": "ACCEPT"'
python -m proto.core.validator.validate docs/examples/reject_pt_mismatch.json | grep -q 'REJECT_PT_MISMATCH'
python -m proto.core.validator.validate docs/examples/reject_pod_sample_fail.json | grep -q 'REJECT_POD_SAMPLE_FAIL'

echo "SELFCHECK_OK"

python -m proto.core.adapters.audit_log.emit_block --log docs/examples/audit_demo.log --out /tmp/audit_block.json
python -m proto.core.validator.validate /tmp/audit_block.json | grep -q '"verdict": "ACCEPT"'
