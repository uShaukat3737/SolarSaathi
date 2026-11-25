import unittest


class GroupedSplitTest(unittest.TestCase):
    def test_assigns_whole_groups_to_one_split(self):
        from vision.grouped_split import assign_group_splits

        records = [
            ("a", "Clean", "g1"), ("b", "Clean", "g1"),
            ("c", "Dusty", "g2"), ("d", "Dusty", "g3"),
            ("e", "Physical damage", "g4"), ("f", "Bird droppings", "g5"),
        ]
        assignment = assign_group_splits(records)
        self.assertEqual(assignment["a"], assignment["b"])
        self.assertEqual(set(assignment), {record[0] for record in records})


if __name__ == "__main__":
    unittest.main()
