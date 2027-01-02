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
PER_ITERATION_OUTPUT = "LoopTestIterationOutput"
SHARED_SOURCE = "LoopTestSharedSource"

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
            PER_ITERATION_OUTPUT: _dummy_node(PER_ITERATION_OUTPUT),
            SHARED_SOURCE: _dummy_node(SHARED_SOURCE),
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

    def prompt_with_iteration_output(self, num_iterations):
        """Preview/save style node placed inside the body and wired to termination0."""
        return {
            "1": {"class_type": START_NAME,
                  "inputs": {"num_iterations": num_iterations, "start_index": 0}},
            "2": {"class_type": BODY_LOADER, "inputs": {"directory_path": "/tmp", "index": ["1", 0]}},
            "3": {"class_type": BODY_STEP, "inputs": {"prompt": ["2", 0]}},
            "6": {"class_type": PER_ITERATION_OUTPUT, "inputs": {"images": ["3", 0]}},
            "4": {"class_type": END_NAME,
                  "inputs": {"output_value": ["2", 0], "accumulate": False, "termination0": ["6", 0]}},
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

    def test_output_node_inside_the_body_is_copied_for_every_iteration(self):
        # This placement is what makes every generation visible and saved while
        # the loop is still running, instead of all at once after the last pass.
        prompt = self.prompt_with_iteration_output(3)
        _, _, _, result = self.expand(prompt, "1", "4", {"6"}, 3, 0)
        self.assertIn("6", prompt["1"]["_loop_body"],
                      "an output node reachable from the opening node must belong to the body")

        copies = self.nodes_of_class(result.expand, PER_ITERATION_OUTPUT)
        self.assertEqual(len(copies), 3, "the output node must run once per iteration")
        steps = set(self.nodes_of_class(result.expand, BODY_STEP))
        for info in copies.values():
            self.assertIn(info["inputs"]["images"][0], steps,
                          "every copy must consume the result of its own iteration")

    def test_terminations_make_the_next_iteration_wait_for_the_output_node(self):
        prompt = self.prompt_with_iteration_output(3)
        _, _, _, result = self.expand(prompt, "1", "4", {"6"}, 3, 0)
        expanded = result.expand
        copies = set(self.nodes_of_class(expanded, PER_ITERATION_OUTPUT))
        iterations = self.nodes_of_class(expanded, "LoopIteration")
        progress = self.nodes_of_class(expanded, "LoopProgress")
        self.assertEqual(len(progress), 3)

        for info in progress.values():
            dependencies = {value[0] for key, value in info["inputs"].items()
                            if key.startswith("dependency")}
            self.assertTrue(copies & dependencies,
                            "every iteration must finish its output node before the next pass starts")

        dependent = [info for info in iterations.values() if "dependency0" in info["inputs"]]
        self.assertEqual(len(dependent), 2, "only the first iteration has no predecessor")
        for info in dependent:
            dependencies = {value[0] for key, value in info["inputs"].items()
                            if key.startswith("dependency")}
            self.assertTrue(copies & dependencies)

    def test_termination_links_are_removed_from_the_closing_node(self):
        prompt = self.prompt_with_iteration_output(2)
        _, dynprompt, _, _ = self.expand(prompt, "1", "4", {"6"}, 2, 0)
        self.assertEqual(
            dynprompt.get_node("4"),
            {"class_type": END_NAME, "inputs": {"accumulate": False}},
            "output_value, next_iteration_value and termination links must be detached from the closer",
        )

    def test_output_node_after_the_closing_node_is_not_duplicated(self):
        # Kept as a regression test for the reported symptom: a save node placed
        # after the closing node is not duplicated, so nothing is written until
        # every iteration has finished.
        prompt = self.prompt_with_body(3, 0, True)
        _, _, _, result = self.expand(prompt, "1", "4", {"5"}, 3, 0)
        self.assertNotIn("5", prompt["1"]["_loop_body"])
        self.assertEqual(self.nodes_of_class(result.expand, FINAL_OUTPUT), {})

    def test_source_outside_the_body_is_shared_by_all_iterations(self):
        prompt = self.prompt_with_iteration_output(3)
        prompt["7"] = {"class_type": SHARED_SOURCE, "inputs": {"ckpt_name": "model.safetensors"}}
        prompt["3"]["inputs"]["model"] = ["7", 0]
        _, _, _, result = self.expand(prompt, "1", "4", {"6"}, 3, 0)
        self.assertNotIn("7", prompt["1"]["_loop_body"],
                         "a node that does not depend on the loop is not part of the body")
        self.assertEqual(self.nodes_of_class(result.expand, SHARED_SOURCE), {},
                         "a node outside the body must not be duplicated per iteration")
        for info in self.nodes_of_class(result.expand, BODY_STEP).values():
            self.assertEqual(info["inputs"]["model"], ["7", 0],
                             "every iteration must read the single shared source result")


if __name__ == "__main__":
    unittest.main(verbosity=2)
