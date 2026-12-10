# DrumScoreAI

把音频自动转换成鼓谱的工具，输出 MuseScore 工程、PDF 与 MIDI。

可直接运行的 Windows 整合包（517 MB，内含 MuseScore 与分轨模型）：[Releases](https://github.com/BEN159111/DrumScoreAI/releases/latest)

## 用到的开源项目

| 项目 | 用途 | 许可 |
|---|---|---|
| [Demucs](https://github.com/facebookresearch/demucs) | 四轨分离（人声 / 鼓 / 贝斯 / 其他） | MIT |
| [ADTOF-pytorch](https://github.com/MZehren/ADTOF) | 鼓点帧级识别（5 类鼓件） | 见 `ADTOF-pytorch-main/LICENSE` |
| [librosa](https://librosa.org/) | 节拍与速度估计 | ISC |
| [MuseScore](https://musescore.org/) | `.mscx` → PDF 排版导出（仅整合包内，不随仓库分发） | GPL-3.0 |
| [PyTorch](https://pytorch.org/) | 推理后端 | BSD-3 |

`demucs-main/`、`ADTOF-pytorch-main/` 是上述项目的源码副本，仅为离线安装方便而内置，版权归原作者所有。

本仓库代码采用 [MIT](LICENSE) 许可。

---

*本项目仅供个人学习与音乐分析使用，请勿用于传播受版权保护的乐谱。*
