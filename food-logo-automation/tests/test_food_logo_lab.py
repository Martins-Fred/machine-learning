import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from food_logo_lab.generator import STYLES, create_logo, process_logo
from food_logo_lab.tokens import encode_tokens, tokenize


class TokenizerTests(unittest.TestCase):
    def test_splits_words_and_punctuation_and_encodes_repeated_tokens(self):
        tokens = tokenize("Sunny Spoon, sunny!")
        vocabulary, ids = encode_tokens(tokens)

        self.assertEqual(tokens, ["sunny", "spoon", ",", "sunny", "!"])
        self.assertEqual(ids, [0, 1, 2, 0, 3])
        self.assertEqual(vocabulary["sunny"], 0)


class LogoGenerationTests(unittest.TestCase):
    def test_create_logo_writes_transparent_png_thumbnail_and_token_manifest(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "brand.png"
            files = create_logo("Sunny Spoon", "tomato", output, size=256)

            with Image.open(files["logo"]) as logo:
                self.assertEqual(logo.size, (256, 256))
                self.assertEqual(logo.mode, "RGBA")
                self.assertEqual(logo.getpixel((0, 0))[3], 0)
            with Image.open(files["thumbnail"]) as thumbnail:
                self.assertEqual(thumbnail.size, (320, 320))
            manifest = json.loads(files["manifest"].read_text(encoding="utf-8"))
            self.assertEqual(manifest["text_token_demo"]["tokens"], files["tokens"])
            self.assertIn("not learned visual tokens", manifest["text_token_demo"]["note"])

    def test_image_processing_resizes_and_rejects_too_small_preview(self):
        source = Image.new("RGBA", (80, 80), (20, 40, 60, 255))
        self.assertEqual(process_logo(source, size=64).size, (64, 64))
        with self.assertRaises(ValueError):
            process_logo(source, size=16)

    def test_invalid_style_is_reported(self):
        self.assertIn("garden", STYLES)
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(ValueError, "Unknown style"):
                create_logo("Brand", "bread", Path(temp_dir) / "brand.png", style="unknown")


if __name__ == "__main__":
    unittest.main()
