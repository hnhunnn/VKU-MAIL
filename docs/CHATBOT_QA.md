# Chatbot QA — VKU Assistant

Tài liệu kiểm thử thủ công (manual QA) cho widget chatbot nổi (Floating Chat) trong **VKU Auto Email**.

| Mục | Giá trị |
| --- | --- |
| Phiên bản tài liệu | 1.0 |
| Ngày cập nhật | 2026-06-06 |
| Phạm vi | FE widget + API `/api/chat/*` |
| Người test | |
| Môi trường | Local / Staging |

---

## 1. Điều kiện tiên quyết

### 1.1 Môi trường chạy

| # | Điều kiện | Cách kiểm tra |
| --- | --- | --- |
| PRE-01 | Backend chạy tại `http://127.0.0.1:8000` | `GET /api/chat/status` trả `200` |
| PRE-02 | Frontend chạy tại `http://127.0.0.1:8001` | Mở app, không lỗi console nghiêm trọng |
| PRE-03 | `OPENROUTER_API_KEY` đã cấu hình trong `BE/.env` | `GET /api/chat/status` → `configured: true` |
| PRE-04 | Model OpenRouter khả dụng ở VN (mặc định `deepseek/deepseek-chat`) | Hỏi chatbot câu đơn giản, không thấy *"OpenRouter tạm không khả dụng"* |
| PRE-05 | Tài khoản Gmail VKU hợp lệ (OAuth hoặc app password) | Đăng nhập thành công |
| PRE-06 | Inbox đã đồng bộ ít nhất 1 email trong 7 ngày | Tab Inbox có email, hoặc chat báo số email > 0 |

### 1.2 Dữ liệu test gợi ý

Chuẩn bị ít nhất **2 email** trong 7 ngày gần nhất, ví dụ:

- Email A: nhãn **Urgent** (vd. thông báo TOEIC)
- Email B: nhãn **Info** (vd. khóa học BDA)

Ghi lại `imap_id` / tiêu đề để đối chiếu kết quả.

### 1.3 Ký hiệu ưu tiên

| Mức | Ý nghĩa |
| --- | --- |
| **P0** | Lỗi chặn luồng chính — phải pass trước khi release |
| **P1** | Tính năng quan trọng — cần pass |
| **P2** | UX/phụ — có thể defer |

### 1.4 Cột ghi kết quả

Mỗi test case có cột: **Kết quả** (`Pass` / `Fail` / `Blocked` / `N/A`) và **Ghi chú**.

---

## 2. Ma trận tính năng

| Module | Mô tả ngắn |
| --- | --- |
| UI | Widget robot, mở/đóng, kéo thả, gợi ý nhanh |
| Auth | Chặn khi chưa đăng nhập |
| Danh sách tuần | Liệt kê email 7 ngày, chọn email |
| Hỏi đáp email | Tóm tắt, người gửi, deadline, nội dung |
| Phân loại intent | Không nhầm câu hỏi với lệnh soạn mail |
| Soạn mail AI | Tạo nháp, chỉnh sửa, thêm người nhận |
| Trả lời tin nhắn | Context menu *Trả lời* |
| Đồng bộ & lỗi | Sync inbox, session hết hạn, fallback AI |
| Quyền riêng tư | Không lưu body email vào DB |

---

## 3. Test cases — Giao diện widget (UI)

| ID | Ưu tiên | Tiền điều kiện | Bước thực hiện | Kết quả mong đợi |
| --- | --- | --- | --- | --- |
| UI-01 | P1 | Đã đăng nhập | Quan sát góc màn hình | Icon robot hiển thị, không có bong bóng chat thừa |
| UI-02 | P1 | — | Click icon robot | Panel chat mở, hiện tên *VKU Assistant* |
| UI-03 | P1 | Panel đang mở | Click nút đóng / icon lần nữa | Panel đóng, icon vẫn hiển thị |
| UI-04 | P2 | — | Kéo icon robot sang vị trí khác, thả tay | Icon snap về một trong 4 góc màn hình |
| UI-05 | P2 | Đã kéo icon | Refresh trang (F5) | Vị trí icon được giữ (localStorage) |
| UI-06 | P1 | Panel mở, chưa có tin nhắn | Đọc vùng trống | Hiện placeholder gợi ý hỏi deadline / email khẩn |
| UI-07 | P1 | Panel mở | Đọc dòng privacy | Hiện: *"Nội dung email chỉ lấy từ Gmail khi bạn hỏi. Hệ thống không lưu body vào database."* |
| UI-08 | P1 | Panel mở | Quan sát 3 gợi ý nhanh | Có: *Danh sách mail tuần này*, *Viết mail xin nghỉ…*, câu hỏi mẫu về email khẩn |
| UI-09 | P2 | Chế độ sáng/tối (nếu có) | Mở widget ở cả hai chế độ | Mặt robot/visor không bị trắng xóa ở day mode |

---

## 4. Test cases — Xác thực & phiên

| ID | Ưu tiên | Tiền điều kiện | Bước thực hiện | Kết quả mong đợi |
| --- | --- | --- | --- | --- |
| AUTH-01 | P0 | Chưa đăng nhập | Mở chat, gửi bất kỳ câu hỏi | Thông báo cần đăng nhập, không gọi API chat thành công |
| AUTH-02 | P0 | Đã đăng nhập | Gửi câu hỏi bất kỳ | Không báo lỗi auth |
| AUTH-03 | P1 | Đã đăng nhập, restart BE | Gửi câu hỏi sau khi BE restart | Báo session hết hạn hoặc yêu cầu đăng nhập lại |

---

## 5. Test cases — Danh sách email tuần

| ID | Ưu tiên | Prompt / Thao tác | Bước chi tiết | Kết quả mong đợi |
| --- | --- | --- | --- | --- |
| LIST-01 | P0 | `Cho tôi xem tất cả mail trong tuần` | Gõ prompt → Gửi | Assistant trả: *"Có N email trong 7 ngày…"*, kèm danh sách email có thể bấm chọn |
| LIST-02 | P0 | Gợi ý *Danh sách mail tuần này* | Bấm chip gợi ý | Hành vi giống LIST-01 |
| LIST-03 | P1 | `Cho tôi xem tất cả mail trong tuần` | Inbox chưa sync / không có email 7 ngày | Báo chưa có email, gợi ý đồng bộ Inbox |
| LIST-04 | P1 | Sau LIST-01 | Bấm chọn **Email A** trong danh sách | Assistant: *"Đã chọn: [tiêu đề]. Bạn có thể hỏi…"*; thanh focus hiện email đã chọn |
| LIST-05 | P1 | Đã chọn Email A | Bấm *Bỏ chọn email* | Focus bị xóa, placeholder trở về mặc định |
| LIST-06 | P2 | Đã chọn Email A | Gửi lại `Cho tôi xem tất cả mail trong tuần` | Vẫn liệt kê tuần (không bị kẹt ở email đã chọn) hoặc hành vi nhất quán đã thống nhất |

---

## 6. Test cases — Hỏi đáp về email đã chọn

> **Tiền điều kiện chung:** Hoàn thành LIST-04 (đã chọn Email A — vd. TOEIC).

| ID | Ưu tiên | Prompt | Kết quả mong đợi |
| --- | --- | --- | --- |
| QA-SEL-01 | P0 | `tóm tắt mail này` | Trả lời tóm tắt **chỉ về Email A**; không hiện bản nháp soạn mail |
| QA-SEL-02 | P0 | `ai là người gửi mail này` | Trả lời tên/email người gửi của **Email A**; **không** tạo bản nháp email |
| QA-SEL-03 | P0 | `ai là người gửi` | Giống QA-SEL-02 |
| QA-SEL-04 | P1 | `deadline là khi nào` | Trích deadline từ Email A (nếu có trong metadata/body) |
| QA-SEL-05 | P1 | `nội dung email nói gì` | Tóm tắt nội dung chính từ body Gmail |
| QA-SEL-06 | P1 | `ai là người gửi mail này` | Phần *Email tham khảo* chỉ liên quan Email A, không ưu tiên email khác |
| QA-SEL-07 | P2 | Hỏi tiếp 3–4 câu khác nhau về cùng Email A | Bot giữ ngữ cảnh, vẫn bám Email A (focus_imap_id) |

### 6.1 Regression — Phân loại intent (bug đã sửa)

| ID | Ưu tiên | Prompt | Kết quả mong đợi | Không được xảy ra |
| --- | --- | --- | --- | --- |
| REG-01 | P0 | `ai là người gửi mail này` | Câu trả lời text ngắn | Thẻ *Bản nháp email* với nút Gửi ngay |
| REG-02 | P0 | `tóm tắt mail này` | Tóm tắt tự nhiên từ AI | Dòng *"OpenRouter tạm không khả dụng"* (khi API OK) |
| REG-03 | P1 | `mail này ai gửi` | Hỏi đáp thường | Kích hoạt soạn mail |

---

## 7. Test cases — Hỏi đáp không chọn email (RAG)

| ID | Ưu tiên | Tiền điều kiện | Prompt | Kết quả mong đợi |
| --- | --- | --- | --- | --- |
| QA-FREE-01 | P1 | Không chọn email, inbox có email | `Tuần này có email khẩn nào không?` | Liệt kê hoặc mô tả email Urgent phù hợp |
| QA-FREE-02 | P1 | Có email TOEIC trong inbox | `Thông báo TOEIC nói gì` | Trả lời dựa trên email TOEIC, kèm nguồn tham khảo |
| QA-FREE-03 | P2 | Inbox trống | `Có deadline nào không?` | Báo chưa có email / cần đồng bộ |

---

## 8. Test cases — Soạn mail bằng AI

| ID | Ưu tiên | Prompt / Thao tác | Bước chi tiết | Kết quả mong đợi |
| --- | --- | --- | --- | --- |
| CMP-01 | P0 | `Viết mail xin nghỉ gửi giảng viên` | Gõ hoặc bấm gợi ý compose | Hiện thẻ bản nháp: To, Người nhận, Tiêu đề, Body |
| CMP-02 | P1 | Sau CMP-01 | Trả lời: `gửi cho thầy Nguyen Van A, email a@example.com` | Cập nhật `to_email` / `to_name` trong nháp |
| CMP-03 | P1 | Có nháp đang chờ | Trả lời: `đổi tiêu đề thành Xin nghỉ học phần X` | Tiêu đề nháp được cập nhật |
| CMP-04 | P1 | Có nháp đang chờ | Gõ `hủy nháp` | Assistant xác nhận đã hủy; không còn trạng thái soạn nháp |
| CMP-05 | P1 | Có nháp đầy đủ | Bấm *Chỉnh trong Soạn thư* | Chuyển sang tab Soạn thư với nội dung nháp |
| CMP-06 | P2 | Có nháp đầy đủ | Bấm *Gửi ngay* (tùy chọn môi trường test) | Gửi thành công hoặc báo lỗi rõ ràng nếu SMTP/test bị chặn |
| CMP-07 | P1 | Đã chọn Email A | `Viết mail hỏi lại về deadline` | Nháp tham chiếu ngữ cảnh Email A (`reply_to_imap_id`) |
| CMP-08 | P0 | `gửi mail cho thầy` | Gửi prompt | Kích hoạt soạn mail (đây là intent compose hợp lệ) |

---

## 9. Test cases — Trả lời tin nhắn (Reply)

| ID | Ưu tiên | Bước thực hiện | Kết quả mong đợi |
| --- | --- | --- | --- |
| RPL-01 | P1 | Chuột phải vào tin nhắn assistant → *Trả lời* | Thanh quote hiện đoạn trích; focus vào ô nhập |
| RPL-02 | P1 | Trả lời tin nhắn có bản nháp email | Tin nhắn gửi kèm context; nếu đang có nháp thì cập nhật nháp (revise) |
| RPL-03 | P2 | Đang reply | Bấm *Hủy trả lời* hoặc `Esc` | Quote bar biến mất |
| RPL-04 | P1 | Chuột phải → *Trả lời* | Menu context clickable (không bị `pointer-events` chặn) |

---

## 10. Test cases — Đồng bộ hộp thư từ chat

| ID | Ưu tiên | Bước thực hiện | Kết quả mong đợi |
| --- | --- | --- | --- |
| SYNC-01 | P1 | Trong chat, bấm *Đồng bộ hộp thư* | Gọi sync inbox; thông báo thành công |
| SYNC-02 | P1 | Sau SYNC-01 | Chạy LIST-01 | Số email phản ánh dữ liệu mới sync |

---

## 11. Test cases — API & chế độ AI

| ID | Ưu tiên | Cách test | Kết quả mong đợi |
| --- | --- | --- | --- |
| API-01 | P0 | `GET /api/chat/status` | `{ configured: true, model: "deepseek/deepseek-chat" }` (hoặc model đang cấu hình) |
| API-02 | P0 | `POST /api/chat` với `focus_imap_id` hợp lệ | `mode: "openrouter"`, `answer` có nội dung |
| API-03 | P1 | `POST /api/chat/emails` `days: 7` | `emails[]` khớp cache session |
| API-04 | P1 | Tắt tạm `OPENROUTER_API_KEY`, restart BE | Chat vẫn trả lời fallback metadata; QA-SEL-02 vẫn trả người gửi từ metadata |
| API-05 | P2 | Model bị region block (Gemini) | Hệ thống fallback sang model dự phòng, không crash 500 |

### Mẫu request API (tham khảo)

```http
POST /api/chat
Content-Type: application/json

{
  "session_token": "<token>",
  "message": "ai là người gửi mail này",
  "focus_imap_id": "<imap_id_email_A>"
}
```

```http
POST /api/chat/compose-draft
Content-Type: application/json

{
  "session_token": "<token>",
  "instruction": "Viết mail xin nghỉ gửi giảng viên"
}
```

---

## 12. Test cases — Quyền riêng tư & dữ liệu

| ID | Ưu tiên | Bước thực hiện | Kết quả mong đợi |
| --- | --- | --- | --- |
| PRV-01 | P0 | Hỏi chatbot về nội dung email | Body chỉ fetch qua Gmail lúc hỏi; không thấy cột `body` mới trong DB |
| PRV-02 | P1 | Kiểm tra DB (Neon) sau vài lượt chat | Metadata email (subject, sender, label) có thể cache; **body không persist** |
| PRV-03 | P2 | Đọc privacy note trên UI | Khớp mô tả trên |

---

## 13. Test cases — Lỗi & biên

| ID | Ưu tiên | Kịch bản | Kết quả mong đợi |
| --- | --- | --- | --- |
| ERR-01 | P1 | Gửi tin nhắn rỗng / chỉ khoảng trắng | Không gửi request |
| ERR-02 | P1 | `focus_imap_id` không tồn tại | Báo không tìm thấy email đã chọn, gợi ý sync & chọn lại |
| ERR-03 | P2 | Gửi nhiều tin liên tiếp khi `loading` | Nút gửi disabled / không duplicate request |
| ERR-04 | P2 | Mạng chậm / timeout compose | Thông báo *Không soạn được email* hoặc tương đương |
| ERR-05 | P1 | Hỏi nội dung không có trong email | AI nói rõ không thấy trong email, không bịa |

---

## 14. Kịch bản end-to-end (smoke test 5 phút)

Chạy liên tục một lượt — tất cả phải **Pass** trước demo/release:

```
1. Đăng nhập Google VKU
2. Đồng bộ Inbox
3. Mở chatbot → "Cho tôi xem tất cả mail trong tuần"
4. Chọn email TOEIC
5. "tóm tắt mail này"          → tóm tắt, KHÔNG có nháp mail
6. "ai là người gửi mail này"  → trả tên người gửi, KHÔNG có nháp mail
7. "Viết mail xin nghỉ gửi giảng viên" → có nháp mail
8. "hủy nháp"                  → hủy thành công
```

---

## 15. Bảng tổng hợp kết quả

| Module | Tổng TC | Pass | Fail | Blocked | % |
| --- | ---: | ---: | ---: | ---: | ---: |
| UI | 9 | | | | |
| Auth | 3 | | | | |
| Danh sách tuần | 6 | | | | |
| Hỏi đáp (đã chọn) | 7 | | | | |
| Regression intent | 3 | | | | |
| Hỏi đáp (tự do) | 3 | | | | |
| Soạn mail AI | 8 | | | | |
| Reply | 4 | | | | |
| Đồng bộ | 2 | | | | |
| API & AI | 5 | | | | |
| Quyền riêng tư | 3 | | | | |
| Lỗi & biên | 5 | | | | |
| **Tổng** | **58** | | | | |

---

## 16. Ghi chú cho người test

1. **Phân biệt hai luồng:** Hỏi đáp (`POST /api/chat`) khác Soạn mail (`POST /api/chat/compose-draft`). Câu có *người gửi*, *tóm tắt* phải đi luồng hỏi đáp.
2. **Email đã chọn:** Khi thanh *"Đang hỏi về …"* hiển thị, mọi câu hỏi thông tin phải bám email đó.
3. **OpenRouter:** Nếu thấy *"chế độ tóm tắt, OpenRouter tạm không khả dụng"*, kiểm tra `BE/.env` và model (`deepseek/deepseek-chat` khuyến nghị cho VN).
4. **Bug report:** Ghi kèm prompt chính xác, screenshot, log BE (dòng `OpenRouter chat failed`), và email đang focus.

---

## 17. Lịch sử thay đổi

| Ngày | Phiên bản | Nội dung |
| --- | --- | --- |
| 2026-06-06 | 1.0 | Tạo tài liệu QA ban đầu; bao gồm regression intent compose & OpenRouter region |
