import unittest
from polyscribe_backend.libs.billing.calculator import CostCalculator

class TestBilling(unittest.TestCase):
    def test_estimate(self):
        # 50,000 word book (approx 200 pages)
        cost = CostCalculator.estimate_job_cost(50000, "gpt-4o")
        print(f"Estimated Cost for 50k words: ${cost}")
        self.assertTrue(cost > 0)

    def test_actual(self):
        usage = {"input_tokens": 1000, "output_tokens": 1000, "model": "gpt-4o"}
        cost = CostCalculator.calculate_actual_cost(usage)
        # Input: 1 * 0.005 = 0.005
        # Output: 1 * 0.015 = 0.015
        # Total: 0.02
        self.assertAlmostEqual(cost, 0.02)

if __name__ == "__main__":
    unittest.main()