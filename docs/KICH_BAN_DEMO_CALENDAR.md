# KỊCH BẢN THUYẾT TRÌNH VÀ CHỈ CODE: GOOGLE CALENDAR & CHATBOT

> **Đề tài:** VKU Student Assistant (Tích hợp Google Calendar & Chatbot AI)  
> **Mục đích:** Hướng dẫn chi tiết lời thoại ("nói gì") và thao tác mở file/dòng code tương ứng ("chỉ vào đâu") khi báo cáo hoặc phản biện trước Hội đồng.

---

## PHẦN 1: Kết Nối Tài Khoản & Xác Thực OAuth 2.0 (Thời lượng: ~45 giây)

### 🗣️ Lời thoại (Nói gì):
> *"Thưa thầy cô, để trợ lý ảo có quyền truy cập và ghi thông báo hạn chót lên lịch cá nhân của sinh viên, em đã phát triển luồng xác thực Google OAuth 2.0 bằng Python. Khi sinh viên bấm nút 'Kết nối Google Calendar', backend FastAPI sẽ dựng luồng OAuth Flow để sinh đường dẫn đăng nhập an toàn, và xử lý callback chuyển hướng từ Google để lưu mã token bảo mật."*

### 💻 Thao tác chỉ code (Mở file & chỉ dòng):
1. **Mở file** [google_oauth_service.py](file:///c:/Users/cellh/vku-mail-1/BE/src/services/google_oauth_service.py):
   * **Chỉ vào dòng 92–106 (`create_authorization_url`)**: 
     > *"Ở đây, em sử dụng thư viện `google_auth_oauthlib.flow.Flow` kết hợp với thông tin Client ID/Secret được tải từ file cấu hình `.env` để sinh URL xác thực. Em đặt `access_type='offline'` để nhận Refresh Token, và gửi kèm tham số `state` chứa `session_token` của sinh viên nhằm chống tấn công giả mạo (CSRF)."*
   * **Chỉ vào dòng 226–233 (`refresh_credentials_if_needed`)**:
     > *"Tại hàm này, mỗi khi gọi API Google Calendar, hệ thống sẽ tự động kiểm tra xem Access Token đã hết hạn chưa. Nếu hết hạn, nó tự động gọi `credentials.refresh(Request())` bằng Refresh Token để lấy token mới mà không cần bắt sinh viên đăng nhập lại."*
2. **Mở file** [oauth_callback_handler.py](file:///c:/Users/cellh/vku-mail-1/BE/src/services/oauth_callback_handler.py):
   * **Chỉ vào dòng 26–78 (`handle_google_oauth_callback`)**:
     > *"Đây là endpoint callback đón nhận phản hồi chuyển hướng từ Google. Hàm phân tích `state` để phân biệt luồng Đăng nhập hệ thống (`vku:login:`) hay kết nối Lịch (`vku:`), thực hiện trao đổi mã code lấy token và gọi hàm `attach_google_oauth` để đính kèm token lịch vào session của sinh viên trong cơ sở dữ liệu."*

---

## PHẦN 2: Nhận Diện Ý Định & Soạn Bản Nháp Lịch Bằng AI (Thời lượng: ~60 giây)

### 🗣️ Lời thoại (Nói gì):
> *"Chức năng thứ hai là Chatbot thông minh tự động hỗ trợ soạn lịch. Khi sinh viên nhập yêu cầu bằng ngôn ngữ tự nhiên như 'nhắc tôi nộp báo cáo NCKH vào 5h chiều ngày mai', hệ thống sẽ phân tách ý định bằng Regex. Nếu đúng ý định tạo lịch, hệ thống gọi API OpenRouter gửi Prompt đến mô hình ngôn ngữ lớn (LLM) để trích xuất thông tin thô thành cấu trúc bản nháp JSON chuẩn chỉnh."*

### 💻 Thao tác chỉ code (Mở file & chỉ dòng):
1. **Mở file** [chat_calendar_service.py](file:///c:/Users/cellh/vku-mail-1/BE/src/services/chat_calendar_service.py):
   * **Chỉ vào dòng 29–37 (`is_calendar_intent`)**:
     > *"Hàm này sử dụng biểu thức chính quy Regex `_CALENDAR_INTENT_RE` để quét tin nhắn. Nếu tin nhắn chứa các động từ như 'nhắc', 'tạo lịch', 'ghi lịch', 'đặt lịch' kèm theo danh từ 'lịch/calendar' thì hệ thống sẽ nhận diện và chuyển luồng chat thông thường sang luồng soạn thảo lịch."*
   * **Chỉ vào dòng 124–156 (`_build_calendar_prompt`)**:
     > *"Em dựng Prompt yêu cầu LLM phân tích tin nhắn của sinh viên kết hợp với nội dung chi tiết của email đang chọn để xác định ngày giờ. Quy tắc nghiêm ngặt là AI phải phản hồi về đúng định dạng JSON có cấu trúc gồm tiêu đề, mô tả, thời gian và cờ cả ngày (`all_day`)."*
   * **Chỉ vào dòng 180–246 (`draft_calendar_event`)**:
     > *"Hàm chính điều phối việc gọi LLM. Đầu tiên, nó lấy ngữ cảnh email (`_fetch_email_context`). Sau đó gửi prompt tới OpenRouter bằng hàm `generate_text_with_fallback`. Em có thêm hàm `_normalize_start` để chuyển đổi thời gian bất kỳ mà AI trả về về chuẩn định dạng ngày tháng ISO (YYYY-MM-DD)."*
   * **Chỉ vào dòng 86–122 (`_fallback_from_email_context`)**:
     > *"Đặc biệt, nếu mô hình AI bị lỗi hoặc chưa có API Key, hệ thống sẽ tự động chuyển sang chế độ dự phòng (fallback). Hệ thống dùng Regex tự động trích xuất các trường hạn chót (`deadline`) từ metadata email để tự tạo bản nháp lịch cả ngày cho sinh viên mà không làm gián đoạn chương trình."*

---

## PHẦN 3: Ghi Sự Kiện & Đồng Bộ Lịch Lên Google Calendar (Thời lượng: ~45 giây)

### 🗣️ Lời thoại (Nói gì):
> *"Sau khi sinh viên kiểm tra bản nháp và ấn nút 'Xác nhận thêm', hoặc khi họ bấm nút 'Đồng bộ hạn chót' trực tiếp từ danh sách email, backend sẽ kết nối trực tiếp đến Google Calendar API v3 bằng thư viện Python để tạo sự kiện chính thức trên lịch."*

### 💻 Thao tác chỉ code (Mở file & chỉ dòng):
1. **Mở file** [calendar_service.py](file:///c:/Users/cellh/vku-mail-1/BE/src/services/calendar_service.py):
   * **Chỉ vào dòng 102–141 (`push_email_deadlines`)**:
     > *"Hàm này thực hiện vòng lặp duyệt qua các deadline email của sinh viên. Để tránh đồng bộ trùng lặp làm rác lịch, em tạo một khóa `sync_key` ghép từ 'tiêu đề thư + ngày hạn chót'. Nếu khóa đã tồn tại trong session cache, hệ thống sẽ bỏ qua nhờ từ khóa `continue`. Nếu chưa có, em gọi API của Google qua đối tượng client `service.events().insert(calendarId='primary', body=body).execute()` để chèn sự kiện lịch cả ngày (All-day event)."*
   * **Chỉ vào dòng 155–186 (`create_event`)**:
     > *"Hàm này tạo sự kiện cụ thể. Nếu sinh viên set giờ cụ thể (không phải cả ngày), em gán múi giờ mặc định cho sự kiện bắt đầu và kết thúc là `Asia/Ho_Chi_Minh` để hiển thị chuẩn xác giờ học tập tại Việt Nam."*
2. **Mở file** [calendar.py (API Routes)](file:///c:/Users/cellh/vku-mail-1/BE/src/routes/calendar.py):
   * **Chỉ vào dòng 131–150 (`create_calendar_event`)**:
     > *"Đây là API route tiếp nhận payload xác nhận tạo lịch từ frontend, xác thực session thông qua hàm `require_session` và chuyển giao quyền xử lý ghi lịch cho `calendar_service.create_event`."*

---

## PHẦN 4: Câu hỏi phụ từ Hội đồng (Cách phản xạ nhanh)

*   **Hỏi:** *"Tại sao tạo lịch cả ngày lại cần ngày kết thúc cộng thêm 1 ngày?"*
    > 🗣️ *"Dạ thưa thầy, theo tài liệu đặc tả Google Calendar API, đối với sự kiện cả ngày (`date` thay vì `dateTime`), ngày kết thúc là ngày không bao gồm (exclusive). Ví dụ để sự kiện diễn ra trọn vẹn ngày 25/06 thì ngày kết thúc gửi lên Google API phải là ngày 26/06."* (Chứng minh ở dòng 88 file `calendar_service.py`).
*   **Hỏi:** *"Lưu thông tin xác thực Google Calendar ở đâu?"*
    > 🗣️ *"Dạ em mã hóa và lưu trữ dict credentials ngay trong session của sinh viên trong bảng cơ sở dữ liệu session, quản lý qua hàm `maybe_persist_session` để đảm bảo khi sinh viên đăng xuất, toàn bộ token truy cập lịch sẽ bị xóa hoàn toàn để bảo mật."*
