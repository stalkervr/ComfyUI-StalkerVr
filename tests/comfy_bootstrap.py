"""Import the node package outside a running ComfyUI process.

ComfyUI loads this project the same way (importlib spec + relative imports), so
the node classes can be imported without the server. Real host modules are used
whenever they are importable. Minimal in-memory stubs are installed only for host
modules that fail to import in the current environment, and every stub is recorded
in STUBBED_MODULES so reports never claim full host fidelity.
"""

from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_NAME = "stalkervr_nodes_under_test"

# Recorded for honest reporting: which host APIs were stubbed instead of real.
STUBBED_MODULES: list[str] = []

# Host modules imported at module level by node implementations.
REQUIRED_HOST_MODULES = ("folder_paths", "comfy.utils", "comfy.sd", "comfy.model_management")


def find_comfyui_root() -> Path | None:
    """Locate the ComfyUI installation for this custom node pack."""
    candidates: list[Path] = []
    env_root = os.environ.get("COMFYUI_ROOT")
    if env_root:
        candidates.append(Path(env_root))
    # This pack lives in <ComfyUI>/custom_nodes/ComfyUI-StalkerVr.
    candidates.append(REPO_ROOT.parent.parent)
    candidates.append(REPO_ROOT.parent)
    for candidate in candidates:
        if _looks_like_comfyui(candidate):
            return candidate.resolve()
    return None


def _looks_like_comfyui(path: Path) -> bool:
    return (path / "folder_paths.py").is_file() and (path / "nodes.py").is_file()


def _stub_folder_paths(comfy_root: Path | None) -> ModuleType:
    """Provide the folder_paths subset used at import and INPUT_TYPES time."""
    models_dir = (comfy_root / "models") if comfy_root else Path(tempfile.gettempdir()) / "stalkervr_stub_models"
    input_dir = (comfy_root / "input") if comfy_root and (comfy_root / "input").is_dir() else Path(
        tempfile.gettempdir()
    )

    module = ModuleType("folder_paths")
    module.models_dir = str(models_dir)
    module.folder_names_and_paths = {}

    def add_model_folder_path(folder_name, folder_paths_):
        module.folder_names_and_paths.setdefault(folder_name, (list(folder_paths_), set()))

    def get_filename_list(folder_name):
        return []

    def get_full_path(folder_name, file_name, folder_layout=0):
        return None

    def get_input_directory():
        return str(input_dir)

    def get_output_directory():
        return str(models_dir.parent / "output") if comfy_root else str(input_dir)

    def get_temp_directory():
        return str(tempfile.gettempdir())

    def get_user_directory():
        return str(tempfile.gettempdir())

    def exists_annotated_filepath(image_path):
        return False

    def get_annotated_filepath(image_path):
        return str(input_dir / image_path)

    module.add_model_folder_path = add_model_folder_path
    module.get_filename_list = get_filename_list
    module.get_full_path = get_full_path
    module.get_input_directory = get_input_directory
    module.get_output_directory = get_output_directory
    module.get_temp_directory = get_temp_directory
    module.get_user_directory = get_user_directory
    module.exists_annotated_filepath = exists_annotated_filepath
    module.get_annotated_filepath = get_annotated_filepath
    return module


def _stub_comfy() -> list[ModuleType]:
    """Provide comfy.* placeholders for symbols used only inside node methods."""
    comfy = ModuleType("comfy")
    comfy.__path__ = []

    utils = ModuleType("comfy.utils")

    def _unavailable(name):
        def _raise(*args, **kwargs):
            raise NotImplementedError(f"comfy.{name} is unavailable in contract tests")

        return _raise

    utils.load_torch_file = _unavailable("utils.load_torch_file")
    utils.torch_load = _unavailable("utils.torch_load")
    utils.resolve_filenames = _unavailable("utils.resolve_filenames")

    sd = ModuleType("comfy.sd")
    sd.set_lora = _unavailable("sd.set_lora")
    sd.load_lora = _unavailable("sd.load_lora")

    model_management = ModuleType("comfy.model_management")
    model_management.get_all_torch_models = _unavailable("model_management.get_all_torch_models")

    comfy.utils = utils
    comfy.sd = sd
    comfy.model_management = model_management
    return [comfy, utils, sd, model_management]


def ensure_host_modules(comfy_root: Path | None) -> list[str]:
    """Import real host modules, stubbing only the ones that fail here."""
    for name in REQUIRED_HOST_MODULES:
        try:
            __import__(name)
        except Exception as exc:  # reported via STUBBED_MODULES, never silent
            STUBBED_MODULES.append(f"{name} ({type(exc).__name__}: {exc})")

    if any(entry.startswith("folder_paths") for entry in STUBBED_MODULES):
        sys.modules["folder_paths"] = _stub_folder_paths(comfy_root)
    if any(entry.startswith("comfy.") for entry in STUBBED_MODULES):
        for module in _stub_comfy():
            sys.modules[module.__name__] = module
    return STUBBED_MODULES


def load_node_package(force: bool = False) -> ModuleType:
    """Load the ComfyUI-StalkerVr package exactly like the ComfyUI loader does."""
    if PACKAGE_NAME in sys.modules and not force:
        return sys.modules[PACKAGE_NAME]

    comfy_root = find_comfyui_root()
    if comfy_root and str(comfy_root) not in sys.path:
        sys.path.insert(0, str(comfy_root))
    ensure_host_modules(comfy_root)

    init_file = REPO_ROOT / "__init__.py"
    spec = importlib.util.spec_from_file_location(
        PACKAGE_NAME,
        str(init_file),
        submodule_search_locations=[str(REPO_ROOT)],
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot build a module spec for {init_file}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[PACKAGE_NAME] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(PACKAGE_NAME, None)
        raise
    return module


def load_registry() -> tuple[dict, dict]:
    """Return copies of the two registration mappings."""
    package = load_node_package()
    mappings = getattr(package, "NODE_CLASS_MAPPINGS", None)
    display = getattr(package, "NODE_DISPLAY_NAME_MAPPINGS", None)
    if not isinstance(mappings, dict) or not isinstance(display, dict):
        raise AssertionError("NODE_CLASS_MAPPINGS or NODE_DISPLAY_NAME_MAPPINGS is not a dict")
    return dict(mappings), dict(display)


def category_prefix() -> str:
    """Return CATEGORY_PREFIX as defined by the loaded package itself."""
    load_node_package()
    constants = importlib.import_module(f"{PACKAGE_NAME}.common.constants")
    prefix = getattr(constants, "CATEGORY_PREFIX", None)
    if not isinstance(prefix, str) or not prefix.strip():
        raise AssertionError("CATEGORY_PREFIX is missing from common/constants.py")
    return prefix


def imported_node_modules() -> list[ModuleType]:
    """Return node submodules already imported by __init__.py.

    Standalone scripts such as nodes/llm/llama_cpp_worker.py are not imported by
    the package, so they are intentionally out of scope for contract checks.
    """
    load_node_package()
    prefix = f"{PACKAGE_NAME}.nodes."
    return [
        module
        for name, module in list(sys.modules.items())
        if name.startswith(prefix) and isinstance(module, ModuleType)
    ]
