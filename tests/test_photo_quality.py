from io import BytesIO
import unittest

from PIL import Image, ImageDraw


def panel_like_image():
    image = Image.new("RGB", (448, 448), (20, 38, 58))
    draw = ImageDraw.Draw(image)
    for coordinate in range(0, 449, 56):
        draw.line((coordinate, 0, coordinate, 448), fill=(190, 200, 205), width=3)
        draw.line((0, coordinate, 448, coordinate), fill=(190, 200, 205), width=3)
    return image


class PhotoQualityTest(unittest.TestCase):
    def test_rejects_small_images(self):
        from vision.photo_quality import check_photo_quality

        image = BytesIO()
        Image.new("RGB", (32, 32), "white").save(image, format="PNG")
        image.seek(0)

        quality = check_photo_quality(image)

        self.assertFalse(quality.acceptable)
        self.assertIn("at least 224 x 224", quality.message)

    def test_accepts_a_clear_sized_structured_panel_like_image(self):
        from vision.photo_quality import check_photo_quality

        image = BytesIO()
        panel_like_image().save(image, format="PNG")
        image.seek(0)

        quality = check_photo_quality(image)

        self.assertTrue(quality.acceptable)

    def test_rejects_unstructured_noise_as_not_a_panel_photo(self):
        from vision.photo_quality import check_photo_quality

        image = BytesIO()
        Image.effect_noise((224, 224), 30).convert("RGB").save(image, format="PNG")
        image.seek(0)

        quality = check_photo_quality(image)

        self.assertFalse(quality.acceptable)
        self.assertIn("could not identify a solar panel", quality.message.lower())
