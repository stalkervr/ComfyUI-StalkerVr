# Contract tests

Static checks for the ComfyUI node interface of every node registered by this pack.
Node functions are never executed: no GPU, models or network access are required.

## Run

From the repository root:

```bash
/mnt/ai/ComfyUI/.venv/bin/python -m unittest discover -s tests -t . -v
```

Single test case:

```bash
/mnt/ai/ComfyUI/.venv/bin/python -m unittest tests.test_node_contract.RegistryTableTest -v
```

The suite runs on the project interpreter only. `pytest` is not used and must not be
installed for these checks.

## What is checked

- `NODE_CLASS_MAPPINGS` and `NODE_DISPLAY_NAME_MAPPINGS` contain the same keys.
- Registered values are classes.
- Every node declares a non-empty `FUNCTION`.
- The method named in `FUNCTION` exists and is callable.
- Every node declares a callable `INPUT_TYPES`.
- `INPUT_TYPES()` returns valid `required`/`optional`/`hidden` sections.
- `RETURN_TYPES` and `RETURN_NAMES` have equal length when both are present.
- Every node declares a non-empty `CATEGORY` starting with `CATEGORY_PREFIX`.
- Every node class defined in an imported `nodes/` module is present in the registry.

## ComfyUI API fidelity

`tests/comfy_bootstrap.py` loads the pack the same way the ComfyUI loader does
(`importlib` spec plus relative imports) and prefers real host modules. If a host
module cannot be imported in the current environment, a minimal in-memory stub is
installed instead and the run prints the affected modules:

```text
Host APIs replaced by stubs in this run:
  - comfy.sd (RuntimeError: No CUDA GPUs are available)
```

A run that reports stubbed modules verifies node interface metadata only, not host
integration. `nodes/llm/llama_cpp_worker.py` is a subprocess entry point and is not
imported by the package, so it is out of scope for these checks.

## Known limitations

- Input widget semantics, execution order and `IS_CHANGED` behaviour are not verified.
- JavaScript socket/widget names in `web/` are not verified here.
- No CI configuration is added in scope of this task.
