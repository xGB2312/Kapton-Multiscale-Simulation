# ReaxFF force field for Kapton + atomic oxygen

Recommended validation reference:

Rahnamoun, A.; van Duin, A. C. T. Reactive Molecular Dynamics Simulation on the
Disintegration of Kapton, POSS Polyimide, Amorphous Silica, and Teflon during
Atomic Oxygen Impact Using the ReaxFF Reactive Force-Field Method. The Journal
of Physical Chemistry A 2014, 118, 2780-2787. DOI: 10.1021/jp4121029.

Use this reference for the production Kapton/AO ReaxFF parameter file. The
current runner can fall back to a generic C/H/N/O ReaxFF candidate only to test
the workflow. Treat that fallback as a screening calculation, not as a validated
Kapton/AO result.

Expected setup:

```bash
cd /mnt/c/Users/92702/Documents/Codex/2026-05-12/new-chat/kapton_amorphous_model
bash install_kapton_ao_ffield.sh /path/to/Rahnamoun_vanDuin_2014_CHONSi_reaxff
bash run_lammps_wsl.sh
```

If the force field is stored elsewhere, pass it explicitly:

```bash
FFIELD=/path/to/Rahnamoun_vanDuin_2014_CHONSi_reaxff bash run_lammps_wsl.sh
```

Minimum checks before running:

- The file must be plain text, not an HTML download page.
- The atom parameter section must contain C, H, N, and O.
- Do not use the HNS fallback file for formal results.
- The LAMMPS `pair_coeff` mapping is `C H N O` for relaxation and `C H N O O`
  for AO bombardment, where atom type 5 is incident atomic oxygen.
