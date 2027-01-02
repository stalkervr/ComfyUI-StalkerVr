"""Interface tests for the generation loop nodes (Issue #24).

Run from the repository root:

    /mnt/ai/ComfyUI/.venv/bin/python -m unittest discover -s tests -t . -v

Loop expansion only happens inside the running ComfyUI executor, so the nodes are
inspected through their schemas and the iteration helper is checked in isolation.
No prompt is executed and no model or GPU access is used.
"""

from __future__ import annotations

import importlib.util
import math
import sys
import types
import unittest
from unittest import mock

from .comfy_bootstrap import load_registry

NODE_MAPPINGS, DISPLAY_MAPPINGS = load_registry()

START_NAME = "GenerationLoopStart"
END_NAME = "GenerationLoopEnd"


def node_module():
    """Module object that defines both node classes under test."""
    return sys.modules[NODE_MAPPINGS[START_NAME].__module__]


def input_sections(node_name: str) -> dict:
    return NODE_MAPPINGS[node_name].INPUT_TYPES()


class GenerationLoopRegistrationTest(unittest.TestCase):
    """Both boundary nodes must be registered as one pair."""

    def test_both_nodes_are_registered_with_display_names(self):
        for name in (START_NAME, END_NAME):
            with self.subTest(node=name):
                self.assertIn(name, NODE_MAPPINGS)
                self.assertIn(name, DISPLAY_MAPPINGS)

    def test_both_nodes_share_the_loop_category(self):
        prefix = NODE_MAPPINGS[START_NAME].CATEGORY
        self.assertEqual(prefix, END_NAME and NODE_MAPPINGS[END_NAME].CATEGORY)
        self.assertTrue(prefix.endswith("/Loop"), f"unexpected category {prefix!r}")

    def test_display_names_follow_the_loop_wording(self):
        self.assertEqual(DISPLAY_MAPPINGS[START_NAME], "Generation Loop Start")
        self.assertEqual(DISPLAY_MAPPINGS[END_NAME], "Generation Loop End")

    def test_nodes_use_the_host_loop_node_base_class(self):
        # execution.py only reads loop_boundary from V3 (io.ComfyNode) classes, so
        # a legacy class would never be paired as a loop boundary.
        from comfy_api.latest._io import _ComfyNodeInternal

        for name in (START_NAME, END_NAME):
            with self.subTest(node=name):
                self.assertTrue(issubclass(NODE_MAPPINGS[name], _ComfyNodeInternal))


class GenerationLoopSchemaTest(unittest.TestCase):
    """ComfyUI loop contract of the two nodes."""

    def test_start_is_an_expandable_loop_opener(self):
        schema = NODE_MAPPINGS[START_NAME].GET_SCHEMA()
        self.assertEqual(schema.loop_boundary, "start")
        self.assertTrue(schema.enable_expand)

    def test_end_is_the_matching_loop_closer(self):
        schema = NODE_MAPPINGS[END_NAME].GET_SCHEMA()
        self.assertEqual(schema.loop_boundary, "end")

    def test_iteration_count_is_set_on_the_loop_node(self):
        required = input_sections(START_NAME)["required"]
        self.assertIn("num_iterations", required)
        self.assertEqual(required["num_iterations"][0], "INT")
        self.assertEqual(required["num_iterations"][1]["min"], 0)

    def test_start_index_offset_is_available(self):
        required = input_sections(START_NAME)["required"]
        self.assertIn("start_index", required)
        self.assertEqual(required["start_index"][1]["min"], 0)

    def test_start_output_is_the_prompt_index_contract(self):
        node_class = NODE_MAPPINGS[START_NAME]
        self.assertEqual(list(node_class.RETURN_TYPES), ["INT", "BOOLEAN", "BOOLEAN"])
        self.assertEqual(list(node_class.RETURN_NAMES), ["index", "is_first", "is_last"])

    def test_start_needs_the_host_hidden_inputs(self):
        hidden = input_sections(START_NAME)["hidden"]
        self.assertEqual(sorted(hidden), ["dynprompt", "execution_list", "unique_id"])

    def test_end_needs_the_execution_list(self):
        hidden = input_sections(END_NAME)["hidden"]
        self.assertEqual(sorted(hidden), ["execution_list", "unique_id"])

    def test_end_uses_the_socket_names_read_by_the_host_expansion(self):
        # comfy_extras/nodes_loop.py reads these names from the closing node.
        sections = input_sections(END_NAME)
        self.assertIn("accumulate", sections["required"])
        for name in ("output_value", "next_iteration_value", "terminations"):
            self.assertIn(name, sections["optional"])

    def test_end_returns_a_list_of_iteration_results(self):
        node_class = NODE_MAPPINGS[END_NAME]
        self.assertEqual(list(node_class.RETURN_NAMES), ["outputs"])
        self.assertEqual(list(node_class.OUTPUT_IS_LIST), [True])

    def test_both_nodes_handle_inputs_as_single_lists(self):
        for name in (START_NAME, END_NAME):
            with self.subTest(node=name):
                self.assertTrue(NODE_MAPPINGS[name].INPUT_IS_LIST)

    def test_loop_expansion_is_invalidated_on_every_execution(self):
        fingerprint = NODE_MAPPINGS[START_NAME].fingerprint_inputs()
        self.assertTrue(math.isnan(fingerprint), "a cached expansion would skip iterations")


class LoopIterationValuesTest(unittest.TestCase):
    """Index values produced for the loop body copies."""

    def test_values_are_sequential_with_the_requested_offset(self):
        self.assertEqual(node_module().build_iteration_values(3, 2), [2, 3, 4])

    def test_host_list_wrapped_inputs_are_unwrapped(self):
        self.assertEqual(node_module().build_iteration_values([4], [10]), [10, 11, 12, 13])

    def test_zero_iterations_produces_an_empty_body(self):
        self.assertEqual(node_module().build_iteration_values(0, 0), [])

    def test_negative_iteration_count_is_rejected(self):
        with self.assertRaises(ValueError):
            node_module().build_iteration_values(-1, 0)

    def test_negative_start_index_is_rejected(self):
        with self.assertRaises(ValueError):
            node_module().build_iteration_values(2, -1)

    def test_missing_iteration_count_is_rejected(self):
        with self.assertRaises(ValueError):
            node_module().build_iteration_values(None, 0)


class GenerationLoopProgressTextTest(unittest.TestCase):
    """Progress text must never abort an otherwise valid loop."""

    def test_missing_server_module_is_reported_without_raising(self):
        module = node_module()
        with mock.patch.dict(sys.modules, {"server": None}):
            module._send_progress_text("Iteration 0 / 3", "12", START_NAME)

    def test_prompt_server_without_instance_is_reported_without_raising(self):
        module = node_module()
        fake_server = types.SimpleNamespace(PromptServer=types.SimpleNamespace())
        with mock.patch.dict(sys.modules, {"server": fake_server}):
            module._send_progress_text("Iteration 0 / 3", "12", START_NAME)

    def test_progress_text_is_sent_when_a_server_instance_exists(self):
        module = node_module()
        server_instance = mock.Mock()
        fake_server = types.SimpleNamespace(
            PromptServer=types.SimpleNamespace(instance=server_instance)
        )
        with mock.patch.dict(sys.modules, {"server": fake_server}):
            module._send_progress_text("Iteration 0 / 3", "12", START_NAME)
        server_instance.send_progress_text.assert_called_once_with("Iteration 0 / 3", "12")


class GenerationLoopHostDependencyTest(unittest.TestCase):
    """The nodes delegate expansion to the host loop engine."""

    def test_host_loop_module_is_available(self):
        self.assertIsNotNone(importlib.util.find_spec(node_module().HOST_LOOP_MODULE))

    def test_missing_host_loop_engine_reports_the_required_comfyui(self):
        module = node_module()
        with mock.patch.object(module.importlib, "import_module", side_effect=ImportError("no such module")):
            with self.assertRaises(RuntimeError) as context:
                module._host_expand_loop()
        message = str(context.exception)
        self.assertIn(module.HOST_LOOP_MODULE, message)
        self.assertIn("ComfyUI 0.50.0", message)


if __name__ == "__main__":
    unittest.main(verbosity=2)
