# Smart Healthcare System Using Blockchain Technology 🏥⛓️

A runnable Python prototype of a blockchain-anchored medical record system, companion to my paper *"Smart Healthcare System Using Blockchain Technology"* (Journal of NCBA&E).

## The Idea

Medical records are sensitive, long-lived, and shared between patients, doctors, hospitals, and insurers — yet they are usually stored in centralised databases where silent edits are hard to detect and access is hard to audit. This prototype demonstrates the core design from the paper:

- **Hash-chained ledger** — every medical-record event (record added, access granted/revoked, access attempt) is appended as a block containing the SHA-256 hash of the record content and the previous block's hash. Editing history breaks the chain and is detected.
- **No medical data on-chain** — records themselves live in an off-chain store; only their hashes are anchored on the ledger, so integrity can be verified without exposing patient data.
- **Patient-owned access control** — a doctor can read a patient's record only after the patient grants access; grants can be revoked at any time.
- **Immutable access log** — every read attempt, granted or denied, is recorded on the ledger.

## Honest Scope

This is an **educational prototype, not a production blockchain**. It deliberately omits: a peer-to-peer network, a real consensus protocol (the proof-of-work here is trivial and illustrative), encryption of off-chain records, key management, and any regulatory compliance (HIPAA/GDPR). Its purpose is to make the paper's architecture concrete and testable — the integrity and access-control guarantees it demonstrates are real, the deployment is not.

## Demo Results

Running `demo.py` executes a full scenario (output saved to `results/demo_summary.json`):

| Check | Result |
|---|---|
| Records added (hashes anchored on-chain) | 2 |
| Authorised doctor read after patient grant | ✅ GRANTED |
| Unauthorised doctor read (no grant) | ✅ DENIED |
| Patient reading own record | ✅ GRANTED |
| Doctor read after patient revokes access | ✅ DENIED |
| Ledger verification (untouched, 9 blocks) | ✅ Valid |
| Off-chain record edited (HbA1c falsified 6.1% → 5.0%) | ✅ Detected — integrity check FAILS |
| On-chain block rewritten | ✅ Detected — chain verification FAILS |
| Chain after restoring original data | ✅ Valid |

All **11 unit tests pass** (`test_blockchain.py`), covering chain growth, tamper detection (edited block, broken link), grant/revoke access control, patient self-access, cross-patient denial, access logging, and record integrity.

## How to Run

```bash
# No third-party dependencies — standard library only (Python 3.10+)
python demo.py                                  # end-to-end scenario
python -m unittest test_blockchain -v           # unit tests
```

## Project Structure

```
smart-healthcare-blockchain/
├── blockchain.py        # Block, ledger, access-control system
├── demo.py              # End-to-end scenario + tamper tests
├── test_blockchain.py   # 11 unit tests
├── requirements.txt     # (none — standard library only)
├── results/
│   └── demo_summary.json
├── LICENSE
└── README.md
```

## Design Notes

- **Identifiers are hashed** (`patient_id_hash`, `actor_id_hash`) so the ledger itself carries no raw patient or doctor IDs.
- **Proof-of-work** (`Block.mine`, difficulty 2) exists only to illustrate mining; a real deployment would use a permissioned consensus (e.g., PBFT) among hospitals, as discussed in the paper.
- **Access attempts are first-class events**: denied reads are logged on-chain, making probing behaviour auditable.

## Future Work

- Permissioned multi-node network with PBFT-style consensus between hospitals
- AES-encrypted off-chain storage with per-patient key wrapping (patient-held keys)
- Smart-contract-style consent expiry (time-limited grants)
- FHIR-compliant record schemas and HL7 interoperability

## Reference

- Raza, H. et al. *Smart Healthcare System Using Blockchain Technology.* Journal of NCBA&E.

## License

MIT — see [LICENSE](LICENSE).
