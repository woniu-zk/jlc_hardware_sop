<#
.SYNOPSIS
    Install the lceda-design skill wrapper into a project (or the current user).

.DESCRIPTION
    Writes an absolute-path config (.lceda-design.json) and a generated SKILL.md
    wrapper, so the skill can be invoked in any project without copying the tool
    repository and without depending on the caller's working directory.

.PARAMETER Project
    Target project directory. Created if missing. Required unless -Global is used.

.PARAMETER Global
    Install the wrapper into $HOME\.dsh\skills\lceda-design and the config into
    $HOME\.dsh\lceda-design.json, so every project can use it.

.PARAMETER DesignRoot
    Relative directory under the project that holds board workspaces. Default: hardware.

.PARAMETER Reviewer
    Default G1 reviewer name recorded in the config. May stay empty.

.PARAMETER Force
    Overwrite an existing config or skill wrapper.

.PARAMETER SkipDoctor
    Do not run the hw-intake doctor preflight after installation.

.EXAMPLE
    & .\scripts\install.ps1 -Project E:\fw\my-board -Reviewer "Zhang San"
#>
[CmdletBinding()]
param(
    [string]$Project,
    [switch]$Global,
    [string]$DesignRoot = 'hardware',
    [string]$Reviewer = '',
    [switch]$Force,
    [switch]$SkipDoctor
)

$ErrorActionPreference = 'Stop'

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$hw = Join-Path $repoRoot 'bin\hw.ps1'
$template = Join-Path $repoRoot 'templates\lceda-design.project.SKILL.md'

$required = @(
    $hw,
    $template,
    (Join-Path $repoRoot 'packages\hw-intake'),
    (Join-Path $repoRoot 'packages\hw-ds'),
    (Join-Path $repoRoot 'packages\hw-spec-core'),
    (Join-Path $repoRoot 'skills\hw-design-intake\SKILL.md'),
    (Join-Path $repoRoot 'packages\hw-spec-core\skills\hw-arch-planner\SKILL.md')
)
foreach ($path in $required) {
    if (-not (Test-Path $path)) {
        throw "tool repository is incomplete: missing $path"
    }
}

if ($Global) {
    $Project = $null
}
else {
    if (-not $Project) {
        throw 'pass -Project <path>, or -Global for a per-user installation'
    }
    if (-not (Test-Path $Project)) {
        New-Item -ItemType Directory -Path $Project -Force | Out-Null
    }
    $Project = (Resolve-Path $Project).Path
    $projectKey = $Project -replace '\\+$', ''
    $repoKey = $repoRoot -replace '\\+$', ''
    if ($projectKey -eq $repoKey) {
        throw 'refusing to install into the tool repository itself; use it in place or pass -Global'
    }
    $projectPrefix = ($projectKey + '\').ToLower()
    if (-not $repoRoot.ToLower().StartsWith($projectPrefix)) {
        Write-Warning "the tool repository is outside this project; a workspace-write sandbox may block Python writes to its .venv/__pycache__. Vendoring it under <project>\tools\ is more reliable."
    }
}

$configPath = if ($Global) {
    Join-Path $HOME '.dsh\lceda-design.json'
}
else {
    Join-Path $Project '.lceda-design.json'
}
$skillDir = if ($Global) {
    Join-Path $HOME '.dsh\skills\lceda-design'
}
else {
    Join-Path $Project '.agents\skills\lceda-design'
}
$skillPath = Join-Path $skillDir 'SKILL.md'

if ((Test-Path $configPath) -and -not $Force) {
    throw "config already exists: $configPath (pass -Force to overwrite)"
}
if ((Test-Path $skillPath) -and -not $Force) {
    throw "skill wrapper already exists: $skillPath (pass -Force to overwrite)"
}

$installCmd = if ($Global) {
    "& '$PSCommandPath' -Global -Force"
}
else {
    "& '$PSCommandPath' -Project '$Project' -Force"
}

$config = [ordered]@{
    version      = 1
    tool_root    = $repoRoot
    hw           = $hw
    design_root  = $DesignRoot
    defaults     = [ordered]@{
        scope      = 'phase0-1'
        stop_at    = 'g1'
        network    = $true
        ask_policy = 'batch'
        reviewer   = $Reviewer
    }
    installed_at = (Get-Date).ToUniversalTime().ToString('o')
    installed_by = $installCmd
}

New-Item -ItemType Directory -Path (Split-Path -Parent $configPath) -Force | Out-Null
[System.IO.File]::WriteAllText($configPath, ($config | ConvertTo-Json -Depth 6))

New-Item -ItemType Directory -Path $skillDir -Force | Out-Null
$content = Get-Content -Raw -Encoding UTF8 -Path $template
$content = $content.Replace('__TOOL_ROOT__', $repoRoot).Replace('__INSTALL_CMD__', $installCmd)
[System.IO.File]::WriteAllText($skillPath, $content)

Write-Host "installed skill : $skillPath"
Write-Host "installed config: $configPath"
Write-Host "tool repository : $repoRoot"
Write-Host ''
Write-Host 'Next: open the project and say:'
Write-Host '  "Use the lceda-design skill to design <board name> from scratch and stop at G1 for approval."'

if (-not $SkipDoctor) {
    Write-Host ''
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        Write-Host 'Preflight: hw.ps1 intake doctor'
        & $hw intake doctor
        $doctorCode = $LASTEXITCODE
        if ($null -ne $doctorCode -and $doctorCode -ne 0) {
            Write-Warning "doctor exited with $doctorCode; inspect the output above."
        }
    }
    else {
        Write-Warning 'uv was not found on PATH; install uv before using the toolchain.'
    }
}
