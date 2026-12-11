<#
.SYNOPSIS
    Path-independent entry point for the jlc_hardware_sop toolchain.

.DESCRIPTION
    Runs every CLI group from the tool repository root, so callers never depend
    on their current working directory. All output and exit codes are forwarded.

.EXAMPLE
    & .\bin\hw.ps1 intake doctor

.EXAMPLE
    & .\bin\hw.ps1 ds batch-plan .\design\datasheet -o .\design\extracted
#>
[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [string]$Command,

    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Rest
)

$ErrorActionPreference = 'Stop'

# Keep the tool repository clean (and reduce write pressure when it lives outside
# the agent workspace): never emit __pycache__ from the CLIs we launch.
$env:PYTHONDONTWRITEBYTECODE = '1'

if ($null -eq $Rest) { $Rest = @() }

if (-not $Command -or $Command -in @('-h', '--help', 'help')) {
    $usage = @'
Usage: hw.ps1 <group> <subcommand> [args...]

Groups:
  intake   hw-intake       Phase 0 datasheet acquisition (doctor/fetch/add/adopt/import-bom/schema)
  ds       hw-ds           Phase 0 extraction (batch-plan/render/sync/build-project-index/...)
  lint     hw-spec-lint    Phase 1 intent lint and G1 gate
  bom      lcsc-bom-audit  Phase 1 BOM, inventory and fee audit
  review-html            export G1 review and architecture to HTML
  doctor   shortcut for "intake doctor"

Examples:
  hw.ps1 intake doctor
  hw.ps1 intake import-bom <src_dir> --bom <design_dir>\design_intake.bom.json
  hw.ps1 intake fetch <src_dir> --accept exact
  hw.ps1 ds batch-plan <src_dir> -o <extracted>
  hw.ps1 lint check --project <design_dir> --extracted <extracted>
  hw.ps1 bom audit --project <design_dir> --extracted <extracted>
'@
    Write-Host $usage
    exit 0
}

if ($Command -eq 'doctor') {
    $Command = 'intake'
    $Rest = @('doctor') + $Rest
}

$toolRoot = Split-Path -Parent $PSScriptRoot
$uv = if ($env:JLC_HW_UV) { $env:JLC_HW_UV } else { 'uv' }

if ($Command -eq 'review-html') {
    $renderer = Join-Path $toolRoot 'packages/hw-spec-core/skills/hw-arch-planner/render-g1-review.py'
    $python = Get-Command python -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($python) {
        & $python.Source -c 'import sys; from importlib.metadata import version; sys.exit(sys.version_info < (3, 11) or version("markdown-it-py").split(".")[0] != "4")' 2>$null
        if ($LASTEXITCODE -eq 0) {
            & $python.Source $renderer @Rest
            exit $LASTEXITCODE
        }
    }
    & $uv run --script $renderer @Rest
    exit $LASTEXITCODE
}

$groups = @{
    'intake' = @('packages/hw-intake', 'hw-intake')
    'ds'     = @('packages/hw-ds', 'hw-ds')
    'lint'   = @('packages/hw-spec-core', 'hw-spec-lint')
    'bom'    = @('packages/hw-spec-core', 'lcsc-bom-audit')
}

if (-not $groups.ContainsKey($Command)) {
    Write-Host "hw.ps1: unknown command group '$Command'. Run 'hw.ps1 help'."
    exit 2
}

$group = $groups[$Command]
$projectDir = $group[0]
$entryPoint = $group[1]

Push-Location $toolRoot
try {
    & $uv run --project $projectDir $entryPoint @Rest
    $code = $LASTEXITCODE
}
catch {
    Write-Host "hw.ps1: $_"
    $code = 1
}
finally {
    Pop-Location
}

if ($null -eq $code) { $code = 0 }
exit $code
