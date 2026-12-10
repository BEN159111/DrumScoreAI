"""命令行入口：python drumscore.py <音频文件> [--hq]"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main() -> int:
    ap = argparse.ArgumentParser(description="把一首歌自动转成鼓谱（PDF + MIDI）")
    ap.add_argument("audio", help="音频文件路径")
    ap.add_argument("-o", "--out", default=None, help="输出目录（默认在音频旁边）")
    ap.add_argument("--hq", action="store_true", help="使用 htdemucs_ft 高精度分轨（更慢）")
    ap.add_argument("--deep", action="store_true",
                    help="深度投票：3 次独立分轨+识别（约 6 分钟，最干净）")
    ap.add_argument("--no-ensemble", action="store_true", help="关闭多参数投票（最快）")
    ap.add_argument("--meter", default="auto",
                    choices=["auto", "4/4", "3/4", "2/4", "6/8", "9/8"],
                    help="拍号（默认 auto：以 4/4 为主，明显是三拍子才切 3/4）")
    ap.add_argument("--title", default=None, help="乐谱标题")
    ap.add_argument("--composer", default="", help="作者/乐队")
    ap.add_argument("--keep-work", action="store_true", help="保留中间文件")
    args = ap.parse_args()

    # imported after argument parsing: --help then works without torch/librosa
    from dsai.pipeline import run

    src = Path(args.audio)
    if not src.exists():
        print(f"找不到文件：{src}", file=sys.stderr)
        return 2
    out = Path(args.out) if args.out else src.parent / f"{src.stem}_鼓谱"
    if args.meter == "auto":
        time_sig: tuple[int, int] | str = "auto"
    else:
        num, den = (int(x) for x in args.meter.split("/"))
        time_sig = (num, den)
    res = run(
        src,
        out_dir=out,
        model_name="htdemucs_ft" if args.hq else "htdemucs",
        title=args.title or src.stem,
        composer=args.composer,
        cleanup=not args.keep_work,
        ensemble=1 if args.no_ensemble else 7,
        audio_runs=3 if args.deep else 1,
        time_sig=time_sig,
    )
    print("完成：")
    for k, v in res.items():
        print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
