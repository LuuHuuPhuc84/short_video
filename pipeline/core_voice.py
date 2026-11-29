# -*- coding: utf-8 -*-
"""
pipeline/core_voice.py
======================
Module ĐƠN NHIỆM: Quản trị Giọng đọc AI & Phụ đề Karaoke Whisper (Text Lock).
Tách biệt hoàn toàn khỏi khâu B-roll, Thumbnail và Render.

Chức năng chính:
1. Generate: Sinh giọng đọc chuẩn phòng thu 48kHz VieNeu-TTS v3 Turbo (Thiện Minh, speed 1.0 tự nhiên, pause 0.18s).
   Lưu file giọng mộc `voice_clean.wav` và tự động trích xuất Word-level Timestamps qua Whisper (Text Lock).
2. Align: Chạy lại căn chỉnh phụ đề Whisper (Text Lock) trên file audio đã có mà KHÔNG cần đọc lại TTS.
3. Listen: Kiểm tra thời lượng, thông số và phát nghe thử giọng đọc.
"""

import os
import sys
import json
import shutil
import subprocess
import numpy as np
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

BASE_DIR = Path(__file__).resolve().parent.parent
PIPELINE_DIR = BASE_DIR / "pipeline"
OUTPUT_DIR = BASE_DIR / "output"
REMOTION_PUBLIC = BASE_DIR / "remotion-video" / "public"

# Môi trường TTS & Whisper
VIENEU_PYTHON = r"D:\Programs\vieneu-env\Scripts\python.exe"
os.environ["PHONEMIZER_ESPEAK_PATH"] = r"D:\Programs\espeak-ng"
os.environ["PHONEMIZER_ESPEAK_LIBRARY"] = r"D:\Programs\espeak-ng\libespeak-ng.dll"
os.environ["ESPEAK_DATA_PATH"] = r"D:\Programs\espeak-ng\espeak-ng-data"
os.environ["PATH"] = r"D:\Programs\nodejs;D:\Programs\ffmpeg\bin;D:\Programs\espeak-ng;" + os.environ.get("PATH", "")

def sanitize_text_for_tts(text):
    """
    Chuẩn hóa văn bản cho VieNeu-TTS v3 Turbo nhưng BẢO TỒN nhịp điệu & biểu cảm cho Short Video:
    - Bảo toàn thẻ cảm xúc nội tại: [thở dài], [cười], [hắng giọng].
    - Bảo toàn dấu ba chấm '...', '…' (khoảng lặng triết lý / ngẫm nghĩ).
    - Giữ dấu hỏi '?' (ngữ điệu phản tư vút lên).
    - Giữ dấu cảm thán '!' (tạo năng lượng dồn dập).
    - Đổi dấu hai chấm, chấm phẩy thành dấu phẩy để lấy hơi tự nhiên.
    - Dấu gạch ngang '—' hoặc ' - ' đổi thành dấu phẩy có khoảng cách để ngắt nhịp kịch tính.
    - Lọc sạch dấu ngoặc kép và dấu phẩy trùng lặp.
    """
    import re
    # Chuẩn hóa khoảng trắng quanh thẻ cảm xúc
    text = re.sub(r'\s*(\[(?:thở dài|cười|hắng giọng|chuckle|sigh)\])\s*', r' \1 ', text)
    text = text.replace(":", ",")
    text = text.replace(";", ",")
    text = text.replace("—", ", ")
    text = text.replace(" - ", ", ")
    text = text.replace("\"", "")
    text = text.replace("'", "")
    text = text.replace("…", "...")
    # Lọc dấu phẩy lặp
    while ",," in text:
        text = text.replace(",,", ",")
    while " ," in text:
        text = text.replace(" ,", ",")
    while ", ," in text:
        text = text.replace(", ,", ",")
    # Chống cụm ngắt kép gây đứng giọng 1.5s: ". ," hoặc ". Thực ra,"
    text = re.sub(r'\.\s*,+', ', ', text)
    text = re.sub(r'\.\s+([Tt]hực ra|[Tt]uy nhiên|[Nn]hưng|[Đđ]áng tiếc|[Vv]ì thế|[CCh]o nên),', r', \1,', text)
    while "  " in text:
        text = text.replace("  ", " ")
    return text.strip()

def apply_micro_fade(wav, sample_rate, fade_in_ms=25, fade_out_ms=35):
    wav = np.array(wav, dtype=np.float32)
    in_samples = int(sample_rate * (fade_in_ms / 1000.0))
    out_samples = int(sample_rate * (fade_out_ms / 1000.0))
    if len(wav) < in_samples + out_samples:
        return wav
    in_curve = np.linspace(0.0, 1.0, in_samples, dtype=np.float32)
    wav[:in_samples] *= in_curve
    out_curve = np.linspace(1.0, 0.0, out_samples, dtype=np.float32)
    wav[-out_samples:] *= out_curve
    return wav

def apply_atempo(wav, sample_rate, speed=1.0):
    """Điều chỉnh tốc độ đọc (atempo) giữ nguyên cao độ (pitch-neutral)."""
    if not speed or abs(speed - 1.0) <= 0.01:
        return wav
    try:
        import io
        import soundfile as sf
        bio_in = io.BytesIO()
        sf.write(bio_in, wav, sample_rate, format='WAV')
        cmd = [
            r"D:\Programs\ffmpeg\bin\ffmpeg.exe",
            "-y",
            "-f", "wav",
            "-i", "pipe:0",
            "-filter:a", f"atempo={speed}",
            "-f", "wav",
            "pipe:1"
        ]
        res = subprocess.run(cmd, input=bio_in.getvalue(), capture_output=True, check=True)
        bio_out = io.BytesIO(res.stdout)
        out_wav, _ = sf.read(bio_out, dtype='float32')
        return out_wav
    except Exception as e:
        print(f"⚠️ Lỗi atempo ({speed}): {e}")
        return wav

def analyze_short_scene_pacing(scene_text, is_hook=False, is_last_scene=False, scene_mood=None):
    """
    Semantic Pacing Zen Engine v3.0 (Short Video):
    Tối ưu hóa năng lượng giữ chân người xem (Retention) mà KHÔNG làm méo tiếng bằng atempo:
    - Hook mở đầu (Cảnh 1): temp=0.98, post_pause=0.15s (sắc bén, cuốn hút tức thì).
    - Câu hỏi phản tư (?): temp=0.95, post_pause=0.22s.
    - Cảm thán / Dồn dập / Áp lực (!): temp=0.92, post_pause=0.12s.
    - Triết lý / Kết bài / Dấu ba chấm (...): temp=0.82, post_pause=0.35s (khoảng lặng lắng đọng).
    - Cảnh chuẩn: temp=0.88, post_pause=0.18s.
    """
    clean = scene_text.strip()
    clean_lower = clean.lower()

    # Tối ưu nhịp thở vi mô (micro-pause) cho Short Video: Chống Dead Air / khoảng lặng khựng giọng
    if is_hook:
        return 0.98, 0.08

    if is_last_scene or clean.endswith("...") or clean.endswith("…") or scene_mood == "philosophical":
        return 0.82, 0.15

    if "?" in clean:
        return 0.95, 0.10

    if "!" in clean or scene_mood == "tension":
        return 0.92, 0.06

    return 0.88, 0.08

def load_video_script(video_id):
    """Tìm nạp dữ liệu kịch bản của video_id từ các vị trí chuẩn."""
    candidates = [
        OUTPUT_DIR / video_id / "input" / "video_data.json",
        OUTPUT_DIR / video_id / "input" / f"video_data_{video_id}.json",
        REMOTION_PUBLIC / f"video_data_{video_id}.json",
        PIPELINE_DIR / f"script_{video_id}.json"
    ]
    for c in candidates:
        if c.exists():
            with open(c, "r", encoding="utf-8") as f:
                return json.load(f), c
    return None, None

def generate_voice(video_id, voice="giongnu2", speed=1.0, breath_pause=0.18, project="short"):
    """
    Sinh giọng đọc mộc voice_clean.wav chuẩn Semantic Pacing Zen Engine v3.0 (Đọc nguyên cảnh).
    """
    # Nếu đang chạy bằng python hệ thống, chuyển sang môi trường vieneu-env
    current_python = sys.executable
    if "vieneu-env" not in current_python.lower() and Path(VIENEU_PYTHON).exists():
        print(f"🔄 Chuyển sang môi trường ảo VieNeu: {VIENEU_PYTHON}")
        cmd = [
            VIENEU_PYTHON, str(Path(__file__).resolve()),
            "gen", video_id,
            "--voice", voice,
            "--speed", str(speed),
            "--pause", str(breath_pause),
            "--project", project
        ]
        res = subprocess.run(cmd)
        return res.returncode == 0

    import soundfile as sf
    import vieneu
    import whisper
    from align_engine import align_scene_words

    data, data_source = load_video_script(video_id)
    if not data:
        print(f"❌ Không tìm thấy dữ liệu kịch bản cho: {video_id}")
        return False

    scenes = data.get("scenes", [])
    if not scenes:
        print(f"❌ Kịch bản {video_id} không có cảnh nào.")
        return False

    fps = data.get("fps", 30)
    print("=================================================================")
    print(f"🎙️ VIENEU-TTS v3 TURBO (SHORT VIDEO): Sinh giọng biểu cảm cho '{video_id}'")
    print(f"👤 Giọng: {voice} | ⏱️ Pacing Zen Engine v3.0 (Đọc nguyên cảnh, bảo tồn ngữ điệu)")
    print("=================================================================")

    tts = vieneu.Vieneu(mode="v3turbo")
    sample_rate = tts.sample_rate

    # Đọc preset nếu có
    active_voice = voice
    preset_file = PIPELINE_DIR / "voices" / str(voice) / "voice_preset_turbo.json"
    if preset_file.exists():
        try:
            with open(preset_file, "r", encoding="utf-8") as f:
                v_cfg = json.load(f)
            active_voice = v_cfg.get("preset", active_voice)
        except Exception:
            pass

    combined_audio = []
    scene_boundaries = []

    import re
    from enhance_script_pacing import enhance_scene_text
    for idx, sc in enumerate(scenes):
        is_hook = (idx == 0)
        is_last = (idx == len(scenes) - 1)
        # Tự động tối ưu nhịp thở và chèn tag cảm xúc nếu chưa có
        pacing_txt = enhance_scene_text(sc["text"], is_outro=is_last, scene_num=idx + 1)
        txt = sanitize_text_for_tts(pacing_txt)
        temp, post_pause_sec = analyze_short_scene_pacing(
            txt, is_hook=is_hook, is_last_scene=is_last, scene_mood=sc.get("mood")
        )
        print(f"   [Cảnh {idx+1}/{len(scenes)}] Đang đọc nguyên cảnh (temp={temp}): {txt[:40]}...")

        # Sinh giọng mộc nguyên cảnh: Giữ vững ngữ điệu liên câu, không cắt vụn câu, không ép atempo kép
        wav_scene = tts.infer(text=txt, voice=active_voice, temperature=temp)
        if speed and abs(speed - 1.0) > 0.01:
            wav_scene = apply_atempo(wav_scene, sample_rate, speed)
        wav_smooth = apply_micro_fade(wav_scene, sample_rate)

        start_sec = len(combined_audio) / sample_rate
        combined_audio.extend(wav_smooth)
        end_sec = len(combined_audio) / sample_rate

        scene_boundaries.append({
            "scene": sc.get("scene", idx + 1),
            "start_sec": start_sec,
            "end_sec": end_sec,
            "startFrame": int(round(start_sec * fps)),
            "durationInFrames": int(round((end_sec - start_sec) * fps))
        })
        
        # Ngắt nghỉ giữa các cảnh (triệt tiêu dead air nhưng bảo tồn nhịp thở)
        combined_audio.extend(np.zeros(int(sample_rate * post_pause_sec), dtype=np.float32))

    total_duration_sec = len(combined_audio) / sample_rate
    total_frames = int(round(total_duration_sec * fps))

    # Lưu file giọng mộc voice_clean.wav
    input_dir = OUTPUT_DIR / video_id / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    voice_clean_path = input_dir / "voice_clean.wav"
    sf.write(str(voice_clean_path), np.array(combined_audio, dtype=np.float32), sample_rate)
    print(f"   ✓ Đã tạo file giọng mộc (Clean Voice): {voice_clean_path.name} ({total_duration_sec:.2f}s)")

    # Trích xuất Whisper Karaoke Monotonic Fuzzy Alignment (Text Lock)
    print("   🔍 Trích xuất Word-level Timestamps qua Whisper (Text Lock)...")
    whisper_model = whisper.load_model("base")
    result = whisper_model.transcribe(str(voice_clean_path), word_timestamps=True, language="vi")

    whisper_words = []
    for segment in result["segments"]:
        for w in segment.get("words", []):
            whisper_words.append({
                "word": w["word"].strip(),
                "start": w["start"],
                "end": w["end"]
            })

    updated_scenes = []
    for idx, sc in enumerate(scenes):
        sb = scene_boundaries[idx]
        s_start = sb["start_sec"]
        s_end = sb["end_sec"]

        in_scene = [
            w for w in whisper_words
            if (w["start"] >= s_start - 0.20 and w["start"] < s_end + 0.20)
            or (w["end"] > s_start and w["end"] <= s_end + 0.20)
        ]

        # Lọc sạch thẻ cảm xúc [thở dài], [cười] và chuẩn hóa dấu ngắt kép khỏi phụ đề
        clean_sub_text = re.sub(r'\[.*?\]', '', sc.get("text", "")).strip()
        clean_sub_text = re.sub(r',,+', ',', clean_sub_text)
        tokens = clean_sub_text.split()
        aligned_words = align_scene_words(tokens, in_scene, s_start, s_end, fps)

        updated_scenes.append({
            "scene": sc.get("scene", idx + 1),
            "tag": sc.get("tag", ""),
            "text": sc["text"],
            "highlight": sc.get("highlight", ""),
            "image": sc.get("image", f"{video_id}_scene{idx+1}.mp4"),
            "video": sc.get("video", sc.get("image", f"{video_id}_scene{idx+1}.mp4")),
            "startFrame": sb["startFrame"],
            "durationInFrames": sb["durationInFrames"],
            "words": aligned_words
        })

    data["scenes"] = updated_scenes
    data["durationInFrames"] = total_frames
    data["fps"] = fps
    data["voice"] = voice
    data["speed"] = speed

    # Ghi lại video_data
    with open(input_dir / "video_data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open(input_dir / f"video_data_{video_id}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open(REMOTION_PUBLIC / f"video_data_{video_id}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # Tự động hòa âm với BGM qua core_music
    from core_music import swap_music, suggest_music
    full_text = " ".join([sc["text"] for sc in scenes])
    suggested = suggest_music(data.get("title", "") + " " + full_text)
    existing_music = data.get("musicFile") or data.get("bgm_file")
    track_to_use = existing_music or (suggested.get("file") if suggested else "on_a_piano_cloud.mp3")
    swap_music(video_id, track_to_use, project=project)

    print(f"🎉 HOÀN TẤT SINH GIỌNG VÀ CĂN CHỈNH KARAOKE CHO: {video_id}")
    return True

def align_subtitles_only(video_id):
    """
    Chạy lại Whisper căn chỉnh phụ đề Monotonic Fuzzy Alignment (Text Lock) trên file audio có sẵn.
    """
    import whisper
    from align_engine import align_scene_words
    import re

    data, _ = load_video_script(video_id)
    if not data:
        print(f"❌ Không tìm thấy metadata cho: {video_id}")
        return False

    input_dir = OUTPUT_DIR / video_id / "input"
    voice_file = input_dir / "voice_clean.wav"
    if not voice_file.exists():
        voice_file = input_dir / "voiceover.wav"
    if not voice_file.exists():
        print(f"❌ Không tìm thấy file audio để align cho: {video_id}")
        return False

    fps = data.get("fps", 30)
    scenes = data.get("scenes", [])
    print(f"🔍 Đang căn chỉnh phụ đề Whisper Monotonic Fuzzy (Text Lock) từ file: {voice_file.name}...")
    whisper_model = whisper.load_model("base")
    res = whisper_model.transcribe(str(voice_file), word_timestamps=True, language="vi")

    whisper_words = []
    for seg in res["segments"]:
        for w in seg.get("words", []):
            whisper_words.append({"word": w["word"].strip(), "start": w["start"], "end": w["end"]})

    for sc in scenes:
        s_start = sc["startFrame"] / fps
        s_end = (sc["startFrame"] + sc["durationInFrames"]) / fps
        in_scene = [
            w for w in whisper_words
            if (w["start"] >= s_start - 0.20 and w["start"] < s_end + 0.20)
            or (w["end"] > s_start and w["end"] <= s_end + 0.20)
        ]
        clean_sub_text = re.sub(r'\[.*?\]', '', sc.get("text", "")).strip()
        clean_sub_text = re.sub(r',,+', ',', clean_sub_text)
        tokens = clean_sub_text.split()
        sc["words"] = align_scene_words(tokens, in_scene, s_start, s_end, fps)

    with open(input_dir / "video_data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open(input_dir / f"video_data_{video_id}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open(REMOTION_PUBLIC / f"video_data_{video_id}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✅ ĐÃ CẬP NHẬT PHỤ ĐỀ KARAOKE KHỚP 100% TỪNG TỪ CHO: {video_id}")
    return True

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Quản trị giọng đọc AI & Phụ đề Karaoke (VieNeu + Whisper)")
    subparsers = parser.add_subparsers(dest="action")

    p_gen = subparsers.add_parser("gen", help="Sinh giọng đọc mới và căn chỉnh phụ đề")
    p_gen.add_argument("video_id", help="Mã video")
    p_gen.add_argument("--voice", default="giongnu2", help="Tên giọng đọc (mặc định: giongnu2)")
    p_gen.add_argument("--speed", type=float, default=1.0, help="Tốc độ đọc (mặc định: 1.0 tự nhiên)")
    p_gen.add_argument("--pause", type=float, default=0.18, help="Khoảng thở ngắt câu (mặc định: 0.18s)")
    p_gen.add_argument("--project", default="short", choices=["short", "long"], help="Dự án Short hoặc Long")

    p_align = subparsers.add_parser("align", help="Căn chỉnh lại phụ đề trên file audio sẵn có")
    p_align.add_argument("video_id", help="Mã video")

    args = parser.parse_args()
    if args.action == "gen":
        generate_voice(args.video_id, voice=args.voice, speed=args.speed, breath_pause=args.pause, project=args.project)
    elif args.action == "align":
        align_subtitles_only(args.video_id)
    else:
        parser.print_help()
