<#  Installs what the skill needs on Windows and skips everything that is already there:
    Blender 5.3 or newer, Git, GitHub CLI, Python 3 and Claude Desktop.
    Look first:  powershell -ExecutionPolicy Bypass -File setup_windows.ps1 -CheckOnly
    Install:     powershell -ExecutionPolicy Bypass -File setup_windows.ps1                                    #>
param([switch]$CheckOnly)
$ErrorActionPreference = 'Stop'; $failed = @()
$keys = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*'
function Get-Installed($Pattern) { Get-ItemProperty $keys -ErrorAction SilentlyContinue | Where-Object { $_.PSObject.Properties['DisplayName'] -and $_.DisplayName -match $Pattern } }
function Get-AsVersion($Text) { if ("$Text" -match '(\d+)\.(\d+)') { [version]"$($Matches[1]).$($Matches[2])" } }
function Find-Blender {
    $v = @(); foreach ($e in Get-Installed '^blender') { $x = Get-AsVersion $e.DisplayVersion; if ($x) { $v += $x } }
    $files = @(); $c = Get-Command blender -ErrorAction SilentlyContinue; if ($c) { $files += $c.Source }; if ($env:BLENDER) { $files += $env:BLENDER }
    $files += Get-ChildItem "$env:ProgramFiles\Blender Foundation\*\blender.exe" -ErrorAction SilentlyContinue | ForEach-Object FullName
    foreach ($f in $files) { if (Test-Path $f) { $x = Get-AsVersion ((& $f --version | Select-Object -First 1) -join ''); if ($x) { $v += $x } } }
    $v | Where-Object { $_ -ge [version]'5.3' } | Sort-Object -Descending | Select-Object -First 1
}
function Find-Python { foreach ($n in 'python', 'py') { $c = Get-Command $n -ErrorAction SilentlyContinue; if ($c -and $c.Source -notmatch 'WindowsApps') { try { $x = Get-AsVersion ((& $c.Source --version) -join ''); if ($x -ge [version]'3.9') { return $x } } catch { } } } }
function Find-Claude { if ((Get-Installed '^claude') -or (Test-Path "$env:LOCALAPPDATA\AnthropicClaude") -or (Get-AppxPackage -Name '*Claude*' -ErrorAction SilentlyContinue)) { 'found' } }
function Find-Tool($Name, $Path) { if ((Get-Command $Name -ErrorAction SilentlyContinue) -or (Test-Path $Path)) { 'found' } }
$need = @(
    @{ Name = 'Blender 5.3+'; Id = 'BlenderFoundation.Blender'; Find = { Find-Blender } }
    @{ Name = 'Git'; Id = 'Git.Git'; Find = { Find-Tool 'git' "$env:ProgramFiles\Git\cmd\git.exe" } }
    @{ Name = 'GitHub CLI'; Id = 'GitHub.cli'; Find = { Find-Tool 'gh' "$env:ProgramFiles\GitHub CLI\gh.exe" } }
    @{ Name = 'Python 3.9+'; Id = 'Python.Python.3.13'; Find = { Find-Python } }
    @{ Name = 'Claude Desktop'; Id = 'Anthropic.Claude'; Find = { Find-Claude } }
)
foreach ($n in $need) {
    $have = & $n.Find
    if ($have) { Write-Host "already installed, skipped: $($n.Name) $(if ($have -ne 'found') { $have })"; continue }
    if ($CheckOnly) { Write-Host "missing: $($n.Name)"; $failed += $n.Name; continue }
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Write-Host "winget is missing. Install 'App Installer' from the Microsoft Store, then run this again."; exit 1 }
    Write-Host "installing: $($n.Name) ..."
    & winget install --id $n.Id --exact --source winget
    if ($LASTEXITCODE -ne 0 -and -not (& $n.Find)) { $failed += $n.Name; Write-Host "could not install $($n.Name) (winget code $LASTEXITCODE)" }
}
if ($failed) { Write-Host "Not ready. Missing: $($failed -join ', ')"; exit 1 }
Write-Host 'Everything is there. If something was just installed, open a new terminal, then run:  python run.py check'
exit 0
