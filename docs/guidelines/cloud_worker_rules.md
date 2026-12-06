# CLOUD WORKER RULES — GITHUB ACTIONS RENDER & UPLOAD

> Quy định nghiêm ngặt về điều phối, bảo mật và xử lý sự cố Cloud Runner trên GitHub Actions cho kênh Shorts.

---

## 1. NGUYÊN TẮC ZERO-TRACE & QUY TRÌNH NHÁNH TẠM
- **Cắt B-roll 100% tại Local:** Toàn bộ B-roll phải được cắt gọn chính xác theo từng cảnh (`{video_id}_scene{N}.mp4`) tại máy local trước khi commit. Tuyệt đối không commit video gốc dài/nặng lên GitHub để tránh làm phình Git payload (lỗi `RPC failed / curl 55/56`).
- **Nhánh tạm độc lập:** Mọi lệnh render cloud được đẩy lên nhánh tạm có tên `render-{video_id}` (hoặc batch render qua `pipeline/batch_render_on_github.py`).
- **Quy trình Cloud 2 Pha (Tách Render khỏi Upload YouTube để chống bóp Shorts Feed):**
  - **Pha 1 — Cloud Render & Drive Sync (`render_short_video.yml` / `batch_render_shorts.yml`):**
    1. Cloud Runner pull nhánh `render-{video_id}` (hoặc `render-batch`).
    2. Render video chuẩn Studio Quality (CRF 16, audio 320k, 1080x1920 60fps/30fps).
    3. Tải trọn gói 1 lần duy nhất lên Google Drive (`1FUTzv6wXSe6o-0q_7Fuy-al7b9CsZ2qx`): gồm file MP4 hoàn chỉnh, Thumbnail nghệ thuật, `info.json`, và toàn bộ thư mục `input/`.
    4. Xóa sạch nhánh tạm `render-{video_id}` / `render-batch` trên GitHub (Zero-Trace). Không tự upload YouTube ngay sau render.
  - **Pha 2 — Cloud Daily Upload nhỏ giọt (`upload_short_video.yml` + `.github/scripts/daily_upload_from_drive.py`):**
    1. Kích hoạt định kỳ mỗi ngày lúc `09:00` qua **Antigravity Automation** (`workflow_dispatch` trên nhánh `main`) hoặc thủ công qua `python pipeline/cli.py upload run`.
    2. Chốt chặn cứng `MAX_UPLOADS_PER_24H = 1`: kiểm tra YouTube API trong 24h gần nhất; nếu đã có video upload thì dừng an toàn.
    3. Quét các thư mục `nct_v*` trên Google Drive, bỏ qua thư mục đã có cờ `youtube_uploaded.json` và đối chiếu `#nct_vXXX` trên YouTube API để chống up trùng tuyệt đối.
    4. Tải MP4 + Thumbnail `1080x1920` + `info.json` của đúng **01 tập** kế tiếp, upload YouTube Shorts (Scheduled `19:30`, tick `containsSyntheticMedia: True`) và ghi file cờ `youtube_uploaded.json` vào thư mục Drive đó.

---

## 2. CHỐNG TREO RUNNER (ANTI-HANG SPECIFICATION)
Để đảm bảo Cloud Runner không bị treo hoặc ngốn thời lượng GitHub Actions:
- **Thời gian chờ tối đa (Timeout):** Bắt buộc thiết lập `timeout-minutes: 15` cho toàn bộ workflow.
- **Biến môi trường APT:** Luôn khai báo `DEBIAN_FRONTEND=noninteractive`.
- **Cấm gói thừa:** **TUYỆT ĐỐI CẤM** cài đặt `fonts-noto-cjk` (gây tải hàng trăm MB font không cần thiết và dễ nghẽn mạng).
- **Cấu hình mạng:** Thiết lập `Acquire::http::Timeout "20"` và `Acquire::Retries "3"` khi chạy lệnh `apt-get`.

---

## 3. XỬ LÝ SỰ CỐ & LỖI WORKFLOW (FAILURE RECOVERY)
- **Khi Workflow thất bại hoặc Timeout:**
  - **GIỮ NGUYÊN NHÁNH TẠM:** Tuyệt đối không xóa nhánh `render-{video_id}` khi xảy ra lỗi để phục vụ việc tải log và debug nguyên nhân.
  - **Báo cáo lập tức:** Cung cấp link Run ID của GitHub Actions kèm thông điệp lỗi cụ thể ở bước nào (Render Remotion, Drive Upload, hay YouTube API).
  - **Chính sách Retry:** Chỉ cho phép kích hoạt chạy lại tối đa **01 lần** sau khi đã sửa lỗi mã nguồn hoặc cấu hình. Nếu tiếp tục lỗi, bắt buộc dừng lại xin chỉ thị.

---

## 4. QUẢN LÝ QUOTA VÀ BẢO MẬT API YOUTUBE
- **Hạn mức Quota YouTube API:**
  - Tài khoản YouTube API đã được xác nhận (Verified/Quota Extended) nên cho phép tải lên số lượng lớn hơn hạn mức mặc định mà không bị giới hạn cứng 06 video/ngày.
  - Vẫn duy trì cơ chế đặt lịch phát sóng (Scheduled) cách đều theo các khung giờ vàng của kênh (sáng `11:30` - tối `19:30` hoặc `20:00`).
- **Vòng đời OAuth Refresh Token:**
  - Nếu Google Cloud App đang ở chế độ `Testing`, refresh token sẽ **hết hạn sau đúng 7 ngày**. Khi đó Cloud Worker sẽ báo lỗi `invalid_grant`.
  - Bắt buộc chuyển App sang chế độ `In Production` trong Google Cloud Console để duy trì token vĩnh viễn, hoặc chạy `pipeline/cli.py doctor` kiểm tra trước mỗi đợt phát sóng lớn.
- **Kiểm tra trạng thái sau Upload:**
  - Nếu Project Google Cloud chưa qua kiểm duyệt (Audit), YouTube có thể tự động khóa video ở trạng thái `Locked as private`.
  - Luôn kiểm tra lại trạng thái trên YouTube Studio sau mỗi đợt upload đầu tiên của chu kỳ.
- **Bảo mật GitHub Secrets:**
  - Toàn bộ token và service account key phải lưu ở GitHub Secrets (`GDRIVE_SERVICE_ACCOUNT`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`, `GH_TOKEN`).
  - **TUYỆT ĐỐI CẤM** in token ra log màn hình hoặc commit file `.env`, file JSON OAuth vào Git.
