# Build a fresh unsigned release candidate from a clean checkout.
param([Parameter(Mandatory)][string]$Compiler)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$compilerPath = (Resolve-Path -LiteralPath $Compiler).Path
$python = '.\.venv\Scripts\python.exe'
$version = & $python -c 'import replay; print(replay.__version__)'
if ($LASTEXITCODE -or $version -notmatch '^\d+\.\d+\.\d+$') { throw 'Invalid app version' }
& "$PSScriptRoot\build.ps1"
& $python tools/windows_bundle.py stage
if ($LASTEXITCODE) { throw 'Could not stage release files' }
$bundle = (Resolve-Path 'dist\SkillHubReplay').Path
& $compilerPath /Q "/DBundleDir=$bundle" "/DAppVersion=$version" tools\installer.iss
if ($LASTEXITCODE) { throw 'Installer build failed' }
$installer = "dist\SkillHub-Replay-$version-Setup.exe"
foreach ($file in "$bundle\SkillHubReplay.exe", $installer) {
    $info = (Get-Item -LiteralPath $file).VersionInfo
    # Inno Setup pads fixed-width version-resource strings with spaces.
    if ($info.ProductName.TrimEnd() -cne 'SkillHub Replay' -or $info.ProductVersion.TrimEnd() -cne $version) {
        throw "Product metadata mismatch in $file ($($info.ProductName), $($info.ProductVersion))"
    }
    Write-Output "$file $($info.ProductName) $($info.ProductVersion)"
}
Get-FileHash -LiteralPath $installer
