---
name: motionclone
description: Set up and run MotionClone (ICLR 2025, LPengYang/MotionClone), which copies the camera or object motion from a reference video onto new AI-generated clips (text-to-video, image-to-video, sketch-to-video) using Stable Diffusion 1.5 + AnimateDiff. Use when the user wants to clone or transfer motion from a reference video, re-skin a camera move or a subject's movement with a new prompt, or mentions MotionClone. Needs an NVIDIA GPU machine; it does not run on a Mac.
---

# MotionClone

MotionClone takes a **reference video** and a **new prompt** and makes a new clip that moves the same way: same camera move (zoom, pan, dolly) or the same subject motion (walking, head turn), with new content. It needs no training and no video inversion. The motion is read straight from AnimateDiff's temporal attention in one denoising step.

Source: https://github.com/LPengYang/MotionClone. These instructions were checked against commit `8b3d937` (2025-06-17), the latest at the time of writing.

## Know the limits before you start

- **Output:** 16 frames at 512×512, saved at 8 fps, so about **2 seconds** per clip. It has the look of Stable Diffusion 1.5 + a community checkpoint, not a modern video model. Plan to upscale or use the clips as texture and b-roll, not as a finished hero shot.
- **Hardware:** NVIDIA GPU with CUDA 11.8 (pinned: PyTorch 2.0.1, xformers 0.0.20, diffusers 0.16.0). **It does not run on macOS / Apple Silicon.** Use a cloud GPU (RunPod, Lambda, Vast.ai, Paperspace, Colab Pro) or a Windows/Linux PC with an NVIDIA card. The authors don't publish a VRAM figure. A 24 GB card (RTX 3090/4090, A10G, L4) is the safe choice. 16 GB may work with `--L` lowered.
- **Not in this sandbox:** Claude Code's cloud container has no GPU and can't reach huggingface.co. Write the commands for the user's GPU machine, or connect to that machine before running anything.

## Rules for this repo

- **No license.** MotionClone's repo has no LICENSE file, which means all rights are reserved. **Never copy its code into this repo or any public repo.** Clone it from upstream on the GPU machine. Code written here (prompt files, helper scripts) is fine.
- **Untrusted checkpoints.** The `.ckpt` files are loaded with `torch.load` (Python pickle, which can run code). Download them **only** from `huggingface.co/guoyww/animatediff`. Prefer `.safetensors` wherever there's a choice.
- **Compiled files.** The repo commits 20 compiled `__pycache__/*.pyc` files. Delete them after cloning so only the readable `.py` source runs.

## Setup (on the GPU machine)

```bash
git clone https://github.com/LPengYang/MotionClone.git
cd MotionClone
git checkout 8b3d937                       # the commit this skill was checked against
find . -name '__pycache__' -type d -prune -exec rm -rf {} +
conda env create -f environment.yaml       # python 3.11.3, pytorch 2.0.1, CUDA 11.8
conda activate motionclone
```

### Model files: names and paths must match the configs

| Put it at | Get it from |
|---|---|
| `models/StableDiffusion/` (only the parts used, ~4.3 GB) | `stable-diffusion-v1-5/stable-diffusion-v1-5`, the official mirror of the `runwayml/...` repo named in the upstream README, which was taken down. **Don't `git clone` it whole: that's ~45 GB of variants.** Use the command below. |
| `models/Motion_Module/v3_sd15_mm.ckpt` | huggingface.co/guoyww/animatediff |
| `models/Motion_Module/v3_sd15_adapter.ckpt` | same repo. The upstream README misspells it `v3_adapter_sd_v15.ckpt`; the configs expect `v3_sd15_adapter.ckpt` |
| `models/SparseCtrl/v3_sd15_sparsectrl_rgb.ckpt` | same repo (needed for image-to-video only) |
| `models/SparseCtrl/v3_sd15_sparsectrl_scribble.ckpt` | same repo (needed for sketch-to-video only) |
| `models/DreamBooth_LoRA/realisticVisionV60B1_v51VAE.safetensors` | Realistic Vision **V6.0 B1** on Civitai (model 4201). The upstream README says V5.1 but every config points at this V6.0 B1 filename. |

Download with the Hugging Face CLI run **outside** the conda env (`pipx run` keeps it separate). Upgrading `huggingface_hub` inside the env breaks diffusers 0.16.

```bash
hf() { pipx run --spec 'huggingface_hub[cli]' huggingface-cli download "$@"; }

hf stable-diffusion-v1-5/stable-diffusion-v1-5 --local-dir models/StableDiffusion \
  --include "model_index.json" "scheduler/*" "tokenizer/*" \
            "text_encoder/config.json" "text_encoder/model.safetensors" \
            "vae/config.json" "vae/diffusion_pytorch_model.safetensors" \
            "unet/config.json" "unet/diffusion_pytorch_model.bin"

hf guoyww/animatediff v3_sd15_mm.ckpt v3_sd15_adapter.ckpt --local-dir models/Motion_Module            # 1.7 GB + 0.1 GB
hf guoyww/animatediff v3_sd15_sparsectrl_rgb.ckpt v3_sd15_sparsectrl_scribble.ckpt --local-dir models/SparseCtrl   # 2 GB each, i2v only
```

The UNet must be the `.bin` file: MotionClone's loader opens `unet/diffusion_pytorch_model.bin` by name and won't read the `.safetensors` copy. Total download is about 6 GB for text-to-video and 10 GB with both SparseCtrl models, plus the Civitai checkpoint.

Any SD 1.5 `.safetensors` checkpoint can replace Realistic Vision for a different look: anime, illustration, a comic style. Point `dreambooth_path` in the YAML at it.

## Smoke test with the bundled samples

```bash
python t2v_video_sample.py --inference_config configs/t2v_camera.yaml --examples configs/t2v_camera.jsonl
```

Results land in `generated_videos/` as `<reference>_<prompt><seed>_<seed>.mp4`.

## Run it on your own footage

### 1. Prepare the reference video

The loader samples **16 frames spread across the whole file** and **stretches** them to 512×512. A long clip becomes choppy and a widescreen clip gets squashed. So trim to the 2–3 seconds of motion you want and crop to a square first:

```bash
ffmpeg -ss 00:00:04 -t 2.5 -i input.mov \
  -vf "crop='min(iw,ih)':'min(iw,ih)',scale=512:512,fps=24" \
  -an -c:v libx264 -crf 18 reference_videos/my_move.mp4
```

- **Camera motion** (zoom, pan, orbit) transfers most reliably. Keep the move smooth and the shot free of cuts.
- **Object motion** works best when one clear subject fills the frame, like the bundled `sample_cat.mp4` / `sample_astronaut.mp4`.

### 2. Write an examples file (one JSON object per line)

```jsonl
{"video_path": "reference_videos/my_move.mp4", "new_prompt": "Graffiti-covered subway tunnel, neon lights", "seed": 42}
{"video_path": "reference_videos/my_move.mp4", "new_prompt": "Comic book city at night, halftone shading", "seed": 7}
```

For image-to-video add `"condition_image_paths": ["condition_images/rgb/my_frame.png"]` (a 512×512 PNG of the first frame you want). For sketch-to-video use a scribble in `condition_images/scribble/`.

### 3. Pick the matching config and run

| Goal | Script | Config |
|---|---|---|
| New scene, copy the camera move | `t2v_video_sample.py` | `configs/t2v_camera.yaml` |
| New subject, copy its movement | `t2v_video_sample.py` | `configs/t2v_object.yaml` |
| Animate your own image with the reference's motion | `i2v_video_sample.py` | `configs/i2v_rgb.yaml` |
| Animate a sketch with the reference's motion | `i2v_video_sample.py` | `configs/i2v_sketch.yaml` |

```bash
python t2v_video_sample.py --inference_config configs/t2v_camera.yaml --examples my_examples.jsonl --visible_gpu 0
```

Flags: `--L` frames (default 16), `--W`/`--H` (default 512), `--default-seed`, `--generated-videos-save-dir`, `--without-xformers` (if xformers won't install, at the cost of speed and memory).

### Tuning (in the YAML)

- `motion_guidance_weight` (2000): how hard the motion is enforced. Raise it if the motion doesn't follow, lower it if the image breaks up.
- `guidance_steps` (40–50 of `inference_steps` 100): how many steps steer the motion.
- `negative_prompt`: keep as is.

## Known quirks

- **The quality prompt is never applied.** The camera/object YAMLs spell the key `postive_prompt`, but the script reads `positive_prompt`, so "8k, high detailed, film grain…" is never added. Either fix the spelling in your local YAML or put the quality words in `new_prompt` yourself.
- **Stale motion cache.** The motion is cached in `motion_representation/<video name>.pt`. If you replace a reference video but keep its filename, delete the matching `.pt` (or rename the video) so the new motion is used.
- `ImportError: cannot import name 'cached_download'` means `huggingface_hub` is too new for diffusers 0.16. Fix it inside the env with `pip install 'huggingface_hub<0.26'`.
- The output name includes the whole prompt, so very long prompts can hit filename-length limits. Keep `new_prompt` short.

## After generating

- Clips are 512×512 at 8 fps. Upscale (e.g. Real-ESRGAN, Topaz) and interpolate frames (RIFE) for smooth 24/30 fps.
- To drop them into a Remotion video, put the MP4 in the project's `public/` and use `<Video src={staticFile('clip.mp4')} />` from `@remotion/media` (see the `remotion-markup` skill). Into iMovie, import directly.

## No GPU? Hosted alternative

If the user has no NVIDIA machine and doesn't want to rent one, a hosted motion-control service can do a similar transfer (reference video + new prompt or image) with a modern video model at higher resolution. These cost credits, so get the user's OK before submitting a paid generation.
