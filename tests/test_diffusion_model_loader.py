"""Interface and behavior tests for DiffusionModelLoader (Issue #18).

Run from the repository root:

    /mnt/ai/ComfyUI/.venv/bin/python -m unittest discover -s tests -t . -v

The node method is executed with the host path resolver and the host model loader
replaced by mocks. No model files, GPU or network access are used.
"""

from __future__ import annotations

import sys
import unittest
from unittest import mock

from .comfy_bootstrap import load_registry

NODE_MAPPINGS, DISPLAY_MAPPINGS = load_registry()

NODE_NAME = "DiffusionModelLoader"
MODEL_NAME = "qwen/example.safetensors"
RESOLVED_PATH = "/tmp/stalkervr_unittest/models/diffusion_models/example.safetensors"


def node_module():
    """Module object that defines the node class under test."""
    return sys.modules[NODE_MAPPINGS[NODE_NAME].__module__]


def host_folder_paths():
    """Host folder_paths module as seen by the node module."""
    return node_module().folder_paths


class DiffusionModelLoaderInterfaceTest(unittest.TestCase):
    """Registration and ComfyUI socket contract."""

    def test_node_is_registered_with_a_display_name(self):
        self.assertIn(NODE_NAME, NODE_MAPPINGS)
        self.assertIn(NODE_NAME, DISPLAY_MAPPINGS)

    def test_model_and_name_outputs_are_declared(self):
        node_class = NODE_MAPPINGS[NODE_NAME]
        self.assertEqual(node_class.RETURN_TYPES, ("MODEL", "STRING"))
        self.assertEqual(node_class.RETURN_NAMES, ("model", "model_name"))

    def test_host_widget_names_are_reused(self):
        required = NODE_MAPPINGS[NODE_NAME].INPUT_TYPES()["required"]
        self.assertIn("unet_name", required)
        self.assertIn("weight_dtype", required)

    def test_weight_dtype_offers_the_host_options(self):
        choices = NODE_MAPPINGS[NODE_NAME].INPUT_TYPES()["required"]["weight_dtype"][0]
        self.assertEqual(choices, ["default", "fp8_e4m3fn", "fp8_e4m3fn_fast", "fp8_e5m2"])

    def test_model_list_comes_from_the_diffusion_models_folder(self):
        choices = NODE_MAPPINGS[NODE_NAME].INPUT_TYPES()["required"]["unet_name"][0]
        expected = host_folder_paths().get_filename_list("diffusion_models")
        self.assertEqual(list(choices), list(expected))


@unittest.skipUnless(
    hasattr(host_folder_paths(), "get_full_path_or_raise"),
    "host folder_paths.get_full_path_or_raise is unavailable in this run",
)
class DiffusionModelLoaderBehaviorTest(unittest.TestCase):
    """The node method runs against mocked host APIs."""

    def call(self, model_name=MODEL_NAME, **overrides):
        resolver = mock.Mock(return_value=RESOLVED_PATH)
        loader = mock.Mock(return_value=object())
        with mock.patch.object(node_module().folder_paths, "get_full_path_or_raise", resolver), \
             mock.patch.object(node_module().comfy.sd, "load_diffusion_model", loader, create=True):
            result = NODE_MAPPINGS[NODE_NAME]().load_model(model_name, **overrides)
        return result, resolver, loader

    def test_host_path_resolver_is_used(self):
        (_, _), resolver, loader = self.call()
        resolver.assert_called_once_with("diffusion_models", MODEL_NAME)
        self.assertEqual(loader.call_args.args[0], RESOLVED_PATH)

    def test_name_output_is_the_file_name_without_the_folder_part(self):
        (model, name), _resolver, loader = self.call()
        self.assertEqual(name, "example.safetensors")
        self.assertIs(model, loader.return_value)

    def test_host_resolver_still_receives_the_folder_qualified_name(self):
        (model, name), resolver, _loader = self.call(model_name="flux2/nested/deep/z_image_turbo_bf16.safetensors")
        resolver.assert_called_once_with("diffusion_models", "flux2/nested/deep/z_image_turbo_bf16.safetensors")
        self.assertEqual(name, "z_image_turbo_bf16.safetensors")

    def test_top_level_model_name_is_returned_unchanged(self):
        (model, name), _resolver, _loader = self.call(model_name="z_image_turbo_bf16.safetensors")
        self.assertEqual(name, "z_image_turbo_bf16.safetensors")

    def test_default_dtype_adds_no_model_options(self):
        (_, _), _resolver, loader = self.call()
        self.assertEqual(loader.call_args.kwargs["model_options"], {})

    def test_fp8_dtypes_are_passed_to_the_host_loader(self):
        import torch

        expected = {
            "fp8_e4m3fn": torch.float8_e4m3fn,
            "fp8_e4m3fn_fast": torch.float8_e4m3fn,
            "fp8_e5m2": torch.float8_e5m2,
        }
        for weight_dtype, dtype in expected.items():
            with self.subTest(weight_dtype=weight_dtype):
                (_, _), _resolver, loader = self.call(weight_dtype=weight_dtype)
                options = loader.call_args.kwargs["model_options"]
                self.assertEqual(options["dtype"], dtype)
                if weight_dtype == "fp8_e4m3fn_fast":
                    self.assertTrue(options["fp8_optimizations"])

    def test_missing_model_file_raises_instead_of_returning_an_empty_output(self):
        loader = mock.Mock(return_value=object())
        with mock.patch.object(node_module().comfy.sd, "load_diffusion_model", loader, create=True):
            with self.assertRaises(FileNotFoundError):
                NODE_MAPPINGS[NODE_NAME]().load_model("definitely_not_installed_model.safetensors")
        loader.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
