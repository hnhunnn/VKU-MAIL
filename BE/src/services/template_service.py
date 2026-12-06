"""
template_service.py
===================
GHI CHÚ TỔNG QUAN:
    Module quản lý các mẫu email sinh viên VKU được định sẵn.
    Cung cấp 4 loại mẫu email học thuật phổ biến nhất:
      1. xin_nghi_om       – Xin phép nghỉ học vì lý do ốm đau/bệnh
      2. xin_nghi_viec_rieng – Xin phép nghỉ vì việc gia đình đột xuất
      3. nop_bai_tap       – Nộp bài tập/đồ án cho giảng viên
      4. xin_bang_diem     – Xin bảng điểm quá trình học phần

    Mỗi template có placeholders dạng {tên_biến} – được điền tự động
    bằng hàm render_template() qua thông tin hồ sơ sinh viên.
    Module chat_compose_service.py sử dụng các template này để chatbot
    soạn email nhanh theo yêu cầu sinh viên.
"""

from typing import Dict


# GHI CHÚ: Từ điển chứa tất cả các mẫu email định sẵn của hệ thống VKU
# Khóa ngoài: mã nhận dạng template (dùng trong API)
# Khóa trong: "name" (tên hiển thị), "subject" (tiêu đề), "body" (nội dung)
# Các placeholder {student_name}, {lecturer_name}, v.v. sẽ được thay thế khi render
EMAIL_TEMPLATES: Dict[str, Dict[str, str]] = {
    "xin_nghi_om": {
        "name": "Xin nghi hoc (Do om dau)",
        "subject": "[Don xin phep nghi hoc] - {course_name} - {student_name}",
        "body": """Kinh gui Thay/Co {lecturer_name},

Em ten la: {student_name}
Ma so sinh vien: {student_id}
Lop sinh hoat: {home_class}
Lop hoc phan: {class_module}

Em viet thu nay de xin phep Thay/Co cho em duoc vang mat buoi hoc mon {course_name} vao ngay hom nay.
Ly do: Hien tai suc khoe cua em khong dam bao ({reason}), nen em khong the den lop de tham gia buoi hoc.

Em xin hua se muon vo cua ban de chep bai va tu nghien cuu tai lieu day du. Em xin gui kem minh chung y te (neu co).

Kinh mong Thay/Co thong cam va chap thuan.
Em xin chan thanh cam on!

Tran trong,
{student_name}""",
    },
    "xin_nghi_viec_rieng": {
        "name": "Xin nghi hoc (Viec gia dinh)",
        "subject": "[Xin phep vang mat] - {course_name} - {student_name}",
        "body": """Kinh gui Thay/Co {lecturer_name},

Em ten la: {student_name} (MSSV: {student_id})
Sinh vien lop: {home_class}

Em viet thu nay kinh mong Thay/Co luong thu va cho phep em duoc nghi buoi hoc mon {course_name}.
Ly do: Gia dinh em co viec ban dot xuat ({reason}) can su co mat cua em de giai quyet.

Em cam ket se hoan thanh day du bai tap va cap nhat kien thuc cua buoi hoc.
Rat mong nhan duoc su chap thuan cua Thay/Co.

Em xin chan thanh cam on.

Sinh vien,
{student_name}""",
    },
    "nop_bai_tap": {
        "name": "Nop bai tap/Do an",
        "subject": "[Nop bai tap] - {course_name} - {student_name}",
        "body": """Kinh gui Thay/Co {lecturer_name},

Em ten la: {student_name} (MSSV: {student_id})

Em xin gui Thay/Co bai tap/do an mon {course_name} theo yeu cau.
Cac file lien quan em da dinh kem trong email nay.
Ghi chu them: {reason}

Em xin chan thanh cam on va chuc Thay/Co mot ngay lam viec hieu qua.

Tran trong,
{student_name}""",
    },
    "xin_bang_diem": {
        "name": "Xin bang diem qua trinh",
        "subject": "[Xin bang diem] - {course_name} - {student_name}",
        "body": """Kinh thua Thay/Co {lecturer_name},

Em la: {student_name} (MSSV: {student_id})
Lop hoc phan: {class_module}

Em xin phep duoc lien he de xin Thay/Co cho em xem lai bang diem qua trinh cua mon {course_name}.
Muc dich la de em ra soat lai cac sai sot (neu co) truoc khi thi ket thuc hoc phan.

Em xin cam on su ho tro cua Thay/Co!

Tran trong,
{student_name}""",
    },
}


def list_templates() -> Dict[str, Dict[str, str]]:
    # GHI CHÚ: Trả về toàn bộ danh sách template để frontend hiển thị dropdown chọn loại email
    return EMAIL_TEMPLATES


def render_template(template_key: str, payload: Dict[str, str]) -> Dict[str, str]:
    """
    GHI CHÚ: Điền thông tin thực tế vào template email được chọn.

    Tham số:
        template_key : Mã template (vd: "xin_nghi_om")
        payload      : Dict chứa giá trị điền vào placeholder
                       (student_name, student_id, lecturer_name, course_name, reason, v.v.)

    Trả về:
        Dict {"subject": "...", "body": "..."} đã điền đầy đủ thông tin.

    Lưu ý: Nếu template_key không hợp lệ, ném ValueError để ngăn crash khi format() thiếu key.
    """
    if template_key not in EMAIL_TEMPLATES:
        raise ValueError("Template key is invalid.")

    tpl = EMAIL_TEMPLATES[template_key]
    return {
        # GHI CHÚ: str.format(**payload) điền tất cả placeholder {tên_biến} trong chuỗi
        "subject": tpl["subject"].format(**payload),
        "body": tpl["body"].format(**payload),
    }
