import unittest


class DatasetDedupTest(unittest.TestCase):
    def test_keeps_held_out_image_when_training_image_is_near_duplicate(self):
        from vision.dataset_dedup import find_cross_split_duplicates

        train_image = "train/Clean/panel-a.jpg"
        test_image = "test/Clean/panel-b.jpg"
        hashes_by_split = {
            "train": {train_image: 0b10110010},
            "test": {test_image: 0b10110011},
        }

        self.assertEqual(
            find_cross_split_duplicates(hashes_by_split, max_distance=1),
            {train_image},
        )
