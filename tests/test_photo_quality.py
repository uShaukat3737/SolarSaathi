from io import BytesIO
import unittest

from PIL import Image


class PhotoQualityTest(unittest.TestCase):
    def test_rejects_small_images(self):
        from vision.photo_quality import check_photo_quality

        image = BytesIO()
        Image.new("RGB", (32, 32), "white").save(image, format="PNG")
        image.seek(0)

        quality = check_photo_quality(image)

        self.assertFalse(quality.acceptable)
        self.assertIn("at least 224 x 224", quality.message)

    def test_accepts_a_clear_sized_panel_photo(self):
        from vision.photo_quality import check_photo_quality

        image = BytesIO()
        source = Image.effect_noise((224, 224), 30).convert("RGB")
        source.save(image, format="PNG")
        image.seek(0)

        quality = check_photo_quality(image)

        self.assertTrue(quality.acceptable)
