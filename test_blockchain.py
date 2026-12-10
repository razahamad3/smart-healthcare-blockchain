"""Unit tests for the Smart Healthcare Blockchain prototype.

Run with either:
    python -m unittest test_blockchain -v
    pytest test_blockchain.py
"""

import unittest

from blockchain import HealthcareBlockchain, SmartHealthcareSystem


class TestChainIntegrity(unittest.TestCase):
    def test_genesis_and_growth(self):
        chain = HealthcareBlockchain()
        self.assertEqual(len(chain.chain), 1)
        chain.add_event("RECORD_ADDED", "P1", "D1", "record-content")
        self.assertEqual(len(chain.chain), 2)
        valid, _ = chain.verify_chain()
        self.assertTrue(valid)

    def test_tampered_block_detected(self):
        chain = HealthcareBlockchain()
        chain.add_event("RECORD_ADDED", "P1", "D1", "record-content")
        chain.chain[1].record_hash = "f" * 64
        valid, _ = chain.verify_chain()
        self.assertFalse(valid)

    def test_broken_link_detected(self):
        chain = HealthcareBlockchain()
        chain.add_event("RECORD_ADDED", "P1", "D1", "a")
        chain.add_event("RECORD_ADDED", "P1", "D1", "b")
        chain.chain[2].previous_hash = "0" * 64
        chain.chain[2].mine(chain.difficulty)
        valid, _ = chain.verify_chain()
        self.assertFalse(valid)


class TestAccessControl(unittest.TestCase):
    def setUp(self):
        self.system = SmartHealthcareSystem()
        self.record_hash = self.system.add_medical_record(
            "PATIENT-001", "DR-AHMAD", {"test": "HbA1c", "value": "6.1%"}
        )

    def test_doctor_without_grant_denied(self):
        self.assertIsNone(
            self.system.read_record(self.record_hash, "DR-AHMAD", "doctor")
        )

    def test_granted_doctor_can_read(self):
        self.system.grant_access("PATIENT-001", "DR-AHMAD")
        record = self.system.read_record(self.record_hash, "DR-AHMAD", "doctor")
        self.assertEqual(record["value"], "6.1%")

    def test_revoked_doctor_denied(self):
        self.system.grant_access("PATIENT-001", "DR-AHMAD")
        self.system.revoke_access("PATIENT-001", "DR-AHMAD")
        self.assertIsNone(
            self.system.read_record(self.record_hash, "DR-AHMAD", "doctor")
        )

    def test_patient_can_read_own_record(self):
        record = self.system.read_record(
            self.record_hash, "PATIENT-001", "patient"
        )
        self.assertIsNotNone(record)

    def test_other_patient_cannot_read(self):
        self.assertIsNone(
            self.system.read_record(self.record_hash, "PATIENT-999", "patient")
        )

    def test_every_access_is_logged(self):
        before = len(self.system.access_log)
        self.system.read_record(self.record_hash, "DR-X", "doctor")
        self.assertEqual(len(self.system.access_log), before + 1)
        self.assertEqual(self.system.access_log[-1]["status"], "DENIED")


class TestRecordIntegrity(unittest.TestCase):
    def test_untouched_record_passes(self):
        system = SmartHealthcareSystem()
        h = system.add_medical_record("P1", "D1", {"value": "6.1%"})
        self.assertTrue(system.verify_record_integrity(h))

    def test_edited_record_fails(self):
        system = SmartHealthcareSystem()
        h = system.add_medical_record("P1", "D1", {"value": "6.1%"})
        system.records[h]["record"]["value"] = "5.0%"
        self.assertFalse(system.verify_record_integrity(h))


if __name__ == "__main__":
    unittest.main()
