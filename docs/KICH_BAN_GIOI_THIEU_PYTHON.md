# Kịch bản giới thiệu Python — khi thầy hỏi *"Em dùng Python ở đâu, làm gì?"*

> **Đề tài:** VKU Student Assistant (quản lý email học vụ bằng AI)  
> **Vai trò file này:** Lời thoại + thứ tự demo — đọc trước khi báo cáo / phản biện.  
> **Tra cứu chi tiết file/dòng:** [`PYTHON_APPLIED_IN_PROJECT.md`](./PYTHON_APPLIED_IN_PROJECT.md)

---

## 1. Câu mở đầu (~30 giây)

> *"Thưa thầy, em dùng **Python làm toàn bộ backend** của hệ thống — chạy API FastAPI cổng 8000, kết nối Gmail, phân loại email bằng PhoBERT (PyTorch), chatbot, lịch và database PostgreSQL. Ngoài ra em có **script Python offline** để đánh giá model bằng Pandas, scikit-learn và vẽ biểu đồ Matplotlib cho báo cáo NCKH. Frontend là Vue.js; **phần xử lý logic và AI là Python**."*

**Nếu thầy hỏi ngay:** *"Python nằm ở đâu trong máy?"*

> *"Trong thư mục `BE/` — khoảng 40 file `.py` dưới `BE/src/`. Em chạy bằng `uvicorn src.main:app`. Các script đánh giá ở `evaluate_phobert.py` và `docs/visualize_model_eval.py`."*

---

## 2. Sơ đồ một câu (nhớ thuộc)

```
Gmail  →  Python (email_service)  →  Python (PhoBERT/PyTorch)  →  Neon DB
                ↓
         Python (chat_service + OpenRouter)  →  trả lời sinh viên
```

**Python không làm:** giao diện web (Vue), build frontend (Vite/Node).

---

## 3. Kịch bản theo chức năng — *"Dùng làm gì?"*

### 3.1. Chạy server & API (Buổi 1 — Intro Python)

**Thầy hỏi:** *"Python đóng vai trò gì trong hệ thống?"*

**Em trả lời:**

> *"Python là **ngôn ngữ backend**. File `BE/src/main.py` tạo ứng dụng FastAPI, đăng ký các API: đăng nhập, đồng bộ inbox, chat, soạn mail, lịch. Khi server bật, Python còn khởi tạo database và **nạp sẵn model PhoBERT** để lần đồng bộ email đầu không bị chậm."*

| Việc làm | File | Mở dòng |
|----------|------|---------|
| Entry point API | `BE/src/main.py` | 27–49 (`create_app`) |
| Khởi động DB + AI | `BE/src/main.py` | 21–26 (`lifespan`, `warmup_model`) |
| Khai báo thư viện | `BE/requirements.txt` | toàn file |

**Demo nhanh (nếu được):** mở Swagger `http://127.0.0.1:8000/docs` — *"Đây là các endpoint do Python FastAPI sinh ra."*

---

### 3.2. Đồng bộ & phân loại email Inbox (Buổi 2 + 4 + 5)

**Thầy hỏi:** *"Python xử lý email thế nào?"*

**Em trả lời:**

> *"Khi sinh viên bấm Đồng bộ hộp thư, Python dùng thư viện chuẩn **`imaplib`** kết nối Gmail, parse subject/body, làm sạch HTML. Sau đó gọi **`predict_labels_batch`** — model PhoBERT chạy trên **PyTorch** — gán nhãn **Urgent / Info / Spam** và % tin cậy. Metadata lưu vào PostgreSQL (Neon); **nội dung thư đầy đủ không lưu DB**, chỉ tải khi cần."*

| Bước | File | Mở dòng |
|------|------|---------|
| IMAP + parse Gmail | `BE/src/services/email_service.py` | ~402–410 |
| Gọi PhoBERT batch | `BE/src/services/classification_service.py` | 117–167 |
| Load model lúc startup | `BE/src/services/classification_service.py` | 107–111 |
| Làm sạch HTML | `BE/src/utils/text_utils.py` | `clean_html` |

**Câu nhấn mạnh PyTorch (Buổi 5):**

> *"Ở `classification_service.py` dòng 151–153: em tokenize batch email thành tensor (`return_tensors='pt'`), chạy `softmax` + `argmax` để ra nhãn và confidence. Đây là chỗ **Python + PyTorch** chạy thật mỗi lần sync inbox."*

---

### 3.3. Chatbot hỏi đáp (Buổi 2 — regex, hàm)

**Thầy hỏi:** *"Chatbot có dùng Python không?"*

**Em trả lời:**

> *"Có. Python nhận diện **ý định** câu hỏi bằng **regex và hàm** — ví dụ 'hôm nay có thông báo gì' trả danh sách, 'viết mail xin nghỉ' chuyển sang soạn thư, 'ghi vào lịch' chuyển calendar. Phần trả lời tự nhiên gọi **OpenRouter API** (HTTP từ Python), nhưng **routing và chọn email liên quan** là code Python thuần."*

| Việc | File | Ví dụ hàm |
|------|------|-----------|
| Hỏi đáp / danh sách email | `BE/src/services/chat_service.py` | `build_today_brief_reply`, `answer_question` |
| Nhận diện soạn mail | `BE/src/services/chat_compose_service.py` | `is_compose_intent` |
| Nhận diện ghi lịch | `BE/src/services/chat_calendar_service.py` | `is_calendar_intent` |
| Parse deadline | `BE/src/utils/date_utils.py` | `parse_deadline_to_date` |

**Lưu ý nếu thầy hỏi RAG/ChromaDB:** *"Em **không** dùng vector DB; chatbot chọn email từ metadata đã sync và tải body Gmail theo yêu cầu."*

---

### 3.4. Soạn mail & Google Calendar (Buổi 2 + 4 — thư viện)

**Em trả lời ngắn:**

> *"Soạn/gửi mail: Python `smtplib` + `email` trong `email_service.py`. Calendar: Python gọi **Google Calendar API** (`googleapiclient`) trong `calendar_service.py`. OAuth Google cũng xử lý bằng Python."*

---

### 3.5. Database & OOP (Buổi 3 + 9)

**Thầy hỏi:** *"Em có áp dụng OOP không?"*

**Em trả lời:**

> *"Có. Em dùng **class Pydantic** validate request API (`schemas/chat.py`), **class SQLAlchemy** map bảng PostgreSQL (`db/models.py`: `UserSession`, `EmailMetadata`, `StudentProfile`), và tách **Route → Service → Repository** để code dễ bảo trì."*

| Lớp | File ví dụ |
|-----|------------|
| Schema (Pydantic) | `BE/src/schemas/chat.py` |
| Model ORM | `BE/src/db/models.py` |
| Repository | `BE/src/repositories/session_repository.py` |
| Service | `BE/src/services/*.py` |
| Route | `BE/src/routes/*.py` |

---

### 3.6. Đánh giá model & báo cáo (Buổi 6 + 7 — offline)

**Thầy hỏi:** *"Pandas, Matplotlib em dùng ở đâu?"*

**Em trả lời:**

> *"Phần này **không chạy khi sinh viên dùng web hàng ngày**, mà dùng khi em **báo cáo NCKH**: đọc CSV bằng **Pandas**, chia train/test bằng **scikit-learn**, inference bằng **PyTorch**, xuất accuracy/F1 ra `docs/MODEL_EVAL.md`, vẽ biểu đồ bằng **Matplotlib**. Dashboard có nút 'Tạo lại biểu đồ' — backend Python gọi script `visualize_model_eval.py`."*

| Script | Thư viện Python | Output |
|--------|-----------------|--------|
| `evaluate_phobert.py` | pandas, torch, sklearn | `docs/MODEL_EVAL.md` |
| `docs/visualize_model_eval.py` | pandas, torch, matplotlib, sklearn | `docs/figures/*.png` |

**Phân biệt NumPy:** *"Em **không** `import numpy` trực tiếp; NumPy nằm **bên dưới** sklearn và Matplotlib. Runtime phân loại email dùng **PyTorch tensor**, khái niệm tương tự mảng số Buổi 5."*

---

## 4. Bảng trả lời nhanh — map buổi học → chỗ dùng

| Buổi | Khái niệm | Em dùng ở đâu | Chức năng hệ thống |
|------|-----------|---------------|-------------------|
| 1 | Intro, script, server | `main.py`, `requirements.txt` | Chạy API |
| 2 | Hàm, regex, vòng lặp | `chat_service.py`, `date_utils.py`, `email_service.py` | Chat, deadline, Gmail |
| 3 | OOP, class | `schemas/`, `db/models.py` | API validate, DB |
| 4 | Thư viện | `imaplib`, `transformers`, `googleapiclient` | Mail, AI, Calendar |
| 5 | Tensor / xác suất | `classification_service.py` (**PyTorch**) | Phân loại Inbox |
| 6 | Pandas | `evaluate_phobert.py` | Đánh giá model |
| 7 | Matplotlib | `visualize_model_eval.py` | Biểu đồ báo cáo |
| 9 | Tách lớp | `routes/` → `services/` → `repositories/` | Kiến trúc backend |

---

## 5. Câu hỏi khó — gợi ý trả lời

### *"Em có dùng NumPy không?"*

> *"Trong code em **không import NumPy trực tiếp**. Phân loại email runtime dùng **PyTorch** (`softmax`, `argmax` trên tensor). Khi đánh giá model offline, **sklearn** và **Matplotlib** dùng NumPy bên trong (ví dụ confusion matrix)."*

### *"PyTorch dùng ở đâu?"*

> *"Ba chỗ: (1) **`classification_service.py`** — mỗi lần sync Inbox; (2) **`evaluate_phobert.py`** — script đánh giá; (3) **`visualize_model_eval.py`** — vẽ confusion matrix. Chatbot **không** dùng PyTorch."*

### *"Python có train model trên server không?"*

> *"Server chỉ **inference** (suy luận) model đã train sẵn trong thư mục `model/`. Train/fine-tune và đánh giá em chạy script riêng `evaluate_phobert.py` trên dataset CSV."*

### *"Sao không dùng PHP/Java?"*

> *"Python có hệ sinh thái AI mạnh (`torch`, `transformers`) và viết API nhanh với FastAPI, phù hợp đề tài NLP + tích hợp Gmail/Google API."*

---

## 6. Kịch bản demo 3 phút (nếu thầy cho mở máy)

| Phút | Làm gì | Nói gì |
|------|--------|--------|
| 0:00 | Mở `BE/src/main.py` dòng 21–26 | *"Python khởi động server và load PhoBERT."* |
| 0:40 | Mở `classification_service.py` dòng 147–165 | *"Đây là softmax/argmax — PhoBERT gán nhãn email."* |
| 1:20 | Mở `email_service.py` dòng 402–410 | *"Sync inbox gọi `predict_labels_batch`."* |
| 1:50 | Mở app → Đồng bộ Inbox → chỉ nhãn Urgent/Info/Spam | *"Kết quả Python vừa chạy."* |
| 2:20 | Mở `chat_service.py` — hàm intent / today brief | *"Chatbot routing bằng Python regex, không cần LLM."* |
| 2:50 | (Tuỳ chọn) Mở `docs/figures/` hoặc Dashboard biểu đồ | *"Pandas + Matplotlib cho báo cáo model."* |

**Lệnh chuẩn bị trước:**

```powershell
cd BE
.\.venv\Scripts\activate
uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend (terminal khác): `cd FE` → `npm run dev` (cổng 8001).

---

## 7. Kết thúc (~15 giây)

> *"Tóm lại, Python trong đề tài em gồm **hai lớp**: (1) **Backend runtime** — FastAPI, Gmail, PhoBERT/PyTorch, chatbot, DB; (2) **Script nghiên cứu** — Pandas/sklearn/Matplotlib đánh giá và minh chứng độ chính xác model. Chi tiết từng file và số dòng em đã ghi trong `docs/PYTHON_APPLIED_IN_PROJECT.md` ạ."*

---

## 8. Checklist trước khi gặp thầy

- [ ] Backend chạy được (`uvicorn`, port 8000)
- [ ] Đã đồng bộ Inbox ít nhất một lần (có email + nhãn PhoBERT)
- [ ] Biết mở 3 file: `main.py`, `classification_service.py`, `email_service.py`
- [ ] Có sẵn `docs/MODEL_EVAL.md` hoặc ảnh `docs/figures/`
- [ ] Nhớ: **Chatbot = Python routing + OpenRouter**, không phải ChromaDB/RAG vector
- [ ] Nhớ: **Database = Neon PostgreSQL**, không phải SQLite/ChromaDB

---

*Tài liệu liên quan:* [`PYTHON_APPLIED_IN_PROJECT.md`](./PYTHON_APPLIED_IN_PROJECT.md) · [`HUONG_DAN_CAI_DAT.md`](./HUONG_DAN_CAI_DAT.md) · [`MODEL_EVAL.md`](./MODEL_EVAL.md)
