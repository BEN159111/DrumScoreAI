# 从源码恢复运行环境

仓库里**只放代码**（约 1MB）。下面三样东西太大，不进 Git，需要按需准备：

| 目录 | 大小 | 内容 | 怎么来 |
|---|---|---|---|
| `.venv\` | ≈1.5GB | Python 3.14 + torch + demucs + ADTOF + librosa | 见下方「1. Python 环境」 |
| `models\demucs\` | ≈400MB | 5 个 Demucs 权重 + 2 个 yaml | 见下方「2. Demucs 权重」 |
| `vendor\musescore\` | ≈322MB | MuseScore 4 便携副本 | 见下方「3. MuseScore」 |

## 1. Python 环境

```powershell
cd DrumScoreAI
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U pip
# 国内建议加清华镜像
.\.venv\Scripts\python.exe -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install numpy scipy soundfile librosa pymupdf mido matplotlib lxml tkinterdnd2 omegaconf dora-search einops julius pretty_midi
.\.venv\Scripts\python.exe -m pip install --no-deps -e .\demucs-main
.\.venv\Scripts\python.exe -m pip install --no-deps -e .\ADTOF-pytorch-main
```
> `demucs-main` 与 `ADTOF-pytorch-main` 两个源码目录必须在仓库里（它们很小），pip 用 `-e` 指向它们。

## 2. Demucs 权重

三个来源任选：

1. 装了 UVR（Ultimate Vocal Remover）：把 `D:\TOOLS\UVR\Ultimate Vocal Remover\models\Demucs_Models\v3_v4_repo\*.th`
   复制到 `models\demucs\`，再放上 `htdemucs.yaml`、`htdemucs_ft.yaml`（在 `demucs-main\demucs\remote\` 里）。
2. 让 demucs 自己下载：删掉 `models\demucs`，模型会从 `dl.fbaipublicfiles.com` 拉取（需能访问外网）。
3. 从本项目 Release 页面下载 `demucs-weights.zip` 解压到 `models\demucs\`。

## 3. MuseScore

程序导出 PDF 需要 `MuseScore4.exe`。两种方式：

- **便携**：把安装好的 MuseScore 4 整个目录复制到 `vendor\musescore\`（含 `bin\MuseScore4.exe`）。
  程序会优先用这份，完全自包含。
- **已安装**：直接装 MuseScore 4，然后改 `dsai\config.py` 里的 `_INSTALLED_MUSESCORE` 路径。

## 4. 验证

```powershell
.\.venv\Scripts\python.exe tools\smoke_test.py
```
输出 `REGRESSION OK` 即可。
