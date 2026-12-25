import unittest
from unittest.mock import patch
from ueep_preflight import evaluate, fetch, main


def healthy(path):
    return {"/health": {"alive": True, "service": "rhns-agent-runtime"},
            "/ready": {"ready": True, "external_actions_enabled": False}}[path]


class PreflightTests(unittest.TestCase):
    def test_bounded_pass(self):
        report = evaluate(healthy)
        self.assertTrue(report["rhns_preflight_pass"])
        self.assertFalse(report["full_stack_ready"])
        self.assertFalse(report["qih_runtime_verified"])
    def test_wrong_identity(self):
        self.assertFalse(evaluate(lambda p: {"alive": True, "ready": True})["rhns_preflight_pass"])
    def test_strict_boolean(self):
        self.assertFalse(evaluate(lambda p: {**healthy(p), "ready": 1})["rhns_preflight_pass"])
    def test_external_enabled(self):
        self.assertFalse(evaluate(lambda p: {**healthy(p), "external_actions_enabled": True})["rhns_preflight_pass"])
    def test_network_failure(self):
        def broken(path):
            raise TimeoutError()
        self.assertFalse(evaluate(broken)["rhns_preflight_pass"])
    def test_mutating_route_denied(self):
        with self.assertRaises(ValueError):
            fetch("/tasks")
    def test_execution_modes_blocked(self):
        with patch("ueep_preflight.evaluate") as observer, patch("builtins.print"):
            for mode in ("cloud", "database", "storage", "cache", "messages", "search", "ml", "graphql"):
                self.assertEqual(main(["--mode", mode]), 2)
            observer.assert_not_called()
    def test_default_check(self):
        with patch("ueep_preflight.evaluate", return_value=evaluate(healthy)), patch("builtins.print"):
            self.assertEqual(main([]), 0)


if __name__ == "__main__":
    unittest.main()
