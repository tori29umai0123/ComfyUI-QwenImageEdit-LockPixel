import math

import node_helpers
import torch
import torch.nn.functional as F
import comfy.model_management
import comfy.utils


LLAMA_TEMPLATE = (
    "<|im_start|>system\n"
    "Describe the key features of the input image (color, shape, size, texture, objects, background), "
    "then explain how the user's text instruction should alter or modify the image. Generate a new image "
    "that meets the user's requirements while maintaining consistency with the original input where appropriate."
    "<|im_end|>\n<|im_start|>user\n{}<|im_end|>\n<|im_start|>assistant\n"
)


def pad_image_to_multiple(image, multiple=32, mode="replicate", fill=0.0):
    samples = image.movedim(-1, 1)
    _, _, height, width = samples.shape
    pad_h = (multiple - height % multiple) % multiple
    pad_w = (multiple - width % multiple) % multiple

    if pad_h == 0 and pad_w == 0:
        padded = samples
    elif mode == "constant":
        padded = F.pad(samples, (0, pad_w, 0, pad_h), mode="constant", value=fill)
    else:
        # Reflect requires the pad width to be smaller than the source extent.
        actual_mode = mode
        if mode == "reflect" and (pad_w >= width or pad_h >= height):
            actual_mode = "replicate"
        padded = F.pad(samples, (0, pad_w, 0, pad_h), mode=actual_mode)

    info = {
        "orig_height": int(height),
        "orig_width": int(width),
        "padded_height": int(height + pad_h),
        "padded_width": int(width + pad_w),
        "pad_bottom": int(pad_h),
        "pad_right": int(pad_w),
        "multiple": int(multiple),
    }
    return padded.movedim(1, -1), info


def crop_back_image(image, info):
    height = int(info["orig_height"])
    width = int(info["orig_width"])
    return image[:, :height, :width, :]


def make_empty_latent_like(ref_latent):
    return {"samples": ref_latent}


def make_empty_latent(width, height, batch_size=1, channels=4):
    device = comfy.model_management.intermediate_device()
    return {
        "samples": torch.zeros(
            [batch_size, channels, height // 8, width // 8],
            device=device,
        )
    }


def make_vl_image(image, target_size=384, upscale_method="area"):
    samples = image.movedim(-1, 1)
    _, _, height, width = samples.shape
    total = int(target_size * target_size)
    scale_by = math.sqrt(total / max(1, width * height))
    vl_width = max(1, round(width * scale_by))
    vl_height = max(1, round(height * scale_by))
    resized = comfy.utils.common_upscale(samples, vl_width, vl_height, upscale_method, "disabled")
    return resized.movedim(1, -1)[:, :, :, :3]


def encode_qwen_lockpixel(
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
    images = [image1, image2, image3]
    images_vl = []
    ref_latents = []
    image_prompt = ""

    for index, image in enumerate(images, start=1):
        if image is None:
            continue
        images_vl.append(make_vl_image(image, vl_target_size, vl_upscale_method))
        ref_latents.append(vae.encode(image[:, :, :, :3]))
        image_prompt += f"Picture {index}: <|vision_start|><|image_pad|><|vision_end|>"

    tokens = clip.tokenize(image_prompt + (prompt or ""), images=images_vl, llama_template=LLAMA_TEMPLATE)
    conditioning = clip.encode_from_tokens_scheduled(tokens)

    if qwen_2511:
        conditioning = node_helpers.conditioning_set_values(
            conditioning,
            {"reference_latents_method": "index_timestep_zero"},
        )

    if ref_latents:
        conditioning = node_helpers.conditioning_set_values(
            conditioning,
            {"reference_latents": ref_latents},
            append=True,
        )
        latent_index = max(1, min(int(latent_image_index), len(ref_latents))) - 1
        latent = {"samples": ref_latents[latent_index]}
    else:
        latent = make_empty_latent(1024, 1024)

    return conditioning, latent
