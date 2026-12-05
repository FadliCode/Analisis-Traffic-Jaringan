import unittest
from src.generator import generate_records
from src.sequential import analyze_sequential
from src.parallel import analyze_parallel
from src.validation import validate_results

class IntegrationTests(unittest.TestCase):
    def test_sequential_parallel_same_result(self):
        records = generate_records(3000, seed=123)
        seq = analyze_sequential(records)
        par = analyze_parallel(records, workers=2)
        valid, message = validate_results(seq, par)
        self.assertTrue(valid, message)

    def test_generator_reproducible(self):
        self.assertEqual(generate_records(100, seed=7), generate_records(100, seed=7))

if __name__ == "__main__":
    unittest.main()
