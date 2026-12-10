"""
Demo: Smart Healthcare Blockchain prototype
--------------------------------------------
Runs an end-to-end scenario and writes a summary to results/demo_summary.json:

1. A doctor adds medical records for two patients (hashes anchored on-chain).
2. A patient grants a doctor access; the doctor reads the record (GRANTED).
3. A different doctor without a grant tries to read it (DENIED).
4. The patient revokes access; the first doctor is now denied too.
5. Tamper test A: an attacker edits the off-chain record -> the integrity
   check against the on-chain hash FAILS (tampering detected).
6. Tamper test B: an attacker edits a block in the chain -> chain
   verification FAILS (tampering detected).
7. The untouched chain verifies cleanly.

Run:
    python demo.py
"""

import json
from pathlib import Path

from blockchain import SmartHealthcareSystem

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    system = SmartHealthcareSystem()
    summary = {}

    print("=" * 64)
    print("SMART HEALTHCARE BLOCKCHAIN — PROTOTYPE DEMO")
    print("=" * 64)

    # 1. Add records ------------------------------------------------------
    print("\n[1] Adding medical records (hashes anchored on-chain)...")
    rec1 = system.add_medical_record(
        patient_id="PATIENT-001",
        doctor_id="DR-AHMAD",
        record={
            "type": "lab_report",
            "test": "HbA1c",
            "value": "6.1%",
            "date": "2026-11-02",
            "notes": "Pre-diabetic range; lifestyle advice given.",
        },
    )
    rec2 = system.add_medical_record(
        patient_id="PATIENT-002",
        doctor_id="DR-FATIMA",
        record={
            "type": "prescription",
            "medication": "Amoxicillin 500mg",
            "course_days": 5,
            "date": "2026-11-05",
        },
    )
    print(f"    PATIENT-001 record hash: {rec1[:16]}...")
    print(f"    PATIENT-002 record hash: {rec2[:16]}...")
    summary["records_added"] = 2

    # 2. Grant + authorised read -----------------------------------------
    print("\n[2] PATIENT-001 grants DR-AHMAD access; doctor reads record...")
    system.grant_access("PATIENT-001", "DR-AHMAD")
    got = system.read_record(rec1, "DR-AHMAD", role="doctor")
    print(f"    Read result: {'GRANTED' if got else 'DENIED'} -> {got}")
    summary["authorised_read_granted"] = got is not None

    # 3. Unauthorised read -------------------------------------------------
    print("\n[3] DR-OTHER (no grant) tries to read PATIENT-001's record...")
    got = system.read_record(rec1, "DR-OTHER", role="doctor")
    print(f"    Read result: {'GRANTED' if got else 'DENIED'}")
    summary["unauthorised_read_denied"] = got is None

    # 4. Patient reads own record; then revoke ----------------------------
    print("\n[4] PATIENT-001 reads own record, then revokes DR-AHMAD...")
    got = system.read_record(rec1, "PATIENT-001", role="patient")
    print(f"    Patient read: {'GRANTED' if got else 'DENIED'}")
    summary["patient_own_read_granted"] = got is not None
    system.revoke_access("PATIENT-001", "DR-AHMAD")
    got = system.read_record(rec1, "DR-AHMAD", role="doctor")
    print(f"    DR-AHMAD after revoke: {'GRANTED' if got else 'DENIED'}")
    summary["revoked_access_denied"] = got is None

    # 5. Verify untouched chain -------------------------------------------
    print("\n[5] Verifying ledger integrity (untouched)...")
    valid, msg = system.verify_ledger()
    print(f"    {msg}")
    summary["chain_valid_before_tamper"] = valid
    summary["chain_length_blocks"] = len(system.ledger.chain)
    summary["access_log_entries"] = len(system.access_log)

    # 6. Tamper test A: edit off-chain record ------------------------------
    print("\n[6] TAMPER TEST A: attacker edits the off-chain lab result...")
    system.records[rec1]["record"]["value"] = "5.0%"  # falsify HbA1c
    intact = system.verify_record_integrity(rec1)
    print(f"    Record integrity check: {'PASS' if intact else 'FAIL — tampering detected'}")
    summary["offchain_tamper_detected"] = not intact
    system.records[rec1]["record"]["value"] = "6.1%"  # restore

    # 7. Tamper test B: edit a block ---------------------------------------
    print("\n[7] TAMPER TEST B: attacker rewrites a block's record hash...")
    victim = system.ledger.chain[1]
    original = victim.record_hash
    victim.record_hash = "f" * 64
    valid, msg = system.verify_ledger()
    print(f"    Chain verification: {'PASS' if valid else 'FAIL — ' + msg}")
    summary["onchain_tamper_detected"] = not valid
    victim.record_hash = original
    valid, msg = system.verify_ledger()
    print(f"    After restore: {msg}")
    summary["chain_valid_after_restore"] = valid

    print("\n" + "=" * 64)
    print("DEMO SUMMARY")
    print("=" * 64)
    for key, value in summary.items():
        print(f"  {key}: {value}")

    with open(RESULTS_DIR / "demo_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nSaved {RESULTS_DIR / 'demo_summary.json'}")


if __name__ == "__main__":
    main()
