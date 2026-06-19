from typing import Any, Dict, Optional

PROFILE_KEYS = (
    "student_name",
    "student_id",
    "home_class",
    "class_module",
    "course_name",
    "phone",
    "default_lecturer_email",
    "default_lecturer_name",
)

DEFAULT_PROFILE: Dict[str, str] = {key: "" for key in PROFILE_KEYS}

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
    profile = dict(DEFAULT_PROFILE)
    if not raw:
        return profile
    for key in PROFILE_KEYS:
        profile[key] = str(raw.get(key, "") or "").strip()
    return profile


def profile_prompt_block(profile: Dict[str, str], student_email: str) -> str:
    lines = [f"Email sinh viên đang đăng nhập: {student_email}"]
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
        lines.append(
            "Chưa có hồ sơ cá nhân — có thể hỏi sinh viên bổ sung tên, MSSV, lớp nếu cần."
        )
    return "\n".join(lines)
