"""Behaviour tests for the text directory loader nodes (Issue #11).

Run from the repository root:

    /mnt/ai/ComfyUI/.venv/bin/python -m unittest discover -s tests -t . -v

The tests read plain text files from a temporary directory created by unittest.
They never call the ComfyUI executor and never touch models, GPU or network.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from .comfy_bootstrap import load_registry

NODE_MAPPINGS, _ = load_registry()


class TextDirectoryLoaderTest(unittest.TestCase):
    """Shared fixtures for TextLoadFromDirectory and TextLoadFromDirectoryList."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="stalkervr_text_dir_")
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)

        (self.directory / "01_alpha.txt").write_text("alpha one\n--\nalpha two", encoding="utf-8")
        (self.directory / "02_beta.md").write_text("# Beta\nmarkdown body\n--\nsecond block", encoding="utf-8")
        (self.directory / "03_gamma.txt").write_text("gamma content", encoding="utf-8")
        (self.directory / "ignored.json").write_text('{"note": "not selected"}', encoding="utf-8")

    def call(self, node_name: str, **overrides):
        params = {
            "directory_path": str(self.directory),
            "extension": ".txt",
            "mode": "single",
            "sort_by": "name",
            "separator": "\n--\n",
        }
        params.update(overrides)
        return NODE_MAPPINGS[node_name]().load_texts(**params)


class LoadFromDirectoryTest(TextDirectoryLoaderTest):
    """TextLoadFromDirectory: list outputs plus the new file_name output."""

    def test_markdown_extension_is_offered_and_loaded(self):
        widgets = NODE_MAPPINGS["TextLoadFromDirectory"].INPUT_TYPES()["required"]["extension"][0]
        self.assertIn(".md", widgets)

        texts, names = self.call("TextLoadFromDirectory", extension=".md")
        self.assertEqual(names, ["02_beta.md"])
        self.assertEqual(texts, ["# Beta\nmarkdown body\n--\nsecond block"])

    def test_single_mode_returns_aligned_names(self):
        texts, names = self.call("TextLoadFromDirectory")
        self.assertEqual(texts, ["alpha one\n--\nalpha two", "gamma content"])
        self.assertEqual(names, ["01_alpha.txt", "03_gamma.txt"])

    def test_split_mode_repeats_source_name_per_item(self):
        texts, names = self.call("TextLoadFromDirectory", mode="split")
        self.assertEqual(texts, ["alpha one", "alpha two", "gamma content"])
        self.assertEqual(names, ["01_alpha.txt", "01_alpha.txt", "03_gamma.txt"])

    def test_output_contract_is_a_pair_of_lists(self):
        node_cls = NODE_MAPPINGS["TextLoadFromDirectory"]
        self.assertEqual(node_cls.RETURN_NAMES, ("text", "file_name"))
        self.assertEqual(node_cls.RETURN_TYPES, ("STRING", "STRING"))
        self.assertEqual(node_cls.OUTPUT_IS_LIST, (True, True))

    def test_empty_directory_returns_two_empty_lists(self):
        temp = tempfile.TemporaryDirectory(prefix="stalkervr_text_empty_")
        self.addCleanup(temp.cleanup)

        texts, names = self.call("TextLoadFromDirectory", directory_path=temp.name, extension=".md")
        self.assertEqual((texts, names), ([], []))


class LoadFromDirectoryListTest(TextDirectoryLoaderTest):
    """TextLoadFromDirectoryList: legacy list mode plus selection by index."""

    def test_default_and_negative_index_keep_list_behaviour(self):
        for kwargs in ({}, {"index": -1}):
            texts, names, item_count = self.call("TextLoadFromDirectoryList", **kwargs)
            self.assertEqual(texts, ["alpha one\n--\nalpha two", "gamma content"])
            self.assertEqual(names, ["01_alpha.txt", "03_gamma.txt"])
            self.assertEqual(item_count, 2)

    def test_index_returns_single_entry_and_name(self):
        texts, names, item_count = self.call("TextLoadFromDirectoryList", index=1)
        self.assertEqual(texts, "gamma content")
        self.assertEqual(names, "03_gamma.txt")
        self.assertEqual(item_count, 2)

    def test_index_with_markdown_returns_markdown_entry(self):
        texts, names, item_count = self.call("TextLoadFromDirectoryList", extension=".md", index=0)
        self.assertEqual(texts, "# Beta\nmarkdown body\n--\nsecond block")
        self.assertEqual(names, "02_beta.md")
        self.assertEqual(item_count, 1)

    def test_index_applies_to_split_mode_items(self):
        texts, names, item_count = self.call("TextLoadFromDirectoryList", mode="split", index=1)
        self.assertEqual(texts, "alpha two")
        self.assertEqual(names, "01_alpha.txt")
        self.assertEqual(item_count, 3)

    def test_index_out_of_range_raises_value_error(self):
        with self.assertRaises(ValueError):
            self.call("TextLoadFromDirectoryList", index=99)

    def test_index_widget_is_optional_with_list_default(self):
        optional = NODE_MAPPINGS["TextLoadFromDirectoryList"].INPUT_TYPES()["optional"]
        self.assertIn("index", optional)
        self.assertEqual(optional["index"][1]["default"], -1)
        self.assertFalse(hasattr(NODE_MAPPINGS["TextLoadFromDirectoryList"], "OUTPUT_IS_LIST"))

    def test_item_count_is_the_last_output(self):
        node_cls = NODE_MAPPINGS["TextLoadFromDirectoryList"]
        self.assertEqual(node_cls.RETURN_NAMES, ("text", "file_name", "item_count"))
        self.assertEqual(node_cls.RETURN_TYPES, ("STRING", "STRING", "INT"))
        self.assertEqual(len(node_cls.RETURN_TYPES), len(node_cls.RETURN_NAMES))

    def test_item_count_matches_the_loaded_list_length(self):
        texts, _, list_count = self.call("TextLoadFromDirectoryList")
        self.assertEqual(list_count, len(texts))
        self.assertEqual(list_count, 2)

        _, _, split_count = self.call("TextLoadFromDirectoryList", mode="split")
        self.assertEqual(split_count, 3)

        _, _, markdown_count = self.call("TextLoadFromDirectoryList", extension=".md")
        self.assertEqual(markdown_count, 1)

    def test_item_count_is_zero_for_a_directory_without_matches(self):
        temp = tempfile.TemporaryDirectory(prefix="stalkervr_text_none_")
        self.addCleanup(temp.cleanup)

        texts, names, item_count = self.call("TextLoadFromDirectoryList", directory_path=temp.name)
        self.assertEqual((texts, names, item_count), ([], [], 0))

    def test_item_count_stays_total_when_an_entry_is_selected(self):
        content, name, item_count = self.call("TextLoadFromDirectoryList", mode="split", index=2)
        self.assertEqual(content, "gamma content")
        self.assertEqual(name, "03_gamma.txt")
        self.assertEqual(item_count, 3)

    def test_non_list_variant_is_untouched(self):
        node_cls = NODE_MAPPINGS["TextLoadFromDirectory"]
        self.assertEqual(node_cls.RETURN_NAMES, ("text", "file_name"))
        self.assertEqual(node_cls.RETURN_TYPES, ("STRING", "STRING"))
        self.assertEqual(node_cls.OUTPUT_IS_LIST, (True, True))
        self.assertNotIn("index", node_cls.INPUT_TYPES().get("optional", {}))


if __name__ == "__main__":
    unittest.main()
