import unittest
from datetime import datetime
import numpy as np

from caregate import db, policy


def U(**k):
    base = dict(name="T", role="NURSE", start_hour=6, end_hour=14, active=1, valid_until=None)
    base.update(k)
    return base


NOON = datetime(2026, 1, 5, 12, 0)


class ShiftTests(unittest.TestCase):
    def test_day_shift(self):
        self.assertTrue(policy.in_shift(6, 14, 6))
        self.assertFalse(policy.in_shift(6, 14, 14))

    def test_night_wraps_midnight(self):
        self.assertTrue(policy.in_shift(22, 6, 23))
        self.assertTrue(policy.in_shift(22, 6, 3))
        self.assertFalse(policy.in_shift(22, 6, 12))

    def test_all_day(self):
        self.assertTrue(all(policy.in_shift(0, 24, h) for h in range(24)))


class PolicyTests(unittest.TestCase):
    def test_unknown(self):
        self.assertFalse(policy.decide(None, "ICU", NOON).granted)

    def test_nurse_icu_in_shift(self):
        self.assertTrue(policy.decide(U(), "ICU", NOON).granted)

    def test_nurse_outside_shift(self):
        d = policy.decide(U(), "ICU", datetime(2026, 1, 5, 20, 0))
        self.assertFalse(d.granted)
        self.assertIn("OUTSIDE SHIFT", d.reason)

    def test_night_nurse_at_2am(self):
        n = U(start_hour=22, end_hour=6)
        self.assertTrue(policy.decide(n, "ICU", datetime(2026, 1, 5, 2, 0)).granted)

    def test_role_blocked(self):
        d = policy.decide(U(role="VISITOR", start_hour=0, end_hour=24), "ICU", NOON)
        self.assertFalse(d.granted)

    def test_pharmacist_cannot_enter_ot(self):
        self.assertFalse(policy.decide(U(role="PHARMACIST", start_hour=0, end_hour=24),
                                       "Operation Theatre", NOON).granted)

    def test_visitor_pass_expired(self):
        v = U(role="VISITOR", start_hour=0, end_hour=24, valid_until="2026-01-04")
        d = policy.decide(v, "General Ward", NOON)
        self.assertFalse(d.granted)
        self.assertIn("EXPIRED", d.reason)

    def test_visitor_pass_valid_today(self):
        v = U(role="VISITOR", start_hour=0, end_hour=24, valid_until="2026-01-05")
        self.assertTrue(policy.decide(v, "General Ward", NOON).granted)

    def test_disabled(self):
        self.assertFalse(policy.decide(U(active=0), "ICU", NOON).granted)

    def test_code_blue_overrides_shift(self):
        late = datetime(2026, 1, 5, 20, 0)
        self.assertFalse(policy.decide(U(), "ICU", late).granted)
        d = policy.decide(U(), "ICU", late, emergency=True)
        self.assertTrue(d.granted)
        self.assertIn("CODE BLUE", d.reason)

    def test_code_blue_not_for_visitors_or_records(self):
        late = datetime(2026, 1, 5, 20, 0)
        v = U(role="VISITOR", start_hour=16, end_hour=19)
        self.assertFalse(policy.decide(v, "ICU", late, emergency=True).granted)
        self.assertFalse(policy.decide(U(role="NURSE"), "Records Room", late, emergency=True).granted)

    def test_code_blue_respects_expiry(self):
        n = U(valid_until="2026-01-01")
        self.assertFalse(policy.decide(n, "ICU", NOON, emergency=True).granted)


class DbTests(unittest.TestCase):
    def test_embedding_roundtrip(self):
        con = db.connect(":memory:")
        uid = db.add_user(con, "Dr. Arun", "DOCTOR", 0, 24)
        v = np.random.rand(1, 128).astype(np.float32)
        db.add_embedding(con, uid, v)
        g = db.all_embeddings(con)
        self.assertTrue(np.allclose(g[0][1], v))
        db.set_active(con, uid, False)
        self.assertEqual(len(db.all_embeddings(con)), 0)

    def test_settings_and_logs(self):
        con = db.connect(":memory:")
        self.assertEqual(db.get_setting(con, "emergency", "0"), "0")
        db.set_setting(con, "emergency", "1")
        db.set_setting(con, "emergency", "1")
        self.assertEqual(db.get_setting(con, "emergency"), "1")
        db.log_event(con, None, "UNKNOWN", None, "ICU", 0.1, False, "x")
        self.assertEqual(len(db.recent_logs(con)), 1)

    def test_find_and_delete(self):
        con = db.connect(":memory:")
        uid = db.add_user(con, "Meena", "NURSE", 6, 14, "2026-12-31")
        self.assertEqual(db.find_user(con, "Meena", "NURSE")["id"], uid)
        db.add_embedding(con, uid, np.zeros((1, 128)))
        db.delete_user(con, uid)
        self.assertEqual(len(db.all_embeddings(con)), 0)


if __name__ == "__main__":
    unittest.main()
