# Dong goi TransDic thanh ban phat hanh.
# Chay: powershell -ExecutionPolicy Bypass -File build_release.ps1
#
# Ket qua:
#   dist\TransDic\            thu muc chay duoc (TransDic.exe + model)
#   dist\TransDic-<ver>.zip   goi phat hanh

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$env:PYTHONPATH = $root

$version = "1.2.0"
# Chi dong goi model 1.3B (chat luong cao).
$modelDirs = @("nllb-1.3b-ct2-int8")
$distDir = Join-Path $root "dist\TransDic"
$zipPath = Join-Path $root "dist\TransDic-$version.zip"

function Step($message) {
    Write-Host ""
    Write-Host "==> $message" -ForegroundColor Cyan
}

foreach ($name in $modelDirs) {
    $modelSrc = Join-Path $root "models\$name"
    if (-not (Test-Path (Join-Path $modelSrc "model.bin"))) {
        throw "Chua co model $name. Chay: python setup_model.py"
    }
}

Step "Kiem tra ma nguon"
python -m compileall -q transdic app.py
if ($LASTEXITCODE -ne 0) { throw "Ma nguon co loi cu phap" }

Step "Chay kiem thu"
python tests\test_segmenter.py | Out-Null
if ($LASTEXITCODE -ne 0) { throw "test_segmenter that bai" }
python tests\test_glossary_v6.py | Out-Null
if ($LASTEXITCODE -ne 0) { throw "test_glossary_v6 that bai" }

Step "Build bang PyInstaller"
python -m PyInstaller TransDic.spec --noconfirm
if ($LASTEXITCODE -ne 0) { throw "PyInstaller that bai" }

Step "Chep model va du lieu"
New-Item -ItemType Directory -Force -Path (Join-Path $distDir "models") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $distDir "data") | Out-Null
foreach ($name in $modelDirs) {
    Copy-Item (Join-Path $root "models\$name") -Destination (Join-Path $distDir "models") -Recurse -Force
    # Bo metadata cache cua huggingface, khong can cho ban phat hanh.
    $cacheDir = Join-Path $distDir "models\$name\.cache"
    if (Test-Path $cacheDir) { Remove-Item $cacheDir -Recurse -Force }
}
Copy-Item (Join-Path $root "data\glossary.v6.json") -Destination (Join-Path $distDir "data") -Force
Copy-Item (Join-Path $root "data\settings.json") -Destination (Join-Path $distDir "data") -Force
New-Item -ItemType Directory -Force -Path (Join-Path $distDir "assets") | Out-Null
Copy-Item (Join-Path $root "assets\icon.png") -Destination (Join-Path $distDir "assets") -Force
Copy-Item (Join-Path $root "assets\screenshot.png") -Destination (Join-Path $distDir "assets") -Force
Copy-Item (Join-Path $root "README.md") -Destination $distDir -Force

Step "Tu kiem tra ban dong goi"
$exe = Join-Path $distDir "TransDic.exe"
$log = Join-Path $distDir "selftest.log"
if (Test-Path $log) { Remove-Item $log -Force }
$proc = Start-Process -FilePath $exe -ArgumentList "--selftest" -PassThru -Wait
$content = if (Test-Path $log) { Get-Content $log -Raw -Encoding UTF8 } else { "" }
Write-Host $content
if ($content -notmatch "SELFTEST: PASS") {
    throw "Ban dong goi khong vuot qua tu kiem tra"
}
Remove-Item $log -Force

Step "Nen goi phat hanh"
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
Compress-Archive -Path $distDir -DestinationPath $zipPath -CompressionLevel Optimal

$size = [math]::Round((Get-Item $zipPath).Length / 1MB, 1)
$total = [math]::Round(((Get-ChildItem $distDir -Recurse -File | Measure-Object -Sum Length).Sum) / 1MB, 1)

Write-Host ""
Write-Host "XONG" -ForegroundColor Green
Write-Host "  Thu muc : $distDir  ($total MB)"
Write-Host "  Goi zip : $zipPath  ($size MB)"
