"""Run the auditors' original assertions without expected-failure inversion."""
import unittest
from review_goal2_out import test_goal2_acceptance as audit


def suite():
    tests = unittest.defaultTestLoader.loadTestsFromModule(audit)
    for group in tests:
        for test in group:
            fn = getattr(type(test), test._testMethodName)
            if getattr(fn, "__unittest_expecting_failure__", False):
                # Class-local override, never mutate imported functions or files.
                class Strict(type(test)):
                    pass
                def check(self, original=fn):
                    original(self)
                setattr(Strict, test._testMethodName, check)
                test.__class__ = Strict
    assert tests.countTestCases() == 8
    return tests


if __name__ == "__main__":
    raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())

