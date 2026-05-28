import unittest
from database.connection import execute_query

class TestDatabaseConnection(unittest.TestCase):
    def test_dual_query(self):
        """Test a basic select query against Oracle's DUAL table."""
        res = execute_query("SELECT 1 AS ok FROM DUAL")
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]['ok'], 1)

    def test_patients_table(self):
        """Test reading the patient table."""
        res = execute_query("SELECT count(*) as cnt FROM PATIENT")
        self.assertEqual(len(res), 1)
        self.assertGreaterEqual(res[0]['cnt'], 0)

if __name__ == '__main__':
    unittest.main()
