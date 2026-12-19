$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$python = '.\.venv\Scripts\python.exe'
& $python -m replay model
if ($LASTEXITCODE) { throw 'Could not verify model' }
& $python -m PyInstaller --noconfirm --clean --windowed --onedir --name SkillHubReplay --add-data 'demo;demo' --exclude-module mcp --exclude-module huggingface_hub --exclude-module PIL --collect-binaries onnxruntime desktop_entry.py
if ($LASTEXITCODE) { throw 'Build failed' }
$bundle='dist\SkillHubReplay'
New-Item -ItemType Directory -Force -Path "$bundle\.models" | Out-Null
Copy-Item .models\*.onnx, .models\tokenizer.json -Destination "$bundle\.models"
$test=Start-Process -FilePath "$bundle\SkillHubReplay.exe" -ArgumentList '--self-test' -WindowStyle Hidden -PassThru -Wait
if ($test.ExitCode) { throw 'Bundle self-test failed' }
Write-Output 'Bundle self-test passed.'
