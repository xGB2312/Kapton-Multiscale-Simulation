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

for case_dir in rho1p25_main rho1p35_sensitivity; do
  echo "===== Running $case_dir ====="
  (
    cd "$case_dir"
    if [[ -s kapton_sci_after_ao.data ]]; then
      echo "Skipping $case_dir: kapton_sci_after_ao.data already exists."
      exit 0
    fi
    run_lammps in.ao_only_sci | tee log.ao_only_sci
  )
done

python3 summarize_sci_ao_only.py
