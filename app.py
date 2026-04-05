import streamlit as st
import torch
import re
import imaplib
import email
import time
import smtplib
from email.header import decode_header
from urllib.parse import quote
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from bs4 import BeautifulSoup
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

# ==========================================
# CẤU HÌNH TRANG & STATE
# ==========================================
st.set_page_config(page_title="VKU Student Assistant", page_icon="🎓", layout="wide")

if 'logged_in' not in st.session_state: st.session_state.logged_in = False
if 'user_email' not in st.session_state: st.session_state.user_email = ""
if 'user_pass' not in st.session_state: st.session_state.user_pass = ""

# ==========================================
# 1. KHO MẪU EMAIL (ĐÃ NÂNG CẤP LỜI VĂN HAY)
# ==========================================
EMAIL_TEMPLATES = {
    "xin_nghi_om": {
        "name": "🤒 Xin nghỉ học (Do ốm đau)",
        "subject": "[Đơn xin phép nghỉ học] - {course_name} - {student_name}",
        "body": """Kính gửi Thầy/Cô {lecturer_name},

Em tên là: {student_name}
Mã số sinh viên: {student_id}
Lớp sinh hoạt: {home_class}
Lớp học phần: {class_module}

Em viết thư này để xin phép Thầy/Cô cho em được vắng mặt buổi học môn **{course_name}** vào ngày hôm nay.
Lý do: Hiện tại sức khỏe của em không đảm bảo ({reason}), nên em không thể đến lớp để tham gia buổi học.

Em xin hứa sẽ mượn vở của bạn để chép bài và tự nghiên cứu tài liệu đầy đủ. Em xin gửi kèm minh chứng y tế (nếu có).

Kính mong Thầy/Cô thông cảm và chấp thuận.
Em xin chân thành cảm ơn!

Trân trọng,
{student_name}"""
    },
    "xin_nghi_viec_rieng": {
        "name": "🏠 Xin nghỉ học (Việc gia đình)",
        "subject": "[Xin phép vắng mặt] - {course_name} - {student_name}",
        "body": """Kính gửi Thầy/Cô {lecturer_name},

Em tên là: {student_name} (MSSV: {student_id})
Sinh viên lớp: {home_class}

Em viết thư này kính mong Thầy/Cô lượng thứ và cho phép em được nghỉ buổi học môn **{course_name}**.
Lý do: Gia đình em có việc bận đột xuất ({reason}) cần sự có mặt của em để giải quyết.

Em cam kết sẽ hoàn thành đầy đủ bài tập và cập nhật kiến thức của buổi học.
Rất mong nhận được sự chấp thuận của Thầy/Cô.

Em xin chân thành cảm ơn.

Sinh viên,
{student_name}"""
    },
    "nop_bai_tap": {
        "name": "📚 Nộp bài tập/Đồ án",
        "subject": "[Nộp bài tập] - {course_name} - {student_name}",
        "body": """Kính gửi Thầy/Cô {lecturer_name},

Em tên là: {student_name} (MSSV: {student_id})

Em xin gửi Thầy/Cô bài tập/đồ án môn **{course_name}** theo yêu cầu.
Các file liên quan em đã đính kèm trong email này.
Ghi chú thêm: {reason}

Em xin chân thành cảm ơn và chúc Thầy/Cô một ngày làm việc hiệu quả.

Trân trọng,
{student_name}"""
    },
    "xin_bang_diem": {
        "name": "📄 Xin bảng điểm quá trình",
        "subject": "[Xin bảng điểm] - {course_name} - {student_name}",
        "body": """Kính thưa Thầy/Cô {lecturer_name},

Em là: {student_name} (MSSV: {student_id})
Lớp học phần: {class_module}

Em xin phép được liên hệ để xin Thầy/Cô cho em xem lại bảng điểm quá trình của môn **{course_name}**.
Mục đích là để em rà soát lại các sai sót (nếu có) trước khi thi kết thúc học phần.

Em xin cảm ơn sự hỗ trợ của Thầy/Cô!

Trân trọng,
{student_name}"""
    }
}

# ==========================================
# 2. CÁC HÀM BACKEND
# ==========================================

def clean_html(html_content):
    try:
        soup = BeautifulSoup(html_content, "html.parser")
        for script in soup(["script", "style"]): script.extract()
        text = soup.get_text(separator="\n")
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = '\n'.join(chunk for chunk in chunks if chunk)
        return text
    except: return html_content

def verify_login(username, password):
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(username, password)
        mail.logout()
        return True, "Đăng nhập thành công!"
    except: return False, "Sai Email hoặc Mật khẩu ứng dụng!"

def send_email_via_smtp(to_email, subject, body, attachment=None):
    try:
        msg = MIMEMultipart()
        msg['From'] = st.session_state.user_email
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        if attachment:
            part = MIMEBase('application', "octet-stream")
            part.set_payload(attachment.getvalue())
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', f'attachment; filename="{attachment.name}"')
            msg.attach(part)
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(st.session_state.user_email, st.session_state.user_pass)
        server.sendmail(st.session_state.user_email, to_email, msg.as_string())
        server.quit()
        return True, "Gửi thành công!"
    except Exception as e: return False, str(e)

def get_emails(username, password, limit=5):
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(username, password)
        mail.select("inbox")
        status, messages = mail.search(None, "ALL")
        email_ids = messages[0].split()
        latest_emails = email_ids[-limit:]
        email_list = []
        for e_id in reversed(latest_emails):
            _, msg_data = mail.fetch(e_id, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    subject, encoding = decode_header(msg["Subject"])[0]
                    if isinstance(subject, bytes): subject = subject.decode(encoding if encoding else "utf-8")
                    date_sent = msg.get("Date")
                    body, html_content = "", ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            ctype = part.get_content_type()
                            cdisp = str(part.get("Content-Disposition"))
                            try: payload = part.get_payload(decode=True).decode()
                            except: payload = ""
                            if ctype == "text/plain" and "attachment" not in cdisp: body += payload
                            elif ctype == "text/html" and "attachment" not in cdisp: html_content += payload
                    else:
                        ctype = msg.get_content_type()
                        try:
                            payload = msg.get_payload(decode=True).decode()
                            if ctype == "text/html": html_content = payload
                            else: body = payload
                        except: pass
                    if not body.strip() and html_content: body = clean_html(html_content)
                    if not body.strip(): body = "(Không có nội dung văn bản hiển thị)"
                    email_list.append({"subject": subject, "body": body, "time": date_sent})
        mail.close()
        mail.logout()
        return email_list, None
    except Exception as e: return None, str(e)

@st.cache_resource
def load_model():
    try:
        tokenizer = AutoTokenizer.from_pretrained("./model")
        model = AutoModelForSequenceClassification.from_pretrained("./model")
        return tokenizer, model
    except: return None, None
tokenizer, model = load_model()

def extract_info(text):
    info = {'deadline': [], 'money': []}
    deadline_keywords = ["hạn", "deadline", "trước ngày", "kết thúc", "đến hết", "hết hạn", "submit", "due"]
    
    # Regex thông minh: Chỉ bắt ngày dd/mm, KHÔNG bắt "thứ"
    date_pattern = r"\b(\d{1,2}[\/\-]\d{1,2}(?:[\/\-]\d{2,4})?)\b"
    matches = re.finditer(date_pattern, text)
    seen_dates = set()
    
    for m in matches:
        date_str = m.group(1)
        if date_str in seen_dates: continue
        seen_dates.add(date_str)
        
        start_idx = max(0, m.start() - 35)
        context_before = text[start_idx:m.start()].lower()
        is_urgent_date = False
        found_kw = ""
        
        for kw in deadline_keywords:
            if kw in context_before:
                is_urgent_date = True; found_kw = kw; break
        
        if is_urgent_date:
            info['deadline'].insert(0, f"🚨 {found_kw.title()}: **{date_str}**")
        else:
            info['deadline'].append(f"🗓️ Ngày: {date_str}")

    money_pattern = r"\d{1,3}(?:[.,]\d{3})*(?:\s?triệu|\s?nghìn|\s?đ|\s?vnd|\s?k)"
    money = re.findall(money_pattern, text, re.IGNORECASE)
    info['money'] = list(set(money))
    return info

def predict(text):
    if not tokenizer: return "Info", 0
    inputs = tokenizer(text, return_tensors="pt", padding=True, truncation=True, max_length=256)
    with torch.no_grad(): outputs = model(**inputs)
    probs = torch.nn.functional.softmax(outputs.logits, dim=-1)
    idx = torch.argmax(probs, dim=-1).item()
    return {0: 'Urgent', 1: 'Info', 2: 'Spam'}[idx], probs[0][idx].item() * 100

# ==========================================
# 3. GIAO DIỆN CHÍNH
# ==========================================
def login_screen():
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        st.header("🔐 Đăng nhập VKU Assistant")
        email_in = st.text_input("Gmail Sinh viên")
        pass_in = st.text_input("Mật khẩu ứng dụng", type="password")
        if st.button("Đăng nhập ngay", type="primary", use_container_width=True):
            with st.spinner("Đang xác thực..."):
                if verify_login(email_in, pass_in)[0]:
                    st.session_state.logged_in = True
                    st.session_state.user_email = email_in
                    st.session_state.user_pass = pass_in
                    st.rerun()
                else: st.error("Sai thông tin đăng nhập!")

def main_app():
    st.title("🎓 VKU Student Assistant")
    
    with st.sidebar:
        st.info(f"👤 **{st.session_state.user_email}**")
        menu = st.radio("Chọn chức năng:", ["📥 Hộp thư đến", "✍️ Soạn đơn tự động"])
        st.divider()
        if st.button("🚪 Đăng xuất"):
            st.session_state.logged_in = False
            st.rerun()

    # --- HỘP THƯ (INBOX) ---
    if menu == "📥 Hộp thư đến":
        st.header("📥 Hộp thư thông minh")
        
        c1, c2 = st.columns([3, 1])
        with c1: 
            # Toggle tự động
            auto_mode = st.toggle("🔄 Chế độ Real-time (Cập nhật 30s)", value=True)
        with c2: 
            if st.button("Làm mới ngay"): st.rerun()

        # Placeholder để chứa nội dung email
        email_container = st.empty()

        # Hàm hiển thị email
        def render_emails():
            with st.spinner("Đang tải dữ liệu..."):
                emails, error = get_emails(st.session_state.user_email, st.session_state.user_pass)
            
            if error: st.error(error)
            else:
                # Vẽ vào container để dễ xóa đi vẽ lại
                with email_container.container():
                    st.success(f"✅ Cập nhật lúc: {time.strftime('%H:%M:%S')}")
                    for mail in emails:
                        full_text = mail['subject'] + " " + mail['body']
                        lbl, conf = predict(full_text)
                        
                        color = "red" if lbl == 'Urgent' else "blue" if lbl == 'Info' else "gray"
                        icon = "🔥" if lbl == 'Urgent' else "ℹ️" if lbl == 'Info' else "🚫"
                        search_query = quote(f"subject:\"{mail['subject']}\"")
                        gmail_link = f"https://mail.google.com/mail/u/0/#search/{search_query}"
                        
                        with st.expander(f"{icon} {mail['subject']}", expanded=(lbl == 'Urgent')):
                            c1, c2 = st.columns([2, 1])
                            c1.markdown(f"🏷️ **{lbl}** ({conf:.1f}%)")
                            c2.markdown(f"🕒 `{mail['time']}`")
                            st.divider()
                            st.link_button("↗️ Mở trong Gmail", gmail_link)
                            st.info(mail['body'])
                            
                            if lbl == 'Urgent':
                                d = extract_info(full_text)
                                st.warning("🤖 **AI Phân tích:**")
                                ca, cb = st.columns(2)
                                with ca:
                                    st.markdown("**📅 Deadline:**")
                                    if d['deadline']:
                                        for t in d['deadline']: st.markdown(f"- {t}")
                                    else: st.write("--")
                                with cb:
                                    st.markdown("**💰 Tài chính:**")
                                    if d['money']:
                                        for m in d['money']: st.markdown(f"- 💵 {m}")
                                    else: st.write("--")

        # Logic vòng lặp tự động (Auto-refresh loop)
        if auto_mode:
            render_emails() # Vẽ lần đầu
            
            # Đếm ngược 30 giây
            timer_text = st.empty()
            for i in range(30, 0, -1):
                # Kiểm tra nếu người dùng chuyển tab thì dừng vòng lặp ngay
                # (Tuy nhiên với cấu trúc if menu này, streamlit sẽ tự ngắt khi rerun)
                timer_text.caption(f"⏳ Tự động cập nhật sau: {i}s")
                time.sleep(1)
            
            st.rerun() # Chạy lại trang để cập nhật mới
        else:
            render_emails()

    # --- SOẠN ĐƠN (COMPOSE) ---
    elif menu == "✍️ Soạn đơn tự động":
        st.header("✍️ Tạo & Gửi Đơn Tự Động")
        st.caption("Chọn mẫu đơn chuẩn, điền thông tin và gửi ngay.")

        template_key = st.selectbox("📌 Chọn loại đơn:", list(EMAIL_TEMPLATES.keys()), 
                                    format_func=lambda x: EMAIL_TEMPLATES[x]['name'])
        tpl = EMAIL_TEMPLATES[template_key]
        
        st.divider()
        with st.form("email_form"):
            c1, c2 = st.columns(2)
            with c1:
                s_name = st.text_input("Họ tên sinh viên")
                s_id = st.text_input("Mã sinh viên")
                home_class = st.text_input("Lớp sinh hoạt")
            with c2:
                course_name = st.text_input("Tên môn học")
                class_module = st.text_input("Mã lớp học phần")
                lecturer_name = st.text_input("Tên Giảng viên")
            
            lecturer_email = st.text_input("📧 Email Giảng viên")
            reason = st.text_area("📝 Lý do / Ghi chú")
            evidence_file = st.file_uploader("📎 Đính kèm minh chứng")
            
            submitted = st.form_submit_button("🔎 Xem trước Email")
            
            if submitted:
                if not lecturer_email or not s_name:
                    st.error("Vui lòng điền đủ thông tin!")
                else:
                    try:
                        final_sub = tpl['subject'].format(course_name=course_name, student_name=s_name, student_id=s_id)
                        final_body = tpl['body'].format(
                            lecturer_name=lecturer_name, student_name=s_name,
                            student_id=s_id, home_class=home_class,
                            class_module=class_module, course_name=course_name,
                            reason=reason
                        )
                        st.session_state.draft = {
                            "to": lecturer_email, "sub": final_sub, 
                            "body": final_body, "file": evidence_file
                        }
                    except Exception as e: st.error(f"Lỗi tạo mẫu: {e}")

        if 'draft' in st.session_state:
            st.divider()
            with st.container(border=True):
                st.write(f"**Đến:** {st.session_state.draft['to']}")
                st.write(f"**Chủ đề:** {st.session_state.draft['sub']}")
                st.text_area("Nội dung:", value=st.session_state.draft['body'], height=250)
            
            if st.button("🚀 GỬI EMAIL NGAY", type="primary"):
                with st.spinner("Đang gửi..."):
                    ok, msg = send_email_via_smtp(
                        st.session_state.draft['to'], st.session_state.draft['sub'],
                        st.session_state.draft['body'], st.session_state.draft['file']
                    )
                    if ok:
                        st.balloons()
                        st.success(f"✅ {msg}")
                        del st.session_state.draft
                    else: st.error(f"❌ {msg}")

# --- MAIN RUN ---
if st.session_state.logged_in:
    main_app()
else:
    login_screen()