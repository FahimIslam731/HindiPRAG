import unittest
from hindiprag.acceptability import supported_selection


class AcceptabilityTests(unittest.TestCase):
    def test_subset_need_not_reproduce_tie(self):
        self.assertTrue(supported_selection({'A','B'}, {'B'}))

    def test_partial_overlap_is_not_full_support(self):
        self.assertFalse(supported_selection({'A','B'}, {'B','C'}))

    def test_abstention_is_not_automatic_success(self):
        self.assertFalse(supported_selection({'A','B','C'}, set()))

    def test_all_three_accepts_any_nonempty_valid_selection(self):
        for selection in ({'A'}, {'B'}, {'C'}, {'A','B'}, {'A','B','C'}):
            self.assertTrue(supported_selection({'A','B','C'}, selection))
