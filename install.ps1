param([string]$Python='python',[switch]$Skill)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if ($Skill) {
    $target = Join-Path $HOME '.agents\skills\laochen-video-editor'
    if (Test-Path -LiteralPath $target) { throw "Destination exists: $target" }
    New-Item -ItemType Directory -Path $target -Force | Out-Null
    foreach ($name in @('SKILL.md','agents','README.md','LICENSE','THIRD_PARTY_NOTICES.md','scripts','presets','remotion','examples','tests','package.json','requirements.txt','install.ps1','install.sh')) {
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $name) -Destination $target -Recurse
    }
    Set-Location -LiteralPath $target
}
foreach ($command in @($Python,'node','npm.cmd','ffmpeg','ffprobe')) {
    if (-not (Get-Command $command -ErrorAction SilentlyContinue)) { throw "Missing dependency: $command" }
}
function Invoke-CheckedCommand {
    param([string]$Program,[string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program exited with $LASTEXITCODE" }
}
Invoke-CheckedCommand $Python @('-m','venv','.venv')
Invoke-CheckedCommand '.\.venv\Scripts\python.exe' @('-m','pip','install','-r','requirements.txt')
Invoke-CheckedCommand 'npm.cmd' @('install','--no-audit','--no-fund','--no-package-lock')
Invoke-CheckedCommand '.\.venv\Scripts\python.exe' @('scripts/edit.py','--check')
Write-Output "Ready: $(Get-Location)"
