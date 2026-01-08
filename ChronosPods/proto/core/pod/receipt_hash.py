import json
import hashlib
from typing import Any, Dict

def _canonical_json(obj: Any) -> str:
    # Stable canonicalization: sorted keys + compact separators
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def compute_receipt_hash(receipt: Dict[str, Any]) -> str:
    """
    Receipt hash is computed from the receipt payload EXCLUDING:
      - receipt_hash
      - merkle_proof
    """
    payload = dict(receipt)
    payload.pop("receipt_hash", None)
    payload.pop("merkle_proof", None)
    return sha256_hex(_canonical_json(payload))
