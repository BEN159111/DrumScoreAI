# DrumScoreAI · 一键鼓谱生成器

![CI](https://github.com/BEN159111/DrumScoreAI/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey)
![License](https://img.shields.io/badge/license-MIT-green)
![Release](https://img.shields.io/github/v/release/BEN159111/DrumScoreAI)
![Downloads](https://img.shields.io/github/downloads/BEN159111/DrumScoreAI/total)

把一首歌（mp3 / wav / flac / m4a …）丢进去，自动输出**可直接打印的鼓谱 PDF**、**可编辑的 MuseScore 工程**和**MIDI 鼓轨**。

这是为你「UVR 分轨 → 鼓点识别 → 鼓谱制作」这条流程做的全自动版本：不用再手动开 UVR、REAPER、MuseScore 来回倒腾。

| | |
|---|---|
| **输入** | mp3 / flac / wav / m4a（单曲，或一整个文件夹批量） |
| **输出** | 五线鼓谱 PDF + MuseScore 工程 + MIDI |
| **耗时** | 一首 4 分钟的歌约 1.5 分钟；最干净的模式约 7 分钟 |
| **要装什么** | 整合包内置 MuseScore 与分轨模型，双击即用 |
| **要联网吗** | 不用（首次装环境除外） |
| **要懂鼓 / 懂代码吗** | 都不用 |

能自动识别：**底鼓、军鼓、踩镲、高音镲、叮叮镲、嗵鼓**，支持整文件夹批量处理、处理途中追加歌曲。

![界面](docs/images/gui.png)

## 📦 下载（不会用代码的直接下这个）

**[⬇ Download DrumScoreAI v1.0（Windows 整合包，517MB）](https://github.com/BEN159111/DrumScoreAI/releases/latest)**

整合包里已经包含 Python 运行环境搭建脚本、**MuseScore**、**Demucs 分轨模型**，解压后右键运行 `setup.ps1`，再双击 `DrumScoreAI.exe` 即可，不需要另外安装任何东西。

> 仓库里只有源码（12MB）；完整的可运行包在 **Releases** 页面。

生成的鼓谱长这样（五线谱，每行 4 小节，可直接打印）：

![示例谱面](docs/images/score.png)

---

## 1. 怎么用（傻瓜式）

### 方式 A：双击 exe（推荐）
双击 **`DrumScoreAI.exe`** → 深色窗口弹出 → 把音频（或整个文件夹）拖进去 → 点「开始生成鼓谱」（也可直接按 Enter）。

- **单个文件**：拖入文件即可
- **批量**：点「选择文件夹…」或直接把文件夹拖进窗口，列表会列出所有音频，**逐个处理**；顶部是总进度条，每个文件单独显示「等待 / 处理中 / 完成 / 失败」
- 把 mp3 拖到 `DrumScoreAI.exe` 图标上，会直接打开并填好这首歌

界面上可以设：
- **输出目录**（留空 = 每首歌旁边生成 `歌名_鼓谱`；批量时在该目录下按歌名建子文件夹）
- **拍号**：自动（默认，以 4/4 为主，只有明显三拍子才切 3/4）/ 4/4 / 3/4 / 6/8 / 2/4
- **分轨精度**：标准 ≈1.5 分钟 / 高精度 ≈5 分钟
- **投票模式（三选一）**：无投票 ≈1.5 分钟 / 多参数投票（7 组）≈1.5 分钟 / 深度投票（3 次独立分轨）≈7 分钟
- **保留中间文件**：不勾则跑完自动删临时文件

完成后自动打开第一个 PDF，输出目录里只有三样：

```
歌名_鼓谱\
    歌名.pdf      ← 打印用鼓谱（每行 2 小节）
    歌名.mscx     ← MuseScore 工程（可改音符、改段落名、换排版）
    歌名.mid      ← MIDI 鼓轨（可拖进 REAPER + Superior Drummer 听效果）
```

### 方式 B：命令行
```bat
.venv\Scripts\python.exe drumscore.py "歌.mp3" --title "歌名" --composer "乐队"
.venv\Scripts\python.exe drumscore.py "歌.mp3" --deep     :: 3 次独立分轨投票（约 6 分钟）
.venv\Scripts\python.exe drumscore.py "歌.mp3" --hq       :: htdemucs_ft 高精度分轨
```

---

## 2. 它是怎么工作的

```
音频 ──► ① Demucs 分轨 ──► 鼓组 stem ──► ② ADTOF 鼓点识别 ──► ③ 节拍/小节网格
                                                                      │
                                    ⑤ MuseScore 出谱 ◄── ④ 律动归纳与清理 ◄┘
                                          │
                                    PDF / mscx / MIDI
```

| 步骤 | 用什么 | 说明 |
|---|---|---|
| ① 分轨 | Demucs `htdemucs`（高精度用 `htdemucs_ft`）**直接复用你 UVR 里已下载的模型权重** | 不用开 UVR；权重从 `D:\TOOLS\UVR\...\Demucs_Models` 复制到 `models\demucs` |
| ② 鼓点识别 | ADTOF（PyTorch 版，Frame-RNN，5 类：底鼓/军鼓/嗵鼓/踩镲/吊镲） | 在 MDBDrums++ 上 F 值约 88.5%，是目前开源里最稳的鼓转录模型之一 |
| ③ 节拍 | librosa 节拍跟踪 + 最小二乘拟合固定 BPM + 强拍相位投票 | 输出小节线、拍号 4/4、速度标记 |
| ④ 律动归纳 | 自研：16 分音符量化 → 镲片/军鼓/底鼓清理 → **7 轮不同参数的生成 + 逐音符投票取共识** → 相似小节聚类 → 按"最完整的那一小节"回填 → 段落检测（Foote novelty） | **这一步是"不像乱码"的关键**：真人鼓谱写的是重复律动，不是每一击的流水账 |
| ⑤ 出谱 | 直接生成 MuseScore 原生 `.mscx`（单线打击乐谱、× 符头、**双声部：镲在上符杆朝上 / 鼓在下符杆朝下**、**每行 2 小节**）→ `MuseScore4.exe -o` 导 PDF | 双声部是标准鼓谱写法；镲和军鼓拉开 2 个音位，MuseScore 就不会再把第二声部往右挤，符头自然对齐 |

---

## 3. 目录结构

```
DrumScoreAI\
    DrumScoreAI.exe           ← 双击这个（深色界面）
    启动鼓谱生成器.bat         ← 备用启动方式（内容相同）
    拖入音频生成鼓谱.bat       ← 把音频拖到它上面，命令行跑
    gui.py                   图形界面
    drumscore.py             命令行入口
    assets\                  图标
    dsai\                    核心代码
        separate.py           分轨
        transcribe.py         ADTOF 推理 + 峰值提取
        beats.py              节拍/小节网格
        groove.py             律动归纳 + 多轮投票（最关键的一步）
        structure.py          段落检测
        score.py              生成 .mscx（记谱规则都在 DRUMSET 里）
        render.py             调 MuseScore 导 PDF
        pipeline.py           串起来
    models\demucs\            Demucs 权重（从 UVR 复制来的，约 400MB）
    work\<歌名>\              中间文件（勾"保留中间文件"才留）
    out\                      调试产物、对比图
```

---

## 4. 关于你原来的工具链

- **UVR**：不用再开了。它的 Demucs 权重我直接复用，效果一样（甚至更好，因为固定用 `htdemucs`/`htdemucs_ft`，不受 GUI 里模型选择影响）。
- **MuseScore 4**：仍然是出谱引擎，但由程序自动调用，无需手动导入导出。生成的 `.mscx` 可以直接双击打开继续改。
- **REAPER + Superior Drummer 3**：推荐这样用——
  1. 把生成的 `.mid` 拖进 REAPER；
  2. 挂 Superior Drummer 3，听自动鼓谱弹出来对不对；
  3. 哪里不对直接改 MIDI（比改谱快）；
  4. 改完可以把 MIDI 再拖回 MuseScore（或直接改 `.mscx`）出最终 PDF。
- 你之前"做出来跟乱码一样"的根因，通常是两件事：**(a) 没有做律动归纳，把每一击都当音符写**；**(b) MIDI 直接导进 MuseScore，鼓的映射/声部乱掉**。这两点这套流程都专门处理了。

---

## 5. 准确度（拿 18 and Life 对比你给的参考谱）

对照 `C:\Users\WFX\Desktop\DSH\Skid Row - 18 and life.pdf`（89 BPM、4/4、84 小节、2 页）：

| 项目 | 结果 |
|---|---|
| 速度 | 拟合 90.4 BPM，参考谱标 ♩=90 ✅ |
| 拍号/调号 | 4/4、打击乐谱号 ✅ |
| 小节数 | 83 小节 / **4 页**（每行 2 小节，符合"一小节不超过纸宽一半"）|
| 时间对齐 | 自动校准出 ADTOF 约有 +40ms 延迟，校准后 **81% 的鼓点落在 16 分网格上**（校准前 27%）✅ |
| 投票共识 | 深度投票：3 次独立分轨 × 3 组参数 = 9 份谱逐音符投票，只保留过半共识 ✅ |
| 符头对齐 | 全部写成**单声部和弦**，同一时刻的军鼓/踩镲/底鼓共用一根符杆，符头垂直对齐 ✅ |
| 鼓件总数 | 踩镲 587、底鼓 258、军鼓 183、嗵鼓 66、吊镲 28（共 1122 音符，深度投票版） |
| 军鼓数 | 180 ≈ 2/小节（参考也是 2、4 拍反拍为主）✅ |
| 底鼓 | 主体节奏对，个别 16 分加花位置有出入 ⚠️ |
| 踩镲 | 主歌/副歌八分律动对；前奏弱踩镲已用高频包络补检补到八分（第 4 小节起），但仍比参考谱晚 1 小节 ⚠️ |
| 吊镲 | 段落起点基本能抓到，会有零星误判 ⚠️ |
| 段落标记 | 自动检测到 6 个段落（第 9、20、58、66、76、84 小节），参考谱是 10 个（intro/verse/pre chorus/chorus/middle 8/solo/outro）⚠️ |
| 记谱细节 | 无 ghost note、无 flam、无三连音、无开镲标记，量化到 16 分音符 ⚠️ |

**结论**：主体律动（底鼓+军鼓+八分踩镲）已经可以直接用；前奏和加花需要人工补几分钟；段落名建议在 MuseScore 里改成 intro/verse/chorus 这种。

👉 可视化对比：`out\compare_final.png`（左：参考谱，右：自动生成）

---

## 6. 已知问题 / 下一步

1. **弱奏踩镲**：ADTOF 对安静段落不敏感（模型把前奏的踩镲判成了 crash，hihat 通道几乎为 0）。现在用"高频包络 + 每小节相对阈值"补检，并把误判的 crash 降级回踩镲；前奏已能出八分律动，但仍不如参考谱整齐。
2. **段落名是 A/B/C**：程序只能检测"哪里变了"，判断不了"这是副歌"。可在 GUI 里加一个手动标注段落的界面。
3. **嗵鼓/吊镲语义粗**：模型只输出一个"tom"类和"crash"类，具体是高嗵/中嗵/落地嗵、crash/ride 靠规则猜的。
4. **不支持变速歌**：目前用单一 BPM 网格；现场版/渐慢渐快会错位。
5. **投票的多样性**：默认 7 轮是同一份识别结果换参数；勾「深度投票」会跑 3 次**独立分轨**（Demucs shifts 0/1/2）+ 每次识别，再做 9 份谱的投票，多样性明显更好（约 6 分钟）。
6. **双声部的横向偏移**：镲（声部 1，符杆朝上）和鼓（声部 2，符杆朝下）是标准写法。MuseScore 在两声部音符靠得太近时会把下声部往右挪半格；把镲放到比军鼓高 2 个音位后基本不再触发，但在个别密集位置仍可能有 1~2 像素的偏移，属于 MuseScore 排版引擎行为，不是数据错误。
7. **实测耗时**：整首歌标准模式冷启动约 **1 分 27 秒**；深度投票（3 次分轨）实测 **7 分 03 秒**，都在 10 分钟内。
8. **exe 是启动器**：`DrumScoreAI.exe` 只有 54KB，作用是调用同目录 `\.venv` 里的 python 启动 GUI（不弹控制台）。所以**整个文件夹要一起保留**，不能只拷 exe。把 `.venv` + torch 全部打成一个 exe 也能做，但体积 1.5GB+ 且启动更慢，性价比不高。

---

## 7. 环境与依赖（哪些能删、哪些不能）

**必须保留的**
| 组件 | 作用 | 删了会怎样 |
|---|---|---|
| `DrumScoreAI\.venv` | Python 3.14 + torch + demucs + ADTOF + librosa | 程序起不来 |
| `models\demucs` | 5 个 Demucs 权重（约 400MB）+ 2 个 yaml | 分轨失败 |
| `demucs-main` / `ADTOF-pytorch-main` | 源码目录（`pip -e` 指向这里） | 导入失败 |
| `vendor\musescore`（或已装的 MuseScore 4） | 把 `.mscx` 导成 PDF | **仍能出 `.mscx` 和 `.mid`，只是没有 PDF**（程序提示后继续） |

**可以随便删的**
| 组件 | 说明 |
|---|---|
| **UVR / Ultimate Vocal Remover** | 完全不需要。它的 Demucs 权重早已**复制**到 `models\demucs`，代码里没有任何 UVR 路径引用 |
| **Superior Drummer 3** | 从未被调用 |
| **REAPER** | 从未被调用（MIDI 你可以手动拖进去用，但程序不依赖它） |
| **ffmpeg** | 不需要。音频用自带的 libsndfile 解码（已确认支持 MP3），不调 ffmpeg |

MuseScore 现在**随项目自带**：`vendor\musescore\` 是从 `D:\TOOLS\MuseScore 4` 复制的完整便携副本（322MB），
`dsai/config.py` 会优先用它，找不到才回落到已安装路径。所以整个文件夹可以脱离系统里的 MuseScore 独立运行。

- 换 MuseScore：改 `dsai\config.py` 里的 `_INSTALLED_MUSESCORE`。
- 搬到别的电脑：拷整个 `DrumScoreAI` 文件夹即可（含 `.venv`、`models`、`vendor`）。
- 别把 `.exe` 单独拷走——它只是启动器，依赖同目录的 `.venv`。

---

## 8. 上传 GitHub

仓库里**只提交代码**（约 1MB），大文件靠 `.gitignore` 排除：

```
已忽略：.venv/  models/  vendor/  work/  out/  __pycache__/  *_鼓谱/
```

别人 clone 后按 **[docs/SETUP.md](docs/SETUP.md)** 三步恢复环境（Python / Demucs 权重 / MuseScore）。

如果你确实想把 MuseScore、权重一起放进 Git，用 Git LFS：

```powershell
git lfs install
git lfs track "vendor/musescore/**" "models/demucs/**"
git add .gitattributes
```

⚠️ 但这会占 **≈720MB** LFS 配额（GitHub 免费额度 1GB 存储 + 1GB/月流量），克隆也很慢。
更常见的做法是把这两个目录打成 zip 放到 **Release** 里，README 里给下载链接。

本项目就是这么做的：代码在仓库，517MB 整合包在 [Releases](https://github.com/BEN159111/DrumScoreAI/releases)。

---

## 9. 用到的开源项目

| 项目 | 用途 | 许可 |
|---|---|---|
| [Demucs](https://github.com/facebookresearch/demucs) | 人声/鼓/贝斯/其他 四轨分离 | MIT |
| [ADTOF-pytorch](https://github.com/MZehren/ADTOF) | 鼓点帧级识别（5 类鼓件） | 见 `ADTOF-pytorch-main/LICENSE` |
| [librosa](https://librosa.org/) | 节拍/速度估计 | ISC |
| [MuseScore](https://musescore.org/) | `.mscx` → PDF 排版导出（仅整合包内，不随仓库分发） | GPL-3.0 |
| [PyTorch](https://pytorch.org/) | 推理后端 | BSD-3 |

`demucs-main/`、`ADTOF-pytorch-main/` 是上述项目的源码副本，仅为离线安装方便而内置，版权归原作者所有。

---

*本项目仅供个人学习与音乐分析使用，请勿用于传播受版权保护的乐谱。*

## 许可证

[MIT](LICENSE) © 2026 BEN159111
