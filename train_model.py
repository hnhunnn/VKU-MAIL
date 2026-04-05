import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.metrics import classification_report, accuracy_score
import pickle # Để lưu model lại dùng sau này

# 1. Đọc dữ liệu đã xử lý
print("1. Đang đọc dữ liệu...")
df = pd.read_csv('data_processed.csv')

# Lưu ý: Loại bỏ các dòng bị rỗng (nếu có) do quá trình xử lý
df = df.dropna(subset=['Body_Cleaned', 'Label'])

# 2. Chuyển đổi văn bản thành số (Vector hóa - TF-IDF)
# Máy tính không hiểu chữ, phải đổi thành ma trận số
print("2. Đang mã hóa văn bản (Vectorization)...")
tfidf = TfidfVectorizer(max_features=5000) # Lấy 5000 từ quan trọng nhất
X = tfidf.fit_transform(df['Body_Cleaned']).toarray()
y = df['Label']

# 3. Chia dữ liệu: 80% để học (Train), 20% để thi (Test)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 4. Huấn luyện mô hình (Dạy học)
print("3. Đang huấn luyện AI (Naive Bayes)...")
model = MultinomialNB()
model.fit(X_train, y_train)

# 5. Đánh giá kết quả (Cho AI đi thi)
print("4. Đang chấm điểm...")
y_pred = model.predict(X_test)

print("\n------- KẾT QUẢ ĐÁNH GIÁ -------")
print(f"Độ chính xác (Accuracy): {accuracy_score(y_test, y_pred)*100:.2f}%")
print("\nChi tiết từng loại nhãn:")
print(classification_report(y_test, y_pred))

# 6. Lưu model và bộ từ điển để dùng cho Demo sau này
with open('spam_filter_model.pkl', 'wb') as f:
    pickle.dump(model, f)
with open('tfidf_vectorizer.pkl', 'wb') as f:
    pickle.dump(tfidf, f)
    
print("\n=> Đã lưu Model thành công! Sẵn sàng để sử dụng.")