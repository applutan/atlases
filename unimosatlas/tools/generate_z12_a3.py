#!/usr/bin/env python3
"""
generate_z12_a3.py - Exact Computation, Forte Audit, and TikZ Generation for
the D_12 Hexachordal Uniform Universe (z_6^2 on Z_12):
  - 35 dihedral mosaics -> 17 Monomers + 9 Dimers (26 affine macro-orbits under mu_5)

Outputs:
  - tkz/fig_d12_z62_universe.tkz (complete single-page visual plate of all 17 monomers + 9 dimers)
  - Structured Forte set-class & symmetry breakdown of all 26 macro-orbits.

Author: Gemma Knee & Antigra Vitti
Date: December 2026
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

PRIVATEPY = Path.home() / "gemai" / "privatepy"


def load_forte_lookup() -> Dict[Tuple[int, ...], Tuple[str, str]]:
    fp = PRIVATEPY / "forte_table.json"
    if not fp.exists():
        return {}
    with open(fp, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {tuple(item["prime_form"]): (item["forte_id"], item.get("common_name", "")) for item in data}


def pcset_prime_form(pcs: Sequence[int]) -> Tuple[int, ...]:
    uniq = sorted({p % 12 for p in pcs})
    if not uniq:
        return ()
    if len(uniq) == 1:
        return (0,)

    def best_normal(s: List[int]) -> Tuple[int, ...]:
        n = len(s)
        cands = []
        for i in range(n):
            rot = s[i:] + [x + 12 for x in s[:i]]
            norm = tuple(x - rot[0] for x in rot)
            key = (norm[-1],) + tuple(norm[-j] for j in range(2, n))
            cands.append((key, norm))
        cands.sort(key=lambda x: x[0])
        return cands[0][1]

    n1 = best_normal(uniq)
    inv = sorted((-p) % 12 for p in uniq)
    n2 = best_normal(inv)
    key1 = (n1[-1],) + tuple(n1[-j] for j in range(2, len(n1)))
    key2 = (n2[-1],) + tuple(n2[-j] for j in range(2, len(n2)))
    return n1 if key1 <= key2 else n2


def is_block_symmetric(block: Sequence[int], n: int = 12) -> bool:
    sb = sorted(block)
    for c in range(n):
        if sorted((-x + c) % n for x in sb) == sb:
            return True
    return False


def canonical_dihedral_key(blocks: List[List[int]], n: int = 12) -> Tuple[Tuple[int, ...], ...]:
    best = None
    for sgn in (1, -1):
        for shift in range(n):
            cand = tuple(sorted(tuple(sorted((sgn * v + shift) % n for v in b)) for b in blocks))
            if best is None or cand < best:
                best = cand
    assert best is not None
    return best


def get_polygon_vertex_coords(cx: float, cy: float, r: float, n: int = 12) -> List[Tuple[float, float]]:
    step = 360.0 / n
    return [
        (cx + r * math.cos(math.radians(90.0 - k * step)), cy + r * math.sin(math.radians(90.0 - k * step)))
        for k in range(n)
    ]


def render_mosaic_tikz(cx: float, cy: float, r: float, blocks: List[List[int]], n: int = 12) -> List[str]:
    lines = []
    coords = get_polygon_vertex_coords(cx, cy, r, n)
    wire = " -- ".join(f"({x:.2f},{y:.2f})" for x, y in coords) + " -- cycle"
    lines.append(f"    \\draw[gray!40, line width=0.25pt] {wire};")
    for blk in blocks:
        sb = sorted(blk)
        col = "mosaicblue" if is_block_symmetric(sb, n) else "mosaicpink"
        corners = " -- ".join(f"({coords[v][0]:.2f},{coords[v][1]:.2f})" for v in sb) + " -- cycle"
        lines.append(f"    \\fill[{col}, fill opacity=0.62] {corners};")
        lines.append(f"    \\draw[black!85, line width=0.35pt] {corners};")
    return lines


def strip_chiral_suffix(fid: str) -> str:
    return fid[:-1] if fid.endswith(("A", "B")) else fid


def forte_sort_key(fid: str) -> Tuple[int, int]:
    # Sort e.g. '6-Z6' before '6-Z38' numerically
    tail = fid.split("-", 1)[1].lstrip("Z")
    return (int(tail) if tail.isdigit() else 999, 0 if "Z" not in fid else 1)


def load_z62_mosaics(tsv_path: Path, forte_table: Dict[Tuple[int, ...], Tuple[str, str]]) -> List[dict]:
    items = []
    with open(tsv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            if row["n"] == "12" and row["shape"] == "(6,6)":
                blocks = [[int(ch, 16) for ch in b] for b in row["slash"].strip("/").split("/")]
                raw_fids = [strip_chiral_suffix(forte_table.get(pcset_prime_form(b), ("?", ""))[0]) for b in blocks]
                fids = sorted(set(raw_fids), key=forte_sort_key)
                cnames = [forte_table.get(pcset_prime_form(b), ("?", ""))[1] for b in blocks]
                cname = next((c for c in cnames if c), "")
                b0_pf = pcset_prime_form(blocks[0])
                b0_m5_pf = pcset_prime_form([(5 * v) % 12 for v in blocks[0]])
                m5_block_action = "fixes-classes" if b0_pf == b0_m5_pf else "swaps-Z-pair"
                items.append({
                    "id": int(row["id"]),
                    "blocks": blocks,
                    "slash": row["slash"],
                    "orbit_size": int(row["orbit_size"]),
                    "s_count": int(row["s_count"]),
                    "energy": int(row["energy"]),
                    "chirality": row["chirality"],
                    "canon_key": canonical_dihedral_key(blocks, 12),
                    "forte_pair": "/".join(fids),
                    "is_z_pair": len(fids) == 2,
                    "m5_block_action": m5_block_action,
                    "common_name": cname,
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
            # Order dimer pair by 5-tier natural cascade: higher s_count, higher energy, lower id
            key_m = (-m["s_count"], -m["energy"], m["id"])
            key_p = (-partner["s_count"], -partner["energy"], partner["id"])
            pair = (m, partner) if key_m <= key_p else (partner, m)
            dimers.append(pair)
            seen.add(ck)
            seen.add(img_ck)

    # Sort monomers and dimers by 5-tier natural cascade: |O| asc, s desc, E desc, id asc
    monomers.sort(key=lambda x: (x["orbit_size"], -x["s_count"], -x["energy"], x["id"]))
    dimers.sort(key=lambda ab: (ab[0]["orbit_size"], -ab[0]["s_count"], -ab[0]["energy"], ab[0]["id"]))
    return monomers, dimers


def write_z62_tikz(monomers: List[dict], dimers: List[Tuple[dict, dict]], out_path: Path) -> None:
    lines = [
        "% TikZ Plate: The Complete z_6^2 Hexachordal Uniform Universe on Z_12",
        "% 17 Monomers (M1..M17) + 9 Dimers (D1..D9) under mu_5: x -> 5x (mod 12)",
        "\\begin{tikzpicture}[>=latex, line join=round, line cap=round, scale=1.0]",
        "",
        "  % Section Banner: 17 Monomers",
        "  \\node[anchor=west, font=\\small\\bfseries\\sffamily, text=blue!35!black] at (0.0, 0.55) {17 Affine Monomers ($\\mu_5$-invariant hexachordal mosaics)};",
    ]

    # Top band: 17 Monomers in 3 rows (6 + 6 + 5), width ~ 16.2 cm
    r_m = 0.62
    dx_m = 2.75
    dy_m = 2.24
    for idx, m in enumerate(monomers):
        row = idx // 6
        col = idx % 6
        cx = 1.25 + col * dx_m
        cy = -0.88 - row * dy_m
        bx1, bx2 = cx - 1.18, cx + 1.18
        by1, by2 = cy - 0.96, cy + 0.92

        lines.append(f"  % Monomer M{idx+1} (ID {m['id']}, {m['forte_pair']}, |O|={m['orbit_size']})")
        lines.append(f"  \\draw[draw=blue!20!black!25, fill=blue!1.5!black!0.8, rounded corners=4pt, line width=0.4pt] ({bx1:.2f},{by1:.2f}) rectangle ({bx2:.2f},{by2:.2f});")
        lines.append(f"  \\node[anchor=west, fill=white, draw=blue!30!black!30, rounded corners=1.5pt, inner sep=1.2pt, font=\\scriptsize\\bfseries\\sffamily] at ({bx1 + 0.12:.2f},{by2:.2f}) {{$M_{{{idx+1}}}$}};")
        lines.append(f"  \\node[anchor=east, font=\\tiny\\color{{black!55}}] at ({bx2 - 0.12:.2f},{by2 - 0.16:.2f}) {{$|O|={m['orbit_size']}$}};")
        lines.append(f"  \\node[font=\\tiny\\sffamily, text=black!70] at ({cx:.2f},{by1 + 0.16:.2f}) {{{m['forte_pair']}}};")
        lines.extend(render_mosaic_tikz(cx, cy + 0.06, r_m, m["blocks"], 12))

    # Divider & Banner for 9 Dimers
    y_div = -7.35
    lines.append("")
    lines.append(f"  \\draw[gray!35, line width=0.5pt] (0.0,{y_div:.2f}) -- (16.20,{y_div:.2f});")
    lines.append(f"  \\node[anchor=west, font=\\small\\bfseries\\sffamily, text=blue!35!black] at (0.0,{y_div - 0.45:.2f}) {{9 Affine Dimers ($\\mu_1 \\leftrightarrow \\mu_5$ pairs)}};")

    # Bottom band: 9 Dimers in 3 rows x 3 cols of horizontal 2-strips, width ~ 16.2 cm
    r_d = 0.62
    dx_d = 5.55
    dy_d = 2.40
    for idx, (m1, m2) in enumerate(dimers):
        row = idx // 3
        col = idx % 3
        cx_mid = 2.55 + col * dx_d
        cy = (y_div - 1.90) - row * dy_d
        cx1 = cx_mid - 1.18
        cx2 = cx_mid + 1.18
        bx1, bx2 = cx_mid - 2.48, cx_mid + 2.48
        by1, by2 = cy - 0.98, cy + 0.94

        lines.append(f"  % Dimer D{idx+1}: {m1['forte_pair']} <-> {m2['forte_pair']} (|O|={m1['orbit_size']})")
        lines.append(f"  \\draw[draw=blue!20!black!25, fill=blue!1.5!black!0.8, rounded corners=5pt, line width=0.45pt] ({bx1:.2f},{by1:.2f}) rectangle ({bx2:.2f},{by2:.2f});")
        lines.append(f"  \\node[anchor=west, fill=white, draw=blue!30!black!30, rounded corners=1.5pt, inner sep=1.3pt, font=\\scriptsize\\bfseries\\sffamily] at ({bx1 + 0.14:.2f},{by2:.2f}) {{$D_{{{idx+1}}}$}};")
        lines.append(f"  \\node[anchor=east, font=\\tiny\\color{{black!55}}] at ({bx2 - 0.14:.2f},{by2 - 0.16:.2f}) {{$|O|={m1['orbit_size']}$}};")
        lines.append(f"  \\draw[<->, gray!65, line width=0.5pt] ({cx_mid - 0.34:.2f},{cy + 0.06:.2f}) -- ({cx_mid + 0.34:.2f},{cy + 0.06:.2f});")
        lines.append(f"  \\node[font=\\tiny, text=gray!75] at ({cx_mid:.2f},{cy + 0.26:.2f}) {{$\\mu_5$}};")
        lines.append(f"  \\node[font=\\tiny\\sffamily, text=black!70] at ({cx1:.2f},{by1 + 0.16:.2f}) {{{m1['forte_pair']}}};")
        lines.append(f"  \\node[font=\\tiny\\sffamily, text=black!70] at ({cx2:.2f},{by1 + 0.16:.2f}) {{{m2['forte_pair']}}};")
        lines.extend(render_mosaic_tikz(cx1, cy + 0.06, r_d, m1["blocks"], 12))
        lines.extend(render_mosaic_tikz(cx2, cy + 0.06, r_d, m2["blocks"], 12))

    lines.append("\\end{tikzpicture}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate D_12 z_6^2 TikZ figure and Forte audit for Appendix A.3.")
    parser.add_argument(
        "--mosaics-tsv",
        type=Path,
        default=Path("/home/paul/gemai/atlases/allmosatlas/data/mosaics.tsv"),
    )
    parser.add_argument(
        "--output-tkz",
        type=Path,
        default=Path("/home/paul/gemai/atlases/unimosatlas/tkz/fig_d12_z62_universe.tkz"),
    )
    args = parser.parse_args()

    forte_table = load_forte_lookup()
    items = load_z62_mosaics(args.mosaics_tsv, forte_table)
    monomers, dimers = classify_monomers_dimers(items)
    write_z62_tikz(monomers, dimers, args.output_tkz)

    print(f"Loaded {len(items)} z_6^2 mosaics -> {len(monomers)} monomers + {len(dimers)} dimers = {len(monomers)+len(dimers)} macro-orbits")
    print("\n=== 17 MONOMERS (mu_5-invariant) ===")
    for idx, m in enumerate(monomers, 1):
        ztag = m["m5_block_action"] if m["is_z_pair"] else "self-comp"
        print(f"  M{idx:<2} | ID={m['id']:<3} | |O|={m['orbit_size']:<2} | s={m['s_count']} | E={m['energy']:<3} | {m['forte_pair']:<12} | {ztag:<13} | {m['slash']:<15} | {m['common_name']}")
    print("\n=== 9 DIMERS (mu_1 <-> mu_5) ===")
    for idx, (a, b) in enumerate(dimers, 1):
        print(f"  D{idx:<2} | |O|={a['orbit_size']:<2} | {a['forte_pair']:<13} ({a['slash']})  <->  {b['forte_pair']:<13} ({b['slash']})")


if __name__ == "__main__":
    main()
