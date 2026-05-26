$ErrorActionPreference = "Stop"
$solver = "E:\lsdyna\ls-dyna_smp_d_R16.1_180-gd50332dbe5_winx64_ifort190_sse2_studentversion.exe"
if (!(Test-Path $solver)) { throw "LS-DYNA solver not found: $solver" }
$cases = @('00_pristine', '01_AO_only', '02_UV_conservative', '03_AO_UV_lambda0', '04_AO_UV_lambda5', '05_AO_UV_lambda10', '06_AO_UV_lambda15', '07_AO_UV_lambda20')
foreach ($case in $cases) {
    New-Item -ItemType Directory -Force -Path $case | Out-Null
    Copy-Item "$case.key" "$case\$case.key" -Force
    Push-Location $case
    & $solver i="$case.key" ncpu=2 memory=300m
    Pop-Location
}
Write-Host "Done. Conservative UV lambda scan finished."
