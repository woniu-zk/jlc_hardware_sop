[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string] $Project,

    [string] $ArchifyRoot = (Join-Path $PSScriptRoot '../../../../archify')
)

$archifyCli = Join-Path $ArchifyRoot 'archify/bin/archify.mjs'
if (-not (Test-Path -LiteralPath $archifyCli -PathType Leaf)) {
    Write-Warning "Architecture diagram was not updated. Archify entry point not found: $archifyCli"
    exit 1
}
$archifyCli = (Resolve-Path -LiteralPath $archifyCli -ErrorAction Stop).Path

$node = Get-Command node -CommandType Application -ErrorAction SilentlyContinue |
    Select-Object -First 1
if (-not $node) {
    Write-Warning 'Architecture diagram was not updated. Node.js was not found.'
    exit 1
}

$projectPath = (Resolve-Path -LiteralPath $Project -ErrorAction Stop).Path
$evidenceDir = Join-Path '.archify' ([guid]::NewGuid().ToString('N'))
Push-Location -LiteralPath $projectPath -ErrorAction Stop
try {
    & $node.Source $archifyCli finalize architecture arch_plan.architecture.json arch_plan.html `
        --quality showcase --no-update-notice --out-dir $evidenceDir --json
    $renderExitCode = $LASTEXITCODE
} finally {
    Pop-Location
}

if ($renderExitCode -ne 0) {
    Write-Warning 'Architecture diagram did not pass verification. See the Archify diagnostics.'
}
exit $renderExitCode
