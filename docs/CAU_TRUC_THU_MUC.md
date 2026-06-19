# Cấu trúc thư mục dự án VKU Student Assistant

> **Mục đích:** Giải thích từng thư mục / file chính — **làm gì**, **nhiệm vụ**, **chứa những gì**.  
> **Repo:** `vku-auto-email` — hệ thống quản lý email học vụ (Backend Python + Frontend Vue).

---

## 1. Tổng quan cây thư mục (mức gốc)

```
vku-auto-email/
├── BE/                    # Backend Python (FastAPI) — cổng 8000
├── FE/                    # Frontend Vue 3 + Vite — cổng 8001
├── model/                 # Model PhoBERT đang dùng (inference)
├── model_backup_*/        # Bản sao lưu model (thử nghiệm / rollback)
├── data/                  # Dataset CSV gán nhãn (train/eval)
├── docs/                  # Tài liệu, script báo cáo, biểu đồ
├── scripts/               # Script tiện ích (ảnh intro, CSS…)
├── evaluate_phobert.py    # Script đánh giá model (CLI, gốc repo)
├── AGENTS.md              # Chỉ dẫn cho AI agent trong Cursor
└── .cursor/               # Rules & skills Cursor (không chạy runtime)
```

**Luồng runtime:** `FE` (giao diện) → gọi API `BE` → Gmail / Google / OpenRouter / Neon PostgreSQL.

---

## 2. `BE/` — Backend Python

### 2.1. Thư mục gốc `BE/`

| File / thư mục | Nhiệm vụ | Chứa gì |
|----------------|----------|---------|
| `src/` | Toàn bộ mã nguồn API | Python modules |
| `tests/` | Test tự động | `test_chatbot_qa.py` |
| `requirements.txt` | Khai báo thư viện | fastapi, torch, transformers, sqlalchemy… |
| `.env` | Cấu hình mật (không commit) | `DATABASE_URL`, `OPENROUTER_API_KEY`, OAuth… |
| `.venv/` | Môi trường ảo Python | Packages đã cài |
| `README.md` | Hướng dẫn chạy backend | Neon DB, uvicorn |

**Chạy:** `cd BE` → `uvicorn src.main:app --reload --host 127.0.0.1 --port 8000`

---

### 2.2. `BE/src/main.py` — Điểm vào

| Nhiệm vụ |
|----------|
| Tạo app FastAPI (`create_app`) |
| Gắn CORS, đăng ký tất cả router dưới `/api` |
| `lifespan`: khởi tạo DB + **warmup PhoBERT** khi server bật |

---

### 2.3. `BE/src/config/`

| File | Nhiệm vụ |
|------|----------|
| `settings.py` | Class `Settings` — đọc biến môi trường từ `.env` (DB, OpenRouter, Google OAuth, CORS, tên app) |

---

### 2.4. `BE/src/routes/` — Lớp API (HTTP endpoints)

Mỗi file định nghĩa router FastAPI; **chỉ nhận request, validate, gọi service**.

| File | Prefix API | Chức năng hệ thống |
|------|------------|-------------------|
| `health.py` | `GET /api/health` | Kiểm tra server sống |
| `auth.py` | `/api/auth/*` | Đăng nhập App Password / Google OAuth, logout, validate session |
| `emails.py` | `/api/emails/*` | Đồng bộ Inbox, tải body email từ Gmail |
| `chat.py` | `/api/chat/*` | Chatbot Q&A, danh sách email tuần, draft mail/lịch từ chat |
| `compose.py` | `/api/compose/*` | Xem trước & gửi email |
| `calendar.py` | `/api/calendar/*` | Kết nối Google Calendar, sync, CRUD sự kiện |
| `profile.py` | `/api/profile/*` | Load/save hồ sơ sinh viên (MSSV, lớp, GV…) |
| `templates.py` | `GET /api/templates` | Danh sách mẫu thư VKU |
| `model.py` | `/api/model/*` | Phục vụ ảnh biểu đồ đánh giá PhoBERT trên Dashboard |

---

### 2.5. `BE/src/schemas/` — Hợp đồng dữ liệu API (Pydantic)

| File | Nhiệm vụ |
|------|----------|
| `auth.py` | Request/response đăng nhập, OAuth |
| `email.py` | Cấu trúc 1 email inbox, fetch body |
| `chat.py` | Tin nhắn chat, email pickable, draft compose/calendar |
| `compose.py` | Soạn/gửi mail |
| `calendar.py` | Sự kiện lịch, sync |
| `profile.py` | Hồ sơ sinh viên |
| `template.py` | Mẫu email |
| `model.py` | Metadata biểu đồ eval |
| `health.py` | Health check |

**Vai trò:** Validate input/output JSON, tài liệu Swagger tự động tại `/docs`.

---

### 2.6. `BE/src/services/` — Logic nghiệp vụ

| File | Nhiệm vụ | Liên quan chức năng UI |
|------|----------|------------------------|
| `email_service.py` | IMAP/SMTP Gmail, parse mail, extract deadline/tiền, gọi PhoBERT | **Inbox**, **Compose** |
| `classification_service.py` | Load PhoBERT, `predict_labels_batch`, softmax/argmax | **Inbox** (nhãn Urgent/Info/Spam) |
| `chat_service.py` | Intent (hôm nay/tuần/khẩn), chọn email, Q&A, lịch sử chat | **Chatbot** |
| `chat_compose_service.py` | Nhận diện "viết mail", draft bằng OpenRouter | **Chatbot → Compose** |
| `chat_calendar_service.py` | Nhận diện "ghi lịch", draft sự kiện AI | **Chatbot → Calendar** |
| `openrouter_service.py` | Gọi LLM qua OpenRouter API | Chat, soạn mail AI |
| `calendar_service.py` | Google Calendar API, đẩy deadline từ email | **Calendar** |
| `account_service.py` | Login/logout, tạo session | **Login** |
| `google_oauth_service.py` | OAuth Gmail & Calendar | Login Google, Calendar |
| `oauth_callback_handler.py` | Xử lý callback OAuth | Redirect sau đăng nhập Google |
| `profile_service.py` | CRUD hồ sơ sinh viên theo email | **Profile** (sidebar) |
| `template_service.py` | Đọc mẫu thư VKU | **Compose** |
| `session_store.py` | Cache session trong memory + persist DB | Toàn app sau login |
| `model_eval_service.py` | Liệt kê/regenerate ảnh Matplotlib | **Dashboard** biểu đồ |

---

### 2.7. `BE/src/repositories/` — Truy cập database

| File | Nhiệm vụ | Bảng DB |
|------|----------|---------|
| `session_repository.py` | CRUD phiên, cache metadata email | `user_sessions`, `email_metadata` |
| `profile_repository.py` | CRUD hồ sơ theo email | `student_profiles` |

**Pattern:** Service gọi Repository — không viết SQL trực tiếp trong route.

---

### 2.8. `BE/src/db/` — ORM SQLAlchemy

| File | Nhiệm vụ |
|------|----------|
| `base.py` | Engine Neon PostgreSQL, `SessionLocal`, `init_db()` |
| `models.py` | `UserSession`, `EmailMetadata`, `StudentProfile` |
| `__init__.py` | Export Base, engine |

**Lưu ý:** Lưu **metadata** email (subject, sender, label, deadline…), **không** lưu body thư.

---

### 2.9. `BE/src/utils/` — Hàm tiện ích

| File | Nhiệm vụ |
|------|----------|
| `text_utils.py` | `clean_html`, parse sender, extract deadline/học phí từ text |
| `date_utils.py` | Parse ngày `dd/mm/yyyy`, timezone VN |
| `crypto.py` | Mã hóa App Password / token trong session (Fernet) |

---

### 2.10. `BE/tests/`

| File | Nhiệm vụ |
|------|----------|
| `test_chatbot_qa.py` | Test intent chatbot, API smoke, metadata fallback |

**Chạy:** `python -m pytest BE/tests/test_chatbot_qa.py`

---

## 3. `FE/` — Frontend Vue 3

### 3.1. Thư mục gốc `FE/`

| File / thư mục | Nhiệm vụ |
|----------------|----------|
| `index.html` | Shell HTML, mount `#app` |
| `vite.config.js` | Dev server cổng **8001**, alias `@` → `resources/js` |
| `package.json` | Dependencies: Vue 3, Vite |
| `.env` / `.env.example` | `VITE_API_BASE_URL` → trỏ backend |
| `public/` | Ảnh tĩnh (`/images/...` — logo, nền dashboard, intro) |
| `resources/` | JS, CSS, Vue components |
| `node_modules/` | Packages npm |

**Chạy:** `cd FE` → `npm run dev` → http://127.0.0.1:8001

---

### 3.2. `FE/resources/js/` — Logic giao diện

| File / thư mục | Nhiệm vụ |
|----------------|----------|
| `app.js` | Khởi tạo Vue app |
| `bootstrap.js` | Bootstrap (nếu dùng) |
| `App.vue` | Layout chính: sidebar, routing tab, theme sáng/tối, nhúng chat |

#### `pages/` — Màn hình

| File | Tab / màn | Chức năng |
|------|-----------|-----------|
| `SystemIntroPage.vue` | Trang giới thiệu (guest) | Landing NCKH, pipeline AI, bảo mật |
| `LoginPage.vue` | Đăng nhập | App Password + Google |
| `DashboardPage.vue` | Home | Tóm tắt inbox, lịch hôm nay, biểu đồ PhoBERT |
| `InboxPage.vue` | Inbox | Bọc `InboxPanel` |
| `ComposePage.vue` | Soạn thư | Mẫu VKU, gửi mail |
| `CalendarPage.vue` | Lịch | Ngày/tuần/tháng, Google sync |
| `ProfilePage.vue` | Hồ sơ (sidebar foot) | MSSV, lớp, email GV cho soạn mail AI |

#### `components/` — UI tái sử dụng

| File | Nhiệm vụ |
|------|----------|
| `InboxPanel.vue` | Danh sách email, lọc Urgent/Info/Spam, xem body |
| `FloatingChatWidget.vue` | Chatbot nổi, gợi ý câu hỏi, chọn email |
| `ComposePanel.vue` | Form soạn mail kiểu Gmail |
| `LoginCard.vue` | Form đăng nhập |
| `SenderAvatar.vue` | Avatar Gravatar người gửi |
| `AppAlertModal.vue` | Modal thông báo lỗi/thành công |

#### `composables/` — State & logic Vue

| File | Nhiệm vụ |
|------|----------|
| `useAssistant.js` | **Trung tâm app:** auth, inbox, chat, compose, calendar, profile, gọi API |
| `useI18n.js` | Vi/En |
| `useCalendar.js` | Logic lịch (nếu tách riêng) |

#### `services/` — Gọi API backend

| File | Nhiệm vụ |
|------|----------|
| `apiClient.js` | Base URL, axios/fetch config |
| `assistantService.js` | Wrapper API: login, inbox, chat, model figures… |
| `calendarService.js` | API calendar |

#### `i18n/`

| File | Nhiệm vụ |
|------|----------|
| `messages.js` | Chuỗi tiếng Việt / English toàn app |

#### `utils/`

| File | Nhiệm vụ |
|------|----------|
| `calendarEvents.js` | Format timeline, truncate text sự kiện |

#### `templates/feature/` — Mẫu scaffold (mở rộng sau)

| File | Nhiệm vụ |
|------|----------|
| `FeaturePage.vue`, `useFeature.js`… | Template thêm tính năng mới |

---

### 3.3. `FE/resources/css/` — Style

| File | Gắn với |
|------|---------|
| `app.css` | Global |
| `dashboard-shell.css` | Layout dashboard, sidebar |
| `dashboard-panels.css` | Panel inbox/dashboard |
| `login-page.css` | Màn login |
| `intro-page.css` | Trang giới thiệu |
| `floating-chat.css` | Widget chat |
| `compose-gmail.css` | Soạn thư |
| `profile-page.css` | Hồ sơ |
| `app-alert.css` | Modal alert |

---

## 4. `model/` — Model AI production

| Nội dung | Nhiệm vụ |
|----------|----------|
| `config.json`, `tokenizer_config.json`, `vocab.txt`, `bpe.codes`… | Cấu hình PhoBERT + tokenizer |
| `model.safetensors` | Trọng số model (~500MB, **Git LFS**) |

**Ai đọc:** `classification_service.py` lúc startup và mỗi lần phân loại inbox.

**Nhãn output:** `Urgent` | `Info` | `Spam`

---

## 5. `model_backup_*` — Sao lưu model

| Thư mục | Mục đích |
|---------|----------|
| `model_backup_20260618/` | Backup sau thử nghiệm |
| `model_backup_20260618_v2/` | Biến thể backup |
| `model_backup_before_restore_1000/` | Trước khi restore dataset 1000 |

**Không dùng runtime** trừ khi đổi đường dẫn trong code. Giữ để so sánh / rollback.

---

## 6. `data/` — Dataset

| File | Nhiệm vụ |
|------|----------|
| `data_synthetic_1000.csv` | 1000 mẫu synthetic (train/eval sớm) |
| `data_synthetic_3000.csv` | 3000 mẫu |
| `data_synthetic_4000.csv` | **Dataset chính** đánh giá hiện tại |

**Cột điển hình:** Subject, Body, Label (Urgent/Info/Spam), bản cleaned.

**Ai dùng:** `evaluate_phobert.py`, `docs/visualize_model_eval.py`

---

## 7. `docs/` — Tài liệu & script báo cáo

### 7.1. Tài liệu Markdown (đọc)

| File | Nội dung |
|------|----------|
| `HUONG_DAN_CAI_DAT.md` | Cài đặt từ clone → chạy BE/FE |
| `PYTHON_APPLIED_IN_PROJECT.md` | Map buổi học Python → file/dòng code |
| `KICH_BAN_GIOI_THIEU_PYTHON.md` | Lời thoại khi thầy hỏi Python |
| `CAU_TRUC_THU_MUC.md` | **File này** — cấu trúc thư mục |
| `MODEL_EVAL.md` | Kết quả accuracy/F1 PhoBERT |
| `CHATBOT_QA.md` | Kịch bản test chatbot |
| `CHATBOT_QA_RESULTS.md` | Kết quả test |
| `CHATBOT_SMOKE_LIVE.md` | Smoke test live |
| `PROJECT_PLAN.md` | Kế hoạch dự án |
| `FE_STANDARD_GUIDE.md` | Chuẩn code FE |
| `FE_CODE_REVIEW_CHECKLIST.md` | Checklist review FE |

### 7.2. Script Python trong `docs/`

| File | Nhiệm vụ |
|------|----------|
| `visualize_model_eval.py` | Vẽ `figures/*.png` (Matplotlib) |
| `run_chatbot_qa.py` | Chạy pytest chatbot |
| `run_chatbot_smoke_live.py` | Test live API chat |
| `generate_chatbot_qa_xlsx.py` | Xuất Excel testcase chatbot |
| `generate_system_qa_xlsx.py` | Xuất Excel QA hệ thống |

### 7.3. `docs/figures/` (output)

Ảnh PNG: phân bố nhãn, confusion matrix — hiển thị trên **Dashboard** qua API `/api/model/figures/...`.

---

## 8. Script gốc repo

| File | Nhiệm vụ |
|------|----------|
| `evaluate_phobert.py` | CLI đánh giá model trên CSV → in metrics + ghi `MODEL_EVAL.md` |

---

## 9. `scripts/` — Tiện ích phụ (không chạy app)

| File | Nhiệm vụ |
|------|----------|
| `extract_intro_images.py` | Tách ảnh cho trang intro |
| `remove_hero_bg.py`, `remove_checkerboard_bg.py` | Xử lý nền ảnh |
| `build_intro_css.py` | Build CSS intro |
| `process_wave_layer.py` | Xử lý layer sóng SVG intro |
| `dump_intro_sections.py` | Dump nội dung section intro |

---

## 10. `.cursor/` & `AGENTS.md`

| Thành phần | Nhiệm vụ |
|------------|----------|
| `AGENTS.md` | Index skill cho AI coding assistant |
| `.cursor/rules/` | Rule bắt buộc đọc skill trước khi code |
| `.cursor/skills/` | Hướng dẫn review, Laravel, Python best practices… |

**Không ảnh hưởng** khi user chạy ứng dụng — chỉ hỗ trợ phát triển trong Cursor.

---

## 11. Luồng file khi user dùng app

### Đăng nhập → Đồng bộ Inbox

```
LoginPage.vue
  → useAssistant.js → assistantService.js
  → BE/routes/auth.py → account_service.py
  → session_repository.py → db/models.py (Neon)

InboxPanel.vue → POST /api/emails/fetch
  → email_service.py → classification_service.py (PyTorch)
  → session_repository.py (lưu metadata)
```

### Hỏi chatbot

```
FloatingChatWidget.vue → POST /api/chat
  → chat_service.py (+ openrouter_service.py nếu cần LLM)
```

### Xem biểu đồ Dashboard

```
DashboardPage.vue → GET /api/model/eval-figures
  → model_eval_service.py → docs/figures/*.png
```

---

## 12. Bảng tra nhanh: *"Tôi cần sửa X thì mở đâu?"*

| Muốn sửa | Mở |
|----------|-----|
| API endpoint mới | `BE/src/routes/` + `schemas/` + `services/` |
| Nhãn PhoBERT / confidence | `BE/src/services/classification_service.py` |
| Logic sync Gmail | `BE/src/services/email_service.py` |
| Chatbot trả lời / intent | `BE/src/services/chat_service.py` |
| Giao diện Inbox | `FE/resources/js/components/InboxPanel.vue` |
| State toàn app | `FE/resources/js/composables/useAssistant.js` |
| Chuỗi tiếng Việt | `FE/resources/js/i18n/messages.js` |
| Cấu hình DB/API key | `BE/.env` |
| Dataset train/eval | `data/*.csv` |
| Báo cáo độ chính xác model | `evaluate_phobert.py`, `docs/MODEL_EVAL.md` |

---

*Tài liệu liên quan:* [`HUONG_DAN_CAI_DAT.md`](./HUONG_DAN_CAI_DAT.md) · [`PYTHON_APPLIED_IN_PROJECT.md`](./PYTHON_APPLIED_IN_PROJECT.md) · [`KICH_BAN_GIOI_THIEU_PYTHON.md`](./KICH_BAN_GIOI_THIEU_PYTHON.md)
