#!/usr/bin/env python3
"""Convert the four master LaTeX chapters into Quarto .qmd files."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path("/home/irving/projects/online_book")
LATEX = ROOT / "book-latex"
OUT = ROOT / "chapters"
TMP = ROOT / ".convert_tmp"
TMP.mkdir(exist_ok=True)

CHAPTERS = [
    {
        "src": LATEX / "Chapters/chapter_introduccion/ch_introduccion.tex",
        "out": OUT / "01-introduccion.qmd",
        "title": "Introducción",
        "img_map": {},
    },
    {
        "src": LATEX / "Chapters/chapter_preeliminares/chapter_preelimiares.tex",
        "out": OUT / "02-preliminares.qmd",
        "title": "Preliminares",
        "img_map": {
            r"Chapters/chapter_preeliminares/figures/": "images/preliminares/",
            r"Chapters/chapter_preeliminares/figures/": "images/preliminares/",
        },
    },
    {
        "src": LATEX / "Chapters/chapter_fundamentos/chapter_fundamentos.tex",
        "out": OUT / "03-fundamentos.qmd",
        "title": "Redes neuronales fundamentales",
        "img_map": {
            r"Chapters/chapter_fundamentos/images/": "images/fundamentos/",
        },
    },
    {
        "src": LATEX / "Chapters/chapter_aprendizaje/chapter_aprendizaje.tex",
        "out": OUT / "04-aprendizaje.qmd",
        "title": "Aprendizaje",
        "img_map": {
            r"Chapters/chapter_aprendizaje/pictures/": "images/aprendizaje/",
        },
    },
]


def resolve_inputs(text: str, base: Path) -> str:
    """Inline \\input{...} and \\include{...} recursively (simple paths)."""

    def repl(match: re.Match[str]) -> str:
        rel = match.group(1).strip()
        if not rel.endswith(".tex"):
            candidate = LATEX / f"{rel}.tex"
            if not candidate.exists():
                # try relative to chapter dir
                candidate = base / f"{rel}.tex"
            if not candidate.exists():
                # path as written from book root
                candidate = LATEX / rel
                if candidate.is_dir():
                    return match.group(0)
                if not str(candidate).endswith(".tex"):
                    candidate = Path(str(candidate) + ".tex")
        else:
            candidate = LATEX / rel if not (base / rel).exists() else base / rel
        if candidate.exists():
            return resolve_inputs(candidate.read_text(encoding="utf-8", errors="replace"), candidate.parent)
        print(f"WARNING: missing input {rel}")
        return f"% missing input: {rel}\n"

    return re.sub(r"\\(?:input|include)\{([^}]+)\}", repl, text)


def preprocess(tex: str, img_map: dict[str, str]) -> str:
    # Drop chapter command; Quarto uses YAML title
    tex = re.sub(r"\\chapter\*?\{[^}]*\}", "", tex, count=1)

    # pythonhighlight environment -> lstlisting-like for pandoc
    tex = tex.replace(r"\begin{python}", r"\begin{verbatim}")
    tex = tex.replace(r"\end{python}", r"\end{verbatim}")

    # Common custom macros / noise
    tex = tex.replace(r"\noindent", "")
    tex = re.sub(r"\\index\{[^}]*\}", "", tex)

    # algorithm2e -> fenced pseudo-code (keep readable text, do not strip math-heavy lines hard)
    def algo_repl(m: re.Match[str]) -> str:
        body = m.group(1)
        caption_m = re.search(r"\\caption\{([^}]*)\}", body)
        caption = caption_m.group(1).strip() if caption_m else "Algoritmo"
        # Soft cleanup only
        body = re.sub(r"\\SetAlgoLined", "", body)
        body = re.sub(r"\\KwData\{([^}]*)\}", r"Entrada: \1", body)
        body = re.sub(r"\\KwResult\{([^}]*)\}", r"Salida: \1", body)
        body = re.sub(r"\\KwRet\{([^}]*)\}", r"return \1", body)
        body = re.sub(r"\\uIf\{([^}]*)\}\{", r"SI (\1) ENTONCES", body)
        body = re.sub(r"\\eIf\{([^}]*)\}\{", r"SI (\1) ENTONCES", body)
        body = re.sub(r"\\Else\{", "SI NO", body)
        body = re.sub(r"\\tcc\*\{([^}]*)\}", r"# \1", body)
        body = re.sub(r"\\caption\{[^}]*\}", "", body)
        body = re.sub(r"\\label\{[^}]*\}", "", body)
        body = re.sub(r"\\begin\{[^}]+\}|\\end\{[^}]+\}", "", body)
        # Keep math commands; only drop leftover braces used as grouping in algorithm2e
        lines = []
        for line in body.splitlines():
            s = line.rstrip()
            if not s.strip():
                continue
            # Unbalanced trailing open braces from algorithm2e blocks
            s = re.sub(r"\{\s*$", "", s)
            s = re.sub(r"^\s*\}", "", s)
            lines.append(s)
        code = "\n".join(lines).strip()
        # Emit as raw markdown verbatim so pandoc preserves it
        return (
            "\n\\begin{verbatim}\n"
            f"# {caption}\n"
            f"{code}\n"
            "\\end{verbatim}\n"
        )

    tex = re.sub(
        r"\\begin\{algorithm\*?\}(.*?)\\end\{algorithm\*?\}",
        algo_repl,
        tex,
        flags=re.DOTALL,
    )

    # Rewrite includegraphics paths
    for old, new in img_map.items():
        tex = tex.replace(old, new)

    # Bare filenames often used with graphicspath
    def graphics_repl(m: re.Match[str]) -> str:
        opts = m.group(1) or ""
        path = m.group(2)
        if "/" not in path and img_map:
            # Prefer first mapped directory
            prefix = next(iter(img_map.values()))
            path = prefix + path
        # Prefer web-friendly extensions later; keep as-is for now
        return f"\\includegraphics{opts}{{{path}}}"

    tex = re.sub(
        r"\\includegraphics(\[[^\]]*\])?\{([^}]+)\}",
        graphics_repl,
        tex,
    )

    # Citations: leave for pandoc (cite -> [@key] with --citeproc? better manual later)
    return tex


def postprocess(md: str, title: str, img_prefix: str) -> str:
    # YAML front matter
    header = f"---\ntitle: \"{title}\"\n---\n\n"

    # Fix remaining cite leftovers like [@key] is good; pandoc may emit [@key]
    # Convert pandoc cite form and raw \cite
    md = re.sub(r"\\cite\{([^}]+)\}", lambda m: " ".join(f"[@{k.strip()}]" for k in m.group(1).split(",")), md)

    # Image path fixes: remove latex width attrs that break, normalize extensions
    def img_fix(m: re.Match[str]) -> str:
        alt = m.group(1)
        path = m.group(2)
        # strip {width=...} pandoc attrs sometimes
        path = path.split("{")[0].strip()
        # Relative from chapters/ -> ../images/...
        if path.startswith("images/"):
            path = "../" + path
        elif not path.startswith("../") and img_prefix and "/" not in path:
            path = f"../{img_prefix}{path}"
        # Swap pdf/eps to png if sibling exists
        p = ROOT / path.lstrip("./").replace("../", "", 1) if path.startswith("../") else ROOT / path
        # path is ../images/... from chapters; file is ROOT/images/...
        file_path = (OUT / path).resolve() if not path.startswith("/") else Path(path)
        if not file_path.exists():
            for ext in (".png", ".jpg", ".jpeg", ".svg", ".gif"):
                alt_path = file_path.with_suffix(ext)
                if alt_path.exists():
                    path = str(Path(path).with_suffix(ext))
                    break
        return f"![{alt}]({path})"

    md = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", img_fix, md)

    # Clean excessive backslashes / empty labels
    md = re.sub(r"\\label\{[^}]*\}", "", md)
    md = md.replace(r"\tightlist", "")

    # Ensure top-level heading exists
    if not re.search(r"^# ", md, re.M):
        md = f"# {title}\n\n" + md

    return header + md.lstrip()


def convert_one(spec: dict) -> None:
    raw = spec["src"].read_text(encoding="utf-8", errors="replace")
    raw = resolve_inputs(raw, spec["src"].parent)
    raw = preprocess(raw, spec["img_map"])
    tmp_tex = TMP / (spec["out"].stem + ".tex")
    tmp_tex.write_text(raw, encoding="utf-8")

    result = subprocess.run(
        [
            str(Path.home() / ".local/bin/pandoc"),
            str(tmp_tex),
            "-f",
            "latex",
            "-t",
            "markdown",
            "--wrap=none",
            "-o",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(result.stderr)
        raise SystemExit(f"pandoc failed for {spec['src']}")

    img_prefix = ""
    if spec["img_map"]:
        img_prefix = next(iter(spec["img_map"].values()))

    qmd = postprocess(result.stdout, spec["title"], img_prefix)
    spec["out"].write_text(qmd, encoding="utf-8")
    print(f"Wrote {spec['out']} ({len(qmd)} chars)")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for spec in CHAPTERS:
        convert_one(spec)


if __name__ == "__main__":
    main()
