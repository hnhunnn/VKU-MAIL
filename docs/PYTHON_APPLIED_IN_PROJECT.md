# Áp dụng Python đã học — chỉ rõ **file và dòng code**

> Đề tài: **VKU Auto Email** (`d:\NCKH_DATA\vku-auto-email`)  
> Mục đích: Trả lời yêu cầu thầy *"chỉ từng chỗ áp dụng code ở đâu"*.

**Cách đọc:** Mỗi dòng bảng = **1 chỗ code thật** trong repo. Mở file → nhảy tới dòng (Ctrl+G trong VS Code/Cursor).

---

## Bảng tra cứu theo buổi học

| Buổi | Chương | Khái niệm đã học | File | Dòng | Đoạn code / hàm | Việc làm trong đề tài |
|------|--------|-------------------|------|------|-----------------|------------------------|
| 1 | Intro Python | Cấu trúc project, entry point | `BE/src/main.py` | 27–49 | `create_app()` | Khởi tạo FastAPI, gắn router API |
| 1 | Intro Python | Chạy server / lifespan | `BE/src/main.py` | 19–24 | `lifespan()` | Khởi động DB + load PhoBERT |
| 1 | Intro Python | Dependency | `BE/requirements.txt` | 1–14 | toàn file | Khai báo thư viện Python |
| 1 | Intro Python | Script độc lập | `evaluate_phobert.py` | 235–311 | `main()` | Chạy đánh giá mô hình |
| 1 | Intro Python | Script độc lập | `docs/visualize_model_eval.py` | 113–147 | `main()` | Vẽ biểu đồ báo cáo |
| 1 | Intro Python | Script test | `docs/run_chatbot_qa.py` | — | toàn file | Chạy pytest chatbot |
| 2 | Basic Python | Biến, dict | `BE/src/services/classification_service.py` | 19 | `_label_map` | Map số → nhãn Urgent/Info/Spam |
| 2 | Basic Python | Hàm + type hint | `BE/src/utils/date_utils.py` | 14–40 | `parse_deadline_to_date()` | Parse `18/07/2026` từ email |
| 2 | Basic Python | Regex | `BE/src/utils/date_utils.py` | 11 | `_DATE_PATTERN` | Pattern ngày dd/mm/yyyy |
| 2 | Basic Python | Regex + if | `BE/src/services/chat_calendar_service.py` | 14–37 | `is_calendar_intent()` | Nhận diện "ghi vào lịch" |
| 2 | Basic Python | Regex + if | `BE/src/services/chat_compose_service.py` | 12–32 | `is_compose_intent()` | Nhận diện "viết mail" |
| 2 | Basic Python | if / elif | `BE/src/services/chat_service.py` | 218–248 | `_focused_metadata_answer()` | Trả lời "ai là người gửi" |
| 2 | Basic Python | List comprehension | `BE/src/services/chat_service.py` | 109–131 | `_pick_relevant_emails()` | Chọn email liên quan câu hỏi |
| 2 | Basic Python | for + if + continue | `BE/src/services/calendar_service.py` | 111–138 | `push_email_deadlines()` | Đẩy deadline email lên Calendar |
| 2 | Basic Python | Chuỗi, list | `BE/src/utils/text_utils.py` | 40–53 | `clean_html()` | Làm sạch HTML body email |
| 2 | Basic Python | assert / test | `BE/tests/test_chatbot_qa.py` | 43–65 | `test_*_intent_classification` | Test regex intent chatbot |
| 3 | OOP | class kế thừa BaseModel | `BE/src/schemas/chat.py` | 6–9 | `class ChatRequest` | Validate body API chat |
| 3 | OOP | class kế thừa BaseModel | `BE/src/schemas/email.py` | 12–24 | `class EmailInfo` | Schema 1 email inbox |
| 3 | OOP | class + method | `BE/src/config/settings.py` | 9–56 | `class Settings` | Đọc cấu hình `.env` |
| 3 | OOP | class ORM | `BE/src/db/models.py` | 13–36 | `class UserSession` | Bảng phiên đăng nhập |
| 3 | OOP | class ORM + relationship | `BE/src/db/models.py` | 39–73 | `class EmailMetadata` | Bảng metadata email |
| 3 | OOP | class ORM base | `BE/src/db/base.py` | 15 | `class Base` | Base SQLAlchemy |
| 4 | Library | import thư viện | `BE/src/services/classification_service.py` | 7–9 | `import torch`, `transformers` | Load PhoBERT |
| 4 | Library | import thư viện | `BE/src/services/email_service.py` | 1–27 | `imaplib`, `smtplib`, `email` | Kết nối Gmail |
| 4 | Library | import thư viện | `BE/src/services/calendar_service.py` | 4–8 | `googleapiclient` | Google Calendar API |
| 4 | Library | sklearn | `evaluate_phobert.py` | 11–17 | `train_test_split`, metrics | Chia train/test |
| 5 | NumPy/torch | tensor, softmax | `BE/src/services/classification_service.py` | 151–153 | `softmax`, `argmax` | Xác suất → nhãn email |
| 5 | NumPy/torch | vòng lặp batch | `BE/src/services/classification_service.py` | 159–165 | `for row, idx in enumerate` | Confidence từng email |
| 5 | NumPy/torch | batch inference | `evaluate_phobert.py` | 88–102 | `predict_batch()` | Dự đoán 16 mẫu/lần |
| 6 | Pandas | read_csv | `evaluate_phobert.py` | 106–112 | `load_dataset()` | Đọc `data_synthetic_1000.csv` |
| 6 | Pandas | map, dropna, apply | `evaluate_phobert.py` | 108–111 | `df["Label"].map(...)` | Lọc & chuẩn hóa nhãn |
| 6 | Pandas | value_counts | `evaluate_phobert.py` | 255–256 | `df["Label"].value_counts()` | In phân bố lớp |
| 6 | Pandas | train_test_split | `evaluate_phobert.py` | 267–275 | `train_test_split(...)` | Chia 80/20 stratified |
| 6 | Pandas | Dataset | `data/data_synthetic_1000.csv` | — | 1000 dòng | Dữ liệu train/eval PhoBERT |
| 7 | Matplotlib | bar chart | `docs/visualize_model_eval.py` | 72–90 | `plot_label_distribution()` | Biểu đồ phân bố nhãn |
| 7 | Matplotlib | heatmap imshow | `docs/visualize_model_eval.py` | 93–110 | `plot_confusion_matrix()` | Ma trận nhầm lẫn |
| 7 | Matplotlib | Output ảnh | `docs/figures/label_distribution.png` | — | file ảnh | Kết quả vẽ |
| 7 | Matplotlib | Output ảnh | `docs/figures/confusion_matrix.png` | — | file ảnh | Kết quả vẽ |
| 9 | OOP (tt) | Repository pattern | `BE/src/repositories/session_repository.py` | 79–100 | `create_session`, `get_session` | CRUD session DB |
| 9 | OOP (tt) | Service tách route | `BE/src/routes/chat.py` | 93+ | `calendar-draft` endpoint | Route gọi service |
| 9 | OOP (tt) | Service domain | `BE/src/services/chat_calendar_service.py` | 180–243 | `draft_calendar_event()` | Soạn sự kiện lịch AI |
| 10–11 | NumPy (tt) | Warmup model | `BE/src/services/classification_service.py` | 107–111 | `warmup_model()` | Load model lúc startup |
| 10–11 | NumPy (tt) | Gọi warmup | `BE/src/main.py` | 23 | `run_in_executor(..., warmup_model)` | Không block API lúc boot |
| 12–14 | Pandas+Matplotlib | Pipeline báo cáo | `evaluate_phobert.py` + `visualize_model_eval.py` | — | 2 script | CSV → metrics → ảnh |
| 12–14 | Pandas+Matplotlib | Báo cáo số | `docs/MODEL_EVAL.md` | 11–37 | Accuracy 78% | Kết quả đánh giá |

---

## Chi tiết từng buổi — mở file tới đúng dòng

### Buổi 1 — Introduce to Python

| # | Mở file | Dòng | Giải thích |
|---|---------|------|------------|
| 1 | `BE/src/main.py` | **27–49** | Hàm `create_app()` — điểm vào backend, đăng ký `/api/chat`, `/api/emails`, … |
| 2 | `BE/src/main.py` | **19–24** | `lifespan` — chạy khi server bật (init DB, warmup AI) |
| 3 | `BE/requirements.txt` | **1–14** | Danh sách package: `fastapi`, `torch`, `transformers`, … |
| 4 | `evaluate_phobert.py` | **314–315** | `if __name__ == "__main__"` — chạy script trực tiếp |
| 5 | `docs/visualize_model_eval.py` | **149–150** | Entry point vẽ biểu đồ |

---

### Buổi 2 — Basic Python

| # | Mở file | Dòng | Khái niệm | Giải thích |
|---|---------|------|-----------|------------|
| 1 | `BE/src/utils/date_utils.py` | **11** | Regex | `_DATE_PATTERN` bắt ngày trong chuỗi deadline |
| 2 | `BE/src/utils/date_utils.py` | **14–40** | Hàm, if/else, try | `parse_deadline_to_date()` — ví dụ input `"18/07/2026"` |
| 3 | `BE/src/services/chat_calendar_service.py` | **14–20** | Regex compile | Pattern nhận diện ghi lịch |
| 4 | `BE/src/services/chat_calendar_service.py` | **31–37** | Hàm + if | `is_calendar_intent("ghi deadline vào lịch")` → `True` |
| 5 | `BE/src/services/chat_compose_service.py` | **12–17** | Regex | Pattern soạn mail |
| 6 | `BE/src/services/chat_compose_service.py` | **32–38** | Hàm + if | `is_compose_intent()` — tách Q&A vs soạn mail |
| 7 | `BE/src/services/chat_service.py` | **218–248** | if/elif, list | `_focused_metadata_answer()` — "ai là người gửi" |
| 8 | `BE/src/services/calendar_service.py` | **111–138** | for, if, continue | Lặp email, bỏ qua deadline đã sync |
| 9 | `BE/tests/test_chatbot_qa.py` | **52–65** | pytest, assert | Test tự động regex intent |

**Ví dụ code (deadline):**

```11:40:BE/src/utils/date_utils.py
_DATE_PATTERN = re.compile(r"\b(\d{1,2})[\/\-](\d{1,2})(?:[\/\-](\d{2,4}))?\b")

def parse_deadline_to_date(text: str, reference: Optional[date] = None) -> Optional[date]:
    ...
```

---

### Buổi 3 — Object-Oriented Programming

| # | Mở file | Dòng | Khái niệm | Giải thích |
|---|---------|------|-----------|------------|
| 1 | `BE/src/schemas/chat.py` | **6–9** | class + kế thừa | `ChatRequest(BaseModel)` — validate API |
| 2 | `BE/src/config/settings.py` | **9–44** | class + method | `Settings` đọc `OPENROUTER_API_KEY` từ `.env` |
| 3 | `BE/src/db/models.py` | **13–36** | class ORM | `UserSession` — lưu token, OAuth |
| 4 | `BE/src/db/models.py` | **39–73** | class + relationship | `EmailMetadata` — 1 session nhiều email |

**Ví dụ code (OOP schema):**

```6:9:BE/src/schemas/chat.py
class ChatRequest(BaseModel):
    session_token: str = Field(min_length=1)
    message: str = Field(min_length=1, max_length=2000)
    focus_imap_id: Optional[str] = None
```

---

### Buổi 4 — Library + NumPy (giới thiệu)

| # | Mở file | Dòng | Thư viện | Giải thích |
|---|---------|------|----------|------------|
| 1 | `BE/src/services/classification_service.py` | **7–9** | torch, transformers | Import PhoBERT |
| 2 | `BE/src/services/classification_service.py` | **85–91** | transformers | `AutoTokenizer.from_pretrained`, load model |
| 3 | `BE/src/services/email_service.py` | **1–7** | imaplib, smtplib | Thư viện chuẩn — đọc/gửi mail |
| 4 | `evaluate_phobert.py` | **9–17** | pandas, sklearn | Import cho đánh giá |
| 5 | `evaluate_phobert.py` | **267–275** | sklearn | `train_test_split` stratify 80/20 |

---

### Buổi 5 — NumPy (tensor, xác suất)

| # | Mở file | Dòng | Khái niệm | Giải thích |
|---|---------|------|-----------|------------|
| 1 | `BE/src/services/classification_service.py` | **133–145** | Tensor | Tokenize batch → `return_tensors="pt"` |
| 2 | `BE/src/services/classification_service.py` | **151–153** | softmax, argmax | Vector 3 nhãn → nhãn cao nhất |
| 3 | `BE/src/services/classification_service.py` | **159–165** | Vòng lặp | Lấy `confidence` % từng email |
| 4 | `evaluate_phobert.py` | **100–102** | softmax, argmax | Cùng logic khi đánh giá offline |

**Ví dụ code (phân loại email):**

```151:165:BE/src/services/classification_service.py
    probs = torch.nn.functional.softmax(outputs.logits, dim=-1)
    indices = torch.argmax(probs, dim=-1)
    ...
        confidence = float(probs[row, idx].item() * 100)
```

---

### Buổi 6 — Pandas

| # | Mở file | Dòng | Hàm Pandas | Giải thích |
|---|---------|------|------------|------------|
| 1 | `data/data_synthetic_1000.csv` | **1–1000** | — | Dataset gán nhãn Urgent/Info/Spam |
| 2 | `evaluate_phobert.py` | **107** | `pd.read_csv()` | Đọc CSV |
| 3 | `evaluate_phobert.py` | **108–111** | `.map()`, `.dropna()`, `.apply()` | Chuẩn hóa cột Label, tạo cột text |
| 4 | `evaluate_phobert.py` | **255–256** | `.value_counts()` | In số lượng từng nhãn |
| 5 | `evaluate_phobert.py` | **292–309** | — | Ghi kết quả ra `docs/MODEL_EVAL.md` |
| 6 | `docs/visualize_model_eval.py` | **119–122** | `pd.read_csv()` | Đọc lại CSV để vẽ |

**Ví dụ code:**

```106:112:evaluate_phobert.py
def load_dataset(data_path: Path) -> pd.DataFrame:
    df = pd.read_csv(data_path)
    df["Label"] = df["Label"].map(normalize_label)
    df = df.dropna(subset=["Label"]).copy()
    df["text"] = df.apply(build_input_text, axis=1)
    df = df[df["text"].str.len() > 0]
    return df
```

---

### Buổi 7 — Matplotlib

| # | Mở file | Dòng | Hàm vẽ | Output |
|---|---------|------|--------|--------|
| 1 | `docs/visualize_model_eval.py` | **72–90** | `ax.bar()` | `docs/figures/label_distribution.png` |
| 2 | `docs/visualize_model_eval.py` | **93–110** | `ax.imshow()` | `docs/figures/confusion_matrix.png` |
| 3 | `docs/visualize_model_eval.py` | **88–89** | `fig.savefig()` | Lưu file PNG 150 dpi |

**Chạy:**

```bash
python docs/visualize_model_eval.py
```

---

### Buổi 8 — Thi giữa kỳ

Ôn Buổi 1–3. Code tham chiếu: `main.py` (Buổi 1), `date_utils.py` + `chat_service.py` (Buổi 2), `schemas/` + `db/models.py` (Buổi 3).

---

### Buổi 9 — OOP (tiếp) — tách lớp

| # | Mở file | Dòng | Pattern | Giải thích |
|---|---------|------|---------|------------|
| 1 | `BE/src/repositories/session_repository.py` | **79–88** | Repository | `create_session()` — ghi DB |
| 2 | `BE/src/repositories/session_repository.py` | **100–116** | Repository | `save_session()` — cập nhật |
| 3 | `BE/src/routes/chat.py` | **93–110** | Route → Service | API `/chat/calendar-draft` |
| 4 | `BE/src/services/chat_calendar_service.py` | **180–243** | Service class logic | `draft_calendar_event()` |
| 5 | `BE/src/services/oauth_callback_handler.py` | **26+** | Handler class/function | OAuth Google callback |

Luồng: **Route** (`routes/`) → **Service** (`services/`) → **Repository** (`repositories/`) → **Model** (`db/models.py`).

---

### Buổi 10–11 — NumPy (tiếp)

| # | Mở file | Dòng | Giải thích |
|---|---------|------|------------|
| 1 | `BE/src/services/classification_service.py` | **107–111** | `warmup_model()` preload PhoBERT |
| 2 | `BE/src/main.py` | **23** | Gọi warmup background khi server start |
| 3 | `evaluate_phobert.py` | **88–89** | Batch size = 16 khi predict |
| 4 | `BE/src/services/classification_service.py` | **183–185** | `predict_labels_batch()` — API inbox gọi hàm này |

---

### Buổi 12–14 — Pandas + Matplotlib (tiếp)

| # | Mở file | Dòng | Pipeline |
|---|---------|------|----------|
| 1 | `data/data_synthetic_1000.csv` | — | Nguồn dữ liệu |
| 2 | `evaluate_phobert.py` | 106–311 | Pandas + sklearn → metrics |
| 3 | `docs/MODEL_EVAL.md` | 11–37 | Báo cáo số (Accuracy 78%) |
| 4 | `docs/visualize_model_eval.py` | 72–147 | Matplotlib → PNG |
| 5 | `docs/figures/*.png` | — | Hình chèn slide/báo cáo |

---

## Luồng code end-to-end (chỉ đường dẫn)

```
Email Gmail
  → BE/src/services/email_service.py          (Buổi 2: IMAP, parse)
  → BE/src/utils/text_utils.py                (Buổi 2: clean_html)
  → BE/src/services/classification_service.py dòng 151–165 (Buổi 5: PhoBERT)
  → BE/src/db/models.py                       (Buổi 3: EmailMetadata)
  → BE/src/services/chat_service.py           (Buổi 2: Q&A)
  → BE/src/services/chat_calendar_service.py  (Buổi 2+9: ghi lịch)
  → BE/src/services/calendar_service.py       (Buổi 2: for deadline)

Đánh giá mô hình
  → data/data_synthetic_1000.csv              (Buổi 6: data)
  → evaluate_phobert.py                       (Buổi 6: Pandas)
  → docs/visualize_model_eval.py              (Buổi 7: Matplotlib)
  → docs/MODEL_EVAL.md + docs/figures/*.png   (Báo cáo)
```

---

## Lệnh demo cho thầy (mở đúng file sau khi chạy)

```bash
# Buổi 6 — Pandas
python evaluate_phobert.py
# → xem docs/MODEL_EVAL.md

# Buổi 7 — Matplotlib
python docs/visualize_model_eval.py
# → xem docs/figures/

# Buổi 2 — test hàm Python
BE\.venv\Scripts\python.exe -m pytest BE/tests/test_chatbot_qa.py -q

# Buổi 1 — chạy hệ thống
cd BE
uvicorn src.main:app --reload --port 8000
```

---

## Gợi ý 1 câu trả lời miệng cho thầy

*"Em map từng chương vào file cụ thể: regex và hàm ở `date_utils.py` dòng 11–40 và `chat_service.py` dòng 218–248; OOP ở `schemas/chat.py` và `db/models.py`; NumPy/torch softmax ở `classification_service.py` dòng 151–165; Pandas ở `evaluate_phobert.py` dòng 106–112; Matplotlib ở `visualize_model_eval.py` dòng 72–110. Tất cả có trong `docs/PYTHON_APPLIED_IN_PROJECT.md` kèm số dòng."*
