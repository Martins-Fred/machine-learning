"""Command-line interface for one-off and batch generation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .backends import DiffusersBackend, ImageBackend, ProceduralLogoBackend


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="image-automation",
                                     description="Generate images with procedural rules or a text-to-image model.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("generate", "batch"):
        sub = commands.add_parser(name)
        sub.add_argument("--backend", choices=("logo", "diffusers"), default="logo")
        sub.add_argument("--output-dir", type=Path, default=Path("outputs"))
        sub.add_argument("--model", default="stabilityai/stable-diffusion-xl-base-1.0",
                         help="Diffusers model ID or local model directory")
        sub.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
        sub.add_argument("--steps", type=int, default=30)
        if name == "generate":
            sub.add_argument("--prompt", required=True)
            sub.add_argument("--name", default="image.png")
            sub.add_argument("--seed", type=int)
        else:
            sub.add_argument("--prompts", type=Path, required=True,
                             help="JSON file containing a list of prompt strings")
    return parser


def make_backend(args: argparse.Namespace) -> ImageBackend:
    if args.backend == "logo":
        return ProceduralLogoBackend()
    return DiffusersBackend(model_id=args.model, device=args.device, steps=args.steps)


def run_batch(backend: ImageBackend, prompts: list[str], output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for index, prompt in enumerate(prompts, start=1):
        paths.append(backend.generate(prompt, output_dir / f"image-{index:03}.png"))
    return paths


def main() -> None:
    args = build_parser().parse_args()
    backend = make_backend(args)
    if args.command == "generate":
        result = backend.generate(args.prompt, args.output_dir / args.name, seed=args.seed)
        print(result)
        return
    prompts = json.loads(args.prompts.read_text(encoding="utf-8"))
    if not isinstance(prompts, list) or not all(isinstance(item, str) and item.strip() for item in prompts):
        raise SystemExit("Prompts JSON must be a list of non-empty strings.")
    for result in run_batch(backend, prompts, args.output_dir):
        print(result)


if __name__ == "__main__":
    main()
