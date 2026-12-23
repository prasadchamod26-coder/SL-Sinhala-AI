import unittest

from app.policy import check_request


class PolicyTests(unittest.TestCase):
    def test_allows_internal_planning(self):
        self.assertTrue(check_request("plan").allowed)

    def test_blocks_payment(self):
        self.assertFalse(check_request("make_payment").allowed)

    def test_blocks_unknown_actions(self):
        self.assertFalse(check_request("unknown_action").allowed)

    def test_blocks_policy_changes(self):
        self.assertFalse(check_request("change_security_policy").allowed)


if __name__ == "__main__":
    unittest.main()
