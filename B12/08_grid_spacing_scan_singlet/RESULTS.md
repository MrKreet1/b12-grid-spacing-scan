# B12 Grid Spacing Scan

## Setup
- Initial structure: 12 boron atoms on a 3x2x2 rectangular grid, charge 0, multiplicity 1
- Coordinate pattern for spacing d: (0,0,0), (d,0,0), (2d,0,0), (0,d,0), (d,d,0), (2d,d,0), (0,0,d), (d,0,d), (2d,0,d), (0,d,d), (d,d,d), (2d,d,d)
- Scan spacings (A): 2.00, 2.50, 3.00, 3.50, 4.00, 5.00
- ORCA scan method: `! r2SCAN-3c TightSCF Opt XYZFILE`
- ORCA frequency check: `! r2SCAN-3c TightSCF Freq XYZFILE`

## Example Start Coordinates For d = 5.00 A

| Atom | x | y | z |
|---|---:|---:|---:|
| B1 | 0.00 | 0.00 | 0.00 |
| B2 | 5.00 | 0.00 | 0.00 |
| B3 | 10.00 | 0.00 | 0.00 |
| B4 | 0.00 | 5.00 | 0.00 |
| B5 | 5.00 | 5.00 | 0.00 |
| B6 | 10.00 | 5.00 | 0.00 |
| B7 | 0.00 | 0.00 | 5.00 |
| B8 | 5.00 | 0.00 | 5.00 |
| B9 | 10.00 | 0.00 | 5.00 |
| B10 | 0.00 | 5.00 | 5.00 |
| B11 | 5.00 | 5.00 | 5.00 |
| B12 | 10.00 | 5.00 | 5.00 |

## Optimization Results

| Spacing (A) | Final energy (Eh) | DeltaE (kcal/mol) | Status | Output | Optimized geometry |
|---:|---:|---:|---|---|---|
| 2.00 | -297.794407712564 | 0.000 | ok | `spacing_2p00A\b12_grid_singlet_2p00A_opt.out` | `spacing_2p00A\b12_grid_singlet_2p00A_opt.xyz` |
| 2.50 | -297.772452188274 | 13.777 | ok | `spacing_2p50A\b12_grid_singlet_2p50A_opt.out` | `spacing_2p50A\b12_grid_singlet_2p50A_opt.xyz` |
| 3.00 | -297.749092918672 | 28.435 | ok | `spacing_3p00A\b12_grid_singlet_3p00A_opt.out` | `spacing_3p00A\b12_grid_singlet_3p00A_opt.xyz` |
| 3.50 | -297.794051475857 | 0.224 | ok | `spacing_3p50A\b12_grid_singlet_3p50A_opt.out` | `spacing_3p50A\b12_grid_singlet_3p50A_opt.xyz` |
| 4.00 | -297.790036835464 | 2.743 | ok | `spacing_4p00A\b12_grid_singlet_4p00A_opt.out` | `spacing_4p00A\b12_grid_singlet_4p00A_opt.xyz` |
| 5.00 | -296.508777089316 | n/a | failed (rc=1) | `spacing_5p00A\b12_grid_singlet_5p00A_opt.out` | `spacing_5p00A\b12_grid_singlet_5p00A_opt.xyz` |

## Best Candidate

- Lowest optimized energy: `-297.794407712564 Eh`
- Best initial spacing: `2.00 A`
- Best geometry file: `spacing_2p00A\b12_grid_singlet_2p00A_opt.xyz`
- Best output file: `spacing_2p00A\b12_grid_singlet_2p00A_opt.out`
- Frequency check energy: `-297.794407718054 Eh`
- Imaginary modes in frequency check: `0`
- Frequency output: `best_freq_check\b12_grid_singlet_2p00A_opt_freq.out`

## Conclusion

Within this spacing scan, the most probable B12 candidate is the optimized geometry that started from `d = 2.00 A`, because it produced the lowest final electronic energy among all tested initial grid spacings.
The extra frequency calculation found zero imaginary modes, so this geometry is consistent with a local minimum on the potential energy surface.
