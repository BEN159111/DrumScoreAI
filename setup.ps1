# 一键重建运行环境（Windows / PowerShell）
# 用法：右键“使用 PowerShell 运行”，或在 PowerShell 里执行：
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "== DrumScoreAI 环境安装 ==" -ForegroundColor Cyan

# 1) 找到 Python 3.10+
$py = $null
foreach ($cand in @("py -3.14", "py -3.13", "py -3.12", "py -3.11", "python")) {
    try {
        $ver = & cmd /c "$cand --version" 2>$null
        if ($ver -match "Python 3\.(\d+)") {
            $minor = [int]$Matches[1]
            if ($minor -ge 10) { $py = $cand; break }
        }
    } catch { }
}
if (-not $py) {
    Write-Host "没有找到 Python 3.10+，请先安装：https://www.python.org/downloads/" -ForegroundColor Red
    exit 1
}
Write-Host "使用：$py"

# 2) 建 venv
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    & cmd /c "$py -m venv .venv"
}
$vpy = ".\.venv\Scripts\python.exe"

# 3) 装依赖（默认清华镜像，可删掉 --index-url 用官方源）
$mirror = "--index-url https://pypi.tuna.tsinghua.edu.cn/simple"
Write-Host "安装 torch（CPU 版，约 250MB）..."
& $vpy -m pip install -U pip $mirror
& $vpy -m pip install torch torchaudio $mirror
Write-Host "安装其余依赖..."
& $vpy -m pip install numpy scipy soundfile librosa pymupdf mido matplotlib lxml tkinterdnd2 omegaconf dora-search einops julius pretty_midi $mirror
Write-Host "安装 demucs / ADTOF（本地源码）..."
& $vpy -m pip install --no-deps -e .\demucs-main
& $vpy -m pip install --no-deps -e .\ADTOF-pytorch-main

# 4) 检查模型
if (-not (Test-Path "models\demucs\955717e8-8726e21a.th")) {
    Write-Host "警告：models\demucs 里没有 Demucs 权重，首次分轨会自动从网上下载（需要能访问外网）。" -ForegroundColor Yellow
}

# 5) 自检
Write-Host "自检..." -ForegroundColor Cyan
& $vpy tools\smoke_test.py
Write-Host "完成！双击 DrumScoreAI.exe 即可使用。" -ForegroundColor Green
pause
