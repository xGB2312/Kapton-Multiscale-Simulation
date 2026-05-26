#!/usr/bin/env bash
set -euo pipefail

LMP="${LMP:-/home/hcczs/.local/bin/lmp}"
NP="${NP:-1}"

cd "$(dirname "$0")"

if [[ ! -x "$LMP" ]]; then
  echo "LAMMPS executable not found or not executable: $LMP"
  exit 1
fi

run_lammps() {
  local input="$1"
  if [[ "$NP" -gt 1 ]] && command -v mpirun >/dev/null 2>&1; then
    mpirun -np "$NP" "$LMP" -in "$input"
  else
    "$LMP" -in "$input"
  fi
}

for case_dir in rho_*; do
  [[ -d "$case_dir" ]] || continue
  echo "===== Running $case_dir ====="
  (
    cd "$case_dir"
    run_lammps in.stabilize_density | tee log.stabilize_density
  )
done

python3 summarize_density_calibration.py
