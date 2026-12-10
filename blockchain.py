"""
Smart Healthcare Blockchain — Educational Prototype
----------------------------------------------------
Companion prototype to the paper:
    "Smart Healthcare System Using Blockchain Technology"
    (Journal of NCBA&E).

This module implements the core ideas of that system in plain Python:

* A hash-chained, append-only ledger of medical-record events. Each block
  stores the SHA-256 hash of an encrypted/off-chain record reference —
  never the medical data itself — plus the previous block's hash, so any
  tampering breaks the chain and is detected by ``verify_chain()``.
* Role-based access control: patients own their records; doctors may read
  a record only after the patient grants access; every access (granted or
  denied) is written to an immutable access log.
* A tamper-detection demonstration (see demo.py).

HONEST SCOPE: this is a teaching prototype, not a production blockchain.
It has no peer-to-peer network, no consensus protocol (blocks are mined
with a trivial proof-of-work only to illustrate the concept), no real
encryption of records, and no regulatory compliance. A production system
would need all of those, plus key management and privacy engineering.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Block
# ---------------------------------------------------------------------------
@dataclass
class Block:
    index: int
    timestamp: float
    event_type: str            # e.g. "RECORD_ADDED", "ACCESS_GRANTED"
    patient_id_hash: str       # SHA-256 of the patient identifier (no raw IDs)
    actor_id_hash: str         # SHA-256 of who performed the action
    record_hash: str           # SHA-256 of the off-chain record content
    previous_hash: str
    nonce: int = 0
    hash: str = ""

    def compute_hash(self) -> str:
        payload = json.dumps(
            {
                "index": self.index,
                "timestamp": self.timestamp,
                "event_type": self.event_type,
                "patient_id_hash": self.patient_id_hash,
                "actor_id_hash": self.actor_id_hash,
                "record_hash": self.record_hash,
                "previous_hash": self.previous_hash,
                "nonce": self.nonce,
            },
            sort_keys=True,
        )
        return sha256_hex(payload)

    def mine(self, difficulty: int = 2) -> None:
        """Trivial proof-of-work: find a nonce whose hash starts with
        ``difficulty`` zero characters. Illustrative only."""
        target = "0" * difficulty
        while not self.compute_hash().startswith(target):
            self.nonce += 1
        self.hash = self.compute_hash()


# ---------------------------------------------------------------------------
# Blockchain ledger
# ---------------------------------------------------------------------------
class HealthcareBlockchain:
    def __init__(self, difficulty: int = 2):
        self.difficulty = difficulty
        self.chain: list[Block] = []
        self._append_genesis()

    def _append_genesis(self) -> None:
        genesis = Block(
            index=0,
            timestamp=time.time(),
            event_type="GENESIS",
            patient_id_hash=sha256_hex("genesis"),
            actor_id_hash=sha256_hex("system"),
            record_hash=sha256_hex("genesis-block"),
            previous_hash="0" * 64,
        )
        genesis.mine(self.difficulty)
        self.chain.append(genesis)

    @property
    def latest_block(self) -> Block:
        return self.chain[-1]

    def add_event(self, event_type: str, patient_id: str, actor_id: str,
                  record_content: str) -> Block:
        block = Block(
            index=len(self.chain),
            timestamp=time.time(),
            event_type=event_type,
            patient_id_hash=sha256_hex(patient_id),
            actor_id_hash=sha256_hex(actor_id),
            record_hash=sha256_hex(record_content),
            previous_hash=self.latest_block.hash,
        )
        block.mine(self.difficulty)
        self.chain.append(block)
        return block

    def verify_chain(self) -> tuple[bool, str]:
        """Recompute every hash and link. Returns (is_valid, message)."""
        for i in range(1, len(self.chain)):
            current, previous = self.chain[i], self.chain[i - 1]
            if current.hash != current.compute_hash():
                return False, f"Block {i}: stored hash does not match content (tampered)"
            if current.previous_hash != previous.hash:
                return False, f"Block {i}: previous-hash link is broken"
        if self.chain[0].hash != self.chain[0].compute_hash():
            return False, "Genesis block hash mismatch"
        return True, f"Chain valid: {len(self.chain)} blocks verified"


# ---------------------------------------------------------------------------
# Healthcare system with access control
# ---------------------------------------------------------------------------
class SmartHealthcareSystem:
    """Patient-owned records + role-based access, anchored on the ledger.

    Record contents live in a local (off-chain) store keyed by their hash,
    mirroring the paper's design where only hashes/pointers go on-chain.
    """

    def __init__(self):
        self.ledger = HealthcareBlockchain()
        self.records: dict[str, dict] = {}        # record_hash -> record
        self.access_grants: dict[str, set[str]] = {}  # patient_id -> {doctor_id}
        self.access_log: list[dict] = []

    # -- records ---------------------------------------------------------
    def add_medical_record(self, patient_id: str, doctor_id: str,
                           record: dict) -> str:
        content = json.dumps(record, sort_keys=True)
        record_hash = sha256_hex(content)
        self.records[record_hash] = {
            "patient_id": patient_id,
            "created_by": doctor_id,
            "record": record,
        }
        self.ledger.add_event("RECORD_ADDED", patient_id, doctor_id, content)
        return record_hash

    # -- access control --------------------------------------------------
    def grant_access(self, patient_id: str, doctor_id: str) -> None:
        self.access_grants.setdefault(patient_id, set()).add(doctor_id)
        self.ledger.add_event(
            "ACCESS_GRANTED", patient_id, patient_id,
            f"grant:{patient_id}->{doctor_id}",
        )

    def revoke_access(self, patient_id: str, doctor_id: str) -> None:
        self.access_grants.get(patient_id, set()).discard(doctor_id)
        self.ledger.add_event(
            "ACCESS_REVOKED", patient_id, patient_id,
            f"revoke:{patient_id}->{doctor_id}",
        )

    def read_record(self, record_hash: str, requester_id: str,
                    role: str) -> dict | None:
        """Return the record if the requester is authorised, else None.
        Every attempt is logged on the ledger."""
        entry = self.records.get(record_hash)
        if entry is None:
            self._log_access(record_hash, requester_id, role, "NOT_FOUND")
            return None
        patient_id = entry["patient_id"]
        authorised = (
            (role == "patient" and requester_id == patient_id)
            or (
                role == "doctor"
                and requester_id in self.access_grants.get(patient_id, set())
            )
        )
        status = "GRANTED" if authorised else "DENIED"
        self._log_access(record_hash, requester_id, role, status,
                         patient_id=patient_id)
        return entry["record"] if authorised else None

    def _log_access(self, record_hash: str, requester_id: str, role: str,
                    status: str, patient_id: str = "unknown") -> None:
        self.access_log.append(
            {
                "timestamp": time.time(),
                "record_hash": record_hash[:12] + "...",
                "requester": requester_id,
                "role": role,
                "status": status,
            }
        )
        self.ledger.add_event(
            f"ACCESS_{status}", patient_id, requester_id,
            f"access:{record_hash}:{requester_id}:{status}",
        )

    # -- integrity -------------------------------------------------------
    def verify_record_integrity(self, record_hash: str) -> bool:
        """Check the off-chain record still hashes to its on-chain anchor."""
        entry = self.records.get(record_hash)
        if entry is None:
            return False
        content = json.dumps(entry["record"], sort_keys=True)
        return sha256_hex(content) == record_hash

    def verify_ledger(self) -> tuple[bool, str]:
        return self.ledger.verify_chain()
