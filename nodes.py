from .lockpixel import crop_back_image, encode_qwen_lockpixel, pad_image_to_multiple


class LockPixelPadImage:
    CATEGORY = "qwen image edit/lockpixel"
    FUNCTION = "pad"
    RETURN_TYPES = ("IMAGE", "LOCKPIXEL_INFO")
    RETURN_NAMES = ("image", "lockpixel_info")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "multiple": ("INT", {"default": 32, "min": 8, "max": 256, "step": 8}),
                "pad_mode": (["replicate", "reflect", "constant"],),
                "constant_value": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 1.0, "step": 0.01}),
            }
        }

    def pad(self, image, multiple=32, pad_mode="replicate", constant_value=0.0):
        return pad_image_to_multiple(image, multiple, pad_mode, constant_value)


class LockPixelQwenEncode:
    CATEGORY = "qwen image edit/lockpixel"
    FUNCTION = "encode"
    RETURN_TYPES = ("CONDITIONING", "LATENT")
    RETURN_NAMES = ("conditioning", "latent")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "clip": ("CLIP",),
                "vae": ("VAE",),
                "prompt": ("STRING", {"multiline": True, "dynamicPrompts": True}),
            },
            "optional": {
                "image1": ("IMAGE",),
                "image2": ("IMAGE",),
                "image3": ("IMAGE",),
                "latent_image_index": ("INT", {"default": 1, "min": 1, "max": 3, "step": 1}),
                "vl_target_size": ("INT", {"default": 384, "min": 256, "max": 1024, "step": 8}),
                "vl_upscale_method": (["area", "lanczos", "bicubic"],),
                "qwen_2511": ("BOOLEAN", {"default": True}),
            },
        }

    def encode(
        self,
        clip,
        vae,
        prompt,
        image1=None,
        image2=None,
        image3=None,
        latent_image_index=1,
        vl_target_size=384,
        vl_upscale_method="area",
        qwen_2511=True,
    ):
        return encode_qwen_lockpixel(
            clip=clip,
            vae=vae,
            prompt=prompt,
            image1=image1,
            image2=image2,
            image3=image3,
            latent_image_index=latent_image_index,
            vl_target_size=vl_target_size,
            vl_upscale_method=vl_upscale_method,
            qwen_2511=qwen_2511,
        )


class LockPixelApplyReference:
    CATEGORY = "qwen image edit/lockpixel"
    FUNCTION = "apply"
    RETURN_TYPES = ("CONDITIONING",)
    RETURN_NAMES = ("conditioning",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "conditioning": ("CONDITIONING",),
                "latent": ("LATENT",),
            }
        }

    def apply(self, conditioning, latent):
        import node_helpers

        conditioning = node_helpers.conditioning_set_values(
            conditioning,
            {"reference_latents": [latent["samples"]]},
            append=True,
        )
        return (conditioning,)


class LockPixelCropBack:
    CATEGORY = "qwen image edit/lockpixel"
    FUNCTION = "crop"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "lockpixel_info": ("LOCKPIXEL_INFO",),
            }
        }

    def crop(self, image, lockpixel_info):
        return (crop_back_image(image, lockpixel_info),)


NODE_CLASS_MAPPINGS = {
    "LockPixelPadImage": LockPixelPadImage,
    "LockPixelQwenEncode": LockPixelQwenEncode,
    "LockPixelApplyReference": LockPixelApplyReference,
    "LockPixelCropBack": LockPixelCropBack,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "LockPixelPadImage": "LockPixel Pad Image",
    "LockPixelQwenEncode": "LockPixel Qwen Encode",
    "LockPixelApplyReference": "LockPixel Apply Reference",
    "LockPixelCropBack": "LockPixel Crop Back",
}
