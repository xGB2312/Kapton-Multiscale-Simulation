#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

is_valid_reaxff() {
  local file="$1"
  [[ -f "$file" ]] || return 1
  grep -Iq . "$file" || return 1
  if head -n 5 "$file" | grep -qiE '<!doctype|<html|sandia.gov'; then
    return 1
  fi
  for element in C H N O; do
    grep -Eq "^[[:space:]]*${element}[[:space:]]+[-+0-9.]" "$file" || return 1
  done
  return 0
}

is_hns_fallback() {
  local file="$1"
  [[ -f "$file" ]] || return 1
  head -n 3 "$file" | grep -qiE 'hns|c/h/o/s/f/cl' && return 0
  grep -qi 'hns' <<< "${file}" && return 0
  return 1
}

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

if [[ -f ffield.reax ]] && ! is_valid_reaxff ffield.reax; then
  echo "Existing ffield.reax is not a valid ReaxFF text file; replacing it."
  mv ffield.reax ffield.reax.invalid
fi

if [[ -f ffield.reax ]] && is_hns_fallback ffield.reax; then
  echo "Existing ffield.reax looks like the HNS fallback, not the Kapton/AO force field."
  mv ffield.reax ffield.reax.hns_backup
fi

if [[ -n "${FFIELD:-}" && -f "${FFIELD:-}" && ! -f ffield.reax ]]; then
  if is_valid_reaxff "$FFIELD"; then
    cp "$FFIELD" ./ffield.reax
  else
    echo "FFIELD=$FFIELD is not a valid ReaxFF text file." >&2
    exit 3
  fi
fi

if [[ ! -f ffield.reax ]]; then
  for candidate in \
    /home/hcczs/lammps-22Jul2025/ffield.reax.CHONSi \
    /home/hcczs/lammps-22Jul2025/ffield.reax.chonsi \
    /home/hcczs/lammps-22Jul2025/ffield.reax.Rahnamoun \
    /home/hcczs/lammps-22Jul2025/ffield.reax.kapton_ao \
    /home/hcczs/lammps-22Jul2025/ffield.reax.CHON \
    /home/hcczs/lammps-build/lammps-22Jul2025/ffield.reax.CHONSi \
    /home/hcczs/lammps-build/lammps-22Jul2025/ffield.reax.chonsi \
    /home/hcczs/lammps-build/lammps-22Jul2025/ffield.reax.Rahnamoun \
    /home/hcczs/lammps-build/lammps-22Jul2025/ffield.reax.kapton_ao
  do
    if is_valid_reaxff "$candidate" && ! is_hns_fallback "$candidate"; then
      echo "Auto-selecting ReaxFF candidate: $candidate"
      cp "$candidate" ./ffield.reax
      break
    elif [[ -f "$candidate" ]]; then
      echo "Skipping invalid ReaxFF candidate: $candidate"
    fi
  done
fi

if ! is_valid_reaxff ffield.reax; then
  echo "Missing a usable Kapton/AO C/H/N/O ffield.reax in $(pwd)." >&2
  echo "Use the Rahnamoun & van Duin 2014 CHONSi/Kapton-AO ReaxFF parameter file." >&2
  echo "Run: FFIELD=/path/to/validated/ffield.reax bash run_lammps_wsl.sh" >&2
  exit 2
fi

if is_hns_fallback ffield.reax; then
  echo "Refusing to run with the HNS fallback force field." >&2
  echo "Use: FFIELD=/path/to/Rahnamoun_vanDuin_2014_CHONSi bash run_lammps_wsl.sh" >&2
  exit 4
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
echo "Working directory: $(pwd)"
echo "Parallel setting: NP=$np MPI process(es), OMP_NUM_THREADS=$OMP_NUM_THREADS"

if [[ -f kapton_smoke_relaxed.data ]]; then
  echo "[1/3] Smoke test already completed; skipping"
else
  echo "[1/3] Smoke test"
  run_lammps -in smoke_reaxff.lmp -log log.smoke_reaxff
fi

if [[ -f kapton_amorphous_relaxed.data ]]; then
  echo "[2/3] Anneal output already exists; skipping"
else
  echo "[2/3] Anneal and densify amorphous Kapton"
  run_lammps -in anneal_kapton_reaxff.lmp -log log.anneal_reaxff
fi

if [[ -f kapton_after_ao.data ]]; then
  echo "[3/3] AO bombardment already completed; skipping"
else
  echo "[3/3] Atomic oxygen bombardment"
  run_lammps -in ao_bombard_reaxff.lmp -log log.ao_bombard_reaxff
fi

echo "Done. Main outputs:"
echo "  kapton_amorphous_relaxed.data"
echo "  kapton_after_ao.data"
echo "  kapton_ao_bombard.lammpstrj"

if command -v python3 >/dev/null 2>&1; then
  python3 summarize_lammps_ao.py || true
fi
