"""检查 chunkwise_videos 目录下的视频片段是否存在编码错误或空视频，并可选删除。

用法:
    python check_video_clips.py [--workers 64] [--dir /path/to/chunkwise_videos]
    python check_video_clips.py --delete                     # 检查并删除问题文件
    python check_video_clips.py --delete-from report.json    # 根据已有报告直接删除

检查项:
    1. 文件大小 ≤ 500 字节  → 空视频（只有 mp4 容器头）
    2. ffprobe 无法读取视频流  → 编码损坏
    3. nb_read_frames == 0    → 无有效帧

输出:
    results/video_clip_check_report.json
"""

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from collections import Counter

MIN_VALID_SIZE = 500  # bytes


def check_one(video_path: str) -> dict | None:
    """返回 None 表示正常，否则返回错误信息 dict。"""
    fname = os.path.basename(video_path)

    size = os.path.getsize(video_path)
    if size <= MIN_VALID_SIZE:
        return {"file": fname, "size": size, "error": "empty_file"}

    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-select_streams", "v:0",
                "-count_frames",
                "-show_entries", "stream=nb_read_frames,codec_name,width,height",
                "-of", "json",
                video_path,
            ],
            capture_output=True, text=True, timeout=30,
        )
    except subprocess.TimeoutExpired:
        return {"file": fname, "size": size, "error": "ffprobe_timeout"}

    if result.returncode != 0:
        return {
            "file": fname, "size": size,
            "error": "ffprobe_failed",
            "stderr": result.stderr.strip()[:200],
        }

    try:
        info = json.loads(result.stdout)
    except json.JSONDecodeError:
        return {"file": fname, "size": size, "error": "ffprobe_bad_json"}

    streams = info.get("streams", [])
    if not streams:
        return {"file": fname, "size": size, "error": "no_video_stream"}

    stream = streams[0]
    nb_frames = stream.get("nb_read_frames", "0")
    if nb_frames in ("0", "N/A", ""):
        return {
            "file": fname, "size": size,
            "error": "zero_frames",
            "codec": stream.get("codec_name"),
        }

    stderr_text = result.stderr.strip()
    if stderr_text:
        return {
            "file": fname, "size": size,
            "error": "decode_warnings",
            "nb_frames": nb_frames,
            "stderr": stderr_text[:200],
        }

    return None


def delete_bad_files(bad_files: list, video_dir: str) -> int:
    """删除问题文件，返回成功删除的数量。"""
    deleted = 0
    for entry in bad_files:
        path = os.path.join(video_dir, entry["file"])
        if os.path.exists(path):
            os.remove(path)
            deleted += 1
    return deleted


def main():
    parser = argparse.ArgumentParser(description="批量检查视频片段完整性")
    parser.add_argument(
        "--dir",
        default="/scratch/dyvm6xra/dyvm6xrauser36/stream_benchs_datasets/OmniMMI/data/chunkwise_videos",
    )
    parser.add_argument("--workers", type=int, default=64)
    parser.add_argument(
        "--output", default="results/video_clip_check_report.json",
    )
    parser.add_argument(
        "--delete", action="store_true",
        help="检查完成后自动删除问题文件",
    )
    parser.add_argument(
        "--delete-from", type=str, default=None, metavar="REPORT.json",
        help="跳过检查，直接根据已有报告删除问题文件",
    )
    args = parser.parse_args()

    video_dir = args.dir

    if args.delete_from:
        with open(args.delete_from) as f:
            report = json.load(f)
        bad_files = report["bad_files"]
        print(f"从 {args.delete_from} 读取到 {len(bad_files)} 个问题文件")
        deleted = delete_bad_files(bad_files, video_dir)
        print(f"已删除 {deleted} 个文件")
        return

    all_files = [
        os.path.join(video_dir, f)
        for f in os.listdir(video_dir)
        if f.endswith(".mp4")
    ]
    all_files.sort()
    total = len(all_files)
    print(f"共 {total} 个文件, 使用 {args.workers} workers")

    bad_files = []
    done = 0

    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(check_one, f): f for f in all_files}
        for fut in as_completed(futures):
            done += 1
            if done % 5000 == 0 or done == total:
                print(f"  进度: {done}/{total}  已发现 {len(bad_files)} 个问题文件")
            result = fut.result()
            if result is not None:
                bad_files.append(result)

    error_counts = Counter(r["error"] for r in bad_files)
    summary = {
        "total_checked": total,
        "total_bad": len(bad_files),
        "error_counts": dict(error_counts),
        "bad_files": sorted(bad_files, key=lambda x: x["file"]),
    }

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\n===== 检查完成 =====")
    print(f"总文件数:   {total}")
    print(f"问题文件数: {len(bad_files)}")
    for err_type, cnt in error_counts.most_common():
        print(f"  {err_type}: {cnt}")
    print(f"报告已写入: {args.output}")

    if args.delete and bad_files:
        deleted = delete_bad_files(summary["bad_files"], video_dir)
        print(f"\n已删除 {deleted} 个问题文件")
    elif bad_files and not args.delete:
        print(f"\n提示: 添加 --delete 参数可自动删除, 或用 --delete-from {args.output} 根据报告删除")


if __name__ == "__main__":
    main()
