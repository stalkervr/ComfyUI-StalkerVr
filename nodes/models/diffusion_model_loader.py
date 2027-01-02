import os

import torch

import comfy.sd
import folder_paths

from ...common.constants import CATEGORY_PREFIX


class DiffusionModelLoader:
    """
    Loads a diffusion model from the ComfyUI diffusion_models folder.

    Mirrors the host "Load Diffusion Model" (UNETLoader) node and adds a second
    output with the file name of the loaded model (folder part removed), so the
    same name can be reused by path, metadata and watermark nodes downstream.
    """

    WEIGHT_DTYPES = ["default", "fp8_e4m3fn", "fp8_e4m3fn_fast", "fp8_e5m2"]

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "unet_name": (folder_paths.get_filename_list("diffusion_models"),),
                "weight_dtype": (list(cls.WEIGHT_DTYPES), {"advanced": True}),
            }
        }

    RETURN_TYPES = ("MODEL", "STRING")
    RETURN_NAMES = ("model", "model_name")
    FUNCTION = "load_model"
    CATEGORY = f"{CATEGORY_PREFIX}/Loaders"
    DESCRIPTION = """
    Loads a diffusion model from models/diffusion_models exactly like the
    standard Load Diffusion Model node and additionally outputs the file name
    of the loaded model without its folder part.
    """

    def load_model(self, unet_name, weight_dtype="default"):
        model_options = {}
        if weight_dtype == "fp8_e4m3fn":
            model_options["dtype"] = torch.float8_e4m3fn
        elif weight_dtype == "fp8_e4m3fn_fast":
            model_options["dtype"] = torch.float8_e4m3fn
            model_options["fp8_optimizations"] = True
        elif weight_dtype == "fp8_e5m2":
            model_options["dtype"] = torch.float8_e5m2

        unet_path = folder_paths.get_full_path_or_raise("diffusion_models", unet_name)
        model = comfy.sd.load_diffusion_model(unet_path, model_options=model_options)
        return (model, os.path.basename(unet_name))
