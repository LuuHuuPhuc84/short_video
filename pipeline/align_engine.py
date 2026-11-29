import os
import sys
import json
import re
import unicodedata
import difflib
from pathlib import Path

os.environ["PATH"] = r"D:\Programs\ffmpeg\bin;" + r"D:\Programs\espeak-ng;" + os.environ.get("PATH", "")

import whisper
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
PIPELINE_DIR = BASE_DIR / "pipeline"
OUTPUT_DIR = BASE_DIR / "output"
REMOTION_PUBLIC = BASE_DIR / "remotion-video" / "public"

NUMBER_MAP = {
    "0": "khong", "1": "mot", "2": "hai", "3": "ba", "4": "bon",
    "5": "nam", "6": "sau", "7": "bay", "8": "tam", "9": "chin",
    "10": "muoi", "20": "hai muoi", "30": "ba muoi"
}

def clean_word(w: str) -> str:
    """Loại bỏ dấu câu và chuẩn hóa chữ thường để so sánh."""
    return re.sub(r'[^\w\s]', '', w.lower().strip())

def strip_vietnamese_accents(text: str) -> str:
    """Chuyển chữ có dấu thành không dấu để so khớp âm học."""
    text = text.replace('đ', 'd').replace('Đ', 'd')
    text = unicodedata.normalize('NFD', text)
    text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
    return text.lower().strip()

def normalize_token_phonetic(tok: str) -> str:
    cleaned = clean_word(tok)
    if cleaned in NUMBER_MAP:
        cleaned = NUMBER_MAP[cleaned]
    return strip_vietnamese_accents(cleaned)

def token_similarity(tok: str, cand: str) -> float:
    c_tok = clean_word(tok)
    c_cand = clean_word(cand)
    if not c_tok or not c_cand:
        return 0.0
    if c_tok == c_cand:
        return 1.0

    p_tok = normalize_token_phonetic(c_tok)
    p_cand = normalize_token_phonetic(c_cand)
    if p_tok == p_cand:
        return 0.95

    # Với từ ngắn <= 3 ký tự (90% tiếng Việt), bắt buộc cùng độ dài để chống so nhầm (ví dụ "đầu" nhầm "đã")
    if min(len(p_tok), len(p_cand)) <= 3 and len(p_tok) != len(p_cand):
        return 0.0

    if abs(len(p_tok) - len(p_cand)) > 1:
        return 0.0

    ratio = difflib.SequenceMatcher(None, p_tok, p_cand).ratio()
    if ratio >= 0.74:
        return ratio
    return 0.0

def align_scene_words(tokens, whisper_words_in_scene, s_start, s_end, fps=30):
    """
    Thuật toán Monotonic Proportional Alignment v4.1 (Global Monotonic DP Sequence Alignment):
    1. So khớp âm học không dấu có khóa độ dài (Phonetic Length-Locked Matching).
    2. Quy hoạch động toàn cục (Global DP Sequence Alignment) mở rộng tầm nhìn 30 từ,
       loại bỏ hoàn toàn lỗi Greedy nhảy cóc từ.
    3. Phân bổ khoảng trống nội suy theo tỷ lệ (Block-based Proportional Interpolation)
       đảm bảo 100% từ có thời lượng >= 3 frame và nằm gọn trong [0, total_scene_frames].
    """
    n_tokens = len(tokens)
    if n_tokens == 0:
        return []

    scene_dur_sec = s_end - s_start
    total_scene_frames = int(round(scene_dur_sec * fps))

    # Danh sách các từ Whisper nghe được trong phạm vi cảnh
    cand_words = []
    for w in whisper_words_in_scene:
        w_start = max(0.0, w["start"] - s_start)
        w_end = max(w_start + 0.08, w["end"] - s_start)
        cand_words.append({
            "word": w["word"],
            "clean": clean_word(w["word"]),
            "start": w_start,
            "end": w_end
        })

    m_cands = len(cand_words)

    # Bước 1: Quy hoạch động tìm chuỗi so khớp đơn điệu tối ưu toàn cục (Global Monotonic DP)
    dp = [[0.0] * (m_cands + 1) for _ in range(n_tokens + 1)]
    backtrack = [[(0, 0)] * (m_cands + 1) for _ in range(n_tokens + 1)]

    for i in range(1, n_tokens + 1):
        for j in range(1, m_cands + 1):
            # Lựa chọn 1: Bỏ qua token i
            best_val = dp[i - 1][j]
            best_prev = (i - 1, j)

            # Lựa chọn 2: Bỏ qua candidate j
            if dp[i][j - 1] > best_val:
                best_val = dp[i][j - 1]
                best_prev = (i, j - 1)

            # Lựa chọn 3: So khớp token i-1 với candidate j-1
            sim = token_similarity(tokens[i - 1], cand_words[j - 1]["word"])
            if sim >= 0.70:
                is_exact = clean_word(tokens[i - 1]) == clean_word(cand_words[j - 1]["word"])
                weight = 2.0 if is_exact else (1.5 * sim)
                val_match = dp[i - 1][j - 1] + weight
                if val_match > best_val:
                    best_val = val_match
                    best_prev = (i - 1, j - 1)

            dp[i][j] = best_val
            backtrack[i][j] = best_prev

    # Truy vết tìm danh sách so khớp chuẩn xác
    aligned_matches = {}
    cur_i, cur_j = n_tokens, m_cands
    while cur_i > 0 and cur_j > 0:
        prev_i, prev_j = backtrack[cur_i][cur_j]
        if prev_i == cur_i - 1 and prev_j == cur_j - 1:
            sim = token_similarity(tokens[cur_i - 1], cand_words[cur_j - 1]["word"])
            if sim >= 0.70:
                aligned_matches[cur_i - 1] = cur_j - 1
        cur_i, cur_j = prev_i, prev_j

    # Bước 2: Khởi tạo mốc thời gian cho các từ đã khớp
    final_timings = []
    for i in range(n_tokens):
        token = tokens[i]
        if i in aligned_matches:
            c_idx = aligned_matches[i]
            cand = cand_words[c_idx]
            sf = min(total_scene_frames - 3, int(round(cand["start"] * fps)))
            ef = min(total_scene_frames, max(sf + 3, int(round(cand["end"] * fps))))
            final_timings.append({
                "word": token,
                "startFrame": sf,
                "endFrame": ef,
                "matched": True
            })
        else:
            final_timings.append({
                "word": token,
                "startFrame": -1,
                "endFrame": -1,
                "matched": False
            })

    # Bước 3: Nội suy tỷ lệ theo khối (Block-based Proportional Interpolation)
    i = 0
    while i < n_tokens:
        if not final_timings[i]["matched"]:
            block_start = i
            while i < n_tokens and not final_timings[i]["matched"]:
                i += 1
            block_end = i  # exclusive

            prev_ef = final_timings[block_start - 1]["endFrame"] if block_start > 0 else 0
            has_next = block_end < n_tokens
            next_sf = final_timings[block_end]["startFrame"] if has_next else total_scene_frames

            block_tokens = final_timings[block_start:block_end]
            n_block = len(block_tokens)
            needed_frames = n_block * 4  # Tối thiểu 4 frames (~0.13s) cho mỗi từ chưa khớp

            # FIX TRIỆT ĐỂ: Nếu next_sf <= prev_ef hoặc không đủ chỗ giữa prev và next:
            # Tuyệt đối KHÔNG gán next_sf = total_scene_frames (gây lỗi dừng 4s rồi đuổi chữ điên cuồng)
            if has_next:
                if next_sf < prev_ef + needed_frames:
                    diff = (prev_ef + needed_frames) - next_sf
                    prev_tok = final_timings[block_start - 1] if block_start > 0 else None
                    if prev_tok and (prev_tok["endFrame"] - prev_tok["startFrame"]) > 6:
                        can_shrink_prev = min((prev_tok["endFrame"] - prev_tok["startFrame"]) - 4, diff // 2)
                        prev_ef -= can_shrink_prev
                        prev_tok["endFrame"] = prev_ef

                    next_sf = prev_ef + needed_frames
                    final_timings[block_end]["startFrame"] = next_sf
                    if final_timings[block_end]["endFrame"] <= next_sf:
                        final_timings[block_end]["endFrame"] = next_sf + 4
            else:
                next_sf = total_scene_frames

            curr_f = prev_ef
            for k, tok_item in enumerate(block_tokens):
                remaining_tokens = n_block - k
                remaining_frames = max(remaining_tokens * 3, next_sf - curr_f)
                tok_dur = max(3, int(round(remaining_frames / remaining_tokens)))
                tok_item["startFrame"] = curr_f
                tok_item["endFrame"] = min(total_scene_frames, curr_f + tok_dur)
                curr_f = tok_item["endFrame"]
        else:
            i += 1

    # Bước 4: Khóa tính đơn điệu & Bảo đảm thời lượng tối thiểu 3 frames / từ
    for i in range(n_tokens):
        if i > 0:
            if final_timings[i]["startFrame"] < final_timings[i - 1]["endFrame"]:
                final_timings[i]["startFrame"] = final_timings[i - 1]["endFrame"]
            if final_timings[i]["endFrame"] <= final_timings[i]["startFrame"]:
                final_timings[i]["endFrame"] = final_timings[i]["startFrame"] + 3

    # Nén ngược nếu từ cuối vượt quá total_scene_frames
    if final_timings and final_timings[-1]["endFrame"] > total_scene_frames:
        overflow = final_timings[-1]["endFrame"] - total_scene_frames
        final_timings[-1]["endFrame"] = total_scene_frames
        for k in range(n_tokens - 1, -1, -1):
            if final_timings[k]["endFrame"] > total_scene_frames:
                final_timings[k]["endFrame"] = total_scene_frames
            if final_timings[k]["startFrame"] >= final_timings[k]["endFrame"]:
                final_timings[k]["startFrame"] = max(0, final_timings[k]["endFrame"] - 3)
            if k > 0 and final_timings[k - 1]["endFrame"] > final_timings[k]["startFrame"]:
                final_timings[k - 1]["endFrame"] = final_timings[k]["startFrame"]

    return [
        {"word": item["word"], "startFrame": item["startFrame"], "endFrame": item["endFrame"]}
        for item in final_timings
    ]

def upgrade_video_karaoke_alignment(video_id: str, fps: int = 30):
    """Nâng cấp toàn bộ timing của video_data.json bằng thuật toán Monotonic Proportional Alignment v4.1."""
    input_dir = OUTPUT_DIR / video_id / "input"
    data_file = input_dir / "video_data.json"
    if not data_file.exists():
        data_file = input_dir / f"video_data_{video_id}.json"

    with open(data_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    voice_path = input_dir / "voice_clean.wav"
    if not voice_path.exists():
        voice_path = input_dir / f"voice_clean_{video_id}.wav"
    if not voice_path.exists():
        voice_path = input_dir / "voiceover.wav"

    print(f"🔍 Đang chạy Whisper phân tích âm học chính xác: {voice_path.name}...")
    model = whisper.load_model("base")
    res = model.transcribe(str(voice_path), word_timestamps=True, language="vi")

    all_whisper_words = []
    for seg in res.get("segments", []):
        for w in seg.get("words", []):
            all_whisper_words.append({
                "word": w["word"].strip(),
                "start": w["start"],
                "end": w["end"]
            })

    print(f"✓ Whisper trích xuất được {len(all_whisper_words)} từ trong toàn bộ audio.")

    scenes = data.get("scenes", [])
    updated_scenes = []

    curr_frame = 0
    for idx, sc in enumerate(scenes):
        sc_dur_frames = sc.get("durationInFrames", 0)
        s_start_sec = sc.get("startFrame", curr_frame) / fps
        s_end_sec = (sc.get("startFrame", curr_frame) + sc_dur_frames) / fps

        in_scene = [
            w for w in all_whisper_words
            if (w["start"] >= s_start_sec - 0.25 and w["start"] < s_end_sec + 0.25)
            or (w["end"] > s_start_sec and w["end"] <= s_end_sec + 0.25)
        ]

        clean_text = re.sub(r'\[.*?\]', '', sc.get("text", "")).strip()
        tokens = clean_text.split()
        aligned_words = align_scene_words(tokens, in_scene, s_start_sec, s_end_sec, fps)

        new_sc = dict(sc)
        new_sc["words"] = aligned_words
        updated_scenes.append(new_sc)
        curr_frame += sc_dur_frames

    data["scenes"] = updated_scenes

    targets = [
        input_dir / "video_data.json",
        input_dir / f"video_data_{video_id}.json",
        REMOTION_PUBLIC / f"video_data_{video_id}.json"
    ]
    for tg in targets:
        with open(tg, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"🎉 Đã nâng cấp thành công Monotonic Proportional Alignment v4.1 cho {len(scenes)} cảnh của '{video_id}'!")
    return True

if __name__ == "__main__":
    vid = sys.argv[1] if len(sys.argv) > 1 else "essay_ep15"
    upgrade_video_karaoke_alignment(vid)
