#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [[ -n "${LMP:-}" ]]; then
  lmp_bin="$LMP"
elif [[ -x /home/hcczs/.local/bin/lmp ]]; then
  lmp_bin=/home/hcczs/.local/bin/lmp
elif [[ -x /home/hcczs/lammps-22Jul2025/build/lmp ]]; then
  lmp_bin=/home/hcczs/lammps-22Jul2025/build/lmp
else
  echo "Cannot find LAMMPS. Set LMP=/path/to/lmp and rerun." >&2
  exit 1
fi

if [[ ! -f kapton_amorphous_relaxed.data ]]; then
  echo "Missing kapton_amorphous_relaxed.data. Run anneal first." >&2
  exit 2
fi

if [[ ! -f ffield.reax ]]; then
  echo "Missing ffield.reax. Install the Kapton/AO ReaxFF force field first." >&2
  exit 3
fi

np="${NP:-1}"
export OMP_NUM_THREADS="${OMP:-1}"

run_lammps() {
  if [[ "$np" -gt 1 ]]; then
    if command -v mpirun >/dev/null 2>&1; then
      mpirun -np "$np" "$lmp_bin" "$@"
    elif command -v mpiexec >/dev/null 2>&1; then
      mpiexec -np "$np" "$lmp_bin" "$@"
    else
      echo "NP=$np requested, but mpirun/mpiexec was not found. Falling back to one process." >&2
      "$lmp_bin" "$@"
    fi
  else
    "$lmp_bin" "$@"
  fi
}

echo "Using LAMMPS: $lmp_bin"
echo "Parallel setting: NP=$np MPI process(es), OMP_NUM_THREADS=$OMP_NUM_THREADS"
echo "Continuing from kapton_amorphous_relaxed.data"
echo "[AO] Atomic oxygen bombardment"
run_lammps -in ao_bombard_reaxff.lmp -log log.ao_bombard_reaxff

echo "Done. Main AO outputs:"
echo "  kapton_after_ao.data"
echo "  kapton_after_ao.xyz"
echo "  kapton_ao_bombard.lammpstrj"
echo "  kapton_ao_bonds.reaxff"

if command -v python3 >/dev/null 2>&1; then
  python3 summarize_lammps_ao.py || true
fi
