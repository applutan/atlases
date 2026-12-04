#!/usr/bin/env python3
"""
generate_z12_relational_data.py - Relational Mosaic-Composition Bridge for the
D_12 Uniform Universe (z_6^2, z_4^3, z_3^4, z_2^6 on Z_12).

Produces normalised, greppable TSV relational datasets matching the exact
unimosatlas schema of z4_*, z9_*, and z16_*:
  - unimosatlas/data/z12_mosaics.tsv       (1,599 dihedral comosaics across 910 macro-orbits)
  - unimosatlas/data/z12_mosaic_blocks.tsv (7,137 constituent block embeddings linked to polyatlas)

Includes --verify to check 100% bijective invertibility of every block manifest
and polygon-class coverage across Z_12 hexachords, tetrachords, trichords, and dyads.

Author: Gemma Knee & Antigra Vitti
Date: December 2026
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple


SHAPES = [
    ("(6,6)", "z62", 2),
    ("(4,4,4)", "z43", 3),
    ("(3,3,3,3)", "z34", 4),
    ("(2,2,2,2,2,2)", "z26", 6),
]


def load_polyatlas_z12(inngons_path: Path) -> Dict[Tuple[int, ...], Dict[str, Any]]:
    poly_map: Dict[Tuple[int, ...], Dict[str, Any]] = {}
    with open(inngons_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 7 or not parts[2].isdigit() or int(parts[2]) != 12:
                continue
            comp, class_id, _, k_str, subset_slash, orb_sz, is_achiral = parts[:7]
            clean = subset_slash.strip("/")
            subset_tuple = () if not clean else tuple(int(ch, 16) for ch in clean)
            poly_map[subset_tuple] = {
                "class_id": class_id,
                "composition": comp,
                "k": int(k_str),
                "is_achiral": bool(int(is_achiral)),
                "orbit_size": int(orb_sz),
            }
    return poly_map


def canonicalise_subset(subset: Sequence[int], n: int = 12) -> Tuple[int, ...]:
    best = None
    for a in (1, n - 1):
        for b in range(n):
            cand = tuple(sorted((a * x + b) % n for x in subset))
            if best is None or cand < best:
                best = cand
    assert best is not None
    return best


def canonical_mosaic_key(blocks: List[List[int]], n: int = 12) -> Tuple[Tuple[int, ...], ...]:
    best = None
    for sgn in (1, -1):
        for shift in range(n):
            cand = tuple(sorted(tuple(sorted((sgn * v + shift) % n for v in b)) for b in blocks))
            if best is None or cand < best:
                best = cand
    assert best is not None
    return best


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


def get_block_strides_hex(block: Sequence[int], n: int = 12) -> str:
    sb = sorted(block)
    m = len(sb)
    strides = [(sb[(i + 1) % m] - sb[i]) % n for i in range(m)]
    return "".join(f"{s:X}" for s in strides)


def analyze_block_embedding(block: Sequence[int], poly_map: Dict[Tuple[int, ...], Dict[str, Any]]) -> Dict[str, Any]:
    sb = sorted(block)
    canon_sub = canonicalise_subset(sb, 12)
    p_info = poly_map[canon_sub]
    poly_class = p_info["class_id"]
    canon_comp = p_info["composition"]
    realised_comp = get_block_strides_hex(sb, 12)
    root = sb[0]

    direct_match = any(tuple(sorted((x + b) % 12 for x in canon_sub)) == tuple(sb) for b in range(12))
    chirality = "+" if p_info["is_achiral"] else ("+" if direct_match else "-")
    token = f"{poly_class}@{root:X}{chirality}:{realised_comp}"
    return {
        "poly_class": poly_class,
        "canon_comp": canon_comp,
        "realised_comp": realised_comp,
        "root": f"{root:X}",
        "chirality": chirality,
        "manifest_token": token,
    }


def format_polygon_profile(class_list: List[str]) -> str:
    counts: Dict[str, int] = defaultdict(int)
    for c in class_list:
        counts[c] += 1
    sorted_classes = sorted(counts.keys(), key=lambda s: tuple(int(p) for p in s.split("-")))
    return "+".join(c if counts[c] == 1 else f"{counts[c]}x{c}" for c in sorted_classes)


def format_slash(blocks: Sequence[Sequence[int]]) -> str:
    return "/" + "/".join("".join(f"{x:X}" for x in sorted(b)) for b in blocks) + "/"


def invert_manifest_token(token: str, n: int = 12) -> List[int]:
    m = re.match(r"^([0-9]+-[0-9]+)@([0-9A-Fa-f]+)([\+\-]):([0-9A-Fa-f]+)$", token)
    if not m:
        raise ValueError(f"Malformed manifest token: {token}")
    _, root_str, _, strides_str = m.groups()
    curr = int(root_str, 16)
    verts = [curr]
    for ch in strides_str[:-1]:
        curr = (curr + int(ch, 16)) % n
        verts.append(curr)
    return sorted(verts)


def load_shape_items(tsv_path: Path, shape_str: str) -> List[dict]:
    items = []
    with open(tsv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            if row["n"] == "12" and row["shape"] == shape_str:
                blocks = [[int(ch, 16) for ch in b] for b in row["slash"].strip("/").split("/")]
                ck = canonical_mosaic_key(blocks, 12)
                canon_blocks = [list(b) for b in ck]
                items.append({
                    "allmos_id": int(row["id"]),
                    "blocks": canon_blocks,
                    "orbit_size": int(row["orbit_size"]),
                    "s_count": int(row["s_count"]),
                    "energy": int(row["energy"]),
                    "strides": tuple(sorted(block_canonical_strides(b, 12) for b in canon_blocks)),
                    "canon_key": ck,
                })
    return items


def classify_shape(items: List[dict], shape_tag: str) -> Tuple[List[dict], List[Tuple[dict, dict]]]:
    by_key = {m["canon_key"]: m for m in items}
    monomers: List[dict] = []
    dimers: List[Tuple[dict, dict]] = []
    seen = set()

    for m in items:
        ck = m["canon_key"]
        if ck in seen:
            continue
        img_ck = canonical_mosaic_key([[(5 * v) % 12 for v in b] for b in m["blocks"]], 12)
        if img_ck == ck:
            monomers.append(m)
            seen.add(ck)
        else:
            partner = by_key[img_ck]
            if shape_tag == "z62":
                km = (-m["s_count"], -m["energy"], m["allmos_id"])
                kp = (-partner["s_count"], -partner["energy"], partner["allmos_id"])
            else:
                km = (-m["energy"], -m["s_count"], m["strides"], m["canon_key"])
                kp = (-partner["energy"], -partner["s_count"], partner["strides"], partner["canon_key"])
            dimers.append((m, partner) if km <= kp else (partner, m))
            seen.add(ck)
            seen.add(img_ck)

    if shape_tag == "z62":
        monomers.sort(key=lambda x: (x["orbit_size"], -x["s_count"], -x["energy"], x["allmos_id"]))
        dimers.sort(key=lambda ab: (ab[0]["orbit_size"], -ab[0]["s_count"], -ab[0]["energy"], ab[0]["allmos_id"]))
    else:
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Z_12 uniform relational TSV datasets for unimosatlas.")
    parser.add_argument(
        "--inngons-tsv",
        type=Path,
        default=Path("/home/paul/gemai/atlases/polyatlas/data/inngons.tsv"),
    )
    parser.add_argument(
        "--allmos-tsv",
        type=Path,
        default=Path("/home/paul/gemai/atlases/allmosatlas/data/mosaics.tsv"),
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("/home/paul/gemai/atlases/unimosatlas/data"),
    )
    parser.add_argument("--verify", action="store_true", help="Verify manifest bijectivity and class coverage.")
    args = parser.parse_args()

    poly_map = load_polyatlas_z12(args.inngons_tsv)
    print(f"Loaded {len(poly_map)} Z_12 polygon classes from {args.inngons_tsv}")

    mosaics_rows: List[List[Any]] = []
    blocks_rows: List[List[Any]] = []
    seen_classes_by_k: Dict[int, set] = defaultdict(set)
    total_classes_by_k: Dict[int, int] = defaultdict(int)
    for info in poly_map.values():
        total_classes_by_k[info["k"]] += 1

    for shape_str, shape_tag, n_blocks in SHAPES:
        items = load_shape_items(args.allmos_tsv, shape_str)
        monomers, dimers = classify_shape(items, shape_tag)
        k_val = 12 // n_blocks
        print(f"  {shape_tag}: {len(items)} mosaics -> {len(monomers)} monomers + {len(dimers)} dimers = {len(monomers)+len(dimers)} macro-orbits")

        def emit_record(orbit_id: str, macro_id: str, otype: str, phase: int, mult: int, is_prim: int, m: dict) -> None:
            part = m["blocks"]
            stab_sz = 24 // m["orbit_size"]
            sig = "[" + "".join("s" if is_block_symmetric(b, 12) else "n" for b in part) + "]"
            p_slash = format_slash(part)
            emb_list = [analyze_block_embedding(b, poly_map) for b in part]
            poly_profile = format_polygon_profile([e["poly_class"] for e in emb_list])
            block_manifest = "/".join(e["manifest_token"] for e in emb_list)

            if args.verify:
                reconstructed = [invert_manifest_token(tok, 12) for tok in block_manifest.split("/")]
                if reconstructed != [sorted(b) for b in part]:
                    raise AssertionError(f"Manifest invertibility failed for {orbit_id}: {reconstructed} != {part}")

            mosaics_rows.append([
                orbit_id, macro_id, shape_tag, otype, phase, mult, is_prim,
                m["orbit_size"], stab_sz, m["s_count"], m["energy"], sig,
                p_slash, poly_profile, block_manifest, m["allmos_id"],
            ])
            for b_idx, (b, emb) in enumerate(zip(part, emb_list), 1):
                seen_classes_by_k[k_val].add(emb["poly_class"])
                blocks_rows.append([
                    orbit_id, macro_id, shape_tag, phase, mult, is_prim, b_idx,
                    " ".join(str(v) for v in sorted(b)),
                    emb["poly_class"], emb["canon_comp"], emb["realised_comp"],
                    emb["root"], emb["chirality"], emb["manifest_token"],
                ])

        for idx, m in enumerate(monomers, 1):
            mid = f"{shape_tag}:M{idx}"
            emit_record(mid, mid, "Monomer", 1, 1, 1, m)
        for idx, (m1, m2) in enumerate(dimers, 1):
            mid = f"{shape_tag}:D{idx}"
            emit_record(f"{mid}.1", mid, "Dimer", 1, 1, 1, m1)
            emit_record(f"{mid}.2", mid, "Dimer", 2, 5, 0, m2)

    m_path = args.out_dir / "z12_mosaics.tsv"
    b_path = args.out_dir / "z12_mosaic_blocks.tsv"
    args.out_dir.mkdir(parents=True, exist_ok=True)

    with open(m_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow([
            "orbit_id", "macro_id", "shape", "oligomer_type", "phase", "dilation_mult", "is_primary",
            "orbit_size", "stab_size", "s_sym", "energy", "chirality_sig",
            "partition", "poly_profile", "block_manifest", "allmos_id",
        ])
        w.writerows(mosaics_rows)

    with open(b_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow([
            "orbit_id", "macro_id", "shape", "phase", "dilation_mult", "is_primary", "block_idx",
            "vertices", "poly_class", "canon_comp", "realised_comp", "root", "chirality", "manifest_token",
        ])
        w.writerows(blocks_rows)

    print(f"Wrote {m_path} ({len(mosaics_rows)} comosaic rows)")
    print(f"Wrote {b_path} ({len(blocks_rows)} block rows)")
    if args.verify:
        print("Manifest bijectivity check: 100% PASSED")
        for k_val in (6, 4, 3, 2):
            print(f"  k={k_val} polygon class coverage: {len(seen_classes_by_k[k_val])}/{total_classes_by_k[k_val]}")


if __name__ == "__main__":
    main()
