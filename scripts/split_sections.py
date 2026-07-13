#!/usr/bin/env python3
"""Split monolithic chapter .qmd files into one page per ## section."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path("/home/irving/projects/online_book")
CHAPTERS_DIR = ROOT / "chapters"
QUARTO_YML = ROOT / "_quarto.yml"

CHAPTERS = [
    {
        "src": "01-introduccion.qmd",
        "dir": "01-introduccion",
        "part": "Introducción",
    },
    {
        "src": "02-preliminares.qmd",
        "dir": "02-preliminares",
        "part": "Preliminares",
    },
    {
        "src": "03-fundamentos.qmd",
        "dir": "03-fundamentos",
        "part": "Redes neuronales fundamentales",
    },
    {
        "src": "04-aprendizaje.qmd",
        "dir": "04-aprendizaje",
        "part": "Aprendizaje",
    },
]


def slugify(title: str) -> str:
    """ASCII-ish slug for filenames."""
    # Drop pandoc/quarto attributes {#...}
    title = re.sub(r"\{[^}]*\}", "", title).strip()
    # Normalize accents for filenames
    trans = str.maketrans(
        "áéíóúüñÁÉÍÓÚÜÑ",
        "aeiouunAEIOUUN",
    )
    s = title.translate(trans).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "seccion"


def strip_yaml(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4 :].lstrip("\n")
    return text


def promote_headings(body: str) -> str:
    """## -> #, ### -> ##, etc. (one level up)."""
    lines = []
    for line in body.splitlines():
        m = re.match(r"^(#{2,6})(\s+.*)$", line)
        if m:
            hashes = m.group(1)
            lines.append("#" * (len(hashes) - 1) + m.group(2))
        else:
            lines.append(line)
    return "\n".join(lines)


def fix_image_paths(body: str) -> str:
    return body.replace("](../images/", "](../../images/")


def is_empty_section(body: str) -> bool:
    """True if only a heading (and whitespace)."""
    lines = [ln for ln in body.splitlines() if ln.strip()]
    if not lines:
        return True
    # First line is the heading; anything else?
    rest = lines[1:]
    return len(rest) == 0


def split_chapter(spec: dict) -> list[str]:
    src = CHAPTERS_DIR / spec["src"]
    out_dir = CHAPTERS_DIR / spec["dir"]
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    text = strip_yaml(src.read_text(encoding="utf-8"))
    # Split keeping the ## headers
    parts = re.split(r"(?=^## )", text, flags=re.M)
    written: list[str] = []
    idx = 0
    for part in parts:
        part = part.strip("\n")
        if not part.strip():
            continue
        if not part.startswith("## "):
            # Preamble before first ## — skip or attach (shouldn't exist after YAML)
            continue
        if is_empty_section(part):
            heading = part.splitlines()[0]
            print(f"  skip empty: {heading}")
            continue
        idx += 1
        # Extract title for filename
        first = part.splitlines()[0]
        title_raw = first[3:].strip()
        slug = slugify(title_raw)
        fname = f"{idx:02d}-{slug}.qmd"
        body = promote_headings(part)
        body = fix_image_paths(body)
        # Ensure trailing newline
        content = body.rstrip() + "\n"
        (out_dir / fname).write_text(content, encoding="utf-8")
        rel = f"chapters/{spec['dir']}/{fname}"
        written.append(rel)
        print(f"  wrote {rel}")
    return written


def update_quarto_yml(parts: list[tuple[str, list[str]]]) -> None:
    yml = QUARTO_YML.read_text(encoding="utf-8")
    lines = [
        "  chapters:",
        "    - index.qmd",
        "    - about.qmd",
    ]
    for part_title, files in parts:
        lines.append(f'    - part: "{part_title}"')
        lines.append("      chapters:")
        for f in files:
            lines.append(f"        - {f}")
    new_block = "\n".join(lines) + "\n"
    yml2, n = re.subn(
        r"  chapters:.*?(?=  page-navigation:)",
        new_block,
        yml,
        count=1,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit(f"Could not replace chapters block (matches={n})")
    QUARTO_YML.write_text(yml2, encoding="utf-8")
    print("updated _quarto.yml")


def main() -> None:
    parts_out: list[tuple[str, list[str]]] = []
    for spec in CHAPTERS:
        print(f"Splitting {spec['src']} -> {spec['dir']}/")
        files = split_chapter(spec)
        parts_out.append((spec["part"], files))
    update_quarto_yml(parts_out)
    # Remove monolithic sources
    for spec in CHAPTERS:
        mono = CHAPTERS_DIR / spec["src"]
        if mono.exists():
            mono.unlink()
            print(f"removed {mono.name}")


if __name__ == "__main__":
    main()
