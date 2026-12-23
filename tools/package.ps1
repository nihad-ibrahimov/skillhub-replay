# Build a fresh unsigned release candidate from a clean checkout.
param([Parameter(Mandatory)][string]$Compiler, [switch]$Preview)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$compilerPath = (Resolve-Path -LiteralPath $Compiler).Path
$python = '.\.venv\Scripts\python.exe'
$mode=@()
$defines=@()
if ($Preview) {
    $version = & $python -c 'import replay; print(replay.PREVIEW_VERSION)'
    $mode=@('--preview')
    $defines=@('/DPreviewBuild')
    $binary='ReplayPreview'
    $title='SkillHub Replay Preview'
    $installer='dist\SkillHub-Replay-Preview-Setup.exe'
} else {
    $version = & $python -c 'import replay; print(replay.__version__)'
    $binary='SkillHubReplay'
    $title='SkillHub Replay'
    $installer="dist\SkillHub-Replay-$version-Setup.exe"
}
if ($LASTEXITCODE -or $version -notmatch '^\d+\.\d+\.\d+$') { throw 'Invalid app version' }
& "$PSScriptRoot\build.ps1" -Preview:$Preview
& $python tools/windows_bundle.py stage @mode
if ($LASTEXITCODE) { throw 'Could not stage release files' }
$bundle = (Resolve-Path "dist\$binary").Path
& $compilerPath /Q @defines "/DBundleDir=$bundle" "/DAppVersion=$version" tools\installer.iss
if ($LASTEXITCODE) { throw 'Installer build failed' }
foreach ($file in "$bundle\$binary.exe", $installer) {
    $info = (Get-Item -LiteralPath $file).VersionInfo
    # Inno Setup pads fixed-width version-resource strings with spaces.
    if ($info.ProductName.TrimEnd() -cne $title -or $info.ProductVersion.TrimEnd() -cne $version) {
        throw "Product metadata mismatch in $file ($($info.ProductName), $($info.ProductVersion))"
    }
    Write-Output "$file $($info.ProductName) $($info.ProductVersion)"
}
Get-FileHash -LiteralPath $installer
