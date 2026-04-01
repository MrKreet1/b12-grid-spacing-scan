from __future__ import annotations

import argparse
import csv
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


GRID_POINTS = [
    (0, 0, 0),
    (1, 0, 0),
    (2, 0, 0),
    (0, 1, 0),
    (1, 1, 0),
    (2, 1, 0),
    (0, 0, 1),
    (1, 0, 1),
    (2, 0, 1),
    (0, 1, 1),
    (1, 1, 1),
    (2, 1, 1),
]

ENERGY_RE = re.compile(r"FINAL SINGLE POINT ENERGY\s+(-?\d+\.\d+)")
IMAGINARY_RE = re.compile(r"\*\*\*imaginary mode\*\*\*")


@dataclass
class JobResult:
    spacing: float
    run_dir: Path
    job_name: str
    terminated_normally: bool
    return_code: int
    final_energy: float | None
    imaginary_modes: int | None = None
    output_file: Path | None = None
    optimized_xyz: Path | None = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Generate B12 grid starts, run ORCA geometry optimizations for a spacing scan, "
            "and write a markdown summary with the lowest-energy candidate."
        )
    )
    parser.add_argument(
        "--spacings",
        default="2.0,2.5,3.0,3.5,4.0,5.0",
        help="Comma-separated list of spacing values in Angstrom.",
    )
    parser.add_argument("--charge", type=int, default=0, help="Total cluster charge.")
    parser.add_argument(
        "--multiplicity",
        type=int,
        default=1,
        help="Spin multiplicity for the ORCA job.",
    )
    parser.add_argument(
        "--nprocs",
        type=int,
        default=1,
        help="Number of ORCA processes in the %%pal section.",
    )
    parser.add_argument(
        "--maxcore",
        type=int,
        default=3000,
        help="ORCA maxcore value in MB.",
    )
    parser.add_argument(
        "--method-line",
        default="! r2SCAN-3c TightSCF Opt XYZFILE",
        help="First line of the ORCA input for the spacing scan.",
    )
    parser.add_argument(
        "--freq-method-line",
        default="! r2SCAN-3c TightSCF Freq XYZFILE",
        help="First line of the ORCA input for the final frequency check.",
    )
    parser.add_argument(
        "--run-freq-on-best",
        action="store_true",
        help="Run a frequency calculation for the best optimized geometry.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-run jobs even if a normally terminated output already exists.",
    )
    return parser.parse_args()


def parse_spacings(raw: str) -> list[float]:
    spacings: list[float] = []
    for item in raw.split(","):
        value = item.strip()
        if not value:
            continue
        spacings.append(float(value))
    if not spacings:
        raise ValueError("At least one spacing value is required.")
    return spacings


def spacing_label(spacing: float) -> str:
    return f"{spacing:.2f}".replace(".", "p")


def spin_label(multiplicity: int) -> str:
    return {
        1: "singlet",
        2: "doublet",
        3: "triplet",
        4: "quartet",
        5: "quintet",
    }.get(multiplicity, f"mult{multiplicity}")


def build_xyz_lines(spacing: float) -> list[str]:
    lines = ["12", f"B12 grid start, spacing {spacing:.2f} A"]
    for x_index, y_index, z_index in GRID_POINTS:
        x = x_index * spacing
        y = y_index * spacing
        z = z_index * spacing
        lines.append(f"B  {x:10.6f}  {y:10.6f}  {z:10.6f}")
    return lines


def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def build_input_text(
    method_line: str,
    xyz_filename: str,
    charge: int,
    multiplicity: int,
    nprocs: int,
    maxcore: int,
) -> str:
    return "\n".join(
        [
            method_line,
            "%pal",
            f"  nprocs {nprocs}",
            "end",
            f"%maxcore {maxcore}",
            "",
            f"* xyzfile {charge} {multiplicity} {xyz_filename}",
            "",
        ]
    )


def parse_output(output_path: Path) -> tuple[bool, float | None, int]:
    text = output_path.read_text(encoding="utf-8", errors="ignore")
    energies = ENERGY_RE.findall(text)
    energy = float(energies[-1]) if energies else None
    terminated_normally = "****ORCA TERMINATED NORMALLY****" in text
    imaginary_modes = len(IMAGINARY_RE.findall(text))
    return terminated_normally, energy, imaginary_modes


def run_orca(run_dir: Path, input_name: str, output_path: Path) -> int:
    orca_executable = shutil.which("orca")
    if orca_executable is None:
        raise FileNotFoundError("ORCA executable was not found in PATH.")

    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        completed = subprocess.run(
            [str(Path(orca_executable).resolve()), input_name],
            cwd=run_dir,
            stdout=handle,
            stderr=subprocess.STDOUT,
            check=False,
        )
    return completed.returncode


def run_scan_job(
    base_dir: Path,
    spacing: float,
    args: argparse.Namespace,
) -> JobResult:
    label = spacing_label(spacing)
    run_dir = base_dir / f"spacing_{label}A"
    run_dir.mkdir(parents=True, exist_ok=True)

    job_name = f"b12_grid_{spin_label(args.multiplicity)}_{label}A_opt"
    xyz_path = run_dir / f"{job_name}_start.xyz"
    input_path = run_dir / f"{job_name}.inp"
    output_path = run_dir / f"{job_name}.out"

    write_text(xyz_path, "\n".join(build_xyz_lines(spacing)) + "\n")
    write_text(
        input_path,
        build_input_text(
            method_line=args.method_line,
            xyz_filename=xyz_path.name,
            charge=args.charge,
            multiplicity=args.multiplicity,
            nprocs=args.nprocs,
            maxcore=args.maxcore,
        ),
    )

    if output_path.exists() and not args.force:
        terminated_normally, energy, imaginary_modes = parse_output(output_path)
        return JobResult(
            spacing=spacing,
            run_dir=run_dir,
            job_name=job_name,
            terminated_normally=terminated_normally,
            return_code=0 if terminated_normally else 1,
            final_energy=energy,
            imaginary_modes=imaginary_modes,
            output_file=output_path,
            optimized_xyz=run_dir / f"{job_name}.xyz",
        )

    return_code = run_orca(run_dir, input_path.name, output_path)
    terminated_normally, energy, imaginary_modes = parse_output(output_path)
    optimized_xyz = run_dir / f"{job_name}.xyz"

    return JobResult(
        spacing=spacing,
        run_dir=run_dir,
        job_name=job_name,
        terminated_normally=terminated_normally,
        return_code=return_code,
        final_energy=energy,
        imaginary_modes=imaginary_modes,
        output_file=output_path,
        optimized_xyz=optimized_xyz if optimized_xyz.exists() else None,
    )


def run_frequency_check(
    base_dir: Path,
    best_result: JobResult,
    args: argparse.Namespace,
) -> JobResult:
    if best_result.optimized_xyz is None or not best_result.optimized_xyz.exists():
        raise FileNotFoundError("Optimized XYZ for the best spacing was not found.")

    freq_dir = base_dir / "best_freq_check"
    freq_dir.mkdir(parents=True, exist_ok=True)

    source_xyz = best_result.optimized_xyz
    freq_xyz = freq_dir / source_xyz.name
    shutil.copyfile(source_xyz, freq_xyz)

    job_name = f"{best_result.job_name}_freq"
    input_path = freq_dir / f"{job_name}.inp"
    output_path = freq_dir / f"{job_name}.out"

    write_text(
        input_path,
        build_input_text(
            method_line=args.freq_method_line,
            xyz_filename=freq_xyz.name,
            charge=args.charge,
            multiplicity=args.multiplicity,
            nprocs=args.nprocs,
            maxcore=args.maxcore,
        ),
    )

    if output_path.exists() and not args.force:
        terminated_normally, energy, imaginary_modes = parse_output(output_path)
        if terminated_normally:
            return JobResult(
                spacing=best_result.spacing,
                run_dir=freq_dir,
                job_name=job_name,
                terminated_normally=True,
                return_code=0,
                final_energy=energy,
                imaginary_modes=imaginary_modes,
                output_file=output_path,
                optimized_xyz=freq_xyz,
            )

    return_code = run_orca(freq_dir, input_path.name, output_path)
    terminated_normally, energy, imaginary_modes = parse_output(output_path)

    return JobResult(
        spacing=best_result.spacing,
        run_dir=freq_dir,
        job_name=job_name,
        terminated_normally=terminated_normally,
        return_code=return_code,
        final_energy=energy,
        imaginary_modes=imaginary_modes,
        output_file=output_path,
        optimized_xyz=freq_xyz,
    )


def write_summary_csv(base_dir: Path, results: list[JobResult]) -> None:
    csv_path = base_dir / "summary.csv"
    successful = [
        result.final_energy
        for result in results
        if result.terminated_normally and result.final_energy is not None
    ]
    best_energy = min(successful) if successful else None
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "spacing_angstrom",
                "job_name",
                "final_energy_eh",
                "delta_kcal_mol_from_best",
                "terminated_normally",
                "return_code",
                "run_dir",
                "output_file",
                "optimized_xyz",
            ]
        )
        for result in results:
            writer.writerow(
                [
                    f"{result.spacing:.2f}",
                    result.job_name,
                    "" if result.final_energy is None else f"{result.final_energy:.12f}",
                    ""
                    if best_energy is None
                    or result.final_energy is None
                    or not result.terminated_normally
                    else f"{(result.final_energy - best_energy) * 627.509474:.3f}",
                    result.terminated_normally,
                    result.return_code,
                    result.run_dir,
                    result.output_file or "",
                    result.optimized_xyz or "",
                ]
            )


def write_results_markdown(
    base_dir: Path,
    results: list[JobResult],
    args: argparse.Namespace,
    freq_result: JobResult | None,
) -> None:
    successful = [
        result
        for result in results
        if result.terminated_normally and result.final_energy is not None
    ]
    best = min(successful, key=lambda item: item.final_energy) if successful else None
    results_md = base_dir / "RESULTS.md"

    lines: list[str] = []
    lines.append("# B12 Grid Spacing Scan")
    lines.append("")
    lines.append("## Setup")
    lines.append(
        f"- Initial structure: 12 boron atoms on a 3x2x2 rectangular grid, charge {args.charge}, multiplicity {args.multiplicity}"
    )
    lines.append(
        "- Coordinate pattern for spacing d: "
        "(0,0,0), (d,0,0), (2d,0,0), (0,d,0), (d,d,0), (2d,d,0), "
        "(0,0,d), (d,0,d), (2d,0,d), (0,d,d), (d,d,d), (2d,d,d)"
    )
    lines.append(f"- Scan spacings (A): {', '.join(f'{value:.2f}' for value in parse_spacings(args.spacings))}")
    lines.append(f"- ORCA scan method: `{args.method_line}`")
    if freq_result is not None:
        lines.append(f"- ORCA frequency check: `{args.freq_method_line}`")
    lines.append("")
    lines.append("## Example Start Coordinates For d = 5.00 A")
    lines.append("")
    lines.append("| Atom | x | y | z |")
    lines.append("|---|---:|---:|---:|")
    for atom_index, (x_index, y_index, z_index) in enumerate(GRID_POINTS, start=1):
        lines.append(
            f"| B{atom_index} | {x_index * 5.0:.2f} | {y_index * 5.0:.2f} | {z_index * 5.0:.2f} |"
        )
    lines.append("")
    lines.append("## Optimization Results")
    lines.append("")
    lines.append("| Spacing (A) | Final energy (Eh) | DeltaE (kcal/mol) | Status | Output | Optimized geometry |")
    lines.append("|---:|---:|---:|---|---|---|")
    for result in sorted(results, key=lambda item: item.spacing):
        energy_text = f"{result.final_energy:.12f}" if result.final_energy is not None else "n/a"
        delta_text = (
            f"{(result.final_energy - best.final_energy) * 627.509474:.3f}"
            if best is not None and result.final_energy is not None and result.terminated_normally
            else "n/a"
        )
        status = "ok" if result.terminated_normally else f"failed (rc={result.return_code})"
        output_name = result.output_file.relative_to(base_dir) if result.output_file else "n/a"
        xyz_name = result.optimized_xyz.relative_to(base_dir) if result.optimized_xyz else "n/a"
        lines.append(
            f"| {result.spacing:.2f} | {energy_text} | {delta_text} | {status} | `{output_name}` | `{xyz_name}` |"
        )
    lines.append("")

    if best is None:
        lines.append("## Best Candidate")
        lines.append("")
        lines.append("No successful ORCA optimization was found in the scan.")
    else:
        lines.append("## Best Candidate")
        lines.append("")
        lines.append(f"- Lowest optimized energy: `{best.final_energy:.12f} Eh`")
        lines.append(f"- Best initial spacing: `{best.spacing:.2f} A`")
        lines.append(f"- Best geometry file: `{best.optimized_xyz.relative_to(base_dir)}`")
        lines.append(f"- Best output file: `{best.output_file.relative_to(base_dir)}`")
        if freq_result is not None:
            imag_text = (
                "n/a"
                if freq_result.imaginary_modes is None
                else str(freq_result.imaginary_modes)
            )
            freq_energy = (
                "n/a"
                if freq_result.final_energy is None
                else f"{freq_result.final_energy:.12f} Eh"
            )
            lines.append(f"- Frequency check energy: `{freq_energy}`")
            lines.append(f"- Imaginary modes in frequency check: `{imag_text}`")
            lines.append(
                f"- Frequency output: `{freq_result.output_file.relative_to(base_dir)}`"
            )
        lines.append("")
        lines.append("## Conclusion")
        lines.append("")
        lines.append(
            "Within this spacing scan, the most probable B12 candidate is the optimized "
            f"geometry that started from `d = {best.spacing:.2f} A`, because it produced "
            "the lowest final electronic energy among all tested initial grid spacings."
        )
        if freq_result is not None:
            if freq_result.imaginary_modes == 0:
                lines.append(
                    "The extra frequency calculation found zero imaginary modes, so this "
                    "geometry is consistent with a local minimum on the potential energy surface."
                )
            elif freq_result.imaginary_modes is not None:
                lines.append(
                    f"The extra frequency calculation found {freq_result.imaginary_modes} imaginary "
                    "mode(s), so the structure is not yet a confirmed minimum and should be perturbed "
                    "along the unstable mode(s) and optimized again."
                )

    write_text(results_md, "\n".join(lines) + "\n")


def main() -> None:
    args = parse_args()
    spacings = parse_spacings(args.spacings)
    base_dir = Path(__file__).resolve().parent

    results: list[JobResult] = []
    for spacing in spacings:
        result = run_scan_job(base_dir=base_dir, spacing=spacing, args=args)
        results.append(result)

    write_summary_csv(base_dir, results)

    freq_result: JobResult | None = None
    successful = [
        result
        for result in results
        if result.terminated_normally and result.final_energy is not None
    ]
    if args.run_freq_on_best and successful:
        best = min(successful, key=lambda item: item.final_energy)
        freq_result = run_frequency_check(base_dir, best, args)

    write_results_markdown(base_dir, results, args, freq_result)


if __name__ == "__main__":
    main()
