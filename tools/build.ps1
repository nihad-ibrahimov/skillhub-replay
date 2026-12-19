$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$python = '.\.venv\Scripts\python.exe'
& $python -m replay model
if ($LASTEXITCODE) { throw 'Could not verify model' }
& $python -m PyInstaller --noconfirm --clean --windowed --onedir --icon docs/app.ico --name SkillHubReplay --add-data 'demo;demo' --exclude-module mcp --exclude-module huggingface_hub --collect-binaries onnxruntime desktop_entry.py
if ($LASTEXITCODE) { throw 'Build failed' }
$bundle='dist\SkillHubReplay'
New-Item -ItemType Directory -Force -Path "$bundle\.models" | Out-Null
foreach ($model in 'tokenizer.json','model_quint8_avx2.onnx','semantic-tokenizer.json','semantic-model_quint8_avx2.onnx','multi-model_quantized.onnx','multi-tokenizer.json','e5-tokenizer.json','e5-model_quantized.onnx','tr-tokenizer.json','tr-encoder_model_quantized.onnx','tr-decoder_model_quantized.onnx') {
    Copy-Item -LiteralPath ".models\$model" -Destination "$bundle\.models"
}
$test=Start-Process -FilePath "$bundle\SkillHubReplay.exe" -ArgumentList '--self-test' -WindowStyle Hidden -PassThru -Wait
if ($test.ExitCode) { throw 'Bundle self-test failed' }
Write-Output 'Bundle self-test passed.'
