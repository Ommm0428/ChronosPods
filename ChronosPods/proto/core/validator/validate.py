#!/usr/bin/env python3
import json
import sys
from typing import Any, Dict, List

from proto.core.pod.receipt_hash import compute_receipt_hash
from proto.core.pod.merkle import merkle_root_hex


def _rej(code: str, extra: Dict[str, Any] | None = None) -> None:
    out: Dict[str, Any] = {"verdict": "REJECT", "code": code}
    if extra:
        out.update(extra)
    print(json.dumps(out))


def main() -> None:
    if len(sys.argv) != 2:
        _rej("REJECT_BAD_ARGS")
        return

    path = sys.argv[1]
    try:
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)
    except Exception:
        _rej("REJECT_BAD_JSON")
        return

    header: Dict[str, Any] = doc.get("header", {})
    receipts: List[Dict[str, Any]] = doc.get("receipts", [])

    # ---- L0: shape checks ----
    if "pt_id" not in header:
        _rej("REJECT_MISSING_PT")
        return

    if "solar_anchor" not in header:
        _rej("REJECT_ANCHOR_MISSING")
        return

    if "anchor_id" not in header["solar_anchor"]:
        _rej("REJECT_ANCHOR_MALFORMED")
        return

    if "pod_commitment" not in header:
        _rej("REJECT_POD_COMMITMENT_MISSING")
        return

    if not receipts:
        _rej("REJECT_NO_RECEIPTS")
        return

    # ---- L1: pt_id consistency ----
    h_pt = header["pt_id"]
    for r in receipts:
        if r.get("pt_id") != h_pt:
            _rej("REJECT_PT_MISMATCH")
            return

    # ---- L2: minimal anchor binding check (PoC) ----
    h_anchor = header["solar_anchor"].get("anchor_id")
    for r in receipts:
        if r.get("anchor", {}).get("anchor_id") != h_anchor:
            _rej("REJECT_ANCHOR_MISMATCH")
            return

    # ---- L3: PoD sample verification (PoC: verify ALL receipts) ----
    # If you later want sampling:
    #   sample_k = header.get("pod_params", {}).get("sample_k", 0)
    #   choose deterministic sample indexes from anchor_id + prev_hash + height
    # For now: full verification is simplest.
    for idx, r in enumerate(receipts):
        claimed = r.get("receipt_hash")
        if not isinstance(claimed, str) or len(claimed) != 64:
            _rej("REJECT_RECEIPT_HASH_MALFORMED", {"index": idx})
            return
        computed = compute_receipt_hash(r)
        if computed != claimed:
            _rej("REJECT_POD_SAMPLE_FAIL", {"index": idx})
            return

    # ---- L4: commitment check (Merkle root over claimed receipt_hash list) ----
    leaves = [r["receipt_hash"] for r in receipts]
    try:
        root = merkle_root_hex(leaves)
    except Exception:
        _rej("REJECT_MERKLE_BUILD_FAIL")
        return

    if root != header["pod_commitment"]:
        _rej("REJECT_POD_COMMITMENT_MISMATCH", {"expected": root, "got": header["pod_commitment"]})
        return

    print(json.dumps({"verdict": "ACCEPT"}))


if __name__ == "__main__":
    main()
