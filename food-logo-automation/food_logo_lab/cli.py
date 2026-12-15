"""Command-line entry point for the food logo lab."""

import argparse
import json
import re
import sys
from pathlib import Path

from .generator import STYLES, create_logo


def _load_batch(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError("Could not read batch JSON {}: {}".format(path, error)) from error
    if not isinstance(data, list) or not data:
        raise ValueError("Batch JSON must contain a non-empty list of logo objects.")
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError("Batch item {} must be a JSON object.".format(index + 1))
        if not isinstance(item.get("name"), str) or not isinstance(item.get("food"), str):
            raise ValueError("Batch item {} needs string 'name' and 'food' fields.".format(index + 1))
        style = item.get("style", "garden")
        if not isinstance(style, str) or style not in STYLES:
            raise ValueError(
                "Batch item {} has unknown style {!r}; choose from {}.".format(
                    index + 1, style, ", ".join(STYLES)
                )
            )
        item["style"] = style
    return data


def _batch(args):
    entries = _load_batch(args.batch)
    slugs = []
    seen = set()
    for item in entries:
        slug = re.sub(r"[^a-z0-9]+", "-", item["name"].lower()).strip("-") or "food-logo"
        if slug in seen:
            raise ValueError("Brand names must be unique after filename cleanup: {!r}.".format(item["name"]))
        seen.add(slug)
        slugs.append(slug)

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = []
    for item, slug in zip(entries, slugs):
        outputs.append(
            create_logo(
                item["name"],
                item["food"],
                output_dir / (slug + ".png"),
                style=item["style"],
                size=args.size,
            )
        )
    return outputs


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Create local, procedural food-company logos and tokenization manifests."
    )
    parser.add_argument("--name", help="Brand name for a single logo.")
    parser.add_argument("--food", help="Food category, such as coffee, bakery, or pizza.")
    parser.add_argument("--style", choices=sorted(STYLES), default="garden")
    parser.add_argument("--output", type=Path, default=Path("output/food-logo.png"))
    parser.add_argument("--batch", type=Path, help="JSON file with a list of {name, food, style?} objects.")
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    parser.add_argument("--size", type=int, default=800, help="Logo width/height in pixels (128-4096).")
    args = parser.parse_args(argv)

    try:
        if args.batch:
            if args.name or args.food:
                parser.error("--batch cannot be combined with --name or --food.")
            results = _batch(args)
        else:
            if not args.name or not args.food:
                parser.error("Provide both --name and --food, or use --batch.")
            results = [
                create_logo(
                    args.name,
                    args.food,
                    args.output,
                    style=args.style,
                    size=args.size,
                )
            ]
    except (OSError, ValueError) as error:
        print("Error: {}".format(error), file=sys.stderr)
        return 2

    for result in results:
        print("Logo:      {}".format(result["logo"]))
        print("Thumbnail: {}".format(result["thumbnail"]))
        print("Manifest:  {}".format(result["manifest"]))
        print("Tokens:    {}".format(result["tokens"]))
        print("Token IDs: {}".format(result["token_ids"]))
    print("Created {} logo(s).".format(len(results)))
    return 0
