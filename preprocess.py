import pandas as pd
from pyvi import ViTokenizer # Thư viện tách từ tiếng Việt

# 1. Đọc dữ liệu
try:
    df = pd.read_csv('data.csv', encoding='utf-8')
except:
    df = pd.read_csv('data.csv', encoding='utf-16')

# 2. Hàm xử lý văn bản
def clean_and_tokenize(text):
    # Chuyển thành chuỗi (đề phòng dữ liệu bị lỗi)
    text = str(text) 
    
    # Chuyển về chữ thường (lowercase)
    text = text.lower() 
    
    # Tách từ tiếng Việt (Word Segmentation)
    # Ví dụ: "sinh viên học lại" -> "sinh_viên học_lại"
    tokenized_text = ViTokenizer.tokenize(text)
    
    return tokenized_text

# 3. Áp dụng cho cột Body và Subject
print("Đang xử lý dữ liệu... Vui lòng chờ...")
df['Subject_Cleaned'] = df['Subject'].apply(clean_and_tokenize)
df['Body_Cleaned'] = df['Body'].apply(clean_and_tokenize)

# 4. Xem kết quả so sánh
print("\n------- SO SÁNH TRƯỚC VÀ SAU KHI TÁCH TỪ -------")
# In ra 5 dòng đầu tiên để kiểm tra
print(df[['Body', 'Body_Cleaned']].head())

# 5. Lưu file đã xử lý để dùng cho bước sau (Training)
df.to_csv('data_processed.csv', index=False, encoding='utf-8')
print("\n=> Đã lưu kết quả vào file 'data_processed.csv'. Hoàn tất!")