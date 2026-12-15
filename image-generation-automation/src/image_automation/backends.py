"""Image generation backends. ML dependencies are imported only when needed."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from PIL import Image, ImageDraw, ImageFont


class ImageBackend(Protocol):
    def generate(self, prompt: str, output: Path, *, seed: int | None = None) -> Path: ...


@dataclass
class ProceduralLogoBackend:
    """Draw a simple prompt-inspired badge with rules; this is not ML."""

    size: int = 768

    def generate(self, prompt: str, output: Path, *, seed: int | None = None) -> Path:
        del seed
        words = [part.strip(" ,.!?:;") for part in prompt.split() if part.strip(" ,.!?:;")]
        title = "COFFEE FOR LAZY PEOPLE"
        image = Image.new("RGB", (self.size, self.size), "#f5f0e8")
        draw = ImageDraw.Draw(image)
        margin = self.size // 12
        draw.rounded_rectangle((margin, margin, self.size-margin, self.size-margin),
                               radius=self.size//9, fill="#173b35", outline="#d99a4e",
                               width=max(3, self.size//100))
        cx = cy = self.size // 2
        radius = self.size // 5
        draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill="#d99a4e")
        draw.polygon([(cx, cy-radius//2), (cx+radius//2, cy), (cx, cy+radius//2),
                      (cx-radius//2, cy)], fill="#f5f0e8")
        bean_w = radius
        bean_h = radius // 2
        draw.ellipse(
            (cx - bean_w//2, cy - bean_h//2, cx + bean_w//2, cy + bean_h//2),
            fill="#4f9b55", outline="#f5f0e8", width=max(2, self.size//100)
        )
        draw.line(
            [(cx - bean_w//3, cy - bean_h//3), (cx, cy), (cx + bean_w//3, cy + bean_h//3)],
            fill="#f5f0e8", width=max(2, self.size//70)
        )
        draw.line(
            [(cx - bean_w//3, cy - bean_h//3), (cx, cy), (cx + bean_w//3, cy + bean_h//3)],
            fill="#f5f0e8", width=max(2, self.size//70)
        )
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", self.size//22)
        except OSError:
            font = ImageFont.load_default()
        box = draw.textbbox((0, 0), title, font=font)
        text_width = box[2] - box[0]
        if text_width > self.size - 2*margin:
            font = ImageFont.load_default()
            box = draw.textbbox((0, 0), title, font=font)
            text_width = box[2] - box[0]
        draw.text(((self.size-text_width)/2, cy+radius+margin//3), title, fill="#f5f0e8", font=font)
        output.parent.mkdir(parents=True, exist_ok=True)
        image.save(output, format="PNG")
        return output


@dataclass
class DiffusersBackend:
    """Generate images with a text-to-image model loaded by Hugging Face Diffusers."""

    model_id: str = "stabilityai/stable-diffusion-xl-base-1.0"
    device: str = "auto"
    steps: int = 30
    guidance_scale: float = 7.0

    def generate(self, prompt: str, output: Path, *, seed: int | None = None) -> Path:
        try:
            import torch
            from diffusers import DiffusionPipeline
        except ImportError as exc:
            raise RuntimeError(
                "ML backend dependencies are missing. Install with: "
                "python -m pip install -e '.[ml]' and install a compatible PyTorch build."
            ) from exc

        device = self.device
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.float16 if device == "cuda" else torch.float32
        pipeline = DiffusionPipeline.from_pretrained(self.model_id, torch_dtype=dtype)
        pipeline = pipeline.to(device)
        generator = None
        if seed is not None:
            generator = torch.Generator(device=device).manual_seed(seed)
        result = pipeline(prompt=prompt, num_inference_steps=self.steps,
                          guidance_scale=self.guidance_scale, generator=generator)
        output.parent.mkdir(parents=True, exist_ok=True)
        result.images[0].save(output)
        return output
