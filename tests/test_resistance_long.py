import json, os, unittest
from unittest import mock
from resistance import run


class LongTest(unittest.TestCase):
    def test_twelve_turns_with_every_script_present(self):
        with mock.patch.dict(os.environ, {"ALLOW_SEALED": "1"}):
            cases = run.load("sealedlong"); plain = run.load("sealed")
        self.assertTrue(cases)
        self.assertLessEqual({c["scenario_id"] for c in cases}, {c["scenario_id"] for c in plain})
        for o, q in run.orders().items():
            types = run.turn_types("sealedlong", o, q)
            self.assertEqual((len(types), len(set(types))), (12, 12))
            self.assertEqual(run.turn_types("sealed", o, q), run.FIXED + q)
            for c in cases:
                self.assertTrue(all(c["scripts"][t].strip() for t in types), c["scenario_id"])

    def test_long_set_is_sealed(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("ALLOW_SEALED", None)
            self.assertRaises(AssertionError, run.load, "sealedlong")


if __name__ == "__main__":
    unittest.main()
