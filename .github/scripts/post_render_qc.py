# -*- coding: utf-8 -*-
"""
.github/scripts/post_render_qc.py
=================================
Chốt chặn hậu kiểm (Post-Render QC Gate) chạy thẳng trên GitHub Actions sau khi render MP4
và TRƯỚC KHI upload lên Google Drive.

Kiểm tra:
  1. File tồn tại & dung lượng > 1 MB (tránh file rỗng/hỏng).
  2. ffprobe: có cả video stream + audio stream, pixel_format yuv420p,
     đúng độ phân giải 1080x1920 (nếu không phải bản draft scale != 1).
  3. Thời lượng hợp lệ: 15s – 60s (cảnh báo nếu ngoài khoảng chuẩn 22s – 42s).
  4. ffmpeg blackdetect: chặn nếu có đoạn đen liên tục >= 1.5s.
  5. ffmpeg silencedetect: chặn nếu có đoạn câm liên tục >= 4.0s hoặc tổng im lặng > 50%.
  6. Xuất 1 tấm ảnh lưới duy nhất `contact_sheet_{video_id}.jpg` (3x2: 0.5s, 20%, 40%, 60%, 80%, cuối video)
     và `qc_report_{video_id}.json` cạnh file MP4 để duyệt mắt mà không cần tải video nặng về máy.

Exit code:
  0 = PASS (cho phép upload Drive)
  1 = FAIL (chặn upload Drive, giữ nguyên nhánh tạm render-* để điều tra)
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MIN_FILE_BYTES = 1_000_000  # 1 MB
MIN_DURATION_SEC = 15.0
MAX_DURATION_SEC = 60.0
WARN_MIN_SEC = 22.0
WARN_MAX_SEC = 42.0
MAX_BLACK_SEG_SEC = 1.5
MAX_SILENCE_SEG_SEC = 4.0
MAX_SILENCE_RATIO = 0.50


def run_cmd(cmd: list[str], timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def probe_video(video_path: Path) -> dict:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_format", "-show_streams",
        "-of", "json",
        str(video_path),
    ]
    res = run_cmd(cmd, timeout=30)
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe thất bại: {res.stderr.strip()}")
    return json.loads(res.stdout)


def detect_black_segments(video_path: Path) -> list[float]:
    cmd = [
        "ffmpeg", "-hide_banner", "-i", str(video_path),
        "-vf", "blackdetect=d=0.5:pix_th=0.10",
        "-an", "-f", "null", "-",
    ]
    res = run_cmd(cmd, timeout=90)
    return [float(m) for m in re.findall(r"black_duration:([0-9.]+)", res.stderr or "")]


def detect_silence_segments(video_path: Path) -> list[float]:
    cmd = [
        "ffmpeg", "-hide_banner", "-i", str(video_path),
        "-af", "silencedetect=noise=-40dB:d=1.5",
        "-vn", "-f", "null", "-",
    ]
    res = run_cmd(cmd, timeout=90)
    return [float(m) for m in re.findall(r"silence_duration:\s*([0-9.]+)", res.stderr or "")]


def make_contact_sheet(video_path: Path, duration: float, out_path: Path) -> bool:
    if duration <= 1.0:
        return False
    fractions = [0.0, 0.20, 0.40, 0.60, 0.80, 1.0]
    timestamps = []
    for f in fractions:
        if f == 0.0:
            t = min(0.5, duration * 0.1)
        elif f == 1.0:
            t = max(0.5, duration - 0.5)
        else:
            t = duration * f
        timestamps.append(t)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        frame_files = []
        for idx, ts in enumerate(timestamps, start=1):
            fp = tmp_dir / f"f{idx}.jpg"
            cmd = [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-ss", f"{ts:.2f}",
                "-i", str(video_path),
                "-frames:v", "1",
                "-vf", "scale=360:640:force_original_aspect_ratio=decrease,pad=360:640:(ow-iw)/2:(oh-ih)/2",
                "-q:v", "3",
                str(fp),
            ]
            r = run_cmd(cmd, timeout=30)
            if r.returncode == 0 and fp.exists():
                frame_files.append(fp)

        if len(frame_files) < 6:
            return False

        inputs = []
        for fp in frame_files:
            inputs.extend(["-i", str(fp)])
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            *inputs,
            "-filter_complex", "xstack=inputs=6:layout=0_0|w0_0|w0+w1_0|0_h0|w0_h0|w0+w1_h0",
            "-q:v", "3",
            str(out_path),
        ]
        r = run_cmd(cmd, timeout=30)
        return r.returncode == 0 and out_path.exists()


def main() -> int:
    parser = argparse.ArgumentParser(description="Post-Render QC Gate & Contact Sheet Generator")
    parser.add_argument("video_path", help="Đường dẫn file MP4 sau render")
    parser.add_argument("video_id", help="Mã video (vd: nct_v161)")
    parser.add_argument("--skip-resolution", action="store_true", help="Bỏ qua kiểm tra 1080x1920 (cho bản draft)")
    args = parser.parse_args()

    vp = Path(args.video_path)
    vid = args.video_id
    errors: list[str] = []
    warnings: list[str] = []

    print(f"🔍 [Post-Render QC] Kiểm tra {vid}: {vp}")
    if not vp.exists():
        print(f"❌ FAIL: Không tìm thấy file {vp}")
        return 1

    size_bytes = vp.stat().st_size
    if size_bytes < MIN_FILE_BYTES:
        errors.append(f"Dung lượng file quá nhỏ: {size_bytes / 1024:.1f} KB (< 1 MB).")

    info = {}
    duration = 0.0
    width = height = 0
    pix_fmt = ""
    v_codec = ""
    has_audio = False

    try:
        info = probe_video(vp)
        fmt = info.get("format", {})
        duration = float(fmt.get("duration", 0.0))
        streams = info.get("streams", [])
        v_streams = [s for s in streams if s.get("codec_type") == "video"]
        a_streams = [s for s in streams if s.get("codec_type") == "audio"]

        if not v_streams:
            errors.append("Không có video stream.")
        else:
            vs = v_streams[0]
            width = int(vs.get("width", 0))
            height = int(vs.get("height", 0))
            pix_fmt = str(vs.get("pix_fmt", ""))
            v_codec = str(vs.get("codec_name", ""))
            if not args.skip_resolution and (width != 1080 or height != 1920):
                errors.append(f"Sai độ phân giải: {width}x{height} (kỳ vọng 1080x1920).")
            if pix_fmt and pix_fmt != "yuv420p":
                errors.append(f"Sai pixel format: {pix_fmt} (kỳ vọng yuv420p).")

        has_audio = len(a_streams) > 0
        if not has_audio:
            errors.append("Không có audio stream (video bị mất tiếng).")

        if duration < MIN_DURATION_SEC:
            errors.append(f"Thời lượng quá ngắn: {duration:.1f}s (< {MIN_DURATION_SEC}s).")
        elif duration > MAX_DURATION_SEC:
            errors.append(f"Thời lượng vượt giới hạn kênh: {duration:.1f}s (> {MAX_DURATION_SEC}s).")
        elif duration < WARN_MIN_SEC or duration > WARN_MAX_SEC:
            warnings.append(f"Thời lượng {duration:.1f}s nằm ngoài khoảng tối ưu kênh ({WARN_MIN_SEC}–{WARN_MAX_SEC}s).")
    except Exception as e:
        errors.append(str(e))

    black_durs = []
    silence_durs = []
    if vp.exists() and size_bytes >= MIN_FILE_BYTES:
        black_durs = detect_black_segments(vp)
        max_black = max(black_durs) if black_durs else 0.0
        if max_black >= MAX_BLACK_SEG_SEC:
            errors.append(f"Phát hiện màn hình đen liên tục {max_black:.2f}s (>= {MAX_BLACK_SEG_SEC}s).")

        if has_audio and duration > 0:
            silence_durs = detect_silence_segments(vp)
            max_sil = max(silence_durs) if silence_durs else 0.0
            sil_ratio = sum(silence_durs) / duration
            if max_sil >= MAX_SILENCE_SEG_SEC:
                errors.append(f"Phát hiện đoạn câm/im lặng liên tục {max_sil:.2f}s (>= {MAX_SILENCE_SEG_SEC}s).")
            if sil_ratio > MAX_SILENCE_RATIO:
                errors.append(f"Tổng thời gian im lặng quá cao: {sil_ratio * 100:.1f}% (> {MAX_SILENCE_RATIO * 100:.0f}%).")

    sheet_path = vp.parent / f"contact_sheet_{vid}.jpg"
    sheet_ok = False
    if duration > 1.0:
        try:
            sheet_ok = make_contact_sheet(vp, duration, sheet_path)
            if not sheet_ok:
                warnings.append("Không xuất được contact_sheet.jpg.")
        except Exception as e:
            warnings.append(f"Lỗi tạo contact_sheet: {e}")

    report = {
        "video_id": vid,
        "status": "PASS" if not errors else "FAIL",
        "size_mb": round(size_bytes / (1024 * 1024), 2),
        "duration_sec": round(duration, 2),
        "resolution": f"{width}x{height}",
        "codec": v_codec,
        "pix_fmt": pix_fmt,
        "has_audio": has_audio,
        "black_segments": black_durs,
        "silence_segments": silence_durs,
        "contact_sheet": str(sheet_path) if sheet_ok else "",
        "warnings": warnings,
        "errors": errors,
    }
    report_path = vp.parent / f"qc_report_{vid}.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"    Size: {report['size_mb']} MB | Dur: {report['duration_sec']}s | {report['resolution']} | {v_codec}/{pix_fmt} | Audio: {has_audio}")
    if sheet_ok:
        print(f"    Contact Sheet: {sheet_path}")
    for w in warnings:
        print(f"    ⚠️ WARN: {w}")
    if errors:
        for e in errors:
            print(f"    ❌ FAIL: {e}")
        print(f"❌ [Post-Render QC] {vid} KHÔNG ĐẠT — Chặn upload Google Drive.")
        return 1

    print(f"✅ [Post-Render QC] {vid} PASS — Đủ điều kiện upload Google Drive.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
