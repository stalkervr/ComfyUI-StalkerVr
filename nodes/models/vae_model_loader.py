import comfy.sd
import comfy.utils
import folder_paths

from ...common.constants import CATEGORY_PREFIX


class VAEModelLoader:
    """
    Loads a VAE from the ComfyUI vae folder.

    Mirrors the host "Load VAE" (VAELoader) node for regular VAE files and adds a
    second output with the name of the loaded VAE file, so the same name can be
    reused by path, metadata and watermark nodes downstream.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "vae_name": (folder_paths.get_filename_list("vae"),),
            }
        }

    RETURN_TYPES = ("VAE", "STRING")
    RETURN_NAMES = ("vae", "vae_name")
    FUNCTION = "load_vae"
    CATEGORY = f"{CATEGORY_PREFIX}/Loaders"
    DESCRIPTION = """
    Loads a VAE from models/vae exactly like the standard Load VAE node and
    additionally outputs the name of the loaded VAE file.
    """

    def load_vae(self, vae_name):
        vae_path = folder_paths.get_full_path_or_raise("vae", vae_name)
        sd, metadata = comfy.utils.load_torch_file(vae_path, return_metadata=True)
        vae = comfy.sd.VAE(sd=sd, metadata=metadata)
        vae.throw_exception_if_invalid()
        return (vae, vae_name)
