# Hướng dẫn cài đặt & sử dụng — VKU Student Assistant

Tài liệu này dành cho người mới clone dự án và chạy thử trên máy cá nhân (Windows / macOS / Linux).

| Mục | Giá trị |
| --- | --- |
| Repo | https://github.com/baopham1410/vku-mail-1 |
| Frontend | http://127.0.0.1:8001 |
| Backend API | http://127.0.0.1:8000 |
| Swagger (API docs) | http://127.0.0.1:8000/docs |

---

## 1. Dự án làm gì?

**VKU Student Assistant** là ứng dụng web hỗ trợ sinh viên VKU quản lý email Gmail:

- **Inbox** — đồng bộ và phân loại email bằng AI (PhoBERT): Urgent / Info / Spam.
- **Compose** — soạn và gửi mail (có mẫu thư VKU).
- **Calendar** — đồng bộ Google Calendar, thêm sự kiện thủ công hoặc từ chatbot.
- **Chatbot** — hỏi đáp về email, soạn nháp thư, tạo sự kiện lịch (cần OpenRouter API key).

---

## 2. Yêu cầu phần mềm

| Phần mềm | Phiên bản gợi ý | Ghi chú |
| --- | --- | --- |
| Git | 2.x | Cần **Git LFS** để tải model AI (~540 MB) |
| Python | 3.10 trở lên | Khuyến nghị 3.11 |
| Node.js | 18 trở lên | Chạy frontend Vue/Vite |
| Tài khoản Gmail VKU | — | Đăng nhập OAuth hoặc App Password |
| Neon PostgreSQL | Miễn phí | Lưu phiên đăng nhập & metadata email |
| OpenRouter API key | Tùy chọn | Bật chatbot AI đầy đủ |

### Cài Git LFS (bắt buộc)

Model PhoBERT được lưu qua Git LFS. Nếu không cài LFS, thư mục `model/` sẽ thiếu file `model.safetensors`.

**Windows (winget):**
```powershell
winget install GitHub.GitLFS
git lfs install
```

**macOS:**
```bash
brew install git-lfs
git lfs install
```

---

## 3. Clone mã nguồn

```bash
git clone https://github.com/baopham1410/vku-mail-1.git
cd vku-mail-1
git lfs pull
```

Kiểm tra model đã tải đủ:

```bash
# Windows PowerShell
(Get-Item model\model.safetensors).Length / 1MB
# Kết quả ~500 MB là OK
```

Nếu file chỉ vài KB → chạy lại `git lfs pull`.

---

## 4. Cài đặt Backend (Python / FastAPI)

### 4.1 Tạo môi trường ảo

```bash
cd BE
python -m venv .venv
```

**Kích hoạt venv:**

- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- Windows CMD: `.venv\Scripts\activate.bat`
- macOS/Linux: `source .venv/bin/activate`

### 4.2 Cài thư viện

```bash
pip install -r requirements.txt
```

> Lần đầu cài `torch` + `transformers` có thể mất 5–15 phút tùy mạng.

### 4.3 Tạo file cấu hình `.env`

```bash
copy .env.example .env    # Windows
# cp .env.example .env    # macOS/Linux
```

Điền các giá trị sau trong `BE/.env`:

| Biến | Bắt buộc | Mô tả |
| --- | --- | --- |
| `DATABASE_URL` | Có | Chuỗi kết nối Neon PostgreSQL (xem mục 4.4) |
| `SESSION_ENCRYPTION_KEY` | Có | Khóa mã hóa phiên (xem mục 4.5) |
| `GOOGLE_CLIENT_ID` | Có* | OAuth Google (xem mục 5) |
| `GOOGLE_CLIENT_SECRET` | Có* | OAuth Google |
| `OPENROUTER_API_KEY` | Không | Bật chatbot AI tự nhiên |

\* Cần để đăng nhập Google và kết nối Calendar. Có thể đăng nhập bằng **App Password** nếu chưa cấu hình OAuth.

Các biến mặc định khác trong `.env.example` thường **không cần đổi** khi chạy local.

### 4.4 Tạo database Neon (miễn phí)

1. Vào [neon.tech](https://neon.tech) → tạo project mới.
2. Copy connection string dạng `postgresql://user:pass@host/db?sslmode=require`.
3. Thêm `+psycopg2` sau `postgresql`:

```env
DATABASE_URL=postgresql+psycopg2://user:password@ep-xxx.region.aws.neon.tech/neondb?sslmode=require
```

Bảng database được tạo **tự động** khi backend khởi động lần đầu.

### 4.5 Tạo khóa mã hóa phiên

Trong terminal đã kích hoạt venv:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Dán kết quả vào `SESSION_ENCRYPTION_KEY=` trong `.env`.

### 4.6 Chạy backend

```bash
cd BE
uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

Kiểm tra:

- Health: http://127.0.0.1:8000/api/health
- Swagger: http://127.0.0.1:8000/docs

> Lần đầu khởi động, backend tải model PhoBERT nền — có thể mất 30–60 giây. API vẫn phản hồi trong lúc đó.

---

## 5. Cấu hình Google OAuth (đăng nhập & Calendar)

### 5.1 Tạo project trên Google Cloud

1. Vào [Google Cloud Console](https://console.cloud.google.com/).
2. Tạo project mới (hoặc dùng project có sẵn).
3. **APIs & Services → Enable APIs** — bật:
   - Gmail API
   - Google Calendar API
4. **OAuth consent screen** — chọn External, thêm email test (tài khoản Gmail của bạn).
5. **Credentials → Create OAuth client ID** — loại **Web application**.

### 5.2 Redirect URI

Thêm **một** URI sau (dùng chung cho đăng nhập và Calendar):

```
http://127.0.0.1:8000/api/calendar/oauth/callback
```

### 5.3 Điền vào `.env`

```env
GOOGLE_CLIENT_ID=<client-id>.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=<client-secret>
GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/api/calendar/oauth/callback
GOOGLE_LOGIN_REDIRECT_URI=http://127.0.0.1:8000/api/calendar/oauth/callback
GOOGLE_FRONTEND_URL=http://127.0.0.1:8001
```

> Nếu người chia sẻ repo đã có sẵn Client ID/Secret cho môi trường dev, bạn có thể xin họ gửi (qua kênh riêng, **không commit lên Git**).

---

## 6. Cài đặt Frontend (Vue 3 / Vite)

Mở terminal **mới** (giữ backend đang chạy):

```bash
cd FE
copy .env.example .env    # Windows
npm install
npm run dev
```

Mở trình duyệt: **http://127.0.0.1:8001**

File `FE/.env` mặc định:

```env
VITE_BACKEND_API_URL=http://127.0.0.1:8000/api
```

---

## 7. Cấu hình OpenRouter (chatbot AI — tùy chọn)

Không có key → chatbot vẫn chạy ở **chế độ tóm tắt metadata** (trả lời cơ bản từ dữ liệu email đã đồng bộ).

Để bật AI đầy đủ (soạn mail, tạo lịch, hỏi đáp tự nhiên):

1. Đăng ký tại [openrouter.ai/keys](https://openrouter.ai/keys).
2. Thêm vào `BE/.env`:

```env
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_MODEL=deepseek/deepseek-chat
```

3. Khởi động lại backend.
4. Kiểm tra: `GET http://127.0.0.1:8000/api/chat/status` → `"configured": true`.

---

## 8. Hướng dẫn sử dụng

### 8.1 Đăng nhập

Có **2 cách**:

| Cách | Khi nào dùng |
| --- | --- |
| **Đăng nhập Google** | Đã cấu hình `GOOGLE_CLIENT_ID` / `SECRET` — khuyến nghị |
| **Email + App Password** | Chưa có OAuth; cần [tạo App Password Gmail](https://myaccount.google.com/apppasswords) (bật 2FA trước) |

Sau khi đăng nhập thành công, app chuyển sang dashboard.

### 8.2 Trang chủ (Home)

- Xem tổng quan: số email, phân loại, deadline gần nhất.
- Nút **Đồng bộ inbox** để tải email mới từ Gmail.

### 8.3 Inbox

1. Chọn khoảng thời gian (hôm nay / 7 ngày / 30 ngày).
2. Bấm **Tải email** (hoặc đồng bộ từ Home).
3. Email được gắn nhãn AI: **Urgent**, **Info**, **Spam**.
4. Bấm một email để xem chi tiết.

### 8.4 Compose (Soạn thư)

- Soạn mail giống Gmail: To, Subject, nội dung.
- Chọn **mẫu thư VKU** (đơn xin nghỉ, báo cáo, …) để điền sẵn khung.
- **Gửi** khi đã điền đủ người nhận.

Chatbot cũng có thể tạo nháp và mở thẳng tab Compose.

### 8.5 Calendar (Lịch)

1. Lần đầu: bấm **Kết nối Google Calendar** → đăng nhập Google và cấp quyền.
2. **Đồng bộ** để tải sự kiện từ Google.
3. **Thêm sự kiện** — điền tiêu đề, thời gian, ghi chú.
4. **Click ô giờ** trên timeline để mở form với giờ đã chọn sẵn.
5. Deadline từ email có thể hiển thị trên lịch (nếu đã đồng bộ inbox).

### 8.6 Chatbot (VKU Assistant)

Nút **robot** góc màn hình — widget chat nổi.

**Luồng cơ bản:**

1. Đăng nhập và **đồng bộ inbox** trước.
2. Mở chat, hỏi ví dụ:
   - *"Tuần này có mail gì?"*
   - *"Ai gửi mail về TOEIC?"*
   - *"Tóm tắt mail deadline thứ Sáu"*
3. Gợi ý nhanh trên widget: danh sách mail tuần, soạn thư, thêm lịch.

**Soạn mail qua chat:**

- Bấm *"Soạn mail cho giảng viên"* hoặc nhập yêu cầu.
- Chatbot tạo nháp → **Mở trong Compose** hoặc **Gửi ngay** (cần có email người nhận).

**Thêm lịch qua chat:**

- Hỏi deadline hoặc bấm *"Thêm deadline vào lịch"*.
- Xác nhận bản nháp sự kiện → **Thêm vào Calendar** (cần đã kết nối Google Calendar).

> Nội dung email **không lưu** trong database — chỉ metadata. Nội dung đầy đủ được lấy từ Gmail khi bạn hỏi.

### 8.7 Đổi ngôn ngữ & giao diện

- Nút **VI / EN** trên thanh điều hướng.
- Nút **sáng / tối** (day / night mode).

### 8.8 Đăng xuất

Nút đăng xuất trên thanh nav — xóa phiên local và database.

---

## 9. Chạy nhanh — tóm tắt lệnh

Cần **2 terminal**:

**Terminal 1 — Backend:**
```bash
cd BE
.venv\Scripts\Activate.ps1          # Windows
uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd FE
npm run dev
```

Truy cập: http://127.0.0.1:8001

---

## 10. Xử lý lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách xử lý |
| --- | --- | --- |
| `Cannot reach backend API` | Backend chưa chạy | Khởi động uvicorn port 8000 |
| Phân loại email lỗi / chậm | Model chưa tải xong | Đợi 1 phút sau khi start BE; kiểm tra `model/model.safetensors` |
| `model.safetensors` quá nhỏ | Thiếu Git LFS | `git lfs install` rồi `git lfs pull` |
| Google sign-in failed | Sai redirect URI hoặc chưa thêm test user | Kiểm tra mục 5; thêm email vào OAuth consent screen |
| Chat chỉ trả lời ngắn, không soạn mail | Thiếu OpenRouter key | Thêm `OPENROUTER_API_KEY` vào `.env` |
| OpenRouter không khả dụng | Model bị chặn region | Đổi `OPENROUTER_MODEL=deepseek/deepseek-chat` |
| Session expired | Backend restart | Đăng nhập lại |
| Lỗi database | Sai `DATABASE_URL` | Kiểm tra chuỗi Neon, có `+psycopg2` |

---

## 11. Kiểm thử (tùy chọn)

**Test chatbot tự động:**
```bash
cd BE
.venv\Scripts\python.exe -m pytest tests/test_chatbot_qa.py -q
```

**Đánh giá model PhoBERT:**
```bash
python evaluate_phobert.py
python docs/visualize_model_eval.py
```

Kết quả biểu đồ lưu tại `docs/figures/`.

---

## 12. File quan trọng — không commit lên Git

| File / thư mục | Lý do |
| --- | --- |
| `BE/.env` | Chứa secret (DB, OAuth, API key) |
| `BE/.venv/` | Môi trường Python local |
| `node_modules/` | Dependency npm |

Chỉ commit `BE/.env.example` và `FE/.env.example` làm mẫu.

---

## 13. Tài liệu tham khảo thêm

| File | Nội dung |
| --- | --- |
| `BE/README.md` | Chi tiết API backend |
| `FE/README.md` | Build production frontend |
| `docs/CHATBOT_QA.md` | Kịch bản test chatbot |
| `docs/PYTHON_APPLIED_IN_PROJECT.md` | Ánh xạ môn Python vào code |
| `docs/MODEL_EVAL.md` | Đánh giá model PhoBERT |

---

*Nếu gặp lỗi không có trong bảng trên, mở issue trên GitHub hoặc liên hệ người gửi repo kèm log terminal + ảnh màn hình.*
