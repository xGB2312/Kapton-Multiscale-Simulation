$ErrorActionPreference = "Stop"
$solver = "E:\lsdyna\ls-dyna_smp_d_R16.1_180-gd50332dbe5_winx64_ifort190_sse2_studentversion.exe"
if (!(Test-Path $solver)) { throw "LS-DYNA solver not found: $solver" }
$cases = @('lambda_6p0', 'lambda_7p0', 'lambda_8p0', 'lambda_9p0')
foreach ($case in $cases) {
    New-Item -ItemType Directory -Force -Path $case | Out-Null
    Copy-Item "$case.key" "$case\$case.key" -Force
    Push-Location $case
    & $solver i="$case.key" ncpu=2 memory=300m
    Pop-Location
}
Write-Host "Done. Lambda refinement scan finished."
