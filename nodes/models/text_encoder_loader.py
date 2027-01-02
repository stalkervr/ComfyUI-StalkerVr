import os

import torch

import comfy.sd
import folder_paths

from ...common.constants import CATEGORY_PREFIX


class TextEncoderLoader:
    """
    Loads a text encoder (CLIP) from the ComfyUI text_encoders folder.

    Mirrors the host "Load CLIP" (CLIPLoader) node and adds a second output with
    the file name of the loaded encoder (folder part removed), so the same name
    can be reused by path, metadata and watermark nodes downstream.
    """

    DEVICES = ["default", "cpu"]

    @classmethod
    def encoder_types(cls):
        """Encoder types supported by the installed host, taken from its own enum."""
        return [member.name.lower() for member in comfy.sd.CLIPType]

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "clip_name": (folder_paths.get_filename_list("text_encoders"),),
                "type": (cls.encoder_types(), {"default": "stable_diffusion"}),
                "device": (list(cls.DEVICES), {"advanced": True}),
            }
        }

    RETURN_TYPES = ("CLIP", "STRING")
    RETURN_NAMES = ("clip", "clip_name")
    FUNCTION = "load_encoder"
    CATEGORY = f"{CATEGORY_PREFIX}/Loaders"
    DESCRIPTION = """
    Loads a text encoder from models/text_encoders exactly like the standard
    Load CLIP node and additionally outputs the file name of the loaded encoder
    without its folder part.
    """

    def load_encoder(self, clip_name, type="stable_diffusion", device="default"):
        clip_type = getattr(comfy.sd.CLIPType, type.upper(), comfy.sd.CLIPType.STABLE_DIFFUSION)

        model_options = {}
        if device == "cpu":
            model_options["load_device"] = model_options["offload_device"] = torch.device("cpu")

        clip_path = folder_paths.get_full_path_or_raise("text_encoders", clip_name)
        clip = comfy.sd.load_clip(
            ckpt_paths=[clip_path],
            embedding_directory=folder_paths.get_folder_paths("embeddings"),
            clip_type=clip_type,
            model_options=model_options,
        )
        return (clip, os.path.basename(clip_name))
