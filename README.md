# Atlases of Cyclic Composition Mosaics

A collection of comprehensive cartographic monographs, algebraic classifications, and discrete geometry atlases exploring cyclic lattices, polygon orbits, and uniform composition mosaics on $\mathbb{Z}\_n$.

## Volumes

1. **`polyatlas/` — The Polygonal Burnsidean**
   * *An Atlas of Inscribed Polygons from* $\mathbb{Z}\_1$ *to* $\mathbb{Z}\_{16}$ (113 pages).
   * Complete algebraic classification of all dihedral orbits of inscribed single polygons, evaluated via the Cauchy--Frobenius bracelet generating polynomial $CF\_n(x)$ alongside cyclic necklace polynomials $N\_n(x)$.
   * Includes 19-column generating function coefficient tables ($n=1 \dots 16$), machine-readable polygon manifests (`inngons.tsv`, `inngons.csv`), and circular stride classification.

2. **`unimosatlas/` — Hexadecality: The Atlas of Hexadecagonal Compositions**
   * *Affine Macro-Orbits and Galois Multiplier Symmetries on* $\mathbb{Z}\_{16}$ (291 pages, December 2026).
   * Exhaustive cartography of **uniform composition mosaics**—set partitions where every block possesses identical cardinality ($z\_d^k$, with $n = dk$). Section 1.2 establishes the general modulus-determination theorem for affine polymer sizes ($|G\_{\text{macro}}(n)| = \varphi(n)/2$). Main chapters catalogue $\mathbb{Z}\_{16}$ ($z\_4^4$, $83{,}488$ dihedral comosaics in $21{,}030$ affine macro-orbits); Appendix A surveys sister universes $\mathbb{Z}\_4$ ($z\_2^2$, 2 monomers), $\mathbb{Z}\_9$ ($z\_3^3$, 25 comosaics in 1 monomer + 8 trimers), and the complete non-square $\mathbb{Z}\_{12}$ uniform universe across all four proper shapes ($z\_6^2, z\_4^3, z\_3^4, z\_2^6$: $1{,}599$ mosaics in 221 monomers + 689 dimers = 910 macro-orbits across 33 plates).
   * Full visual cartouches, Galois dilation cycles ($\mu\_3, \mu\_7, \mu\_5$), dihedral stabiliser classifications, chord dispersion energies, relational polygon bridges into `polyatlas` (`z4_*`, `z9_*`, `z12_*`, `z16_*`), and an interlocking percussion suite (`midipartner` for MIDI and `xmusicpartner` for W3C MusicXML score engraving, documented in [`tools/PERCUSSION_SUITE.md`](tools/PERCUSSION_SUITE.md)).

3. **`allmosatlas/` — An Atlas of Composition Mosaics**
   * *Dihedral Lattices from* $\mathbb{Z}\_1$ *to* $\mathbb{Z}\_9$ *and Uniform Mosaics of* $\mathbb{Z}\_{12}$ (86 pages, December 2026).
   * Exhaustive combinatorial census, algebraic classification, and visual cartography of all **1,859** non-equivalent dihedral composition mosaics across 26,442 set partitions for $\mathbb{Z}\_1..\mathbb{Z}\_9$ (governed by Bell numbers $B\_1 \dots B\_9$, realising OEIS sequence A084708), plus a 28-plate bonus gallery (Section 3.6) of all **1,599** proper uniform dodecagonal mosaics on $\mathbb{Z}\_{12}$ ($z\_6^2, z\_4^3, z\_3^4, z\_2^6$).
   * 61 high-density vector plates (10 plates for $\mathbb{Z}\_1..\mathbb{Z}\_8$, 23 plates for $\mathbb{Z}\_9$, and 28 plates for uniform $\mathbb{Z}\_{12}$) displaying pure shaded geometric tilings, generalising cyclic lattice combinatorics, Faà di Bruno multinomial shape stratification, Singleton Shattering Duality, bilateral block symmetries, and the emergence of chirality at $\mathbb{Z}\_6$.
   * Comprehensive tabular censuses encompassing all 914 partition shapes and $382{,}030{,}946$ mosaics across $\mathbb{Z}\_1..\mathbb{Z}\_{16}$, detailed shape inventory for $\mathbb{Z}\_1..\mathbb{Z}\_{12}$ across 271 shapes, and machine-readable relational datasets (`mosaics.tsv`, `mosaic_blocks.tsv`) containing 219,467 mosaics and 1,202,459 block embeddings bridging directly into `polyatlas`.
