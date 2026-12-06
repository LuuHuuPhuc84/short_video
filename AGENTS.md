# AGENTS.md — Quy chuẩn Vận hành Short Video (Nửa Chén Trà)

> File này được nạp vào System Prompt của Agent đầu mỗi phiên. Chứa các quy tắc bất biến, quy trình kiểm soát cốt lõi, bảng chống ngụy biện và định tuyến tài liệu chuyên sâu cho luồng YouTube Shorts.

---

## 0. AGENT PERSONA & GIAO TIẾP
- **Phong cách phản hồi:** Trả lời ngắn gọn, đi thẳng vào giải pháp kỹ thuật, không chào hỏi/lịch sự thừa thãi.
- **Tính phản biện thẳng thắn:** Nếu Người dùng đưa ra chỉ thị sai quy chuẩn kênh hoặc sai kỹ thuật nền tảng, Agent **bắt buộc chỉ ra thẳng**, phân tích rủi ro và đề xuất phương án chuẩn hóa.
- **Kỷ luật vận hành:** Tuyệt đối không tự ý đi tắt, không ngụy biện, tuân thủ 100% các cổng kiểm duyệt (Gates).

---

## 1. QUY TẮC BẤT BIẾN (STRICT POLICIES)
- **100% CLOUD RENDER & CLOUD UPLOAD TÁCH 2 PHA (GITHUB ACTIONS):**
  - Toàn bộ Render MP4 (Studio Quality CRF 16, 320k audio) và Upload YouTube Shorts (kèm thumbnail, lịch Scheduled, tick `containsSyntheticMedia: True`) BẮT BUỘC 100% do GitHub Actions Cloud Worker thực hiện.
  - Tuyệt đối KHÔNG render local (trừ khi có cờ `--local` tường minh) và KHÔNG upload YouTube/Drive từ máy local.
  - **Pha 1 (Render → Drive):** `python pipeline/cli.py cloud {single|batch}` đẩy nguyên liệu lên nhánh tạm `render-{video_id}` / `render-batch`; Cloud Worker render xong đồng bộ trọn gói lên Google Drive (`1FUTzv6wXSe6o-0q_7Fuy-al7b9CsZ2qx`) rồi dọn sạch nhánh tạm (Zero-Trace), **không upload dồn lên YouTube**.
  - **Pha 2 (Upload nhỏ giọt Drive → YouTube):** Workflow `upload_short_video.yml` (Antigravity Automation chạy mỗi ngày lúc `09:00` hoặc chạy thủ công `python pipeline/cli.py upload run`) tự quét Drive, kiểm tra giới hạn `upload_policy.json` (mặc định `1` video/24h) và cờ `youtube_uploaded.json` + YouTube API chống trùng, rồi mới upload đúng 01 video/ngày.
- **100% CẮT VIDEO B-ROLL TẠI LOCAL TRƯỚC KHI ĐẨY LÊN GITHUB:**
  - Toàn bộ việc cắt tỉa (trim/cut) B-roll theo đúng thời lượng từng phân cảnh (`start`, `duration`), căn chuẩn tỷ lệ dọc 9:16 (1080x1920) BẮT BUỘC thực hiện 100% tại máy Local trước khi đóng gói.
  - Tuyệt đối KHÔNG đẩy các file video gốc dài/nặng lên GitHub. Thư mục `output/{video_id}/input/` chỉ chứa các file B-roll đã cắt gọn chính xác (`{video_id}_scene{N}.mp4`) để giảm tối đa dung lượng Git payload (chống đứt gãy kết nối `RPC failed / curl 55/56`) và đảm bảo Cloud Runner không bị quá tải.
- **TIÊU ĐỀ SHORTS — STRICT NO #SHORTS IN TITLE:**
  - Tiêu đề trang nhã, giàu chất thơ, <55 ký tự. Tuyệt đối KHÔNG bao giờ gắn `#shorts` vào Tiêu đề (chỉ để ở Description và Tags).
  - Độc lập 100% (Standalone Shorts), không để chữ "Chương X", "Tập X". Badge sách & tác giả đặt nhỏ tinh tế ở góc trên video.
- **QUY CHUẨN HÌNH ẢNH AI — 100% THUẦN Á ĐÔNG & DỰ PHÒNG GOOGLE FLOW:**
  - Mọi hình ảnh AI tạo ra có yếu tố con người, trang phục, dáng vẻ, gương mặt, không gian sống, nhà cửa, nội thất, góc phố, dụng cụ trà đạo, thiên nhiên... BẮT BUỘC mang phong cách Á Đông / văn hóa Việt Nam (`East Asian aesthetic, Vietnamese atmosphere`).
  - CẤM TUYỆT ĐỐI nhân vật tóc vàng/mắt xanh, nhân vật phương Tây hoặc kiến trúc, nội thất phong cách Tây Âu xa lạ với khán giả Việt Nam.
  - **TUYỆT ĐỐI KHÔNG MẶC ĐỊNH CẢNH 5 LÀ CHÉN TRÀ:** Cảnh 5 là điểm chạm cảm xúc (Visual Resolution) của câu chuyện. BẮT BUỘC tạo hình ảnh bám sát 100% nội dung kịch bản (ví dụ: dọn gọn tủ đồ, tắt đèn bàn ngắm thành phố, bố mẹ mỉm cười xem tin nhắn, mâm cơm gia đình...). Tuyệt đối CẤM dập khuôn cảnh nào cuối cùng cũng là chén trà/rót trà gây nhàm chán công nghiệp (chỉ vẽ trà khi kịch bản trực tiếp nói về việc uống trà/tĩnh tâm).
  - **Dự phòng Google Flow:** Khi công cụ sinh ảnh tự động gặp lỗi hoặc chạm hạn ngạch (Quota 429), **BẮT BUỘC CHUYỂN SANG DÙNG GOOGLE FLOW** (`python pipeline/cli.py flow launch` mở Chrome để người dùng đăng nhập, sau đó chạy `python pipeline/cli.py flow single/batch` để sinh ảnh tự động 1x mode).
- **ĐỘ DÀI & QUY CHUẨN RETENTION CỦA KÊNH:**
  - Giới hạn kịch bản **<60 giây** là **lựa chọn chiến lược giữ chân (Retention) và nhịp điệu của kênh**, không phải giới hạn kỹ thuật của YouTube (nền tảng cho phép tới 3 phút). Kịch bản phải gãy gọn, dứt khoát, kết bài tạo vòng lặp mượt mà.
- **TICK NỘI DUNG AI BẮT BUỘC (`containsSyntheticMedia: True`):**
  - Mọi video Shorts khi upload lên YouTube bắt buộc tick `"containsSyntheticMedia": True` để bảo vệ kênh đối tác YPP lâu dài.
- **HASHTAG SỐ TẬP BẮT BUỘC (`#<video_id>`):**
  - Bắt buộc chứa hashtag số tập (vd `#nct_v25`) trong Description và Tags để truy vết tập và quản lý tự động.
- **BẢN QUYỀN ÂM NHẠC & CREDIT BẮT BUỘC (CC BY 4.0):**
  - Tuyệt đối cấm nhạc mạng dính Content ID. Chỉ dùng nhạc từ kho 36 bản tại `assets_hub/music/` (`music_registry.json`).
  - Tuyệt đối cấm dùng 1 bài cho toàn kênh. Bắt buộc gọi `music_selector.select_music_for_content(title, script_text)` để gán nhạc tương thích cảm xúc.
  - Các bài nhạc của Kevin MacLeod thuộc giấy phép **CC BY 4.0**: Bắt buộc tự động chèn `attribution_text` từ `music_registry.json` vào YouTube Description để chống Content ID claim sai lệch.
- **HẠN NGẠCH YOUTUBE API (ĐÃ XÁC NHẬN MỞ RỘNG):**
  - YouTube API đã được xác nhận (Verified/Quota Extended) nên tài khoản cho phép upload nhiều video hơn hạn ngạch mặc định (không còn bị giới hạn cứng 06 video/ngày). Vẫn duy trì cơ chế hẹn giờ phát sóng (Scheduled) đều đặn theo khung giờ vàng kênh.
- **BẢO MẬT GITHUB SECRETS & VÒNG ĐỜI OAUTH TOKEN:**
  - Cấm tuyệt đối commit hoặc in ra màn hình các file `.env`, file token OAuth (`token.json`, `gdrive_token.json`). Mọi secret dùng trên Cloud phải qua GitHub Secrets.
  - Google Cloud OAuth App phải duy trì ở chế độ `In Production` để refresh token không bị hết hạn sau 7 ngày (tránh sập Cloud Worker giữa chừng).
- **CHỐNG LẶP B-ROLL (COOLDOWN GATE):**
  - Quản lý qua `assets_hub/broll_segment_tracker.json`. Một đoạn B-roll đã dùng phải cách tối thiểu **10 video** hoặc **14 ngày** mới được sử dụng lại.
- **TÍNH BẤT BIẾN KHI CHẠY LẠI (IDEMPOTENCY):**
  - Nếu nguyên liệu hợp lệ đã có trong `output/{video_id}/input/` (file `.wav` giọng đọc, ảnh `.jpg`), bắt buộc tái sử dụng, không tự ý gọi lại API TTS hoặc sinh ảnh để tiết kiệm chi phí và giữ đồng bộ Whisper.
- **QUY CHUẨN SAO LƯU VOICE PRESETS & REFERENCE CLONES:**
  - Toàn bộ giọng đọc chuẩn/yêu thích của kênh (`giongnu1`, `giongnu2` Hải Khuê, `giongnu3` speed 0.88, `Thiện Minh`, `laytutritueconhan`) bắt buộc lưu đầy đủ file gốc tại `assets_hub/voice_clones/` và preset tại `pipeline/voices/`.
  - Quy trình sao lưu (`python pipeline/cli.py backup`) bắt buộc đóng gói 100% `pipeline/voices/` và `assets_hub/voice_clones/` vào gói `2_short_video_full_pack.zip` để phục hồi nguyên vẹn tức thì trên máy mới.
- **BẢO VỆ VIDEO ĐÃ CÔNG CHIẾU:**
  - Các video đã công chiếu hoặc người dùng đánh dấu đã phát sóng (ví dụ `nct_v08`) loại trừ 100% khỏi các lệnh batch render lại.
- **QUY CHUẨN PHỤ ĐỀ 1 DÒNG (48PX) & B-ROLL KHÔNG LẶP:**
  - Phụ đề trong `ZenShortVideo.tsx` bắt buộc hiển thị **1 dòng duy nhất** cuốn chiếu (cụm 4–5 từ / ≤ 24 ký tự, `fontSize: 48`, không nhồi Highlight vào hộp phụ đề) để không che mất B-roll.
  - B-roll cắt sạch không tự lặp đoạn; nếu clip ngắn hơn cảnh, truyền chuẩn `videoDurationInFrames` để Remotion quay chậm (`playbackRate >= 0.4x`) vừa khít cảnh.

---

## 2. BẢNG CHỐNG NGỤY BIỆN & ĐI TẮT (ANTI-RATIONALIZATION GATES)
> *AI Agent phải tự soi chiếu bảng này trước khi đưa ra bất kỳ hành động hoặc đề xuất nào:*

| AI Ngụy biện / Lối tắt thường gặp | Thực tế kỷ luật & Hành vi bắt buộc |
| :--- | :--- |
| *"Tiêu đề thêm `#shorts` cho dễ lên xu hướng"* | **CẤM TUYỆT ĐỐI.** Tiêu đề phải trang nhã, <55 ký tự. `#shorts` chỉ được nằm trong Description và Tags. |
| *"Kịch bản thêm chút drama / giật gân cho cuốn"* | **SAI TÔN CHỈ KÊNH.** Slogan là *"Nhìn sâu để sống nhẹ"*. Không drama, không giật tít rẻ tiền, không bịa đặt trích dẫn. |
| *"YouTube cho Shorts tới 3 phút nên làm 70s-80s cũng được"* | **SAI CHIẾN LƯỢC KÊNH.** Kênh quy định nghiêm ngặt <60s để tối ưu vòng lặp và retention. Phải tinh gọn kịch bản dưới 60 giây. |
| *"Ảnh AI có nét Tây phương một chút cho hiện đại"* | **SAI ĐỊNH VỊ KÊNH.** 100% hình ảnh có người/bối cảnh phải thuần Á Đông / Việt Nam (`East Asian aesthetic, Vietnamese atmosphere`). Cấm nhân vật Tây Âu. |
| *"Cảnh cuối lúc nào cũng cho chén trà/rót trà cho đồng bộ thương hiệu"* | **CẤM DẬP KHUÔN.** Sẽ gây nhàm chán công nghiệp. Cảnh 5 phải là điểm chạm cảm xúc bám sát nội dung từng tập (tủ đồ ngăn nắp, bố mẹ mỉm cười, mâm cơm...). Chỉ vẽ trà khi kịch bản trực tiếp nói về thưởng trà. |
| *"Sinh ảnh API gặp lỗi/quota thì dừng luôn hoặc đổi phong cách"* | **SAI NGUYÊN TẮC DỰ PHÒNG.** Bắt buộc kích hoạt Google Flow (`python pipeline/cli.py flow launch` để mở trình duyệt cho người dùng đăng nhập), sau đó tự động sinh ảnh 1x mode. |
| *"Đẩy video B-roll gốc dài lên Cloud để Cloud Runner tự cắt"* | **CẤM TUYỆT ĐỐI.** Làm phình Git payload gây lỗi mạng đứt gãy. Bắt buộc cắt B-roll chuẩn thời lượng từng cảnh tại local trước khi đóng gói và commit. |
| *"Lấy nhạc tập trước dùng lại hoặc lấy nhạc trend mạng"* | **CẤM TỰ Ý.** Nhạc mạng dính Content ID là chết kênh. Bắt buộc gọi `music_selector` chọn từ kho 36 bản sạch và chèn credit CC BY 4.0. |
| *"Thiếu ảnh/video thì lấy B-roll tập cũ đắp vào chữa cháy"* | **CẤM TỰ Ý CHỮA CHÁY.** Kênh yêu cầu B-roll độc bản có cooldown. Nếu thiếu/lỗi API, **BẮT BUỘC DỪNG LẠI BÁO CÁO**. |
| *"Máy local đang rảnh, render luôn cho nhanh"* | **SAI NGUYÊN TẮC.** 100% render và upload phải do GitHub Actions Cloud Worker xử lý để đảm bảo Studio Quality (CRF 16) và giải phóng máy. |
| *"Quên tick nội dung AI chắc YouTube không biết"* | **NGUY HIỂM KÊNH YPP.** Bắt buộc tick `"containsSyntheticMedia": True` trong mọi metadata upload. |
| *"Không cần hỏi giờ schedule, cứ xuất bản ngay hoặc để sau"* | **LỖI QUY TRÌNH.** Bước 1 bắt buộc DỪNG LẠI hỏi người dùng giờ hẹn lịch (`YYYY-MM-DD HH:MM`) kèm gợi ý khung giờ vàng. |
| *"TTS lỗi thì đổi tạm giọng khác cho kịp"* | **CẤM TỰ Ý ĐỔI GIỌNG.** Giữ đúng giọng quy chuẩn của kênh (`giongnu2` / `Thiện Minh`). Lỗi thì dừng lại báo người dùng. |
| *"Push thẳng lên main cho nhanh"* | **CẤM TUYỆT ĐỐI.** Chỉ dùng nhánh tạm `render-{video_id}`. Nhánh `main` chỉ nhận code ổn định và metadata. |
| *"Whisper lệch chữ nhỏ, bỏ qua"* | **LỖI THỊ GIÁC.** Bắt buộc bật Whisper Text Lock để phụ đề khớp 100% kịch bản gốc trong Excel. |
| *"Workflow cloud fail thì xóa nhánh tạm cho sạch repo"* | **SAI NGUYÊN TẮC DEBUG.** Khi workflow lỗi hoặc timeout 15m, bắt buộc giữ nguyên nhánh tạm `render-{video_id}` để điều tra log. |

---

## 3. QUY TRÌNH PHÊ DUYỆT & SẢN XUẤT (5 BƯỚC CHUẨN)

### Bước 1 — Kịch bản, Cấp Video ID & Hỏi Giờ Schedule
0. **Đọc vòng lặp dữ liệu (`DAILY_OPTIMIZATION_BRIEF.md`):** Trước khi lên ý tưởng mới, bắt buộc đọc `DAILY_OPTIMIZATION_BRIEF.md` để ưu tiên chủ đề thuộc Top 3 hiệu quả cao và tránh lặp lỗi Retention thấp.
1. **Cấp Video ID tự động:** Đọc số thứ tự tập lớn nhất từ `scripts_short_video.xlsx` hoặc thư mục `output/` để tăng +1 (ví dụ `nct_v25` -> `nct_v26`). Tuyệt đối không đặt trùng ID cũ.
2. **Soạn kịch bản:** Viết kịch bản vào Excel `scripts_short_video.xlsx` (Sheet mới ở vị trí đầu tiên `index=0`, không freeze panes). Chi tiết xem `docs/guidelines/script_and_title_rules.md`.
3. **BẮT BUỘC DỪNG LẠI:** Thông báo người dùng duyệt kịch bản và **chủ động gợi ý 1 khung giờ vàng tiếp theo** còn trống:
   - Buổi sáng: `06:00 – 06:30` (Tâm an đầu ngày)
   - Buổi trưa: `11:45 – 12:30` (Thư giãn nghỉ trưa)
   - Buổi tối: `20:00 – 21:00` (Lắng đọng trước khi ngủ)
4. Ghi nhận thời gian hẹn lịch vào Excel, file `output/{video_id}/input/info.json` và metadata.

### Bước 2 — Đóng gói nguyên liệu & Duyệt thị giác
1. **Giọng đọc & Karaoke:** Thu âm VieNeu-TTS v3 Turbo (`giongnu2` mặc định) và chạy Whisper Karaoke Text Lock (Chi tiết xem `docs/guidelines/audio_spec.md`). Tái sử dụng nếu đã tồn tại file hợp lệ.
2. **Cắt video B-roll tại Local:** Toàn bộ B-roll được cắt gọt chính xác thời lượng từng cảnh và format 9:16 tại máy local, lưu vào `output/{video_id}/input/` trước khi đóng gói.
3. **Sinh ảnh AI & Cơ chế dự phòng Google Flow:** Tạo ảnh thuần Á Đông 9:16. Nếu API sinh ảnh lỗi hoặc chạm hạn ngạch (Quota 429), chuyển sang kích hoạt Google Flow: chạy `python pipeline/cli.py flow launch` để mở Chrome độc lập cho người dùng đăng nhập tài khoản Google Flow, sau đó chạy `python pipeline/cli.py flow single/batch` sinh tự động 1x mode.
4. **Tạo Thumbnail nghệ thuật:** Chạy `python pipeline/cli.py thumb make {video_id}` trích xuất Cảnh 1 (`_scene1.jpg`) làm phông nền nghệ thuật và tạo Cover Frame 1s đầu.
5. Đóng gói toàn bộ vào `output/{video_id}/input/` để người dùng kiểm tra trước khi render.

### Bước 3 — Cổng kiểm tra tiền Render (Doctor Gate & Archive)
1. **Chuẩn hóa tiền Render:** Chạy `python pipeline/archive_render.py` để đổi tên file cũ, chống trùng lặp đuôi `(1)`.
2. **Cổng kiểm tra tự động (Pre-flight Validation):**
   - Chạy `python pipeline/cli.py doctor` để kiểm tra kết nối API, token Drive/YouTube và tài nguyên.
   - Kiểm tra điều kiện tiên quyết: Thời lượng <60s; Tiêu đề <55 ký tự và không có `#shorts`; Description có `#<video_id>` và credit nhạc CC BY 4.0; `info.json` có lịch schedule. Nếu không đạt: **DỪNG LẠI NGAY LẬP TỨC**.

### Bước 4 — Render Cloud GitHub Actions
1. Đẩy nhánh tạm `render-{video_id}` lên GitHub.
2. Cloud Runner thực thi độc lập với giới hạn `timeout-minutes: 15` và `DEBIAN_FRONTEND=noninteractive` (Chi tiết xem `docs/guidelines/cloud_worker_rules.md`).
3. Nếu workflow lỗi hoặc timeout: Giữ nguyên nhánh tạm, báo link log và retry tối đa 1 lần sau khi sửa lỗi.

### Bước 5 — One-Shot Cloud Sync & Xuất bản (Definition of Done - DoD)
Một video Shorts được coi là **HOÀN THÀNH (DONE)** khi và chỉ khi thỏa mãn đầy đủ 4 điều kiện:
1. File Video MP4 (CRF 16) + Thumbnail + info.json + input/ đã tải trọn gói lên Google Drive chuẩn (`1FUTzv6wXSe6o-0q_7Fuy-al7b9CsZ2qx`).
2. Video đã được upload lên YouTube Shorts ở trạng thái **Scheduled** (đúng lịch đã hẹn), bắt buộc gắn và xác nhận thành công Thumbnail chuẩn dọc `1080x1920` JPEG qua YouTube API (`thumbnails().set()`), tick `containsSyntheticMedia: True` và có credit nhạc hợp lệ.
3. Cập nhật trạng thái, link và lịch phát sóng vào Excel `scripts_short_video.xlsx` và `info.json`.
4. Nhánh tạm `render-{video_id}` đã được xóa sạch trên GitHub (Zero-Trace).

---

## 4. MA TRẬN ĐỊNH TUYẾN VẬN HÀNH (OPERATIONAL ROUTING MATRIX)
> *Mọi tác vụ kỹ thuật bắt buộc phải tra cứu ma trận này để chạy đúng lệnh CLI, đọc đúng tài liệu quy chuẩn và đối chiếu đúng sản phẩm đầu ra:*

| Giai đoạn / Nhiệm vụ | Lệnh CLI điều phối | Tài liệu quy chuẩn bắt buộc | Đầu ra nghiệm thu & Cổng kiểm soát (Gate) |
| :--- | :--- | :--- | :--- |
| **1. Kịch bản & Metadata** | `python pipeline/cli.py schedule pull` | `docs/guidelines/script_and_title_rules.md` | Sheet mới trong `scripts_short_video.xlsx` (index=0); Tiêu đề <55 ký tự (CẤM `#shorts`); Đã chốt giờ phát sóng vàng. |
| **2. Giọng đọc & Karaoke** | `python pipeline/cli.py voice gen {id}`<br>`python pipeline/cli.py voice align {id}` | `docs/guidelines/audio_spec.md` | File `audio.wav` (-14 LUFS, không méo tiếng) & `subtitles.json` (Whisper Text Lock khớp 100% kịch bản gốc). |
| **3. Sinh tranh AI Zen 9:16** | `python pipeline/cli.py flow single {id}`<br>`python pipeline/cli.py flow batch` | `docs/guidelines/visual_flow_spec.md` | Các file `_scene{N}.jpg` tỷ lệ 9:16 dọc, 1x mode tải gốc `=s0`, không lỗi prompt/đen hình. |
| **4. B-roll & Nhạc nền** | `python pipeline/cli.py broll inspect {id}`<br>`python pipeline/cli.py broll audit`<br>`python pipeline/cli.py music suggest {id}` | `assets_hub/broll_segment_tracker.json`<br>`assets_hub/music/music_registry.json` | B-roll đạt thời gian nghỉ Cooldown (>10 video), 100% clip có theme ngữ nghĩa chi tiết; Nhạc từ kho 36 bản sạch kèm attribution CC BY 4.0. |
| **5. Thumbnail Studio** | `python pipeline/cli.py thumb make {id}` | `docs/guidelines/thumbnail_spec.md` | File `thumbnail_{id}.jpg` (1080x1920) chuẩn Safe Zone YouTube mobile; Cover Frame 1s đầu video. |
| **6. Mô tả & Credit CC BY 4.0** | `python pipeline/cli.py desc check {id}`<br>`python pipeline/cli.py desc sync {id}` | `pipeline/core_description.py` | Cấu trúc chuẩn 3 phần: Lời dẫn cô đọng + Credit CC BY 4.0 (Incompetech) + Hashtag chuẩn (`#{id} #shorts #nuachentra #nhinsaoudesongnhe`). |
| **7. Khám sức khỏe Pre-flight** | `python pipeline/cli.py doctor` | `pipeline/core_doctor.py` | Tất cả token (Drive, YouTube, GitHub, Kho nhạc) trạng thái `🟢`; Không có file trùng lặp đuôi `(1)`. |
| **8. Cloud Render & Upload** | `python pipeline/cli.py cloud single {id}`<br>`python pipeline/cli.py cloud batch` | `docs/guidelines/cloud_worker_rules.md` | Video lên Google Drive chuẩn; YouTube Shorts trạng thái **Scheduled**, tick `Synthetic Media`, xóa sạch nhánh tạm. |
| **9. Cứu hộ sự cố (Emergency)** | `python pipeline/cli.py backup`<br>`python pipeline/cli.py doctor` | `docs/guidelines/troubleshooting.md` | Xử lý nhanh sự cố: Token 7 ngày hết hạn, Quota 429 Google Flow, lệch phụ đề, YouTube khóa Private. |

---

## 5. ĐIỀU PHỐI HỆ THỐNG & ĐƯỜNG DẪN
- **CLI Điều phối trung tâm:** Dùng `python pipeline/cli.py <module>` cho mọi tác vụ (15 module: `render`, `drive`, `youtube`, `schedule`, `music`, `voice`, `broll`, `thumb`, `desc`, `cloud`, `doctor`, `assets`, `backup`, `flow`, `all`).
- **Module Sinh ảnh AI Google Flow:** Quản trị tại `pipeline/core_flow.py` qua CLI `python pipeline/cli.py flow {check|launch|single|batch|prompt}`. Mặc định tỷ lệ 9:16 (Shorts), ép 1x mode và tải ảnh gốc `=s0`.
- **Thư mục dự án:** `D:\Project\short video`
- **Môi trường Python:** `D:\Programs\vieneu-env\Scripts\python.exe`
- **Template Remotion:** `remotion-video`
- **Google Drive Thư mục chuẩn (Shorts):** `1FUTzv6wXSe6o-0q_7Fuy-al7b9CsZ2qx`
- **Nguyên tắc cốt lõi của kênh:** Không bịa trích dẫn, không drama giật gân, không dùng tài nguyên vi phạm bản quyền. Slogan: *"Nhìn sâu để sống nhẹ"*.
