#!/usr/bin/env python3
"""
z12_uniform_plate_audit.py

Audits the four proper uniform composition mosaic shapes on Z_12
(z_2^6, z_3^4, z_4^3, z_6^2) from allmosatlas/data/mosaics.tsv:
  - Dihedral orbit counts (#o) and raw partition counts (#p)
  - Affine (Galois multiplier mu_5) macro-orbit decomposition into monomers and dimers
  - Exact plate page counts under allmosatlas (60/page), polyatlas (48 first + 54 cont.),
    and unimosatlas dimer-plate (25 dimers/page = 50 mosaics/page) layouts.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PRIVATEPY = Path.home() / "gemai" / "privatepy"
if str(PRIVATEPY) not in sys.path:
    sys.path.insert(0, str(PRIVATEPY))

try:
    import presenter
except ImportError:
    presenter = None

UNIFORM_Z12_SHAPES: List[Tuple[str, str]] = [
    ("z_2^6", "(2,2,2,2,2,2)"),
    ("z_3^4", "(3,3,3,3)"),
    ("z_4^3", "(4,4,4)"),
    ("z_6^2", "(6,6)"),
]


def canonical_dihedral_key(blocks: List[List[int]], n: int = 12) -> Tuple[Tuple[int, ...], ...]:
    """Return lexicographically minimal canonical representation of a partition under D_n."""
    best = None
    for sgn in (1, -1):
        for shift in range(n):
            cand = tuple(sorted(tuple(sorted((sgn * v + shift) % n for v in b)) for b in blocks))
            if best is None or cand < best:
                best = cand
    assert best is not None
    return best


def apply_multiplier(blocks: List[List[int]], a: int = 5, n: int = 12) -> List[List[int]]:
    return [[(a * v) % n for v in b] for b in blocks]


def pages_polyatlas(count: int, first_cap: int = 48, cont_cap: int = 54) -> int:
    if count <= 0:
        return 0
    if count <= first_cap:
        return 1
    return 1 + math.ceil((count - first_cap) / cont_cap)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Audit dihedral/affine counts and plate page totals for uniform Z_12 mosaic shapes."
    )
    parser.add_argument(
        "--mosaics-tsv",
        type=Path,
        default=Path("/home/paul/gemai/atlases/allmosatlas/data/mosaics.tsv"),
        help="Path to allmosatlas mosaics.tsv",
    )
    parser.add_argument(
        "--per-page",
        type=int,
        default=60,
        help="Mosaics per plate in allmosatlas standard grid (default: 60 = 6x10)",
    )
    parser.add_argument(
        "--dimers-per-page",
        type=int,
        default=25,
        help="Dimers per plate in unimosatlas dimer grid (default: 25 = 5x5)",
    )
    parser.add_argument(
        "--style",
        choices=["plain", "unicode", "markdown"],
        default="unicode",
        help="Table output style (default: unicode)",
    )
    parser.add_argument("--unicode", action="store_true", help="Shortcut for --style unicode")
    parser.add_argument("--markdown", action="store_true", help="Shortcut for --style markdown")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()

    style = "markdown" if args.markdown else ("unicode" if args.unicode else args.style)
    target_shapes = {s: lbl for lbl, s in UNIFORM_Z12_SHAPES}
    buckets: Dict[str, List[Tuple[int, List[List[int]]]]] = {lbl: [] for lbl, _ in UNIFORM_Z12_SHAPES}

    with open(args.mosaics_tsv, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            if row["n"] != "12":
                continue
            shp = row["shape"]
            if shp in target_shapes:
                lbl = target_shapes[shp]
                blocks = [[int(ch, 16) for ch in b] for b in row["slash"].strip("/").split("/")]
                buckets[lbl].append((int(row["orbit_size"]), blocks))

    rows: List[Dict[str, Any]] = []
    tot_p = tot_o = tot_mono = tot_dimer = tot_aff = 0
    tot_p60 = tot_ppoly = tot_puni = 0

    for lbl, shp in UNIFORM_Z12_SHAPES:
        items = buckets[lbl]
        num_o = len(items)
        num_p = sum(osize for osize, _ in items)

        # Compute exact mu_5 monomer/dimer decomposition
        canon_map = {}
        for _, blks in items:
            ck = canonical_dihedral_key(blks, 12)
            canon_map[ck] = blks

        monomers = 0
        dimers_double = 0
        for ck, blks in canon_map.items():
            img_ck = canonical_dihedral_key(apply_multiplier(blks, 5, 12), 12)
            if img_ck == ck:
                monomers += 1
            else:
                dimers_double += 1
        assert dimers_double % 2 == 0
        dimers = dimers_double // 2
        aff_orbits = monomers + dimers

        p60 = math.ceil(num_o / args.per_page)
        rem60 = num_o % args.per_page or args.per_page
        ppoly = pages_polyatlas(num_o, 48, 54)
        puni_mono = math.ceil(monomers / args.per_page) if monomers else 0
        puni_dim = math.ceil(dimers / args.dimers_per_page) if dimers else 0
        puni = puni_mono + puni_dim

        tot_p += num_p
        tot_o += num_o
        tot_mono += monomers
        tot_dimer += dimers
        tot_aff += aff_orbits
        tot_p60 += p60
        tot_ppoly += ppoly
        tot_puni += puni

        rows.append({
            "shape": lbl,
            "raw_p": f"{num_p:,}",
            "dihedral_o": f"{num_o:,}",
            "monomers": monomers,
            "dimers": dimers,
            "aff_orbits": aff_orbits,
            "pages_60": f"{p60} ({rem60}/60 last)",
            "pages_poly": ppoly,
            "pages_uni": f"{puni} ({puni_mono}m+{puni_dim}d)",
        })

    packed_60 = math.ceil(tot_o / args.per_page)
    packed_60_rem = tot_o % args.per_page or args.per_page
    packed_uni_mono = math.ceil(tot_mono / args.per_page)
    packed_uni_dim = math.ceil(tot_dimer / args.dimers_per_page)

    summary = {
        "input_tsv": str(args.mosaics_tsv),
        "per_page_allmos": args.per_page,
        "dimers_per_page_unimos": args.dimers_per_page,
        "shapes": rows,
        "totals": {
            "raw_partitions": tot_p,
            "dihedral_mosaics": tot_o,
            "monomers": tot_mono,
            "dimers": tot_dimer,
            "affine_macro_orbits": tot_aff,
            "pages_60_separate": tot_p60,
            "pages_60_packed": packed_60,
            "pages_60_packed_last": packed_60_rem,
            "pages_poly_separate": tot_ppoly,
            "pages_uni_separate": tot_puni,
            "pages_uni_packed": packed_uni_mono + packed_uni_dim,
        },
    }

    if args.json:
        print(json.dumps(summary, indent=2))
        return

    print("=====================================================================================================")
    print(" Z_12 PROPER UNIFORM MOSAICS: DIHEDRAL & AFFINE (mu_5) PLATE PAGE AUDIT")
    print("=====================================================================================================")
    print(f" Source   : {args.mosaics_tsv}")
    print(f" Layouts  : allmosatlas = {args.per_page}/page (6x10) | polyatlas = 48+54n | unimosatlas = {args.per_page}m / {args.dimers_per_page}d")
    print()

    headers = ["Shape", "#p (Partitions)", "#o (D_12)", "Monomers", "Dimers", "Aff(Z_12)", "allmos (60/p)", "poly (48+54)", "unimos (m+d)"]
    keys = ["shape", "raw_p", "dihedral_o", "monomers", "dimers", "aff_orbits", "pages_60", "pages_poly", "pages_uni"]
    footer = [
        "TOTAL (sep.)",
        f"{tot_p:,}",
        f"{tot_o:,}",
        str(tot_mono),
        str(tot_dimer),
        str(tot_aff),
        f"{tot_p60} pp",
        f"{tot_ppoly} pp",
        f"{tot_puni} pp",
    ]
    if presenter is not None:
        print(presenter.filter_table(None, rows, headers=headers, keys=keys, footer=footer, style=style))
    else:
        for r in rows:
            print(r)

    print()
    print(f" Packed continuously (no blank tails between shapes):")
    print(f"   • allmosatlas 60/page : {packed_60} pages ({packed_60_rem}/60 on final page)")
    print(f"   • unimosatlas m+d     : {packed_uni_mono + packed_uni_dim} pages ({packed_uni_mono} monomer + {packed_uni_dim} dimer plates)")


if __name__ == "__main__":
    main()
