"""extract_key dot-notation tests for the image metadata nodes (Issue #32).

Run from the repository root:

    /mnt/ai/ComfyUI/.venv/bin/python -m unittest discover -s tests -t . -v

The tests write PNG files with a `comfy_metadata` chunk into a temporary
directory. They never call the ComfyUI executor, so no model, GPU or network
access is used.
"""

from __future__ import annotations

import importlib
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, PngImagePlugin

from .comfy_bootstrap import PACKAGE_NAME, load_registry

NODE_MAPPINGS, _ = load_registry()
METADATA_MODULE = importlib.import_module(f"{PACKAGE_NAME}.nodes.image.image_metadata_io")

NESTED_METADATA = {
    "prompt": "top level prompt",
    "text_encoder": {
        "positive": "a cat",
        "negative": "blur",
        "adapter": {"name": "detail-lora", "strength": 0.8},
    },
    "steps": 4,
    "flag": True,
    "empty": None,
    "tags": ["alpha", "beta"],
}


def _write_metadata_png(path: Path, metadata: dict) -> None:
    """Writes a PNG whose comfy_metadata chunk carries the given mapping."""
    image = Image.new("RGB", (6, 4), (12, 34, 56))
    pnginfo = PngImagePlugin.PngInfo()
    pnginfo.add_text("comfy_metadata", json.dumps(metadata, ensure_ascii=False))
    image.save(path, pnginfo=pnginfo)


class ExtractValueHelperTest(unittest.TestCase):
    """Direct checks of the shared dot-notation resolver."""

    def resolve(self, key):
        return METADATA_MODULE._extract_metadata_value_static(NESTED_METADATA, key)

    def test_empty_key_returns_empty_string(self):
        for key in ("", "   ", None):
            with self.subTest(key=key):
                self.assertEqual(self.resolve(key), "")

    def test_top_level_key_still_works(self):
        self.assertEqual(self.resolve("prompt"), "top level prompt")

    def test_nested_key_is_resolved(self):
        self.assertEqual(self.resolve("text_encoder.positive"), "a cat")
        self.assertEqual(self.resolve("text_encoder.negative"), "blur")

    def test_deeply_nested_key_is_resolved(self):
        self.assertEqual(self.resolve("text_encoder.adapter.name"), "detail-lora")
        self.assertEqual(self.resolve("text_encoder.adapter.strength"), "0.8")

    def test_object_and_list_leaves_are_serialized_as_json(self):
        parsed = json.loads(self.resolve("text_encoder.adapter"))
        self.assertEqual(parsed, {"name": "detail-lora", "strength": 0.8})

        parsed = json.loads(self.resolve("tags"))
        self.assertEqual(parsed, ["alpha", "beta"])

        parsed = json.loads(self.resolve("text_encoder"))
        self.assertEqual(parsed["positive"], "a cat")

    def test_missing_path_returns_empty_string(self):
        for key in ("missing", "text_encoder.missing", "prompt.deeper", "steps.too.deep"):
            with self.subTest(key=key):
                self.assertEqual(self.resolve(key), "")

    def test_scalars_are_converted_to_strings(self):
        self.assertEqual(self.resolve("steps"), "4")
        self.assertEqual(self.resolve("flag"), "True")
        self.assertEqual(self.resolve("empty"), "")

    def test_whitespace_around_the_key_is_ignored(self):
        self.assertEqual(self.resolve("  text_encoder.positive "), "a cat")


class BatchLoaderExtractKeyTest(unittest.TestCase):
    """The batch loader must resolve nested keys from real PNG files item by item."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="stalkervr_metadata_")
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)

        _write_metadata_png(self.directory / "01_first.png", NESTED_METADATA)
        second = dict(NESTED_METADATA)
        second["text_encoder"] = {"positive": "a dog"}
        _write_metadata_png(self.directory / "02_second.png", second)

    def test_list_variant_resolves_nested_key_per_item(self):
        _, _, meta_json, meta_value, _ = NODE_MAPPINGS["ImagesLoadWithMetadataList"]().load_images_with_metadata(
            directory_path=str(self.directory),
            sort_by="name",
            max_images=-1,
            extract_key="text_encoder.positive",
        )
        self.assertEqual(meta_value, ["a cat", "a dog"])
        self.assertTrue(all(isinstance(entry, str) for entry in meta_json))

    def test_list_variant_resolves_nested_key_in_list_mode(self):
        _, _, _, meta_value, item_count = NODE_MAPPINGS["ImagesLoadWithMetadataList"]().load_images_with_metadata(
            directory_path=str(self.directory),
            sort_by="name",
            max_images=-1,
            extract_key="text_encoder.adapter.name",
        )
        self.assertEqual(meta_value, ["detail-lora", ""])
        self.assertEqual(item_count, 2)

    def test_list_variant_resolves_nested_key_for_a_selected_index(self):
        _, _, _, meta_value, item_count = NODE_MAPPINGS["ImagesLoadWithMetadataList"]().load_images_with_metadata(
            directory_path=str(self.directory),
            sort_by="name",
            max_images=-1,
            extract_key="text_encoder.positive",
            index=1,
        )
        self.assertEqual(meta_value, "a dog")
        self.assertEqual(item_count, 2)

    def test_object_leaf_is_returned_as_json_string(self):
        _, _, _, meta_value, _ = NODE_MAPPINGS["ImagesLoadWithMetadataList"]().load_images_with_metadata(
            directory_path=str(self.directory),
            sort_by="name",
            max_images=-1,
            extract_key="text_encoder.adapter",
            index=0,
        )
        self.assertIsInstance(meta_value, str)
        self.assertEqual(json.loads(meta_value), {"name": "detail-lora", "strength": 0.8})

    def test_missing_key_keeps_empty_string_outputs(self):
        _, _, _, meta_value, _ = NODE_MAPPINGS["ImagesLoadWithMetadataList"]().load_images_with_metadata(
            directory_path=str(self.directory),
            sort_by="name",
            max_images=-1,
            extract_key="text_encoder.missing",
        )
        self.assertEqual(meta_value, ["", ""])

    def test_empty_extract_key_keeps_empty_string_outputs(self):
        _, _, _, meta_value, _ = NODE_MAPPINGS["ImagesLoadWithMetadataList"]().load_images_with_metadata(
            directory_path=str(self.directory),
            sort_by="name",
            max_images=-1,
            extract_key="",
        )
        self.assertEqual(meta_value, ["", ""])


if __name__ == "__main__":
    unittest.main()
