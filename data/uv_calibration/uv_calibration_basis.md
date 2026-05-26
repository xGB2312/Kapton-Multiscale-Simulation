# Kapton UV-only Calibration Basis

Purpose: convert the UV-only term in the AO/UV coupling model from an unstated assumption into an explicit literature-calibrated model.

## Direct Literature Anchor

Qu et al. investigated UV-irradiated polyimide films and reported that macroscopic Young's modulus decreased with irradiation time and stabilized near 3.13 GPa, while the undamaged layer stayed near 3.45 GPa. This gives a direct modulus damage estimate:

`D_modulus,UV = 1 - 3.13 / 3.45 = 0.0928`

This value should be treated as the directly supported UV modulus-loss anchor. Strength loss and failure-strain loss are more sensitive to aging condition and should be presented as calibrated/sensitivity terms unless independent tensile data are added.

Tagawa and Yokota's AO/VUV work is important for the coupling interpretation: UV alone caused no measurable mass change in their polyimide erosion setup, while simultaneous AO+UV could strongly increase erosion rate. This supports treating UV as an embrittlement/activation factor rather than a thickness-loss term in the present model.

## UV Damage Levels

| Level | D_thickness | D_modulus | D_yield | D_failure_strain | D_composite | Status |
|---|---:|---:|---:|---:|---:|---|
| UV_literature_modulus_only | 0.000 | 0.0928 | 0.100 | 0.150 | 0.0857 | defensible lower-bound UV-only level |
| UV_working_medium | 0.000 | 0.1680 | 0.242 | 0.250 | 0.1650 | accelerated UV aging scenario |
| UV_strong_sensitivity | 0.000 | 0.2000 | 0.300 | 0.400 | 0.2250 | sensitivity only, not final unless validated |

## Recommendation for the Paper

Use `UV_literature_modulus_only` as the conservative lower-bound UV-only case, and keep `UV_working_medium` as the accelerated UV aging scenario already used in the lambda-threshold LS-DYNA scan.

The manuscript should avoid saying that the current UV-only values were directly measured in this project. A safer sentence is:

> The UV-only degradation state was introduced as a literature-calibrated embrittlement model. The modulus loss was anchored to reported UV-irradiated polyimide tensile data, while strength and failure-strain reductions were treated as calibrated aging parameters and evaluated through coupling sensitivity.

## Sources

1. Qu, C.; Hu, J.; Liu, X.; Li, Z.; Ding, Y. Morphology and Mechanical Properties of Polyimide Films: The Effects of UV Irradiation on Microscale Surface. Materials 2017, 10, 1329. https://doi.org/10.3390/ma10111329
2. Tagawa, M.; Yokota, K. Atomic oxygen-induced polymer degradation phenomena in simulated LEO space environments: How do polymers react in a complicated space environment? Acta Astronautica 2008, 62, 203-211. https://doi.org/10.1016/j.actaastro.2006.12.043
