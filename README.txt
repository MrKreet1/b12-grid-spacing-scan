B12 ORCA examples

Files:
- b12_icosahedron.xyz — icosahedral start geometry
- b12_ring.xyz — 12-member ring start geometry
- *_preopt.inp — cheap first optimization, also writes optimized XYZ
- *_refine.inp — refinement + frequency calculation from the optimized XYZ of preopt

Recommended order:
1. Run all *_preopt.inp
2. Compare energies in outputs
3. Take the 1–2 lowest-energy structures
4. Re-run the matching *_refine.inp
5. Accept the structure as a minimum only if Freq gives no imaginary frequencies
