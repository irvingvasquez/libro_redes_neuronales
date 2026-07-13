#!/usr/bin/env python3
"""Post-process Quarto chapters: headings, images, citations, cleanup."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path("/home/irving/projects/online_book")
IMAGES = ROOT / "images"
CHAPTERS = ROOT / "chapters"


def convert_raster(src: Path) -> Path | None:
    """Convert PDF/EPS to PNG next to the source file."""
    dst = src.with_suffix(".png")
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return dst
    try:
        if src.suffix.lower() == ".pdf":
            prefix = src.with_suffix("")
            subprocess.run(
                ["pdftoppm", "-png", "-singlefile", "-r", "150", str(src), str(prefix)],
                check=True,
                capture_output=True,
            )
            return dst if dst.exists() else None
        if src.suffix.lower() == ".eps":
            subprocess.run(
                [
                    "gs",
                    "-dSAFER",
                    "-dBATCH",
                    "-dNOPAUSE",
                    "-dQUIET",
                    "-sDEVICE=png16m",
                    "-r150",
                    f"-sOutputFile={dst}",
                    str(src),
                ],
                check=True,
                capture_output=True,
            )
            return dst if dst.exists() else None
        subprocess.run(
            ["convert", "-density", "150", str(src), str(dst)],
            check=True,
            capture_output=True,
        )
        return dst if dst.exists() else None
    except Exception as exc:  # noqa: BLE001
        print(f"WARN convert failed {src.name}: {exc}")
        return None


def ensure_web_images() -> None:
    for path in IMAGES.rglob("*"):
        if path.suffix.lower() in {".pdf", ".eps"}:
            out = convert_raster(path)
            if out:
                print(f"rasterized {path.relative_to(ROOT)} -> {out.name}")


def resolve_image_ref(path: str) -> str:
    """Normalize markdown image path to an existing web-friendly file."""
    raw = path.strip().split("{")[0].strip().replace("%20", " ")

    replacements = [
        ("Chapters/chapter_fundamentos/images/", "../images/fundamentos/"),
        ("Chapters/chapter_aprendizaje/pictures/", "../images/aprendizaje/"),
        ("Chapters/chapter_preeliminares/figures/", "../images/preliminares/"),
    ]
    for old, new in replacements:
        raw = raw.replace(old, new)

    if not raw.startswith("../images/") and not raw.startswith("images/"):
        name = Path(raw).name
        matches = list(IMAGES.rglob(name))
        if not matches:
            stem = Path(name).stem
            for ext in (".png", ".jpg", ".jpeg", ".svg", ".pdf", ".eps"):
                matches = list(IMAGES.rglob(stem + ext))
                if matches:
                    break
        if matches:
            raw = "../" + str(matches[0].relative_to(ROOT))

    candidate = (CHAPTERS / raw).resolve() if raw.startswith("../") else ROOT / raw
    if not candidate.exists():
        for ext in (".png", ".jpg", ".jpeg", ".pdf", ".eps", ".svg"):
            alt = Path(str(candidate) + ext) if candidate.suffix == "" else candidate.with_suffix(ext)
            if alt.exists():
                candidate = alt
                raw = str(Path(raw).with_suffix(alt.suffix)) if Path(raw).suffix else raw + alt.suffix
                break

    if candidate.exists() and candidate.suffix.lower() in {".pdf", ".eps"}:
        png = convert_raster(candidate)
        if png and png.exists():
            raw = str(Path(raw).with_suffix(".png"))

    parts = raw.split("/")
    parts[-1] = parts[-1].replace(" ", "%20")
    return "/".join(parts)


def demote_headings(md: str) -> str:
    """Demote ATX headings one level so YAML title is the chapter title."""
    return "\n".join("#" + line if line.startswith("#") else line for line in md.splitlines())


def fix_display_math(md: str) -> str:
    md = re.sub(r"\$\$(\S)", r"$$\n\n\1", md)
    return md


def fix_chapter(path: Path) -> None:
    text = path.read_text(encoding="utf-8")

    if text.startswith("---"):
        end = text.find("\n---", 3)
        yaml, body = (text[: end + 4], text[end + 4 :]) if end != -1 else ("", text)
    else:
        yaml, body = "", text

    body = demote_headings(body.lstrip("\n"))
    body = fix_display_math(body)

    def img_repl(m: re.Match[str]) -> str:
        return f"![{m.group(1)}]({resolve_image_ref(m.group(2))})"

    body = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)(?:\{[^}]*\})?\\?", img_repl, body)

    body = re.sub(r'\\(["\'])', r"\1", body)
    body = body.replace(r"\-", "-")
    body = re.sub(r"\{\.unnumbered\}", "", body)
    body = re.sub(r"(?m)^\\+$", "", body)

    def maybe_python(m: re.Match[str]) -> str:
        code = m.group(1)
        lang = "python" if re.search(r"\b(import|def |print\(|np\.|torch\.)", code) else ""
        return f"```{lang}\n{code.rstrip()}\n```"

    body = re.sub(r"```\n(.*?)```", maybe_python, body, flags=re.DOTALL)

    path.write_text(yaml + "\n" + body.lstrip() + "\n", encoding="utf-8")
    print(f"fixed {path.name}")


def main() -> None:
    ensure_web_images()
    for qmd in sorted(CHAPTERS.glob("*.qmd")):
        fix_chapter(qmd)


if __name__ == "__main__":
    main()
