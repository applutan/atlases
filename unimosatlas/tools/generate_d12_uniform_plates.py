#!/usr/bin/env python3
"""
generate_d12_uniform_plates.py - Generate the complete visual plates booklet for
the remaining three proper uniform shapes of the D_12 universe on Z_12:
  - z_4^3 (tetrachords): 49 Monomers (1 plate) + 124 Dimers (5 plates) = 6 plates
  - z_3^4 (trichords):   63 Monomers (1 plate) + 325 Dimers (13 plates) = 14 plates
  - z_2^6 (dyads):       92 Monomers (2 plates) + 231 Dimers (10 plates) = 12 plates
Total: 32 plates (together with Figure A.3 for z_6^2 -> 33 visual plates covering
all 221 monomers + 689 dimers = 910 affine macro-orbits / 1,599 dihedral mosaics).

Matches unimosatlas house style:
  - 5-tier natural sorting cascade (|O| asc, s desc, E desc, strides, canonical blocks)
  - Monomer plates: 7 cols x up to 9 rows = 63 monomers/page (rounded cards, M_k + |O|)
  - Dimer plates:   5 cols x 5 rows = 25 vertical bi-cartouches/page (D_k + |O|,
                    top = higher energy canonical rep, bottom = mu_5 conjugate)
  - Colour taxonomy: mosaicblue (blue!30) for symmetric blocks, mosaicpink (red!25)
    for chiral blocks; 2-vertex chords rendered as thick blue!55 strokes + dark core.

Author: Gemma Knee & Antigra Vitti
Date: December 2026
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple


SHAPES_SPEC = [
    ("(4,4,4)", "z_4^3", "Tetrachordal Mosaics"),
    ("(3,3,3,3)", "z_3^4", "Trichordal Mosaics"),
    ("(2,2,2,2,2,2)", "z_2^6", "Dyadic Mosaics"),
]


def is_block_symmetric(block: Sequence[int], n: int = 12) -> bool:
    sb = sorted(block)
    for c in range(n):
        if sorted((-x + c) % n for x in sb) == sb:
            return True
    return False


def block_canonical_strides(block: Sequence[int], n: int = 12) -> Tuple[int, ...]:
    sb = sorted(block)
    k = len(sb)
    strides = [(sb[(i + 1) % k] - sb[i]) % n for i in range(k)]
    rots = [tuple(strides[i:] + strides[:i]) for i in range(k)]
    rev = list(reversed(strides))
    rots += [tuple(rev[i:] + rev[:i]) for i in range(k)]
    return min(rots)


def canonical_dihedral_key(blocks: List[List[int]], n: int = 12) -> Tuple[Tuple[int, ...], ...]:
    best = None
    for sgn in (1, -1):
        for shift in range(n):
            cand = tuple(sorted(tuple(sorted((sgn * v + shift) % n for v in b)) for b in blocks))
            if best is None or cand < best:
                best = cand
    assert best is not None
    return best


def get_dodecagon_coords(cx: float, cy: float, r: float) -> List[Tuple[float, float]]:
    return [
        (cx + r * math.cos(math.radians(90.0 - k * 30.0)), cy + r * math.sin(math.radians(90.0 - k * 30.0)))
        for k in range(12)
    ]


def render_mosaic_tikz(cx: float, cy: float, r: float, blocks: List[List[int]]) -> List[str]:
    lines: List[str] = []
    coords = get_dodecagon_coords(cx, cy, r)
    wire = " -- ".join(f"({x:.2f},{y:.2f})" for x, y in coords) + " -- cycle"
    lines.append(f"    \\draw[gray!42, line width=0.28pt] {wire};")

    for blk in blocks:
        sb = sorted(blk)
        sym = is_block_symmetric(sb, 12)
        if len(sb) == 2:
            p1 = f"({coords[sb[0]][0]:.2f},{coords[sb[0]][1]:.2f})"
            p2 = f"({coords[sb[1]][0]:.2f},{coords[sb[1]][1]:.2f})"
            lines.append(f"    \\draw[blue!52, line width=1.85pt, line cap=round] {p1} -- {p2};")
            lines.append(f"    \\draw[black!82, line width=0.35pt, line cap=round] {p1} -- {p2};")
            lines.append(f"    \\fill[blue!65!black] {p1} circle (0.85pt) {p2} circle (0.85pt);")
        else:
            col = "mosaicblue" if sym else "mosaicpink"
            corners = " -- ".join(f"({coords[v][0]:.2f},{coords[v][1]:.2f})" for v in sb) + " -- cycle"
            lines.append(f"    \\fill[{col}, fill opacity=0.62] {corners};")
            lines.append(f"    \\draw[black!85, line width=0.38pt] {corners};")
    return lines


def load_shape_mosaics(tsv_path: Path, shape_str: str) -> List[dict]:
    items: List[dict] = []
    with open(tsv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            if row["n"] == "12" and row["shape"] == shape_str:
                blocks = [[int(ch, 16) for ch in b] for b in row["slash"].strip("/").split("/")]
                strides = tuple(sorted(block_canonical_strides(b, 12) for b in blocks))
                ck = canonical_dihedral_key(blocks, 12)
                items.append({
                    "id": int(row["id"]),
                    "blocks": blocks,
                    "orbit_size": int(row["orbit_size"]),
                    "s_count": int(row["s_count"]),
                    "energy": int(row["energy"]),
                    "strides": strides,
                    "canon_key": ck,
                })
    return items


def classify_monomers_dimers(items: List[dict]) -> Tuple[List[dict], List[Tuple[dict, dict]]]:
    by_key = {m["canon_key"]: m for m in items}
    monomers: List[dict] = []
    dimers: List[Tuple[dict, dict]] = []
    seen = set()

    for m in items:
        ck = m["canon_key"]
        if ck in seen:
            continue
        img_blocks = [[(5 * v) % 12 for v in b] for b in m["blocks"]]
        img_ck = canonical_dihedral_key(img_blocks, 12)
        if img_ck == ck:
            monomers.append(m)
            seen.add(ck)
        else:
            partner = by_key[img_ck]
            # Higher energy on top; tie-break by s_count, strides, canon_key
            key_m = (-m["energy"], -m["s_count"], m["strides"], m["canon_key"])
            key_p = (-partner["energy"], -partner["s_count"], partner["strides"], partner["canon_key"])
            pair = (m, partner) if key_m <= key_p else (partner, m)
            dimers.append(pair)
            seen.add(ck)
            seen.add(img_ck)

    monomers.sort(key=lambda x: (x["orbit_size"], -x["s_count"], -x["energy"], x["strides"], x["canon_key"]))
    dimers.sort(
        key=lambda ab: (
            ab[0]["orbit_size"],
            -ab[0]["s_count"],
            -ab[0]["energy"],
            -ab[1]["energy"],
            ab[0]["strides"],
            ab[0]["canon_key"],
        )
    )
    return monomers, dimers


def render_monomer_page(
    monomers_slice: List[dict],
    start_idx: int,
    shape_tex: str,
    shape_title: str,
    total_monomers: int,
    cols: int = 7,
) -> List[str]:
    """Render up to 63 monomers (7 cols x 9 rows) on a single A4 plate."""
    end_idx = start_idx + len(monomers_slice) - 1
    lines: List[str] = []
    lines.append(f"% Monomer Plate: {shape_tex} M_{start_idx}..M_{end_idx}")
    lines.append("\\noindent\\makebox[\\textwidth][c]{\\begin{tikzpicture}[>=latex, line join=round, line cap=round, scale=1.0]")

    dx = 2.46
    dy = 2.46
    r = 0.72
    w_half = 1.12
    h_half = 1.08

    # Subtle plate banner aligned to grid edges
    x_left = -w_half
    x_right = (cols - 1) * dx + w_half
    lines.append(
        f"  \\node[anchor=west, font=\\small\\bfseries\\sffamily, text=blue!35!black] "
        f"at ({x_left:.2f}, {h_half + 0.48:.2f}) "
        f"{{${shape_tex}$ {shape_title} --- Affine Monomers ($M_{{{start_idx}}}$--$M_{{{end_idx}}}$ of {total_monomers})}};"
    )
    lines.append(
        f"  \\draw[gray!35, line width=0.45pt] ({x_left:.2f}, {h_half + 0.24:.2f}) -- ({x_right:.2f}, {h_half + 0.24:.2f});"
    )

    for idx, m in enumerate(monomers_slice):
        m_num = start_idx + idx
        col = idx % cols
        row = idx // cols
        cx = col * dx
        cy = -row * dy
        bx1, bx2 = cx - w_half, cx + w_half
        by1, by2 = cy - h_half, cy + h_half

        lines.append(
            f"  \\draw[draw=blue!20!black!25, fill=blue!1.5!black!0.8, rounded corners=4.5pt, line width=0.42pt] "
            f"({bx1:.2f},{by1:.2f}) rectangle ({bx2:.2f},{by2:.2f});"
        )
        lines.append(
            f"  \\node[anchor=west, fill=white, draw=blue!30!black!30, rounded corners=2pt, inner sep=1.3pt, "
            f"font=\\scriptsize\\bfseries\\sffamily] at ({bx1 + 0.12:.2f},{by2:.2f}) {{$M_{{{m_num}}}$}};"
        )
        lines.append(
            f"  \\node[anchor=east, font=\\tiny\\color{{black!55}}] at ({bx2 - 0.12:.2f},{by1 + 0.16:.2f}) {{{m['orbit_size']}}};"
        )
        lines.extend(render_mosaic_tikz(cx, cy - 0.02, r, m["blocks"]))

    lines.append("\\end{tikzpicture}}")
    return lines


def render_dimer_page(
    dimers_slice: List[Tuple[dict, dict]],
    start_idx: int,
    shape_tex: str,
    shape_title: str,
    total_dimers: int,
    cols: int = 5,
) -> List[str]:
    """Render up to 25 vertical bi-cartouches (5 cols x 5 rows) matching Chapter 3's dimers_atlas.pdf."""
    end_idx = start_idx + len(dimers_slice) - 1
    lines: List[str] = []
    lines.append(f"% Dimer Plate: {shape_tex} D_{start_idx}..D_{end_idx}")
    lines.append("\\noindent\\makebox[\\textwidth][c]{\\begin{tikzpicture}[>=latex, line join=round, line cap=round, scale=0.96]")

    dx = 3.48
    dy_row = 4.52
    dy_inner = 1.80
    r = 0.76
    w_half = 1.24
    h_top = dy_inner / 2.0 + 1.02
    h_bot = -dy_inner / 2.0 - 1.02

    x_left = -w_half
    x_right = (cols - 1) * dx + w_half
    lines.append(
        f"  \\node[anchor=west, font=\\small\\bfseries\\sffamily, text=blue!35!black] "
        f"at ({x_left:.2f}, {h_top + 0.54:.2f}) "
        f"{{${shape_tex}$ {shape_title} --- Affine Dimers ($D_{{{start_idx}}}$--$D_{{{end_idx}}}$ of {total_dimers})}};"
    )
    lines.append(
        f"  \\draw[gray!35, line width=0.45pt] ({x_left:.2f}, {h_top + 0.28:.2f}) -- ({x_right:.2f}, {h_top + 0.28:.2f});"
    )

    for idx, (top_m, bot_m) in enumerate(dimers_slice):
        d_num = start_idx + idx
        col = idx % cols
        row = idx // cols
        cx = col * dx
        cy = -row * dy_row
        bx1, bx2 = cx - w_half, cx + w_half
        by1, by2 = cy + h_bot, cy + h_top

        lines.append(
            f"  \\draw[draw=blue!20!black!25, fill=blue!1.5!black!0.8, rounded corners=6pt, line width=0.48pt] "
            f"({bx1:.2f},{by1:.2f}) rectangle ({bx2:.2f},{by2:.2f});"
        )
        lines.append(
            f"  \\node[anchor=west, fill=white, draw=blue!30!black!30, rounded corners=2.2pt, inner sep=1.6pt, "
            f"font=\\scriptsize\\bfseries\\sffamily] at ({bx1 + 0.16:.2f},{by2:.2f}) {{$D_{{{d_num}}}$}};"
        )
        lines.append(
            f"  \\node[anchor=east, font=\\tiny\\color{{black!55}}] at ({bx2 - 0.18:.2f},{by1 + 0.20:.2f}) {{{top_m['orbit_size']}}};"
        )
        lines.extend(render_mosaic_tikz(cx, cy + dy_inner / 2.0, r, top_m["blocks"]))
        lines.extend(render_mosaic_tikz(cx, cy - dy_inner / 2.0, r, bot_m["blocks"]))

    lines.append("\\end{tikzpicture}}")
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate standalone LaTeX plates booklet for D_12 uniform shapes z_4^3, z_3^4, z_2^6."
    )
    parser.add_argument(
        "--mosaics-tsv",
        type=Path,
        default=Path("/home/paul/gemai/atlases/allmosatlas/data/mosaics.tsv"),
        help="Master dihedral mosaics TSV from allmosatlas",
    )
    parser.add_argument(
        "--out-tex",
        type=Path,
        default=Path("/home/paul/gemai/atlases/unimosatlas/plates/d12_uniform_atlas.tex"),
        help="Output standalone LaTeX file for the 32-page plates booklet",
    )
    args = parser.parse_args()

    out_lines: List[str] = [
        "% Auto-generated standalone visual plates for D_12 uniform shapes z_4^3, z_3^4, z_2^6",
        "\\documentclass[11pt,a4paper]{article}",
        "\\usepackage[a4paper, left=1.4cm, right=1.4cm, top=2.4cm, bottom=1.8cm]{geometry}",
        "\\usepackage{amsmath,amssymb}",
        "\\usepackage{tikz}",
        "\\usepackage{xcolor}",
        "\\colorlet{mosaicblue}{blue!30}",
        "\\colorlet{mosaicpink}{red!25}",
        "\\pagestyle{empty}",
        "\\begin{document}",
        "",
    ]

    page_num = 0
    summary_rows: List[Tuple[str, int, int, int, int, int, int]] = []

    for shape_str, shape_tex, shape_title in SHAPES_SPEC:
        items = load_shape_mosaics(args.mosaics_tsv, shape_str)
        monomers, dimers = classify_monomers_dimers(items)

        mono_per_page = 63  # 7 x 9
        dimer_per_page = 25  # 5 x 5

        shape_start_page = page_num + 1

        # Monomer plates
        n_mono_pages = math.ceil(len(monomers) / mono_per_page)
        for p in range(n_mono_pages):
            page_num += 1
            s_idx = p * mono_per_page
            chunk = monomers[s_idx : s_idx + mono_per_page]
            if page_num > 1:
                out_lines.append("\\newpage")
            out_lines.extend(render_monomer_page(chunk, s_idx + 1, shape_tex, shape_title, len(monomers)))
            out_lines.append("")

        # Dimer plates
        n_dimer_pages = math.ceil(len(dimers) / dimer_per_page)
        for p in range(n_dimer_pages):
            page_num += 1
            s_idx = p * dimer_per_page
            chunk = dimers[s_idx : s_idx + dimer_per_page]
            out_lines.append("\\newpage")
            out_lines.extend(render_dimer_page(chunk, s_idx + 1, shape_tex, shape_title, len(dimers)))
            out_lines.append("")

        shape_end_page = page_num
        summary_rows.append(
            (shape_tex, len(monomers), n_mono_pages, len(dimers), n_dimer_pages, shape_start_page, shape_end_page)
        )

    out_lines.append("\\end{document}")
    args.out_tex.parent.mkdir(parents=True, exist_ok=True)
    args.out_tex.write_text("\n".join(out_lines) + "\n", encoding="utf-8")

    print(f"Wrote {args.out_tex} ({page_num} plates total):")
    for stex, nm, nmp, nd, ndp, sp, ep in summary_rows:
        print(
            f"  {stex:<6} | {nm:>3} monomers ({nmp}p) + {nd:>3} dimers ({ndp:>2}p) "
            f"= {nm + nd:>3} macro-orbits -> pages {sp}-{ep} ({ep - sp + 1} plates)"
        )


if __name__ == "__main__":
    main()
