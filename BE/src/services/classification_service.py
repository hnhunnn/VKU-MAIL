from pathlib import Path

from typing import Dict, List, Tuple



import torch

from transformers import AutoModelForSequenceClassification, AutoTokenizer



_tokenizer = None

_model = None

_model_checked = False

_label_map: Dict[int, str] = {0: "Urgent", 1: "Info", 2: "Spam"}





def _project_root() -> Path:

    return Path(__file__).resolve().parents[3]





def _resolve_label_map(model) -> Dict[int, str]:

    id2label = getattr(model.config, "id2label", None) or {}

    if not id2label:

        return _label_map



    resolved: Dict[int, str] = {}

    for key, value in id2label.items():

        idx = int(key)

        if str(value).startswith("LABEL_"):

            resolved[idx] = _label_map.get(idx, "Info")

        else:

            resolved[idx] = str(value)

    return resolved or _label_map





def _load_model_once() -> None:

    global _tokenizer, _model, _model_checked, _label_map

    if _model_checked:

        return



    model_dir = _project_root() / "model"

    if not model_dir.exists():

        _model_checked = True

        return



    try:

        # GHI CHÚ: Nạp bộ tách từ (Tokenizer) và mô hình PhoBERT đã tinh chỉnh từ thư mục 'model/' local
        _tokenizer = AutoTokenizer.from_pretrained(str(model_dir))

        _model = AutoModelForSequenceClassification.from_pretrained(str(model_dir))

        _model.eval()

        _label_map = _resolve_label_map(_model)

    except Exception:

        _tokenizer = None

        _model = None

    finally:

        _model_checked = True





def warmup_model() -> None:

    """Load PhoBERT at startup so the first inbox fetch is faster."""

    _load_model_once()





def _decode_batch(texts: List[str]) -> List[Tuple[str, float]]:

    if not texts:

        return []



    _load_model_once()

    if _tokenizer is None or _model is None:

        return [("Info", 0.0) for _ in texts]



    # GHI CHÚ: Tách từ tiếng Việt và mã hóa thành dạng Tensors cho PyTorch (độ dài tối đa 256 tokens)
    inputs = _tokenizer(
        texts,
        return_tensors="pt",
        padding=True,
        truncation=True,
        max_length=256,
    )
    # GHI CHÚ: Chạy dự đoán trong chế độ inference_mode (tắt tính toán gradient để tối ưu hóa RAM/tốc độ)
    with torch.inference_mode():
        outputs = _model(**inputs)
    # GHI CHÚ: Dùng Softmax đổi đầu ra thành xác suất lớp và Argmax lấy nhãn có xác suất lớn nhất (0: Urgent, 1: Info, 2: Spam)
    probs = torch.nn.functional.softmax(outputs.logits, dim=-1)
    indices = torch.argmax(probs, dim=-1)
    results: List[Tuple[str, float]] = []
    for row, idx in enumerate(indices):
        label = _label_map.get(int(idx.item()), "Info")
        confidence = float(probs[row, idx].item() * 100)
        results.append((label, confidence))
    return results
def predict_label(text: str) -> Tuple[str, float]:
    results = _decode_batch([text])
    return results[0] if results else ("Info", 0.0)
def predict_labels_batch(texts: List[str]) -> List[Tuple[str, float]]:
    return _decode_batch(texts)


