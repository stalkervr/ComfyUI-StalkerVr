"""Expansion test for the generation loop pair (Issue #24).

Run from the repository root:

    /mnt/ai/ComfyUI/.venv/bin/python -m unittest discover -s tests -t . -v

The opening node is executed against the real host graph classes
(``DynamicPrompt``, ``ExecutionList``, ``validate_loops``) to check the contract
that matters for generation: the body becomes one sequential copy per iteration.
The ComfyUI web server is never started, and the module is skipped when the host
execution modules cannot be imported here.
"""

from __future__ import annotations

import unittest

from .comfy_bootstrap import load_registry

NODE_MAPPINGS, DISPLAY_MAPPINGS = load_registry()

START_NAME = "GenerationLoopStart"
END_NAME = "GenerationLoopEnd"
BODY_LOADER = "LoopTestPromptLoader"
BODY_STEP = "LoopTestGenerationStep"
FINAL_OUTPUT = "LoopTestSaver"

try:  # host graph classes; the web server is not needed and not imported
    import nodes as host_nodes
    from comfy_api.latest import io as host_io
    from comfy_execution.caching import NullCache
    from comfy_execution.graph import DynamicPrompt, ExecutionList
    from comfy_execution.graph_utils import GraphBuilder
    from comfy_execution.validation import validate_loops

    HOST_READY = True
    HOST_IMPORT_ERROR = ""
except Exception as exc:  # reported by the skip reason, never silent
    HOST_READY = False
    HOST_IMPORT_ERROR = f"{type(exc).__name__}: {exc}"


def _dummy_node(name: str):
    """Minimal class accepted by the host scheduler for a fake body node."""
    return type(name, (), {"INPUT_TYPES": classmethod(lambda cls: {})})


@unittest.skipUnless(HOST_READY, f"host execution modules unavailable: {HOST_IMPORT_ERROR}")
class GenerationLoopExpansionTest(unittest.TestCase):
    """Loop body expansion produced by GenerationLoopStart."""

    def setUp(self):
        start_class = NODE_MAPPINGS[START_NAME]
        end_class = NODE_MAPPINGS[END_NAME]
        registry = {
            START_NAME: start_class,
            END_NAME: end_class,
            BODY_LOADER: _dummy_node(BODY_LOADER),
            BODY_STEP: _dummy_node(BODY_STEP),
            FINAL_OUTPUT: _dummy_node(FINAL_OUTPUT),
        }
        self._saved_registry = {name: host_nodes.NODE_CLASS_MAPPINGS.get(name) for name in registry}
        host_nodes.NODE_CLASS_MAPPINGS.update(registry)

    def tearDown(self):
        for name, previous in self._saved_registry.items():
            if previous is None:
                host_nodes.NODE_CLASS_MAPPINGS.pop(name, None)
            else:
                host_nodes.NODE_CLASS_MAPPINGS[name] = previous

    def expand(self, prompt, start_id, end_id, output_ids, num_iterations, start_index=0):
        """Runs validate_loops plus the opening node exactly like the executor does."""
        pairs = validate_loops(prompt, set(output_ids), set(prompt), {start_id}, {end_id})
        self.assertEqual(pairs, {start_id: end_id})

        dynprompt = DynamicPrompt(prompt)
        execution_list = ExecutionList(dynprompt, NullCache())
        # The scheduler stages the node it is about to run; inhibit_nodes relies on it.
        execution_list.staged_node_id = start_id
        GraphBuilder.set_default_prefix(start_id, 0, 0)

        clone = NODE_MAPPINGS[START_NAME].PREPARE_CLASS_CLONE({
            "hidden_inputs": {
                host_io.Hidden.dynprompt: dynprompt,
                host_io.Hidden.execution_list: execution_list,
                host_io.Hidden.unique_id: start_id,
            }
        })
        result = clone.execute([num_iterations], [start_index])
        self.assertIsNotNone(result.expand, "the opening node must return the expanded graph")
        return pairs, dynprompt, execution_list, result

    @staticmethod
    def nodes_of_class(expanded, class_type):
        return {
            node_id: info
            for node_id, info in expanded.items()
            if info["class_type"] == class_type
        }

    def prompt_with_body(self, num_iterations, start_index, accumulate):
        return {
            "1": {"class_type": START_NAME,
                  "inputs": {"num_iterations": num_iterations, "start_index": start_index}},
            "2": {"class_type": BODY_LOADER, "inputs": {"directory_path": "/tmp", "index": ["1", 0]}},
            "3": {"class_type": BODY_STEP,
                  "inputs": {"prompt": ["2", 0], "is_first": ["1", 1], "is_last": ["1", 2]}},
            "4": {"class_type": END_NAME, "inputs": {"output_value": ["3", 0], "accumulate": accumulate}},
            "5": {"class_type": FINAL_OUTPUT, "inputs": {"images": ["4", 0]}},
        }

    def test_body_is_copied_once_per_iteration_with_the_requested_index(self):
        prompt = self.prompt_with_body(3, 5, True)
        _, _, _, result = self.expand(prompt, "1", "4", {"5"}, 3, 5)
        expanded = result.expand

        iterations = self.nodes_of_class(expanded, "LoopIteration")
        self.assertEqual(len(iterations), 3)
        self.assertEqual(
            sorted(info["inputs"]["iteration_index"] for info in iterations.values()),
            [5, 6, 7],
            "index values must follow start_index and increase by one per iteration",
        )

        loaders = self.nodes_of_class(expanded, BODY_LOADER)
        self.assertEqual(len(loaders), 3, "the body must be duplicated once per iteration")
        for info in loaders.values():
            source_id, socket = info["inputs"]["index"]
            self.assertIn(source_id, iterations)
            self.assertEqual(socket, 0)
            self.assertEqual(iterations[source_id]["class_type"], "LoopIteration")

    def test_iterations_depend_on_the_previous_iteration_output(self):
        # This dependency chain is what forces one generation after another
        # instead of a batch pass over all prompts.
        prompt = self.prompt_with_body(3, 0, True)
        _, _, _, result = self.expand(prompt, "1", "4", {"5"}, 3, 0)
        expanded = result.expand

        steps = self.nodes_of_class(expanded, BODY_STEP)
        iterations = self.nodes_of_class(expanded, "LoopIteration")
        dependent = [info for info in iterations.values() if "dependency0" in info["inputs"]]
        self.assertEqual(len(dependent), 2, "only the first iteration has no predecessor")
        step_ids = set(steps)
        for info in dependent:
            self.assertIn(info["inputs"]["dependency0"][0], step_ids)

    def test_first_and_last_flags_mark_the_boundary_iterations(self):
        prompt = self.prompt_with_body(3, 0, True)
        _, _, _, result = self.expand(prompt, "1", "4", {"5"}, 3, 0)
        flags = sorted(
            (info["inputs"]["iteration_index"], info["inputs"]["is_first"], info["inputs"]["is_last"])
            for info in self.nodes_of_class(result.expand, "LoopIteration").values()
        )
        self.assertEqual(flags, [(0, True, False), (1, False, False), (2, False, True)])

    def test_body_copies_keep_the_submitted_node_ids_for_the_ui(self):
        prompt = self.prompt_with_body(2, 0, True)
        _, _, _, result = self.expand(prompt, "1", "4", {"5"}, 2, 0)
        for original_id in ("2", "3"):
            displays = {info.get("override_display_id")
                        for info in self.nodes_of_class(result.expand, BODY_LOADER if original_id == "2" else BODY_STEP).values()}
            self.assertEqual(displays, {original_id})

    def test_accumulate_returns_every_iteration_result(self):
        prompt = self.prompt_with_body(3, 0, True)
        _, _, _, result = self.expand(prompt, "1", "4", {"5"}, 3, 0)
        results = self.nodes_of_class(result.expand, "LoopResult")
        self.assertEqual(len(results), 1)
        output_keys = sorted(key for key in next(iter(results.values()))["inputs"] if key.startswith("output"))
        self.assertEqual(output_keys, ["output0", "output1", "output2"])

    def test_without_accumulate_only_the_last_iteration_result_is_returned(self):
        prompt = self.prompt_with_body(3, 0, False)
        _, _, _, result = self.expand(prompt, "1", "4", {"5"}, 3, 0)
        results = self.nodes_of_class(result.expand, "LoopResult")
        output_keys = sorted(key for key in next(iter(results.values()))["inputs"] if key.startswith("output"))
        self.assertEqual(output_keys, ["output0"])

    def test_closing_node_is_blocked_and_detached_from_the_body(self):
        prompt = self.prompt_with_body(2, 0, True)
        _, dynprompt, execution_list, _ = self.expand(prompt, "1", "4", {"5"}, 2, 0)
        self.assertEqual(
            dynprompt.get_node("4"),
            {"class_type": END_NAME, "inputs": {"accumulate": True}},
            "the closing node must not keep links into the inhibited body",
        )
        self.assertEqual(execution_list.externalBlocks, 1)
        self.assertEqual(execution_list.get_external_block_result("4"), None)

    def test_zero_iterations_expand_to_a_single_result_node(self):
        prompt = self.prompt_with_body(0, 0, True)
        _, dynprompt, _, result = self.expand(prompt, "1", "4", {"5"}, 0, 0)
        self.assertEqual({info["class_type"] for info in result.expand.values()}, {"LoopResult"})
        self.assertEqual(result.result, (None, False, True))
        self.assertEqual(dynprompt.get_node("4"), {"class_type": END_NAME, "inputs": {"accumulate": True}})


if __name__ == "__main__":
    unittest.main(verbosity=2)
