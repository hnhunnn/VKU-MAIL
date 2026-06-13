# Chatbot Smoke Test — Live API

- **Thời gian:** 2026-06-13 14:09
- **Kết quả:** 8/8 bước Pass
- **Excel:** `D:\NCKH_DATA\vku-auto-email\docs\CHATBOT_QA.xlsx`

| Bước | Tên | Kết quả | Chi tiết |
| ---: | --- | --- | --- |
| 1 | Đăng nhập (session DB) | Pass | Email: baopq.23ite@vku.udn.vn |
| 2 | Đồng bộ Inbox (cache) | Pass | 2 email trong 7 ngày |
| 3 | Danh sách mail tuần | Pass | Có 2 email trong 7 ngày gần đây. Chọn một email bên dưới để hỏi chi tiết: |
| 4 | Chọn email: Thông báo v/v đăng ký thi TOEIC - Tháng 07/2026 | Pass | imap_id=2693 |
| 5 | tóm tắt mail này | Pass | **Tiêu đề email:** Thông báo v/v đăng ký thi TOEIC - Tháng 07/2026

Trung tâm Ngoại ngữ - Tin học VK |
| 6 | ai là người gửi mail này | Pass | **Tiêu đề email:** Thông báo v/v đăng ký thi TOEIC - Tháng 07/2026  

Người gửi email là: **Trung tâ |
| 7 | Viết mail xin nghỉ gửi giảng viên | Pass | subject=Thư xin phép nghỉ học |
| 8 | hủy nháp (intent check) | Pass | Hủy nháp xử lý ở FE; API compose intent=False |