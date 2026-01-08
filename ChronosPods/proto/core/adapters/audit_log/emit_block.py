#!/usr/bin/env python3
import argparse
import json
import time
import hashlib
from typing import Any, Dict, List

from proto.core.pod.receipt_hash import compute_receipt_hash
from proto.core.pod.merkle import merkle_root_hex


def sha256_hex(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def canonical_event_bytes(line: str) -> bytes:
    """
    Accepts either:
      - JSON object per line (NDJSON)
      - plain text line
    Canonicalize JSON by sorting keys, else use raw stripped text.
    """
    s = line.strip()
    if not s:
        return b""
    try:
        obj = json.loads(s)
        canon = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return canon.encode("utf-8")
    except Exception:
        return s.encode("utf-8")


def build_anchor(anchor_id: str, t_low: int, t_high: int, provider: str = "DEMO", proof: str = "deadbeef") -> Dict[str, Any]:
    return {
        "anchor_id": anchor_id,
        "t_low": t_low,
        "t_high": t_high,
        "provider": provider,
        "proof": proof,
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Emit a block JSON from an audit log (NDJSON or plain text lines).")
    p.add_argument("--log", required=True, help="Path to audit log file (one event per line).")
    p.add_argument("--out", default="", help="Output path for block.json (default: stdout).")

    # Header fields
    p.add_argument("--pt-id", default="PT_V0", help="Projection ID (pt_id).")
    p.add_argument("--prev-hash", default="0"*64, help="Prev hash to bind receipts against.")

    # Anchor controls (default: deterministic-ish demo window)
    p.add_argument("--anchor-id", default="ANCHOR_DEMO_001", help="Anchor ID.")
    p.add_argument("--t-low", type=int, default=0, help="Anchor t_low (unix seconds). 0 => now.")
    p.add_argument("--t-high", type=int, default=0, help="Anchor t_high (unix seconds). 0 => now+5.")

    # PoD params (kept for header completeness)
    p.add_argument("--work-id", default="W_AUDIT_V0", help="Workload / receipt work_id.")
    p.add_argument("--sample-k", type=int, default=0, help="Sampling size (PoC validator currently verifies ALL).")

    args = p.parse_args()

    now = int(time.time())
    t_low = args.t_low if args.t_low != 0 else now
    t_high = args.t_high if args.t_high != 0 else (t_low + 5)

    anchor = build_anchor(args.anchor_id, t_low, t_high)

    receipts: List[Dict[str, Any]] = []
    with open(args.log, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            eb = canonical_event_bytes(line)
            if not eb:
                continue
            event_hash = sha256_hex(eb)

            r: Dict[str, Any] = {
                "work_id": args.work_id,
                "pt_id": args.pt_id,
                "anchor": dict(anchor),
                "binding": {
                    "event_hash": event_hash,
                    "prev_hash": args.prev_hash,
                    "session_id": "",
                    "step_id": str(line_no),
                    "artifact_hash": "",
                    "pipeline_run_id": "",
                    "config_hash": "",
                },
                # receipt_hash filled after compute
                "receipt_hash": "",
                "merkle_proof": [],  # PoC: we don't require proofs yet
            }
            r["receipt_hash"] = compute_receipt_hash(r)
            receipts.append(r)

    if not receipts:
        raise SystemExit("No events found (empty log or only blank lines).")

    pod_commitment = merkle_root_hex([r["receipt_hash"] for r in receipts])

    header: Dict[str, Any] = {
        "pt_id": args.pt_id,
        "prev_hash": args.prev_hash,
        "solar_anchor": dict(anchor),
        "pod_commitment": pod_commitment,
        "pod_params": {
            "work_id": args.work_id,
            "receipt_count": len(receipts),
            "sample_k": args.sample_k,
            "bind_anchor": True,
            "bind_prev": True,
        },
    }

    block = {"header": header, "receipts": receipts}

    out_s = json.dumps(block, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as g:
            g.write(out_s + "\n")
    else:
        print(out_s)


if __name__ == "__main__":
    main()
