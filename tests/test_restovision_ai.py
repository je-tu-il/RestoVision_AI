import unittest
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

import server
from auth_engine import AuthEngine

class TestRestoVisionAI(unittest.TestCase):
    def setUp(self):
        self.test_db = os.path.join(BASE_DIR, "test_accounts.db")
        if os.path.exists(self.test_db):
            os.remove(self.test_db)
        self.auth = AuthEngine(self.test_db)

    def tearDown(self):
        if os.path.exists(self.test_db):
            os.remove(self.test_db)

    def test_tables_count(self):
        self.assertEqual(len(server.TABLES), 8)

    def test_staff_forecast(self):
        self.assertEqual(len(server.HOURLY_STAFF_FORECAST), 10)

    def test_manager_account_and_token_payload(self):
        # 1. Register restaurant manager account
        ok, res = self.auth.register("manager@brasserie.fr", "RestoStaff2026!", "ChefManager")
        self.assertTrue(ok)
        self.assertIn("token", res)
        self.assertEqual(res["user"]["email"], "manager@brasserie.fr")

        # 2. Verify JWT token payload
        ok_v, payload = self.auth.verify_token(res["token"])
        self.assertTrue(ok_v)
        self.assertEqual(payload["email"], "manager@brasserie.fr")
        self.assertEqual(payload["tier"], "free")

if __name__ == "__main__":
    unittest.main()
