# Python Image Generation Automation

A small, extensible Python project for automating image creation. It deliberately labels its two engines accurately:

- **`logo`** draws a simple badge with Pillow drawing rules. It is useful for learning automation and image processing, and it is **not machine learning**.
- **`diffusers`** runs an actual text-to-image diffusion model using Hugging Face Diffusers and PyTorch. Model weights are downloaded the first time unless cached or a local model path is provided.

## Quick start: procedural mode

Python 3.10 or newer is required.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
image-automation generate --backend logo --prompt "Northstar coffee" --name northstar.png
```

This writes `outputs/northstar.png`.

## Run actual ML image generation

Install PyTorch for your operating system and hardware using the current instructions at [pytorch.org](https://pytorch.org/get-started/locally/), then install the optional backend:

```powershell
python -m pip install -e ".[ml,test]"
image-automation generate --backend diffusers --prompt "A glass greenhouse on a rainy rooftop at night, cinematic illustration" --name greenhouse.png --seed 42
```

The default model is `stabilityai/stable-diffusion-xl-base-1.0`. You can pass a different compatible model ID or a local model directory with `--model`. Review and follow the model's license and access conditions before use. `--device auto` uses CUDA when PyTorch detects it and otherwise uses CPU. You can explicitly select `--device cuda` or `--device cpu`.

### Resource expectations

The model is large (several gigabytes of weights). A GPU with roughly 8 GB or more VRAM is a practical starting point for SDXL inference, with more headroom preferred; memory-saving options and image size affect actual use. Keep several gigabytes free on disk for model weights and cache. CPU execution is supported but can be very slow and memory intensive. Exact requirements vary by model, PyTorch build, precision, and output size. The starter backend uses half precision on CUDA and full precision on CPU.

## Batch automation

`examples/prompts.json` is a list of prompts. Each prompt produces a numbered PNG in the output directory.

```powershell
image-automation batch --backend diffusers --prompts examples/prompts.json --output-dir outputs/batch
```

To use the quick procedural backend, replace `diffusers` with `logo`. The logo mode produces rule-based badges and does not interpret the prompt semantically.

## Tests

```powershell
python -m pip install -e ".[test]"
python -m pytest
```

The tests cover valid PNG output from the drawing backend, batch file naming/routing, and example prompt data. They do not download model weights or require a GPU. For a real model smoke test, install the ML dependencies, then run the single-image command above; model access, disk, and compute are required.

## Project layout

```text
src/image_automation/backends.py  procedural and Diffusers backends
src/image_automation/cli.py       single-image and JSON batch CLI
examples/prompts.json             starter batch input
tests/                            fast offline tests
```

The Diffusers backend imports ML packages only when selected, so the procedural learning path stays lightweight. This project is a starter automation pipeline, not a claim that the current logo drawing rules are ML image generation.

![Coffee for lazy people logo](examples/coffee-logo.png)