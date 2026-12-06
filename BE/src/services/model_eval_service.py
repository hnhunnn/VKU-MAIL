"""
model_eval_service.py
=====================
GHI CHÚ TỔNG QUAN:
    Module phục vụ việc đánh giá và trực quan hóa kết quả mô hình PhoBERT
    sau khi huấn luyện. Cung cấp 3 chức năng:

    1. list_figure_metadata(): Liệt kê các biểu đồ đánh giá model có sẵn kèm URL API.
    2. resolve_figure_path(): Tra cứu đường dẫn file biểu đồ theo tên an toàn (chống path traversal).
    3. regenerate_figures(): Chạy lại script visualize_model_eval.py để tái tạo biểu đồ mới nhất.

    Biểu đồ được lưu tại: <project_root>/docs/figures/
    Script sinh biểu đồ: <project_root>/docs/visualize_model_eval.py

    Hiện tại chỉ có 1 biểu đồ: label_distribution.png (phân bố nhãn trong tập dữ liệu training).
    Mở rộng: thêm vào FIGURE_SPECS để hệ thống tự động nhận biết biểu đồ mới.
"""

from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# GHI CHÚ: Danh sách biểu đồ đánh giá được hỗ trợ
# Mỗi phần tử là tuple (figure_id, filename, title)
# - figure_id  : Mã định danh dùng trong API
# - filename   : Tên file PNG thực tế trong thư mục docs/figures/
# - title      : Tiêu đề hiển thị trên giao diện người dùng
FIGURE_SPECS: tuple[tuple[str, str, str], ...] = (
    ("label_distribution", "label_distribution.png", "Phân bố nhãn (dataset training)"),
)

# GHI CHÚ: Tập tên file được phép phục vụ qua API – ngăn chặn path traversal attack
ALLOWED_FILENAMES = {spec[1] for spec in FIGURE_SPECS}


def _project_root() -> Path:
    # GHI CHÚ: Lấy thư mục gốc dự án bằng cách đi lên 3 cấp từ vị trí file này
    # (services/ → src/ → BE/ → project_root/)
    return Path(__file__).resolve().parents[3]


def figures_dir() -> Path:
    # GHI CHÚ: Đường dẫn tuyệt đối đến thư mục chứa biểu đồ PNG
    return _project_root() / "docs" / "figures"


def default_dataset_name() -> str:
    # GHI CHÚ: Tên file dataset mặc định dùng để huấn luyện và đánh giá model
    return "data_synthetic_4000.csv"


def _mtime_iso(path: Path) -> str | None:
    # GHI CHÚ: Lấy thời điểm chỉnh sửa cuối cùng của file biểu đồ dạng chuỗi ISO 8601 UTC
    # Trả về None nếu file chưa tồn tại (chưa sinh biểu đồ lần nào)
    if not path.is_file():
        return None
    ts = path.stat().st_mtime
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def list_figure_metadata(api_prefix: str = "/api") -> list[dict]:
    """
    GHI CHÚ: Trả về metadata của tất cả biểu đồ để frontend render danh sách.

    Mỗi phần tử dict gồm:
        id         : Mã biểu đồ
        title      : Tên biểu đồ tiếng Việt
        filename   : Tên file PNG
        url        : URL API để tải biểu đồ (ví dụ: /api/model/figures/label_distribution.png)
        available  : True nếu file tồn tại trên đĩa, False nếu chưa sinh
        updated_at : Thời điểm cập nhật biểu đồ lần cuối (ISO UTC)
    """
    fig_dir = figures_dir()
    items: list[dict] = []
    for figure_id, filename, title in FIGURE_SPECS:
        path = fig_dir / filename
        items.append(
            {
                "id": figure_id,
                "title": title,
                "filename": filename,
                "url": f"{api_prefix}/model/figures/{filename}",
                "available": path.is_file(),           # Kiểm tra file có trên đĩa không
                "updated_at": _mtime_iso(path),        # Thời điểm sinh biểu đồ lần cuối
            }
        )
    return items


def resolve_figure_path(filename: str) -> Path | None:
    """
    GHI CHÚ: Tra cứu đường dẫn tuyệt đối của file biểu đồ theo tên.

    Bảo mật: Chỉ cho phép các tên file nằm trong ALLOWED_FILENAMES
    → Ngăn chặn kẻ tấn công dùng "../../../etc/passwd" để truy cập file hệ thống.
    Trả về None nếu:
        - Tên file không nằm trong danh sách được phép
        - File chưa tồn tại trên đĩa (chưa huấn luyện/sinh biểu đồ)
    """
    if filename not in ALLOWED_FILENAMES:
        return None
    path = figures_dir() / filename
    return path if path.is_file() else None


def regenerate_figures() -> tuple[bool, str]:
    """
    GHI CHÚ: Chạy lại script Python để tái tạo toàn bộ biểu đồ đánh giá model.

    Quy trình:
        1. Xác định đường dẫn script visualize_model_eval.py trong docs/
        2. Chạy script bằng subprocess với cùng Python interpreter đang dùng (sys.executable)
        3. Timeout 300 giây (5 phút) – đủ thời gian xử lý Matplotlib trên dataset lớn
        4. Kiểm tra returncode và danh sách file đầu ra
        5. Trả về (True, message) nếu thành công, (False, error) nếu thất bại

    Hữu ích khi: Giảng viên/admin muốn cập nhật biểu đồ sau khi re-train model.
    """
    root = _project_root()
    script = root / "docs" / "visualize_model_eval.py"
    if not script.is_file():
        return False, f"Script not found: {script}"

    try:
        # GHI CHÚ: Dùng sys.executable để đảm bảo script chạy trong cùng virtual environment
        # capture_output=True → thu thập cả stdout và stderr để phân tích lỗi
        # check=False → không ném exception ngay, kiểm tra returncode thủ công
        completed = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=300,    # 5 phút timeout cho Matplotlib vẽ và lưu biểu đồ
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, "Matplotlib figure generation timed out after 5 minutes."
    except Exception as exc:
        return False, f"Failed to run visualize script: {exc}"

    # GHI CHÚ: Nếu script trả về returncode khác 0 thì có lỗi xảy ra trong quá trình sinh biểu đồ
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "Unknown error").strip()
        return False, detail[:500]  # Giới hạn 500 ký tự để tránh response quá dài

    # GHI CHÚ: Kiểm tra lại tất cả file biểu đồ kỳ vọng đã thực sự được tạo ra
    missing = [name for name in ALLOWED_FILENAMES if not (figures_dir() / name).is_file()]
    if missing:
        return False, f"Figures missing after generation: {', '.join(sorted(missing))}"

    return True, "Matplotlib figures regenerated."
