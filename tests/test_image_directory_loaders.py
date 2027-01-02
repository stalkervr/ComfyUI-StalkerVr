"""Behaviour tests for ImagesLoadWithMetadataList (Issue #28).

Run from the repository root:

    /mnt/ai/ComfyUI/.venv/bin/python -m unittest discover -s tests -t . -v

The tests write small PNG files into a temporary directory created by unittest.
They never call the ComfyUI executor, so no model, GPU or network access is used.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import torch
from PIL import Image, PngImagePlugin

from .comfy_bootstrap import load_registry

NODE_MAPPINGS, _ = load_registry()

NODE_NAME = "ImagesLoadWithMetadataList"


def _write_png(path: Path, color: tuple[int, int, int], prompt: str,
               size: tuple[int, int] = (8, 6), alpha: bool = False) -> None:
    """Writes a solid-colour PNG carrying a 'prompt' text chunk."""
    mode = "RGBA" if alpha else "RGB"
    fill = (*color, 255) if alpha else color
    image = Image.new(mode, size, fill)

    pnginfo = PngImagePlugin.PngInfo()
    pnginfo.add_text("prompt", prompt)
    image.save(path, pnginfo=pnginfo)


class ImagesLoadWithMetadataListTest(unittest.TestCase):
    """Shared fixtures for the List image directory loader."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="stalkervr_image_dir_")
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)

        _write_png(self.directory / "01_red.png", (10, 20, 30), "first prompt")
        _write_png(self.directory / "02_green.png", (40, 50, 60), "second prompt")
        _write_png(self.directory / "03_blue.png", (70, 80, 90), "third prompt", alpha=True)
        (self.directory / "notes.txt").write_text("not an image", encoding="utf-8")

    def call(self, **overrides):
        params = {
            "directory_path": str(self.directory),
            "sort_by": "name",
            "max_images": -1,
            "extract_key": "prompt",
        }
        params.update(overrides)
        return NODE_MAPPINGS[NODE_NAME]().load_images_with_metadata(**params)

    def test_output_contract_appends_item_count(self):
        node_cls = NODE_MAPPINGS[NODE_NAME]
        self.assertEqual(node_cls.RETURN_NAMES, ("image", "mask", "metadata_json", "metadata_value", "item_count"))
        self.assertEqual(node_cls.RETURN_TYPES, ("IMAGE", "MASK", "STRING", "STRING", "INT"))
        self.assertEqual(len(node_cls.RETURN_TYPES), len(node_cls.RETURN_NAMES))
        self.assertFalse(hasattr(node_cls, "OUTPUT_IS_LIST"))

    def test_index_input_is_optional_with_list_default(self):
        optional = NODE_MAPPINGS[NODE_NAME].INPUT_TYPES()["optional"]
        self.assertIn("index", optional)
        self.assertEqual(optional["index"][0], "INT")
        self.assertEqual(optional["index"][1]["default"], -1)
        self.assertEqual(optional["index"][1]["min"], -1)

    def test_default_keeps_list_outputs_and_reports_count(self):
        images, masks, meta_json, meta_value, item_count = self.call()
        self.assertEqual(item_count, 3)
        self.assertEqual(len(images), 3)
        self.assertEqual(len(masks), 3)
        self.assertEqual(len(meta_json), 3)
        self.assertEqual(len(meta_value), 3)
        self.assertTrue(all(isinstance(entry, str) for entry in meta_json))

    def test_negative_index_behaves_like_the_default(self):
        _, _, _, _, default_count = self.call()
        _, _, _, _, explicit_count = self.call(index=-1)
        self.assertEqual(default_count, explicit_count)

    def test_index_returns_single_entries_and_total_count(self):
        images, masks, meta_json, meta_value, item_count = self.call(index=1)

        self.assertEqual(item_count, 3)
        self.assertIsInstance(images, torch.Tensor)
        self.assertEqual(tuple(images.shape), (1, 6, 8, 3))
        self.assertIsInstance(masks, torch.Tensor)
        self.assertEqual(tuple(masks.shape), (1, 6, 8))
        self.assertIn("second prompt", meta_json)
        self.assertEqual(meta_value, "second prompt")

    def test_index_selects_the_sorted_entry(self):
        images, _, _, _, _ = self.call(index=0)
        self.assertAlmostEqual(float(images[0][0][0][0]), 10 / 255, places=5)

        images, _, _, _, _ = self.call(index=2)
        self.assertAlmostEqual(float(images[0][0][0][0]), 70 / 255, places=5)

    def test_alpha_image_produces_a_mask_when_selected(self):
        _, masks, _, _, _ = self.call(index=2)
        self.assertEqual(tuple(masks.shape), (1, 6, 8))
        self.assertAlmostEqual(float(masks.max()), 0.0, places=5)

    def test_index_out_of_range_raises_value_error(self):
        with self.assertRaises(ValueError):
            self.call(index=3)

    def test_item_count_respects_max_images(self):
        images, _, _, meta_value, item_count = self.call(max_images=1)
        self.assertEqual(item_count, 1)
        self.assertEqual(len(images), 1)
        self.assertEqual(meta_value, ["first prompt"])

        with self.assertRaises(ValueError):
            self.call(max_images=1, index=1)

    def test_empty_directory_returns_empty_lists_and_zero_count(self):
        temp = tempfile.TemporaryDirectory(prefix="stalkervr_image_empty_")
        self.addCleanup(temp.cleanup)

        images, masks, meta_json, meta_value, item_count = self.call(directory_path=temp.name)
        self.assertEqual(item_count, 0)
        self.assertEqual((images, masks, meta_json, meta_value), ([], [], [], []))

    def test_non_list_variant_is_untouched(self):
        node_cls = NODE_MAPPINGS["ImagesLoadWithMetadata"]
        self.assertEqual(node_cls.RETURN_NAMES, ("image", "mask", "metadata_json", "metadata_value"))
        self.assertEqual(node_cls.OUTPUT_IS_LIST, (True, True, True, True))
        self.assertNotIn("index", node_cls.INPUT_TYPES()["optional"])


if __name__ == "__main__":
    unittest.main()
