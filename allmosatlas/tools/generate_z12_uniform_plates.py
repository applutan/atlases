#!/usr/bin/env python3
"""
generate_z12_uniform_plates.py - Visual Cartographic Plates Generator for Z_12 Uniform Mosaics

Reads canonical mosaics from allmosatlas/data/mosaics.tsv for ring n=12,
selects the four proper uniform shapes in canonical ascending part-count order:
  - z_6^2  (6,6)          :  35 mosaics ->  1 plate  (p. 1)
  - z_4^3  (4,4,4)        : 297 mosaics ->  5 plates (pp. 2-6)
  - z_3^4  (3,3,3,3)      : 713 mosaics -> 12 plates (pp. 7-18)
  - z_2^6  (2,2,2,2,2,2)  : 554 mosaics -> 10 plates (pp. 19-28)
(leaving the trivial boundary shapes z_12 and z_1^12 to the reader)
and emits high-density TikZ plates (28 pages, 60 mosaics/page, 1,599 mosaics total).

Author: Gemma Knee & Antigra Vitti
Date: December 2026
"""

import argparse
import csv
import math
import os
from typing import Dict, List, Tuple

SHAPES_ORDERED: List[Tuple[str, str, str]] = [
    ("z_6^2", "(6,6)", "Hexachordal Uniform Mosaics (z_6^2)"),
    ("z_4^3", "(4,4,4)", "Tetrachordal Uniform Mosaics (z_4^3)"),
    ("z_3^4", "(3,3,3,3)", "Triadic Uniform Mosaics (z_3^4)"),
    ("z_2^6", "(2,2,2,2,2,2)", "Dyadic Uniform Mosaics (z_2^6)"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate TikZ visual plates booklet for proper uniform Z_12 composition mosaics."
    )
    parser.add_argument(
        "--mosaics-tsv",
        type=str,
        default="/home/paul/gemai/atlases/allmosatlas/data/mosaics.tsv",
        help="Path to allmosatlas mosaics.tsv",
    )
    parser.add_argument(
        "--output-tex",
        type=str,
        default="/home/paul/gemai/atlases/allmosatlas/plates/plates_z12_uniform.tex",
        help="Output path for TikZ LaTeX plates file",
    )
    parser.add_argument(
        "--cols",
        type=int,
        default=6,
        help="Grid columns per plate (default: 6)",
    )
    parser.add_argument(
        "--rows",
        type=int,
        default=10,
        help="Grid rows per plate (default: 10)",
    )
    return parser.parse_args()


def load_z12_uniform_mosaics(tsv_path: str) -> Dict[str, List[dict]]:
    target_shapes = {s: lbl for lbl, s, _ in SHAPES_ORDERED}
    buckets: Dict[str, List[dict]] = {lbl: [] for lbl, _, _ in SHAPES_ORDERED}

    with open(tsv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            if row["n"] != "12":
                continue
            shp = row["shape"]
            if shp in target_shapes:
                lbl = target_shapes[shp]
                slash = row["slash"].strip("/")
                block_strs = slash.split("/")
                part = [[int(ch, 16) for ch in b] for b in block_strs]
                chirality = row["chirality"]
                block_syms = [ch == "s" for ch in chirality]
                buckets[lbl].append({
                    "n": 12,
                    "id": int(row["id"]),
                    "shape_label": lbl,
                    "partition": part,
                    "block_syms": block_syms,
                    "orbit_size": int(row["orbit_size"]),
                    "slash": row["slash"],
                })
    return buckets


def draw_mosaic_tile(f, o: dict, cx: float, cy: float, r: float = 0.62) -> None:
    n = 12
    angles = [math.radians(90.0 - k * (360.0 / n)) for k in range(n)]
    cos_v = [math.cos(a) for a in angles]
    sin_v = [math.sin(a) for a in angles]

    wire_pts = [f"({cx + r * cos_v[k]:.3f},{cy + r * sin_v[k]:.3f})" for k in range(n)]
    f.write(f"  \\draw[gray!35, line width=0.25pt] {' -- '.join(wire_pts)} -- cycle;\n")

    for blk, is_sym in zip(o["partition"], o["block_syms"]):
        col_name = "mosaicblue" if is_sym else "mosaicpink"

        if len(blk) == 1:
            vx = cx + r * cos_v[blk[0]]
            vy = cy + r * sin_v[blk[0]]
            f.write(f"  \\fill[{col_name}!80!black] ({vx:.3f},{vy:.3f}) circle (1.6pt);\n")
        elif len(blk) == 2:
            p1 = f"({cx + r * cos_v[blk[0]]:.3f},{cy + r * sin_v[blk[0]]:.3f})"
            p2 = f"({cx + r * cos_v[blk[1]]:.3f},{cy + r * sin_v[blk[1]]:.3f})"
            f.write(f"  \\draw[{col_name}, line width=1.9pt, line cap=round] {p1} -- {p2};\n")
            f.write(f"  \\draw[black!80, line width=0.35pt, line cap=round] {p1} -- {p2};\n")
        else:
            pts = [f"({cx + r * cos_v[v]:.3f},{cy + r * sin_v[v]:.3f})" for v in blk]
            f.write(f"  \\fill[{col_name}, fill opacity=0.64] {' -- '.join(pts)} -- cycle;\n")
            f.write(f"  \\draw[black!85, line width=0.40pt] {' -- '.join(pts)} -- cycle;\n")

    f.write(
        f"  \\node[anchor=north west, font=\\scriptsize\\bfseries\\sffamily, text=black!85, inner sep=0pt] "
        f"at ({cx - 1.18:.3f},{cy + 0.92:.3f}) {{{o['id']}}};\n"
    )
    f.write(
        f"  \\node[anchor=south east, font=\\scriptsize\\sffamily, text=black!55, inner sep=0pt] "
        f"at ({cx + 1.18:.3f},{cy - 0.90:.3f}) {{{o['orbit_size']}}};\n"
    )


def generate_plates(buckets: Dict[str, List[dict]], out_tex: str, cols: int = 6, rows_per_page: int = 10) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out_tex)), exist_ok=True)
    per_page = cols * rows_per_page
    pitch_x = 2.90
    pitch_y = 2.45
    r = 0.62

    page_counter = 0
    total_mosaics = sum(len(buckets[lbl]) for lbl, _, _ in SHAPES_ORDERED)

    with open(out_tex, "w", encoding="utf-8") as f:
        f.write("% Auto-generated visual plates for proper uniform Z_12 composition mosaics\n")
        f.write("\\documentclass[11pt,a4paper]{article}\n")
        f.write("\\usepackage[margin=1.2cm]{geometry}\n")
        f.write("\\usepackage{amsmath,amssymb}\n")
        f.write("\\usepackage{tikz}\n")
        f.write("\\usepackage{xcolor}\n")
        f.write("\\definecolor{mosaicblue}{RGB}{74, 128, 196}\n")
        f.write("\\definecolor{mosaicpink}{RGB}{224, 102, 102}\n")
        f.write("\\pagestyle{empty}\n")
        f.write("\\begin{document}\n\n")

        for lbl, _, title in SHAPES_ORDERED:
            mosaics = buckets[lbl]
            shape_pages = math.ceil(len(mosaics) / per_page)
            start_page = page_counter + 1
            end_page = page_counter + shape_pages
            print(f"  {lbl:<6} : {len(mosaics):>4} mosaics -> {shape_pages:>2} plate(s) (pages {start_page}-{end_page})")

            for sp in range(shape_pages):
                page_counter += 1
                start_idx = sp * per_page
                end_idx = min(start_idx + per_page, len(mosaics))
                chunk = mosaics[start_idx:end_idx]

                f.write(
                    f"% Plate Page {page_counter} | {title} "
                    f"(items {start_idx + 1}..{end_idx} of {len(mosaics)})\n"
                )
                f.write("\\noindent\\makebox[\\textwidth][c]{\\begin{tikzpicture}[scale=1.0]\n")

                for idx_in_page, o in enumerate(chunk):
                    c = idx_in_page % cols
                    row = idx_in_page // cols
                    cx = c * pitch_x
                    cy = -(row * pitch_y)
                    draw_mosaic_tile(f, o, cx, cy, r)

                f.write("\\end{tikzpicture}}\\clearpage\n\n")

        f.write("\\end{document}\n")

    print(f"Wrote {page_counter} pages ({total_mosaics} mosaics) to {out_tex}")


def main() -> None:
    args = parse_args()
    print(f"Loading proper uniform Z_12 mosaics from {args.mosaics_tsv}...")
    buckets = load_z12_uniform_mosaics(args.mosaics_tsv)
    generate_plates(buckets, args.output_tex, cols=args.cols, rows_per_page=args.rows)


if __name__ == "__main__":
    main()
