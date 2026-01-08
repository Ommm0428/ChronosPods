#!/usr/bin/env python3
import argparse
import json
import time
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from typing import Any, Dict, List, Tuple

from proto.core.pod.receipt_hash import compute_receipt_hash
from proto.core.pod.merkle import merkle_root_hex


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_hex_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def event_hash_from_obj(obj: Any) -> str:
    # Stable event hash: canonical JSON of the event object
    canon = _canonical_json(obj).encode("utf-8")
    return sha256_hex_bytes(canon)


def current_anchor(anchor_id: str, window_s: int, provider: str, proof: str) -> Dict[str, Any]:
    now = int(time.time())
    if window_s <= 0:
        # fallback: 5s window
        window_s = 5
    t_low = (now // window_s) * window_s
    t_high = t_low + window_s
    return {
        "anchor_id": anchor_id,
        "t_low": t_low,
        "t_high": t_high,
        "provider": provider,
        "proof": proof,
    }


class ReceiptStore:
    """
    In-memory store.
    - Receipts are grouped implicitly by anchor window (t_low/t_high).
    - /block returns current receipts under current anchor window.
    """
    def __init__(self, pt_id: str, prev_hash: str, work_id: str, anchor_id: str, anchor_window_s: int,
                 anchor_provider: str = "DEMO", anchor_proof: str = "deadbeef"):
        self.pt_id = pt_id
        self.prev_hash = prev_hash
        self.work_id = work_id
        self.anchor_id = anchor_id
        self.anchor_window_s = anchor_window_s
        self.anchor_provider = anchor_provider
        self.anchor_proof = anchor_proof

        self._receipts: List[Dict[str, Any]] = []
        self._seq: int = 0

    def add_event(self, event_obj: Any) -> Dict[str, Any]:
        self._seq += 1
        anchor = current_anchor(self.anchor_id, self.anchor_window_s, self.anchor_provider, self.anchor_proof)
        ev_hash = event_hash_from_obj(event_obj)

        r: Dict[str, Any] = {
            "work_id": self.work_id,
            "pt_id": self.pt_id,
            "anchor": dict(anchor),
            "binding": {
                "event_hash": ev_hash,
                "prev_hash": self.prev_hash,
                "session_id": "",
                "step_id": str(self._seq),
                "artifact_hash": "",
                "pipeline_run_id": "",
                "config_hash": "",
            },
            "receipt_hash": "",
            "merkle_proof": [],
        }
        r["receipt_hash"] = compute_receipt_hash(r)
        self._receipts.append(r)
        return r

    def build_block(self) -> Dict[str, Any]:
        if not self._receipts:
            # still return a well-formed object, validator will REJECT_NO_RECEIPTS
            anchor = current_anchor(self.anchor_id, self.anchor_window_s, self.anchor_provider, self.anchor_proof)
            header = {
                "pt_id": self.pt_id,
                "prev_hash": self.prev_hash,
                "solar_anchor": dict(anchor),
                "pod_commitment": "",
                "pod_params": {
                    "work_id": self.work_id,
                    "receipt_count": 0,
                    "sample_k": 0,
                    "bind_anchor": True,
                    "bind_prev": True,
                },
            }
            return {"header": header, "receipts": []}

        # Use anchor of the latest receipt as "current block anchor"
        anchor = dict(self._receipts[-1]["anchor"])
        leaves = [r["receipt_hash"] for r in self._receipts]
        commitment = merkle_root_hex(leaves)

        header = {
            "pt_id": self.pt_id,
            "prev_hash": self.prev_hash,
            "solar_anchor": dict(anchor),
            "pod_commitment": commitment,
            "pod_params": {
                "work_id": self.work_id,
                "receipt_count": len(self._receipts),
                "sample_k": 0,
                "bind_anchor": True,
                "bind_prev": True,
            },
        }
        return {"header": header, "receipts": self._receipts}

    def reset(self) -> None:
        self._receipts = []
        self._seq = 0


def _read_json(handler: BaseHTTPRequestHandler) -> Tuple[bool, Any, str]:
    try:
        length = int(handler.headers.get("Content-Length", "0"))
    except Exception:
        return False, None, "bad_content_length"
    body = handler.rfile.read(length) if length > 0 else b""
    if not body:
        return False, None, "empty_body"
    try:
        return True, json.loads(body.decode("utf-8")), ""
    except Exception:
        return False, None, "bad_json"


def _send(handler: BaseHTTPRequestHandler, code: int, payload: Dict[str, Any]) -> None:
    out = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(out)))
    handler.end_headers()
    handler.wfile.write(out)


def make_handler(store: ReceiptStore):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            # quieter logs; comment out to enable
            return

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/health":
                _send(self, 200, {"ok": True})
                return

            if u.path == "/block":
                qs = parse_qs(u.query or "")
                reset = qs.get("reset", ["0"])[0] == "1"
                block = store.build_block()
                _send(self, 200, block)
                if reset:
                    store.reset()
                return

            _send(self, 404, {"error": "not_found", "paths": ["/health", "/event", "/block"]})

        def do_POST(self):
            u = urlparse(self.path)
            if u.path != "/event":
                _send(self, 404, {"error": "not_found", "paths": ["/event"]})
                return

            ok, obj, err = _read_json(self)
            if not ok:
                _send(self, 400, {"verdict": "REJECT", "code": "REJECT_BAD_EVENT", "detail": err})
                return

            # event must be JSON object (dict) for stable canonicalization expectation
            if not isinstance(obj, dict):
                _send(self, 400, {"verdict": "REJECT", "code": "REJECT_EVENT_NOT_OBJECT"})
                return

            receipt = store.add_event(obj)
            _send(self, 200, {"verdict": "ACCEPT", "receipt": receipt})

    return Handler


def main() -> None:
    p = argparse.ArgumentParser(description="Webhook adapter: POST /event -> receipt; GET /block -> block.json")
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--port", type=int, default=8787)

    p.add_argument("--pt-id", default="PT_V0")
    p.add_argument("--prev-hash", default="0" * 64)
    p.add_argument("--work-id", default="W_WEBHOOK_V0")

    p.add_argument("--anchor-id", default="ANCHOR_DEMO_001")
    p.add_argument("--anchor-window-s", type=int, default=10)
    p.add_argument("--anchor-provider", default="DEMO")
    p.add_argument("--anchor-proof", default="deadbeef")

    args = p.parse_args()

    store = ReceiptStore(
        pt_id=args.pt_id,
        prev_hash=args.prev_hash,
        work_id=args.work_id,
        anchor_id=args.anchor_id,
        anchor_window_s=args.anchor_window_s,
        anchor_provider=args.anchor_provider,
        anchor_proof=args.anchor_proof,
    )

    handler = make_handler(store)
    httpd = HTTPServer((args.host, args.port), handler)
    print(f"Webhook server listening on http://{args.host}:{args.port}")
    print("POST  /event  (application/json) -> receipt")
    print("GET   /block[?reset=1] -> block.json")
    httpd.serve_forever()


if __name__ == "__main__":
    main()
