import pandas as pd

# 1. Đọc dữ liệu từ file CSV
try:
    # Thử đọc với encoding utf-8 (chuẩn tiếng Việt)
    df = pd.read_csv('data.csv', encoding='utf-8')
except UnicodeDecodeError:
    # Nếu lỗi font thì thử encoding khác
    df = pd.read_csv('data.csv', encoding='utf-16')

# 2. In ra thông tin cơ bản
print("------- THỐNG KÊ DỮ LIỆU -------")
print(f"Tổng số dòng dữ liệu: {len(df)}")
print("\nSố lượng từng loại nhãn:")
print(df['Label'].value_counts())

print("\n------- 5 DÒNG ĐẦU TIÊN -------")
print(df.head())