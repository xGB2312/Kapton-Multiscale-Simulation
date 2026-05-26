#!/usr/bin/env bash
set -euo pipefail

LMP="${LMP:-/home/hcczs/.local/bin/lmp}"
NP="${NP:-1}"

cd "$(dirname "$0")"

run_lammps() {
  local input="$1"
  if [[ "$NP" -gt 1 ]] && command -v mpirun >/dev/null 2>&1; then
    mpirun -np "$NP" "$LMP" -in "$input"
  else
    "$LMP" -in "$input"
  fi
}

for case_dir in 01_baseline_short 02_bottom_heat_sink 03_low_flux; do
  echo "===== Running $case_dir ====="
  (
    cd "$case_dir"
    if [[ -s after_ao_thermal_sensitivity.data ]]; then
      echo "Skipping $case_dir: after_ao_thermal_sensitivity.data already exists."
      exit 0
    fi
    run_lammps in.ao_thermal_sensitivity | tee log.ao_thermal_sensitivity
  )
done

python3 summarize_ao_thermal_sensitivity.py
