"""
profile_service.py
==================
GHI CHÚ TỔNG QUAN:
    Module quản lý hồ sơ cá nhân sinh viên VKU.
    Hồ sơ được dùng bởi 2 tính năng chính:
      1. Chat AI soạn email (chat_compose_service.py):
         Tự động điền tên, MSSV, lớp, SĐT vào nội dung email mà không hỏi lại sinh viên.
      2. Render template email nhanh (template_service.py):
         Điền thông tin sinh viên vào placeholder {student_name}, {student_id}, v.v.

    Dữ liệu hồ sơ được lưu trong bảng StudentProfile của database (Neon PostgreSQL / SQLite).
"""

from typing import Any, Dict, Optional

# GHI CHÚ: Danh sách các trường hồ sơ sinh viên được hệ thống lưu trữ
# Thứ tự này dùng để lặp, không thay đổi thứ tự tùy tiện
PROFILE_KEYS = (
    "student_name",           # Họ và tên đầy đủ của sinh viên
    "student_id",             # Mã số sinh viên (MSSV)
    "home_class",             # Lớp sinh hoạt (lớp quản lý)
    "class_module",           # Lớp học phần (lớp môn học cụ thể)
    "course_name",            # Tên môn học/học phần hiện tại
    "phone",                  # Số điện thoại liên hệ
    "default_lecturer_email", # Email giảng viên mặc định (dùng khi soạn thư không rõ địa chỉ)
    "default_lecturer_name",  # Tên giảng viên mặc định
)

# GHI CHÚ: Hồ sơ trống mặc định – tất cả trường đều là chuỗi rỗng
DEFAULT_PROFILE: Dict[str, str] = {key: "" for key in PROFILE_KEYS}

# GHI CHÚ: Nhãn tiếng Việt hiển thị trong prompt cho AI để mô tả từng trường
_PROFILE_LABELS = {
    "student_name": "Họ tên",
    "student_id": "MSSV",
    "home_class": "Lớp sinh hoạt",
    "class_module": "Lớp học phần",
    "course_name": "Học phần",
    "phone": "Số điện thoại",
    "default_lecturer_email": "Email giảng viên mặc định",
    "default_lecturer_name": "Tên giảng viên mặc định",
}


def normalize_profile(raw: Optional[Dict[str, Any]]) -> Dict[str, str]:
    """
    GHI CHÚ: Chuẩn hóa dữ liệu hồ sơ từ request của client.

    - Chỉ giữ các key được định nghĩa trong PROFILE_KEYS, bỏ qua key lạ.
    - Ép toàn bộ giá trị sang chuỗi str, xóa khoảng trắng đầu cuối.
    - Trả về hồ sơ trống DEFAULT_PROFILE nếu đầu vào None hoặc rỗng.
    """
    profile = dict(DEFAULT_PROFILE)
    if not raw:
        return profile
    for key in PROFILE_KEYS:
        # GHI CHÚ: `str(... or "").strip()` để xử lý cả trường hợp None và chuỗi có khoảng trắng
        profile[key] = str(raw.get(key, "") or "").strip()
    return profile


def profile_prompt_block(profile: Dict[str, str], student_email: str) -> str:
    """
    GHI CHÚ: Tạo khối văn bản mô tả hồ sơ sinh viên để đưa vào prompt cho AI.

    Mục đích: Cung cấp ngữ cảnh nhận dạng sinh viên cho mô hình LLM khi soạn email,
    giúp AI điền đúng tên, MSSV, lớp mà không cần hỏi lại.

    Luồng:
        1. Luôn bắt đầu bằng dòng email đang đăng nhập.
        2. Nếu có thông tin đã lưu → liệt kê từng trường đã điền.
        3. Thêm quy tắc ràng buộc AI: tự điền thông tin, không hỏi lại.
        4. Nếu chưa có hồ sơ → yêu cầu AI hỏi sinh viên bổ sung.

    Ví dụ đầu ra:
        Email sinh viên đang đăng nhập: abc@vku.udn.vn
        THÔNG TIN CÁ NHÂN SINH VIÊN (đã lưu trên hệ thống — dùng trong email, KHÔNG hỏi lại):
        - Họ tên: Nguyễn Văn A
        - MSSV: 23IT.B001
        ...
        Quy tắc: Tự điền họ tên, MSSV, lớp, SĐT vào nội dung/chữ ký...
    """
    lines = [f"Email sinh viên đang đăng nhập: {student_email}"]
    # GHI CHÚ: Chỉ lấy các trường đã có dữ liệu (không rỗng) để đưa vào prompt
    filled = [
        f"- {_PROFILE_LABELS[key]}: {profile[key]}"
        for key in PROFILE_KEYS
        if profile.get(key)
    ]
    if filled:
        lines.append(
            "THÔNG TIN CÁ NHÂN SINH VIÊN (đã lưu trên hệ thống — dùng trong email, KHÔNG hỏi lại):"
        )
        lines.extend(filled)
        lines.append(
            "Quy tắc: Tự điền họ tên, MSSV, lớp, SĐT vào nội dung/chữ ký. "
            "Nếu thiếu người nhận, ưu tiên email/tên giảng viên mặc định. "
            "Chỉ hỏi thêm thông tin mà sinh viên chưa cung cấp trong yêu cầu "
            "(ví dụ lý do nghỉ bệnh cụ thể)."
        )
    else:
        # GHI CHÚ: Nếu sinh viên chưa điền hồ sơ, cho phép AI chủ động hỏi để bổ sung
        lines.append(
            "Chưa có hồ sơ cá nhân — có thể hỏi sinh viên bổ sung tên, MSSV, lớp nếu cần."
        )
    return "\n".join(lines)
