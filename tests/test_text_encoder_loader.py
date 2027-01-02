"""Interface and behavior tests for TextEncoderLoader (Issue #19).

Run from the repository root:

    /mnt/ai/ComfyUI/.venv/bin/python -m unittest discover -s tests -t . -v

The node method is executed with the host path resolver and the host CLIP loader
replaced by mocks. No model files, GPU or network access are used.
"""

from __future__ import annotations

import sys
import unittest
from unittest import mock

from .comfy_bootstrap import load_registry

NODE_MAPPINGS, DISPLAY_MAPPINGS = load_registry()

NODE_NAME = "TextEncoderLoader"
ENCODER_NAME = "wan/umT5_wan_v1.1_12B.safetensors"
RESOLVED_PATH = "/tmp/stalkervr_unittest/models/text_encoders/umT5.safetensors"


def node_module():
    """Module object that defines the node class under test."""
    return sys.modules[NODE_MAPPINGS[NODE_NAME].__module__]


def host_folder_paths():
    """Host folder_paths module as seen by the node module."""
    return node_module().folder_paths


def host_clip_type():
    """Host encoder type enum, or None when it is unavailable in this run."""
    return getattr(node_module().comfy.sd, "CLIPType", None)


class TextEncoderLoaderInterfaceTest(unittest.TestCase):
    """Registration and ComfyUI socket contract."""

    def test_node_is_registered_with_a_display_name(self):
        self.assertIn(NODE_NAME, NODE_MAPPINGS)
        self.assertIn(NODE_NAME, DISPLAY_MAPPINGS)

    def test_clip_and_name_outputs_are_declared(self):
        node_class = NODE_MAPPINGS[NODE_NAME]
        self.assertEqual(node_class.RETURN_TYPES, ("CLIP", "STRING"))
        self.assertEqual(node_class.RETURN_NAMES, ("clip", "clip_name"))

    def test_host_widget_names_are_reused(self):
        required = NODE_MAPPINGS[NODE_NAME].INPUT_TYPES()["required"]
        for widget in ("clip_name", "type", "device"):
            self.assertIn(widget, required)

    def test_encoder_list_comes_from_the_text_encoders_folder(self):
        choices = NODE_MAPPINGS[NODE_NAME].INPUT_TYPES()["required"]["clip_name"][0]
        expected = host_folder_paths().get_filename_list("text_encoders")
        self.assertEqual(list(choices), list(expected))

    def test_device_offers_the_host_options(self):
        choices = NODE_MAPPINGS[NODE_NAME].INPUT_TYPES()["required"]["device"][0]
        self.assertEqual(choices, ["default", "cpu"])

    @unittest.skipUnless(host_clip_type() is not None, "host comfy.sd.CLIPType is unavailable in this run")
    def test_encoder_types_follow_the_host_enum(self):
        choices = NODE_MAPPINGS[NODE_NAME].INPUT_TYPES()["required"]["type"][0]
        expected = [member.name.lower() for member in host_clip_type()]
        self.assertEqual(choices, expected)
        self.assertIn("stable_diffusion", choices)


@unittest.skipUnless(
    host_clip_type() is not None and hasattr(host_folder_paths(), "get_full_path_or_raise"),
    "host text encoder APIs are unavailable in this run",
)
class TextEncoderLoaderBehaviorTest(unittest.TestCase):
    """The node method runs against mocked host APIs."""

    def call(self, encoder_name=ENCODER_NAME, **overrides):
        resolver = mock.Mock(return_value=RESOLVED_PATH)
        loader = mock.Mock(return_value=object())
        with mock.patch.object(node_module().folder_paths, "get_full_path_or_raise", resolver), \
             mock.patch.object(node_module().comfy.sd, "load_clip", loader, create=True):
            result = NODE_MAPPINGS[NODE_NAME]().load_encoder(encoder_name, **overrides)
        return result, resolver, loader

    def test_host_path_resolver_is_used_for_the_text_encoders_folder(self):
        (_, _), resolver, loader = self.call()
        resolver.assert_called_once_with("text_encoders", ENCODER_NAME)
        self.assertEqual(loader.call_args.kwargs["ckpt_paths"], [RESOLVED_PATH])

    def test_embedding_directory_comes_from_the_host(self):
        (_, _), _resolver, loader = self.call()
        expected = host_folder_paths().get_folder_paths("embeddings")
        self.assertEqual(loader.call_args.kwargs["embedding_directory"], expected)

    def test_name_output_is_the_file_name_without_the_folder_part(self):
        (clip, name), _resolver, loader = self.call()
        self.assertEqual(name, "umT5_wan_v1.1_12B.safetensors")
        self.assertIs(clip, loader.return_value)

    def test_host_resolver_still_receives_the_folder_qualified_name(self):
        encoder_name = "qwen/nested/qwen_3_4b.safetensors"
        (clip, name), resolver, _loader = self.call(encoder_name=encoder_name)
        resolver.assert_called_once_with("text_encoders", encoder_name)
        self.assertEqual(name, "qwen_3_4b.safetensors")

    def test_top_level_encoder_name_is_returned_unchanged(self):
        (clip, name), _resolver, _loader = self.call(encoder_name="qwen_3_4b.safetensors")
        self.assertEqual(name, "qwen_3_4b.safetensors")

    def test_encoder_type_is_mapped_to_the_host_enum(self):
        clip_type = host_clip_type()
        for type_name in ("stable_diffusion", "wan", "qwen_image"):
            with self.subTest(type=type_name):
                (_, _), _resolver, loader = self.call(type=type_name)
                self.assertEqual(loader.call_args.kwargs["clip_type"], getattr(clip_type, type_name.upper()))

    def test_unknown_encoder_type_falls_back_like_the_host(self):
        (_, _), _resolver, loader = self.call(type="not_a_host_encoder_type")
        self.assertEqual(loader.call_args.kwargs["clip_type"], host_clip_type().STABLE_DIFFUSION)

    def test_cpu_device_sets_load_and_offload_devices(self):
        import torch

        (_, _), _resolver, loader = self.call(device="cpu")
        options = loader.call_args.kwargs["model_options"]
        self.assertEqual(options["load_device"], torch.device("cpu"))
        self.assertEqual(options["offload_device"], torch.device("cpu"))

    def test_default_device_adds_no_model_options(self):
        (_, _), _resolver, loader = self.call()
        self.assertEqual(loader.call_args.kwargs["model_options"], {})

    def test_missing_encoder_file_raises_instead_of_returning_an_empty_output(self):
        loader = mock.Mock(return_value=object())
        with mock.patch.object(node_module().comfy.sd, "load_clip", loader, create=True):
            with self.assertRaises(FileNotFoundError):
                NODE_MAPPINGS[NODE_NAME]().load_encoder("definitely_not_installed_encoder.safetensors")
        loader.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
