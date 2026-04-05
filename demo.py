import pickle
import pandas as pd
from pyvi import ViTokenizer

# 1. Nạp lại Model và Bộ từ điển đã huấn luyện
print("Đang khởi động AI...")
with open('spam_filter_model.pkl', 'rb') as f:
    model = pickle.load(f)
with open('tfidf_vectorizer.pkl', 'rb') as f:
    tfidf = pickle.load(f)

# 2. Hàm dự đoán
def predict_email(text):
    # Bước 1: Tiền xử lý (giống hệt lúc train)
    text_clean = ViTokenizer.tokenize(text.lower())
    
    # Bước 2: Số hóa (Vectorization)
    text_vec = tfidf.transform([text_clean]).toarray()
    
    # Bước 3: Dự đoán
    prediction = model.predict(text_vec)[0]
    
    # Bước 4: Lấy xác suất (Độ tự tin của AI)
    proba = model.predict_proba(text_vec).max() * 100
    
    return prediction, proba

# 3. Giao diện nhập liệu
print("\n" + "="*40)
print("   CHƯƠNG TRÌNH PHÂN LOẠI EMAIL SV")
print("="*40)
print("Gõ 'exit' để thoát chương trình.\n")

while True:
    input_text = input("Mời nhập nội dung/tiêu đề email: ")
    
    if input_text.lower() == 'exit':
        break
    
    if input_text.strip() == "":
        continue
        
    label, confidence = predict_email(input_text)
    
    print(f"-> AI dự đoán: [{label}]")
    print(f"-> Độ tin cậy: {confidence:.2f}%")
    print("-" * 30)