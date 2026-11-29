# AUDIO SPECIFICATION — KÊNH NỬA CHÉN TRÀ (SHORTS)

> Tài liệu kỹ thuật chi tiết về Giọng đọc AI, Karaoke Text Lock và Xử lý Âm thanh chuẩn Studio (EBU R128) cho YouTube Shorts.

---

## 1. VIE-NEU TTS V3 TURBO (48kHz)
- **Danh sách giọng chuẩn:**
  - `giongnu2` (Mặc định): Nữ sách nói Hải Khuê — thanh tao, truyền cảm, an yên (lưu tại `pipeline/voices/giongnu2/` và `assets_hub/voice_clones/ref_pho_hai_khue.wav`).
  - `giongnu1`: Nữ Infore1 — rõ chữ, mạch lạc (lưu tại `pipeline/voices/giongnu1/` và `assets_hub/voice_clones/ref_infore1.wav`).
  - `Thiện Minh`: Nam trầm ấm — thiền định, sâu lắng.
- **Quy tắc điều chỉnh tốc độ (Speed Control):**
  - Khi cần đọc chậm lắng đọng (ví dụ speed=0.9), hệ thống áp dụng `apply_atempo` giữ nguyên cao độ (pitch-neutral), sau đó Whisper Karaoke Text Lock tự động căn chỉnh lại toàn bộ timestamps khớp 100% với file audio mới.
- **Quy tắc đọc nguyên cảnh (Scene-level Synthesis):**
  - Đọc liên tục theo từng Cảnh (Scene), giữ trọn vẹn ngữ điệu tự nhiên liên câu.

---

## 2. SEMANTIC PACING ZEN ENGINE V3.0 (PHÂN TẦNG NHỊP ĐIỆU GIỮ CHÂN)
Tự động gán tốc độ (`temp`) và thời gian ngắt nghỉ vi mô (`post_pause`) theo ngữ nghĩa và dấu câu để triệt tiêu hoàn toàn "dead air" và giữ chân người xem:

| Phân loại ngữ cảnh | Dấu hiệu / Vị trí | `temp` (Speed) | `post_pause` | Mục tiêu giữ chân |
| :--- | :--- | :--- | :--- | :--- |
| **Hook mở đầu** | Cảnh 1 (00:00 - 00:03) | `0.98` | `0.08s` | Sắc bén, kích hoạt tò mò tức thì |
| **Dồn dập / Áp lực** | Dấu cảm thán `!` hoặc từ khoá áp lực | `0.92` | `0.06s` | Đẩy cao trào cảm xúc, triệt tiêu khoảng lặng chết |
| **Câu hỏi phản tư** | Dấu hỏi `?` | `0.95` | `0.10s` | Khoảng đệm vi mô vừa đủ để người xem ngẫm |
| **Cảnh diễn giải** | Dấu chấm `.`, câu trần thuật chuẩn | `0.88` | `0.08s` | Điềm tĩnh, nhịp điệu liên hoàn, không ngắt quãng |
| **Triết lý / Kết bài** | Dấu ba chấm `...`, câu kết | `0.82` | `0.15s` | Dư âm lắng đọng khi video lặp lại |

- **Quy chuẩn khử khựng tiếng (Anti-Dead Air):**
  - Khử cụm ngắt kép bên trong một cảnh: Dấu chấm câu `.` đi kèm liên từ hoặc dấu phẩy (như `. Thực ra,`) phải được chuẩn hóa thành dấu phẩy mềm `,` trong `sanitize_text_for_tts` để tránh VieNeu-TTS ngắt giọng 1.2s – 1.5s tạo khoảng lặng chết.

---

## 3. WHISPER KARAOKE TEXT LOCK V4.1
- **Thuật toán căn chỉnh:** Whisper Monotonic Proportional Alignment v4.1 + Text Lock (Quy hoạch động DP toàn cục + Cân đối khung hình cục bộ).
- **Nguyên tắc kỹ thuật:**
  - So khớp âm học không dấu (accent-insensitive acoustic matching) để triệt tiêu lỗi nhận diện từ địa phương/từ mượn.
  - **Khắc phục triệt để lỗi đuổi chữ (Local Frame Borrowing):** Khi Whisper bỏ sót từ hoặc gặp từ không khớp, thuật toán cân đối cục bộ giữa từ trước và từ sau để cấp thời lượng tối thiểu 4-6 frames cho từ bị khuyết. **TUYỆT ĐỐI KHÔNG gán mốc về cuối cảnh (`next_sf = total_scene_frames`)**, xóa bỏ hoàn toàn hiện tượng chữ đứng đơ 3-4 giây rồi nhấp nháy chạy đua đuổi theo lời đọc.
  - **Text Lock:** Luôn khóa phụ đề hiển thị theo kịch bản gốc trong Excel; Whisper chỉ dùng để lấy timestamp từng từ, không được sửa chữ kịch bản.
  - **Lọc thẻ cảm xúc & dấu ngắt kép:** Tự động loại bỏ sạch các thẻ `[thở dài]`, `[nghỉ]` và dấu ngắt kép `,,` khỏi chữ hiển thị trên màn hình.

---

## 4. CHUẨN XỬ LÝ ÂM THANH MASTER (EBU R128 & EQ)
- **Tiêu chuẩn Loudness:** EBU R128 Target `-14 LUFS` (chuẩn khắt khe của YouTube Shorts).
- **Độ tương phản động (LRA):** `LRA = 14` để bảo tồn sắc thái to/nhỏ tự nhiên của giọng đọc và tiếng chuông/nhạc nền.
- **Tỷ lệ âm thanh:**
  - Voice: `-14 LUFS` chuẩn.
  - Background Music (BGM): Ducking xuống `0.08` – `0.12` khi có tiếng đọc; tối đa `0.20` khi vào khoảng lặng triết lý.
- **Hiệu ứng EQ & Mastering loa điện thoại:**
  - **Warmth EQ 220Hz:** Tăng nhẹ độ ấm, tạo cảm giác gần gũi như người đang ngồi đối diện nói chuyện.
  - **De-Esser 6kHz:** Cắt gọt tần số xì xào, chống chói gắt loa điện thoại khi người dùng mở âm lượng lớn.

---

## 5. TÍNH BẤT BIẾN KHI CHẠY LẠI (IDEMPOTENCY)
- Trước khi thực hiện tổng hợp giọng đọc cho `video_id`, kiểm tra thư mục `output/{video_id}/input/`.
- Nếu đã tồn tại file `audio.wav` và `subtitles.json` hợp lệ:
  - **Bắt buộc tái sử dụng**, không tự ý gọi lại TTS API để tiết kiệm tài nguyên và bảo toàn timestamp Whisper đã được đồng bộ.
  - Chỉ tạo lại khi có cờ tường minh hoặc khi người dùng yêu cầu sửa nội dung kịch bản.
