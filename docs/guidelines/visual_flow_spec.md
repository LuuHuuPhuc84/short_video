# VISUAL FLOW SPECIFICATION — GOOGLE FLOW 1X MODE (SHORTS)

> Quy chuẩn sinh tranh AI nghệ thuật phong cách Zen, tối ưu tỷ lệ 9:16 và xử lý ảnh gốc qua Google Flow.

---

## 1. PHONG CÁCH HÌNH ẢNH & PROMPT ENGINEERING (STRICT EAST ASIAN AESTHETIC)
- **Định vị thị giác kênh "Nửa Chén Trà":**
  - **BẮT BUỘC 100% THUẦN Á ĐÔNG / VIỆT NAM (Strict East Asian Aesthetic):**
    - Mọi hình ảnh có yếu tố con người, trang phục, gương mặt, không gian sinh hoạt, nhà cửa, nội thất, góc phố, dụng cụ trà đạo, thiên nhiên... **BẮT BUỘC mang đặc trưng Á Đông / văn hóa Việt Nam** (`East Asian aesthetic, Vietnamese atmosphere`).
    - **CẤM TUYỆT ĐỐI:** Không tạo hình nhân vật da trắng, mắt xanh, tóc vàng, không gian kiến trúc Tây Âu hoặc nội thất phương Tây hiện đại xa lạ với khán giả Việt Nam.
  - **TUYỆT ĐỐI KHÔNG MẶC ĐỊNH CẢNH 5 LÀ CHÉN TRÀ:**
    - Cảnh 5 là điểm chạm cảm xúc (Visual Resolution) kết bài của câu chuyện. BẮT BUỘC tạo hình ảnh bám sát 100% nội dung kịch bản (ví dụ: tủ quần áo gọn gàng đón nắng sớm, người trẻ tắt đèn bàn ngắm thành phố đêm dịu êm, bố mẹ ở quê mỉm cười xem tin nhắn, mâm cơm gia đình...).
    - Tuyệt đối CẤM dập khuôn cảnh nào cuối cùng cũng là chén trà/rót trà gây nhàm chán công nghiệp (chỉ vẽ trà khi kịch bản trực tiếp nói về việc uống trà/tĩnh tâm).
  - Tranh vẽ nghệ thuật mang phong cách thủy mặc (ink wash), màu nước (watercolor), hoặc tranh sơn dầu phong cảnh tối giản (minimalist landscape), hoặc ảnh điện ảnh tĩnh lặng (quiet cinematic realism).
  - Tông màu: Trầm ấm, dịu mắt, sắc thái thiền định (nâu ấm của gỗ, xanh rêu, xanh trúc, ánh nắng ban mai nhẹ, sương mù non nước, hoàng hôn ấm áp).
  - **TUYỆT ĐỐI KHÔNG:** Không tạo hình nhân vật dị dạng, không tạo chữ ký hoặc chữ rác (no text, no watermark, no artifacts) bên trong ảnh.
- **Cấu trúc Prompt chuẩn 9:16:**
  - Mô tả chủ thể rõ ràng ở trung tâm hoặc 1/3 bố cục (rule of thirds).
  - Khóa tỷ lệ dọc & phong cách Á Đông:
    `Vertical 9:16 aspect ratio. Generate exactly 1 image. East Asian aesthetic, Vietnamese atmosphere, [mô tả chủ thể], cinematic lighting, warm muted tones, minimalist aesthetic, peaceful and melancholic mood, shallow depth of field, 8k, no text, no watermark`

---

## 2. QUY CHUẨN KỸ THUẬT GOOGLE FLOW (1X MODE)
- **Cấu hình tạo ảnh (`pipeline/core_flow.py`):**
  - **Tỷ lệ khung hình:** Khóa cố định tỷ lệ `9:16` (1080x1920) cho toàn bộ luồng Shorts.
  - **Chế độ 1x Mode:** Luôn sinh và xuất ở chế độ 1x mode chuẩn, tải ảnh chất lượng gốc với hậu tố `=s0` để tránh bị nén vỡ điểm ảnh.
  - **Đặt tên file quy chuẩn:** File ảnh lưu tại `output/{video_id}/input/{video_id}_scene{N}.jpg` (trong đó `{N}` là số thứ tự cảnh từ 1 đến hết).

---

## 3. LỆNH ĐIỀU PHỐI CLI
- **Kiểm tra trạng thái & đăng nhập:**
  ```powershell
  python pipeline/cli.py flow check
  python pipeline/cli.py flow launch
  ```
- **Sinh ảnh cho từng video:**
  ```powershell
  python pipeline/cli.py flow single <video_id>
  ```
- **Sinh ảnh hàng loạt (Batch):**
  ```powershell
  python pipeline/cli.py flow batch
  ```

---

## 4. XỬ LÝ SỰ CỐ & QUY TRÌNH DỰ PHÒNG GOOGLE FLOW
- **Cơ chế chuyển tiếp dự phòng khi lỗi sinh ảnh:**
  - Khi công cụ sinh ảnh tự động gặp lỗi mạng hoặc chạm hạn ngạch (HTTP 429 Rate Limit / Quota Exceeded), **bắt buộc chuyển ngay sang Google Flow**.
  - Agent thực hiện mở trình duyệt Chrome debug độc lập:
    ```powershell
    python pipeline/cli.py flow launch
    ```
  - Báo người dùng đăng nhập tài khoản Google trên cửa sổ Chrome vừa mở.
  - Sau khi người dùng xác nhận đăng nhập xong, chạy lệnh sinh ảnh tiếp theo:
    ```powershell
    python pipeline/cli.py flow single <video_id>
    ```
- **Yêu cầu nghiệm thu ảnh:**
  - 100% hình ảnh phải đúng phong cách Á Đông / Việt Nam (`East Asian aesthetic, Vietnamese atmosphere`).
  - Phải tải ảnh gốc độ phân giải cao (`=s0`), chế độ 1x mode, tỷ lệ dọc 9:16.
  - CẤM: Không tự ý dùng ảnh trống màu đen/trắng, không lấy ảnh rác đắp vào.
  - Giữ nguyên trạng thái: Giữ nguyên thư mục `output/{video_id}/input/`, chỉ đóng gói và commit khi đã đủ 100% tài nguyên ảnh cho mọi cảnh.
