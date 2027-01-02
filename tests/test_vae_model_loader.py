"""Interface and behavior tests for VAEModelLoader (Issue #20).

Run from the repository root:

    /mnt/ai/ComfyUI/.venv/bin/python -m unittest discover -s tests -t . -v

The node method is executed with the host path resolver, the host torch loader and
the host VAE class replaced by mocks. No model files, GPU or network access are used.
"""

from __future__ import annotations

import sys
import unittest
from unittest import mock

from .comfy_bootstrap import load_registry

NODE_MAPPINGS, DISPLAY_MAPPINGS = load_registry()

NODE_NAME = "VAEModelLoader"
VAE_NAME = "flux/ae.safetensors"
RESOLVED_PATH = "/tmp/stalkervr_unittest/models/vae/ae.safetensors"
STATE_DICT = {"decoder.conv_in.weight": None}
METADATA = {"format": "safetensors"}


def node_module():
    """Module object that defines the node class under test."""
    return sys.modules[NODE_MAPPINGS[NODE_NAME].__module__]


def host_folder_paths():
    """Host folder_paths module as seen by the node module."""
    return node_module().folder_paths


class VAEModelLoaderInterfaceTest(unittest.TestCase):
    """Registration and ComfyUI socket contract."""

    def test_node_is_registered_with_a_display_name(self):
        self.assertIn(NODE_NAME, NODE_MAPPINGS)
        self.assertIn(NODE_NAME, DISPLAY_MAPPINGS)

    def test_vae_and_name_outputs_are_declared(self):
        node_class = NODE_MAPPINGS[NODE_NAME]
        self.assertEqual(node_class.RETURN_TYPES, ("VAE", "STRING"))
        self.assertEqual(node_class.RETURN_NAMES, ("vae", "vae_name"))

    def test_host_widget_name_is_reused(self):
        required = NODE_MAPPINGS[NODE_NAME].INPUT_TYPES()["required"]
        self.assertEqual(list(required), ["vae_name"])

    def test_vae_list_comes_from_the_vae_folder(self):
        choices = NODE_MAPPINGS[NODE_NAME].INPUT_TYPES()["required"]["vae_name"][0]
        expected = host_folder_paths().get_filename_list("vae")
        self.assertEqual(list(choices), list(expected))


@unittest.skipUnless(
    hasattr(host_folder_paths(), "get_full_path_or_raise"),
    "host folder_paths.get_full_path_or_raise is unavailable in this run",
)
class VAEModelLoaderBehaviorTest(unittest.TestCase):
    """The node method runs against mocked host APIs."""

    def call(self, vae_name=VAE_NAME):
        resolver = mock.Mock(return_value=RESOLVED_PATH)
        torch_loader = mock.Mock(return_value=(STATE_DICT, METADATA))
        vae_class = mock.Mock(return_value=mock.Mock())
        with mock.patch.object(node_module().folder_paths, "get_full_path_or_raise", resolver):
            with mock.patch.object(node_module().comfy.utils, "load_torch_file", torch_loader):
                with mock.patch.object(node_module().comfy.sd, "VAE", vae_class):
                    result = NODE_MAPPINGS[NODE_NAME]().load_vae(vae_name)
        return result, resolver, torch_loader, vae_class

    def test_host_path_resolver_is_used_for_the_vae_folder(self):
        (_, _), resolver, torch_loader, _vae_class = self.call()
        resolver.assert_called_once_with("vae", VAE_NAME)
        self.assertEqual(torch_loader.call_args.args[0], RESOLVED_PATH)

    def test_state_dict_and_metadata_are_forwarded_to_the_host_vae(self):
        (_, _), _resolver, _torch_loader, vae_class = self.call()
        self.assertEqual(vae_class.call_args.kwargs["sd"], STATE_DICT)
        self.assertEqual(vae_class.call_args.kwargs["metadata"], METADATA)

    def test_loaded_state_dict_requests_metadata(self):
        (_, _), _resolver, torch_loader, _vae_class = self.call()
        self.assertTrue(torch_loader.call_args.kwargs["return_metadata"])

    def test_invalid_vae_error_is_propagated(self):
        self_raises = RuntimeError("ERROR: VAE is invalid: None")
        with mock.patch.object(node_module().folder_paths, "get_full_path_or_raise", mock.Mock(return_value=RESOLVED_PATH)):
            with mock.patch.object(node_module().comfy.utils, "load_torch_file", mock.Mock(return_value=({}, None))):
                broken = mock.Mock()
                broken.throw_exception_if_invalid.side_effect = self_raises
                with mock.patch.object(node_module().comfy.sd, "VAE", mock.Mock(return_value=broken)):
                    with self.assertRaises(RuntimeError) as caught:
                        NODE_MAPPINGS[NODE_NAME]().load_vae(VAE_NAME)
        self.assertIn("VAE is invalid", str(caught.exception))

    def test_name_output_is_the_file_name_without_the_folder_part(self):
        (vae, name), _resolver, _torch_loader, vae_class = self.call()
        self.assertEqual(name, "ae.safetensors")
        self.assertIs(vae, vae_class.return_value)

    def test_host_resolver_still_receives_the_folder_qualified_name(self):
        vae_name = "flux2/nested/deep/ae.safetensors"
        (vae, name), resolver, _torch_loader, _vae_class = self.call(vae_name=vae_name)
        resolver.assert_called_once_with("vae", vae_name)
        self.assertEqual(name, "ae.safetensors")

    def test_top_level_vae_name_is_returned_unchanged(self):
        (vae, name), _resolver, _torch_loader, _vae_class = self.call(vae_name="ae.safetensors")
        self.assertEqual(name, "ae.safetensors")

    def test_missing_vae_file_raises_instead_of_returning_an_empty_output(self):
        torch_loader = mock.Mock(return_value=({}, None))
        with mock.patch.object(node_module().comfy.utils, "load_torch_file", torch_loader):
            with self.assertRaises(FileNotFoundError):
                NODE_MAPPINGS[NODE_NAME]().load_vae("definitely_not_installed_vae.safetensors")
        torch_loader.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
