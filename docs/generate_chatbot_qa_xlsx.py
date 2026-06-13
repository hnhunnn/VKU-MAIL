"""Generate docs/CHATBOT_QA.xlsx from the chatbot QA test plan."""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

DOCS_DIR = Path(__file__).resolve().parent
OUTPUT = DOCS_DIR / "CHATBOT_QA.xlsx"

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(color="FFFFFF", bold=True)
SUBHEADER_FILL = PatternFill("solid", fgColor="D9E2F3")
THIN = Side(style="thin", color="B4B4B4")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")

TEST_CASES = [
    # UI
    ("UI", "UI-01", "P1", "Đã đăng nhập", "", "Quan sát góc màn hình", "Icon robot hiển thị, không có bong bóng chat thừa", ""),
    ("UI", "UI-02", "P1", "", "", "Click icon robot", "Panel chat mở, hiện tên VKU Assistant", ""),
    ("UI", "UI-03", "P1", "Panel đang mở", "", "Click nút đóng / icon lần nữa", "Panel đóng, icon vẫn hiển thị", ""),
    ("UI", "UI-04", "P2", "", "", "Kéo icon robot sang vị trí khác, thả tay", "Icon snap về một trong 4 góc màn hình", ""),
    ("UI", "UI-05", "P2", "Đã kéo icon", "", "Refresh trang (F5)", "Vị trí icon được giữ (localStorage)", ""),
    ("UI", "UI-06", "P1", "Panel mở, chưa có tin nhắn", "", "Đọc vùng trống", "Hiện placeholder gợi ý hỏi deadline / email khẩn", ""),
    ("UI", "UI-07", "P1", "Panel mở", "", "Đọc dòng privacy", "Hiện: Nội dung email chỉ lấy từ Gmail khi bạn hỏi. Hệ thống không lưu body vào database.", ""),
    ("UI", "UI-08", "P1", "Panel mở", "", "Quan sát 3 gợi ý nhanh", "Có: Danh sách mail tuần này, Viết mail xin nghỉ…, câu hỏi mẫu về email khẩn", ""),
    ("UI", "UI-09", "P2", "Chế độ sáng/tối (nếu có)", "", "Mở widget ở cả hai chế độ", "Mặt robot/visor không bị trắng xóa ở day mode", ""),
    # Auth
    ("Auth", "AUTH-01", "P0", "Chưa đăng nhập", "", "Mở chat, gửi bất kỳ câu hỏi", "Thông báo cần đăng nhập, không gọi API chat thành công", ""),
    ("Auth", "AUTH-02", "P0", "Đã đăng nhập", "", "Gửi câu hỏi bất kỳ", "Không báo lỗi auth", ""),
    ("Auth", "AUTH-03", "P1", "Đã đăng nhập, restart BE", "", "Gửi câu hỏi sau khi BE restart", "Báo session hết hạn hoặc yêu cầu đăng nhập lại", ""),
    # List
    ("Danh sách tuần", "LIST-01", "P0", "", "Cho tôi xem tất cả mail trong tuần", "Gõ prompt → Gửi", 'Assistant trả: "Có N email trong 7 ngày…", kèm danh sách email có thể bấm chọn', ""),
    ("Danh sách tuần", "LIST-02", "P0", "", "Gợi ý Danh sách mail tuần này", "Bấm chip gợi ý", "Hành vi giống LIST-01", ""),
    ("Danh sách tuần", "LIST-03", "P1", "Inbox chưa sync / không có email 7 ngày", "Cho tôi xem tất cả mail trong tuần", "Gõ prompt → Gửi", "Báo chưa có email, gợi ý đồng bộ Inbox", ""),
    ("Danh sách tuần", "LIST-04", "P1", "Sau LIST-01", "", "Bấm chọn Email A trong danh sách", 'Assistant: "Đã chọn: [tiêu đề]…"; thanh focus hiện email đã chọn', ""),
    ("Danh sách tuần", "LIST-05", "P1", "Đã chọn Email A", "", "Bấm Bỏ chọn email", "Focus bị xóa, placeholder trở về mặc định", ""),
    ("Danh sách tuần", "LIST-06", "P2", "Đã chọn Email A", "Cho tôi xem tất cả mail trong tuần", "Gửi lại prompt", "Vẫn liệt kê tuần hoặc hành vi nhất quán đã thống nhất", ""),
    # QA selected
    ("Hỏi đáp (đã chọn)", "QA-SEL-01", "P0", "Đã chọn Email A (LIST-04)", "tóm tắt mail này", "Gửi prompt", "Trả lời tóm tắt chỉ về Email A; không hiện bản nháp soạn mail", ""),
    ("Hỏi đáp (đã chọn)", "QA-SEL-02", "P0", "Đã chọn Email A", "ai là người gửi mail này", "Gửi prompt", "Trả lời tên/email người gửi của Email A; không tạo bản nháp email", ""),
    ("Hỏi đáp (đã chọn)", "QA-SEL-03", "P0", "Đã chọn Email A", "ai là người gửi", "Gửi prompt", "Giống QA-SEL-02", ""),
    ("Hỏi đáp (đã chọn)", "QA-SEL-04", "P1", "Đã chọn Email A", "deadline là khi nào", "Gửi prompt", "Trích deadline từ Email A (nếu có trong metadata/body)", ""),
    ("Hỏi đáp (đã chọn)", "QA-SEL-05", "P1", "Đã chọn Email A", "nội dung email nói gì", "Gửi prompt", "Tóm tắt nội dung chính từ body Gmail", ""),
    ("Hỏi đáp (đã chọn)", "QA-SEL-06", "P1", "Đã chọn Email A", "ai là người gửi mail này", "Gửi prompt", "Email tham khảo chỉ liên quan Email A, không ưu tiên email khác", ""),
    ("Hỏi đáp (đã chọn)", "QA-SEL-07", "P2", "Đã chọn Email A", "", "Hỏi tiếp 3–4 câu khác nhau về cùng Email A", "Bot giữ ngữ cảnh, vẫn bám Email A (focus_imap_id)", ""),
    # Regression
    ("Regression intent", "REG-01", "P0", "Đã chọn Email A", "ai là người gửi mail này", "Gửi prompt", "Câu trả lời text ngắn", "Thẻ Bản nháp email với nút Gửi ngay"),
    ("Regression intent", "REG-02", "P0", "Đã chọn Email A", "tóm tắt mail này", "Gửi prompt", "Tóm tắt tự nhiên từ AI", 'Dòng "OpenRouter tạm không khả dụng" (khi API OK)'),
    ("Regression intent", "REG-03", "P1", "Đã chọn Email A", "mail này ai gửi", "Gửi prompt", "Hỏi đáp thường", "Kích hoạt soạn mail"),
    # QA free
    ("Hỏi đáp (tự do)", "QA-FREE-01", "P1", "Không chọn email, inbox có email", "Tuần này có email khẩn nào không?", "Gửi prompt", "Liệt kê hoặc mô tả email Urgent phù hợp", ""),
    ("Hỏi đáp (tự do)", "QA-FREE-02", "P1", "Có email TOEIC trong inbox", "Thông báo TOEIC nói gì", "Gửi prompt", "Trả lời dựa trên email TOEIC, kèm nguồn tham khảo", ""),
    ("Hỏi đáp (tự do)", "QA-FREE-03", "P2", "Inbox trống", "Có deadline nào không?", "Gửi prompt", "Báo chưa có email / cần đồng bộ", ""),
    # Compose
    ("Soạn mail AI", "CMP-01", "P0", "", "Viết mail xin nghỉ gửi giảng viên", "Gõ hoặc bấm gợi ý compose", "Hiện thẻ bản nháp: To, Người nhận, Tiêu đề, Body", ""),
    ("Soạn mail AI", "CMP-02", "P1", "Sau CMP-01", "gửi cho thầy Nguyen Van A, email a@example.com", "Trả lời trong chat", "Cập nhật to_email / to_name trong nháp", ""),
    ("Soạn mail AI", "CMP-03", "P1", "Có nháp đang chờ", "đổi tiêu đề thành Xin nghỉ học phần X", "Trả lời trong chat", "Tiêu đề nháp được cập nhật", ""),
    ("Soạn mail AI", "CMP-04", "P1", "Có nháp đang chờ", "hủy nháp", "Gõ prompt", "Assistant xác nhận đã hủy; không còn trạng thái soạn nháp", ""),
    ("Soạn mail AI", "CMP-05", "P1", "Có nháp đầy đủ", "", "Bấm Chỉnh trong Soạn thư", "Chuyển sang tab Soạn thư với nội dung nháp", ""),
    ("Soạn mail AI", "CMP-06", "P2", "Có nháp đầy đủ", "", "Bấm Gửi ngay (tùy môi trường test)", "Gửi thành công hoặc báo lỗi rõ ràng nếu SMTP/test bị chặn", ""),
    ("Soạn mail AI", "CMP-07", "P1", "Đã chọn Email A", "Viết mail hỏi lại về deadline", "Gửi prompt", "Nháp tham chiếu ngữ cảnh Email A (reply_to_imap_id)", ""),
    ("Soạn mail AI", "CMP-08", "P0", "", "gửi mail cho thầy", "Gửi prompt", "Kích hoạt soạn mail (intent compose hợp lệ)", ""),
    # Reply
    ("Reply", "RPL-01", "P1", "", "", "Chuột phải vào tin nhắn assistant → Trả lời", "Thanh quote hiện đoạn trích; focus vào ô nhập", ""),
    ("Reply", "RPL-02", "P1", "", "", "Trả lời tin nhắn có bản nháp email", "Tin nhắn gửi kèm context; nếu đang có nháp thì cập nhật nháp (revise)", ""),
    ("Reply", "RPL-03", "P2", "Đang reply", "", "Bấm Hủy trả lời hoặc Esc", "Quote bar biến mất", ""),
    ("Reply", "RPL-04", "P1", "", "", "Chuột phải → Trả lời", "Menu context clickable (không bị pointer-events chặn)", ""),
    # Sync
    ("Đồng bộ", "SYNC-01", "P1", "", "", "Trong chat, bấm Đồng bộ hộp thư", "Gọi sync inbox; thông báo thành công", ""),
    ("Đồng bộ", "SYNC-02", "P1", "Sau SYNC-01", "", "Chạy LIST-01", "Số email phản ánh dữ liệu mới sync", ""),
    # API
    ("API & AI", "API-01", "P0", "", "GET /api/chat/status", "Gọi API", '{ configured: true, model: "deepseek/deepseek-chat" } (hoặc model đang cấu hình)', ""),
    ("API & AI", "API-02", "P0", "", "POST /api/chat với focus_imap_id hợp lệ", "Gọi API", 'mode: "openrouter", answer có nội dung', ""),
    ("API & AI", "API-03", "P1", "", "POST /api/chat/emails days: 7", "Gọi API", "emails[] khớp cache session", ""),
    ("API & AI", "API-04", "P1", "Tắt tạm OPENROUTER_API_KEY, restart BE", "", "Gửi câu hỏi chat", "Chat vẫn trả lời fallback metadata; QA-SEL-02 vẫn trả người gửi từ metadata", ""),
    ("API & AI", "API-05", "P2", "Model bị region block (Gemini)", "", "Gửi câu hỏi chat", "Hệ thống fallback sang model dự phòng, không crash 500", ""),
    # Privacy
    ("Quyền riêng tư", "PRV-01", "P0", "", "", "Hỏi chatbot về nội dung email", "Body chỉ fetch qua Gmail lúc hỏi; không thấy cột body mới trong DB", ""),
    ("Quyền riêng tư", "PRV-02", "P1", "", "", "Kiểm tra DB (Neon) sau vài lượt chat", "Metadata email có thể cache; body không persist", ""),
    ("Quyền riêng tư", "PRV-03", "P2", "", "", "Đọc privacy note trên UI", "Khớp mô tả trên", ""),
    # Errors
    ("Lỗi & biên", "ERR-01", "P1", "", "", "Gửi tin nhắn rỗng / chỉ khoảng trắng", "Không gửi request", ""),
    ("Lỗi & biên", "ERR-02", "P1", "", "focus_imap_id không tồn tại", "Gửi chat với id sai", "Báo không tìm thấy email đã chọn, gợi ý sync & chọn lại", ""),
    ("Lỗi & biên", "ERR-03", "P2", "", "", "Gửi nhiều tin liên tiếp khi loading", "Nút gửi disabled / không duplicate request", ""),
    ("Lỗi & biên", "ERR-04", "P2", "Mạng chậm / timeout compose", "", "Soạn mail", "Thông báo Không soạn được email hoặc tương đương", ""),
    ("Lỗi & biên", "ERR-05", "P1", "", "", "Hỏi nội dung không có trong email", "AI nói rõ không thấy trong email, không bịa", ""),
]

PREREQUISITES = [
    ("PRE-01", "Backend chạy tại http://127.0.0.1:8000", "GET /api/chat/status trả 200"),
    ("PRE-02", "Frontend chạy tại http://127.0.0.1:8001", "Mở app, không lỗi console nghiêm trọng"),
    ("PRE-03", "OPENROUTER_API_KEY đã cấu hình trong BE/.env", "GET /api/chat/status → configured: true"),
    ("PRE-04", "Model OpenRouter khả dụng ở VN (deepseek/deepseek-chat)", "Hỏi chatbot, không thấy OpenRouter tạm không khả dụng"),
    ("PRE-05", "Tài khoản Gmail VKU hợp lệ (OAuth hoặc app password)", "Đăng nhập thành công"),
    ("PRE-06", "Inbox đã đồng bộ ít nhất 1 email trong 7 ngày", "Tab Inbox có email, hoặc chat báo số email > 0"),
]

SMOKE_STEPS = [
    (1, "Đăng nhập Google VKU", "Đăng nhập thành công"),
    (2, "Đồng bộ Inbox", "Có email trong inbox"),
    (3, 'Mở chatbot → "Cho tôi xem tất cả mail trong tuần"', "Hiện danh sách email tuần"),
    (4, "Chọn email TOEIC", "Đã chọn email, hiện thanh focus"),
    (5, '"tóm tắt mail này"', "Tóm tắt, KHÔNG có nháp mail"),
    (6, '"ai là người gửi mail này"', "Trả tên người gửi, KHÔNG có nháp mail"),
    (7, '"Viết mail xin nghỉ gửi giảng viên"', "Có bản nháp email"),
    (8, '"hủy nháp"', "Hủy nháp thành công"),
]

SUMMARY_MODULES = [
    ("UI", 9),
    ("Auth", 3),
    ("Danh sách tuần", 6),
    ("Hỏi đáp (đã chọn)", 7),
    ("Regression intent", 3),
    ("Hỏi đáp (tự do)", 3),
    ("Soạn mail AI", 8),
    ("Reply", 4),
    ("Đồng bộ", 2),
    ("API & AI", 5),
    ("Quyền riêng tư", 3),
    ("Lỗi & biên", 5),
]


def style_header_row(ws, row: int, col_count: int) -> None:
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER


def autosize_columns(ws, widths: dict[int, int]) -> None:
    for col_idx, width in widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width


def build_workbook() -> Workbook:
    wb = Workbook()

    # --- Sheet 1: Thông tin ---
    info = wb.active
    info.title = "Thông tin"
    meta = [
        ("Tài liệu", "Chatbot QA — VKU Assistant"),
        ("Phiên bản", "1.0"),
        ("Ngày cập nhật", "2026-06-06"),
        ("Phạm vi", "FE widget + API /api/chat/*"),
        ("Người test", ""),
        ("Môi trường", "Local / Staging"),
        ("Tổng test case", str(len(TEST_CASES))),
    ]
    info["A1"] = "Mục"
    info["B1"] = "Giá trị"
    style_header_row(info, 1, 2)
    for idx, (key, value) in enumerate(meta, start=2):
        info.cell(row=idx, column=1, value=key).border = BORDER
        info.cell(row=idx, column=2, value=value).border = BORDER
    autosize_columns(info, {1: 22, 2: 55})

    # --- Sheet 2: Điều kiện tiên quyết ---
    pre = wb.create_sheet("Điều kiện tiên quyết")
    pre_headers = ["ID", "Điều kiện", "Cách kiểm tra", "Đạt (Y/N)", "Ghi chú"]
    pre.append(pre_headers)
    style_header_row(pre, 1, len(pre_headers))
    for row in PREREQUISITES:
        pre.append([*row, "", ""])
    dv_yn = DataValidation(type="list", formula1='"Y,N"', allow_blank=True)
    pre.add_data_validation(dv_yn)
    dv_yn.add(f"D2:D{len(PREREQUISITES) + 1}")
    for row in pre.iter_rows(min_row=2, max_row=len(PREREQUISITES) + 1, min_col=1, max_col=5):
        for cell in row:
            cell.alignment = WRAP
            cell.border = BORDER
    autosize_columns(pre, {1: 10, 2: 45, 3: 45, 4: 12, 5: 25})

    # --- Sheet 3: Test Cases (main) ---
    tc = wb.create_sheet("Test Cases")
    tc_headers = [
        "Module",
        "ID",
        "Ưu tiên",
        "Tiền điều kiện",
        "Prompt / Thao tác",
        "Bước thực hiện",
        "Kết quả mong đợi",
        "Không được xảy ra",
        "Kết quả",
        "Ghi chú",
        "Người test",
        "Ngày test",
    ]
    tc.append(tc_headers)
    style_header_row(tc, 1, len(tc_headers))
    for case in TEST_CASES:
        tc.append([*case, "", "", "", ""])
    dv_result = DataValidation(type="list", formula1='"Pass,Fail,Blocked,N/A"', allow_blank=True)
    tc.add_data_validation(dv_result)
    tc.add_data_validation(DataValidation(type="list", formula1='"P0,P1,P2"', allow_blank=True))
    last_row = len(TEST_CASES) + 1
    dv_result.add(f"I2:I{last_row}")
    for row in tc.iter_rows(min_row=2, max_row=last_row, min_col=1, max_col=12):
        for cell in row:
            cell.alignment = WRAP
            cell.border = BORDER
    tc.freeze_panes = "A2"
    tc.auto_filter.ref = f"A1:L{last_row}"
    autosize_columns(tc, {1: 18, 2: 12, 3: 8, 4: 28, 5: 32, 6: 28, 7: 38, 8: 28, 9: 10, 10: 22, 11: 14, 12: 12})

    # --- Sheet 4: Smoke test ---
    smoke = wb.create_sheet("Smoke Test")
    smoke_headers = ["Bước", "Thao tác", "Kết quả mong đợi", "Kết quả", "Ghi chú"]
    smoke.append(smoke_headers)
    style_header_row(smoke, 1, len(smoke_headers))
    for step in SMOKE_STEPS:
        smoke.append([*step, "", ""])
    dv_smoke = DataValidation(type="list", formula1='"Pass,Fail,Blocked,N/A"', allow_blank=True)
    smoke.add_data_validation(dv_smoke)
    smoke.add_data_validation(dv_smoke)
    smoke_last = len(SMOKE_STEPS) + 1
    dv_smoke.add(f"D2:D{smoke_last}")
    for row in smoke.iter_rows(min_row=2, max_row=smoke_last, min_col=1, max_col=5):
        for cell in row:
            cell.alignment = WRAP
            cell.border = BORDER
    autosize_columns(smoke, {1: 8, 2: 48, 3: 38, 4: 12, 5: 25})

    # --- Sheet 5: Tổng hợp ---
    summary = wb.create_sheet("Tổng hợp")
    sum_headers = ["Module", "Tổng TC", "Pass", "Fail", "Blocked", "N/A", "% Pass"]
    summary.append(sum_headers)
    style_header_row(summary, 1, len(sum_headers))
    total = 0
    for module, count in SUMMARY_MODULES:
        total += count
        summary.append([module, count, 0, 0, 0, 0, ""])
    summary.append(["Tổng", total, 0, 0, 0, 0, ""])
    for row_idx in range(2, len(SUMMARY_MODULES) + 3):
        summary.cell(row=row_idx, column=7).value = (
            f"=IF(B{row_idx}=0,\"\",ROUND(C{row_idx}/B{row_idx}*100,1)&\"%\")"
        )
    for row in summary.iter_rows(min_row=2, max_row=len(SUMMARY_MODULES) + 2, min_col=1, max_col=7):
        for cell in row:
            cell.border = BORDER
            cell.alignment = Alignment(vertical="center")
    last_sum = len(SUMMARY_MODULES) + 2
    summary.cell(row=last_sum, column=1).font = Font(bold=True)
    summary.cell(row=last_sum, column=2).font = Font(bold=True)
    for col in range(3, 7):
        summary.cell(row=last_sum, column=col).value = f"=SUM({get_column_letter(col)}2:{get_column_letter(col)}{last_sum - 1})"
    autosize_columns(summary, {1: 22, 2: 10, 3: 8, 4: 8, 5: 10, 6: 8, 7: 10})

    # --- Sheet 6: Hướng dẫn ---
    guide = wb.create_sheet("Hướng dẫn")
    guide["A1"] = "Ghi chú cho người test"
    guide["A1"].font = Font(bold=True, size=14)
    notes = [
        "1. Phân biệt hai luồng: Hỏi đáp (POST /api/chat) khác Soạn mail (POST /api/chat/compose-draft).",
        "   Câu có người gửi, tóm tắt phải đi luồng hỏi đáp.",
        "2. Email đã chọn: Khi thanh Đang hỏi về … hiển thị, mọi câu hỏi thông tin phải bám email đó.",
        "3. OpenRouter: Nếu thấy chế độ tóm tắt, OpenRouter tạm không khả dụng — kiểm tra BE/.env và model.",
        "4. Bug report: Ghi prompt, screenshot, log BE (OpenRouter chat failed), email đang focus.",
        "",
        "Ký hiệu ưu tiên:",
        "P0 — Lỗi chặn luồng chính, phải pass trước release",
        "P1 — Tính năng quan trọng",
        "P2 — UX/phụ, có thể defer",
        "",
        "Cột Kết quả: Pass / Fail / Blocked / N/A",
    ]
    for idx, line in enumerate(notes, start=2):
        guide.cell(row=idx, column=1, value=line).alignment = WRAP
    guide.column_dimensions["A"].width = 95

    return wb


def main() -> None:
    wb = build_workbook()
    wb.save(OUTPUT)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
