"""Sequential generation loop for ComfyUI workflows.

Both nodes in this module are loop boundaries. The ComfyUI executor pairs the
node whose schema declares ``loop_boundary="start"`` with the ``loop_boundary="end"``
node that closes it, records the paired body as ``_loop_body`` / ``_loop_end`` on
the opening node and lets that node expand the body into one copy per iteration.
Expansion is delegated to the host loop engine (``comfy_extras/nodes_loop.py``),
so iterations run one after another instead of being processed as a batch.

Host APIs used here were verified against ComfyUI 0.50.0 (AGENTS.md 6.5).
``comfy_extras.nodes_loop`` is imported lazily inside ``execute`` so importing
this package never pulls the ComfyUI web server into memory.
"""

import importlib

from comfy_api.latest import io

from ...common.constants import CATEGORY_PREFIX
from ...common.logger import LogEntry, log

HOST_LOOP_MODULE = "comfy_extras.nodes_loop"

# Socket names read by the host loop expansion helper. Renaming any of them
# silently breaks the pairing between the opening and the closing node.
OUTPUT_VALUE_INPUT = "output_value"
NEXT_ITERATION_INPUT = "next_iteration_value"
TERMINATION_PREFIX = "termination"


def _scalar(value, default=None):
    """Returns a single value for a list-wrapped input.

    Both nodes declare ``is_input_list``, so every input arrives as a list.
    """
    if isinstance(value, list):
        return value[0] if value else default
    return value if value is not None else default


def build_iteration_values(num_iterations, start_index=0):
    """
    Returns the ``index`` value produced for every iteration.

    The values are sequential, and the list length is the number of times the
    loop body runs. Kept as a plain function so the contract is testable without
    running the ComfyUI executor.
    """
    count = _scalar(num_iterations)
    start = _scalar(start_index)

    if count is None or int(count) < 0:
        raise ValueError("num_iterations must be zero or a positive integer")
    if start is None or int(start) < 0:
        raise ValueError("start_index must be zero or a positive integer")

    return [int(start) + position for position in range(int(count))]


def _host_expand_loop():
    """Returns the host loop expansion helper or raises with an actionable message."""
    try:
        module = importlib.import_module(HOST_LOOP_MODULE)
        return module._expand_loop
    except (ImportError, AttributeError) as exc:
        raise RuntimeError(
            "Generation Loop needs the ComfyUI loop engine in "
            f"'{HOST_LOOP_MODULE}' (ComfyUI 0.50.0 or newer). "
            f"The installed ComfyUI does not provide it: {exc}"
        ) from exc


def _send_progress_text(message, node_id, node_class):
    """Shows loop progress in the ComfyUI UI.

    Progress text is only a UI nicety, so a ComfyUI installation without a live
    server instance is reported through the project logger instead of aborting a
    loop that is otherwise able to run.
    """
    try:
        from server import PromptServer
    except ImportError as exc:
        log(LogEntry(node_class=node_class, title="Progress text unavailable",
                     details={"Reason": f"server module not importable: {exc}"}))
        return

    instance = getattr(PromptServer, "instance", None)
    if instance is None:
        log(LogEntry(node_class=node_class, title="Progress text unavailable",
                     details={"Reason": "PromptServer.instance is not initialized"}))
        return

    instance.send_progress_text(message, node_id)


class GenerationLoopStart(io.ComfyNode):
    """
    GenerationLoopStart
    -------------------
    Opens a sequential generation loop. The body between this node and a
    Generation Loop End node is expanded once per iteration and executed
    iteration by iteration, so every iteration is its own generation pass.
    Connect ``index`` to the ``index`` input of Text LoadFromDirectory (List) to
    feed one prompt file per iteration.

    Only the nodes reachable from this node belong to the body. Anything that
    does not depend on the loop (checkpoint loaders, empty latents, blank
    images) runs once and is shared by every iteration, while the prompt
    dependent chain, including preview and save nodes, runs once per iteration.
    """

    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="GenerationLoopStart",
            display_name="Generation Loop Start",
            category=f"{CATEGORY_PREFIX}/Loop",
            description=(
                "Runs the loop body the selected number of times, one iteration after "
                "another. Only nodes reachable from this node are duplicated per "
                "iteration. The index output selects the prompt entry in "
                "Text LoadFromDirectory (List)."
            ),
            loop_boundary="start",
            is_input_list=True,
            inputs=[
                io.Int.Input(
                    "num_iterations",
                    default=4,
                    min=0,
                    step=1,
                    tooltip="Number of times the loop body runs. Each iteration is a separate generation pass.",
                ),
                io.Int.Input(
                    "start_index",
                    default=0,
                    min=0,
                    step=1,
                    tooltip="First value of the index output. Keep 0 to start with the first entry of a text directory.",
                ),
                io.Int.Input(
                    "parent_iteration",
                    optional=True,
                    force_input=True,
                    tooltip="Connect the index output of an outer Generation Loop Start to nest this loop inside it.",
                ),
                io.MatchType.Input(
                    "initial_iteration_value",
                    io.MatchType.Template("carried_value"),
                    optional=True,
                    tooltip="Value exposed to the first iteration through the carried value of an outer loop.",
                ),
                io.Boolean.Input(
                    "cache_iterations",
                    default=False,
                    advanced=True,
                    tooltip="Reuse unchanged iteration results from the previous execution instead of regenerating every iteration.",
                ),
            ],
            outputs=[
                io.Int.Output(
                    "index",
                    tooltip="Iteration counter starting at start_index. Connect it to the index input of Text LoadFromDirectory (List).",
                ),
                io.Boolean.Output("is_first", tooltip="True during the first iteration."),
                io.Boolean.Output("is_last", tooltip="True during the last iteration."),
            ],
            hidden=[io.Hidden.dynprompt, io.Hidden.execution_list, io.Hidden.unique_id],
            enable_expand=True,
        )

    @classmethod
    def execute(cls, num_iterations, start_index=0, parent_iteration=None,
                initial_iteration_value=None, cache_iterations=False):
        """Expands the loop body into one sequential copy per iteration."""
        dynprompt = cls.hidden.dynprompt
        execution_list = cls.hidden.execution_list
        unique_id = cls.hidden.unique_id
        if dynprompt is None or execution_list is None:
            raise RuntimeError(
                "Generation Loop Start requires the ComfyUI dynprompt and "
                "execution_list hidden inputs"
            )

        loop = dynprompt.get_node(unique_id)
        body = set(loop["_loop_body"])
        close_id = loop["_loop_end"]

        values = build_iteration_values(num_iterations, start_index)
        reuse_cache = bool(_scalar(cache_iterations, False))
        expand_loop = _host_expand_loop()
        expanded = expand_loop(
            dynprompt,
            unique_id,
            body,
            close_id,
            values,
            None,
            loop["inputs"].get("initial_iteration_value"),
            reuse_cache,
        )

        # The closing node must not keep links into the inhibited body, otherwise
        # it waits for nodes that are only present as per-iteration copies.
        close = dynprompt.get_node(close_id)
        close_inputs = close["inputs"].copy()
        for name in tuple(close_inputs):
            if name in (OUTPUT_VALUE_INPUT, NEXT_ITERATION_INPUT) or name.startswith(TERMINATION_PREFIX):
                del close_inputs[name]
        execution_list.add_node(close_id)
        execution_list.add_external_block(close_id)
        execution_list.inhibit_nodes(body)
        dynprompt.override_node(close_id, {"class_type": close["class_type"], "inputs": close_inputs})

        log(LogEntry(
            node_class="GenerationLoopStart",
            title="Loop expanded",
            details={"Iterations": len(values), "Start Index": values[0] if values else None,
                     "Body Nodes": len(body), "Close Node": close_id},
        ))
        _send_progress_text(f"Iteration 0 / {len(values)}", unique_id, "GenerationLoopStart")

        # The result values are placeholders: the host expansion rewires every
        # body copy to its own per-iteration node, so none of them is read back.
        return io.NodeOutput(None, False, not values, expand=expanded)

    @classmethod
    def fingerprint_inputs(cls, cache_iterations=False, **kwargs):
        # Matches the host loop nodes: the body has to be expanded again on every
        # execution, otherwise a cached expansion would skip the iterations.
        return float("NaN")


class GenerationLoopEnd(io.ComfyNode):
    """
    GenerationLoopEnd
    -----------------
    Closes a Generation Loop Start. Every branch of the loop body has to reach
    this node, which is what makes the iterations sequential instead of batched.
    Put the per-iteration output nodes (Preview Image, Save Image) inside the
    body and connect their outputs to the ``termination*`` inputs, so every
    iteration is shown and written as soon as that iteration finishes.
    ``output_value`` with ``accumulate`` collects the iterations and releases
    them only after the last iteration, which is the batch-like timing.
    """

    @classmethod
    def define_schema(cls):
        output_type = io.MatchType.Template("output_value")
        carried_type = io.MatchType.Template("carried_value")
        terminations = io.Autogrow.TemplatePrefix(
            io.AnyType.Input(
                TERMINATION_PREFIX,
                tooltip=(
                    "Connect a preview or save output placed inside the loop body so it runs on "
                    "every iteration. Its value is not returned."
                ),
            ),
            prefix=TERMINATION_PREFIX,
            min=0,
            max=50,
        )
        return io.Schema(
            node_id="GenerationLoopEnd",
            display_name="Generation Loop End",
            category=f"{CATEGORY_PREFIX}/Loop",
            description=(
                "Closes the generation loop. Per-iteration preview and save nodes belong "
                "inside the body, wired to termination. Returns the last iteration result, "
                "or every iteration result when accumulate is enabled."
            ),
            loop_boundary="end",
            is_input_list=True,
            inputs=[
                io.MatchType.Input(
                    OUTPUT_VALUE_INPUT,
                    output_type,
                    optional=True,
                    tooltip=(
                        "Body result returned by this node, for example the decoded IMAGE of "
                        "the iteration. It is released after the loop finishes, so per-iteration "
                        "preview and save nodes belong inside the body."
                    ),
                ),
                io.MatchType.Input(
                    NEXT_ITERATION_INPUT,
                    carried_type,
                    optional=True,
                    tooltip="Value passed to the next iteration through the carried value of the loop.",
                ),
                io.Boolean.Input(
                    "accumulate",
                    default=False,
                    tooltip=(
                        "Return output_value from every iteration; otherwise only the last "
                        "iteration is returned. Both are released after the loop finishes."
                    ),
                ),
                io.Autogrow.Input(
                    "terminations",
                    template=terminations,
                    optional=True,
                    tooltip=(
                        "Body outputs that must run on every iteration, for example Preview "
                        "Image or Save Image placed inside the body. Their values are not "
                        "returned, and the next iteration waits for them."
                    ),
                ),
            ],
            outputs=[
                io.MatchType.Output(
                    output_type,
                    id="outputs",
                    is_output_list=True,
                    tooltip=(
                        "The last iteration output_value, or every iteration value when "
                        "accumulate is enabled. Available only after the loop finished."
                    ),
                ),
            ],
            hidden=[io.Hidden.execution_list, io.Hidden.unique_id],
        )

    @classmethod
    def execute(cls, accumulate, **kwargs):
        """Returns the results released by the loop result node of the expansion."""
        # accumulate is handled by the host expansion, which decides whether one
        # or all iteration results are released to this node.
        outputs = cls.hidden.execution_list.get_external_block_result(cls.hidden.unique_id)
        return io.NodeOutput([value for output in outputs for value in output])
