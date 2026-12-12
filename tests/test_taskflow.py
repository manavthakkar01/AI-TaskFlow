import unittest
from taskflow import _fallback_analysis

class TicketAnalysisTests(unittest.TestCase):
    def test_billing_high_priority(self):
        result = _fallback_analysis("Payment failed", "Money deducted urgently but order not confirmed")
        self.assertEqual(result["category"], "Billing")
        self.assertEqual(result["priority"], "High")
    def test_account_category(self):
        result = _fallback_analysis("Login problem", "I cannot reset my password")
        self.assertEqual(result["category"], "Account")
    def test_general_default(self):
        result = _fallback_analysis("Question", "I would like some information")
        self.assertEqual(result["category"], "General")

if __name__ == "__main__":
    unittest.main()
