# FE Code Review Checklist

## 1) Scope va kien truc

- [ ] Task ro pham vi, khong sua vuot yeu cau.
- [ ] Tach dung tang: UI (`pages/components`), API (`services`), logic dung chung (`composables`).
- [ ] Khong dat business logic phuc tap truc tiep trong component view.
- [ ] Khong de `App.vue` phinh to; uu tien tach component/page.

## 2) Tieu chuan Vue + JavaScript

- [ ] Ten bien/hàm/component ro nghia, dong nhat.
- [ ] Moi component co trach nhiem don nhat (single responsibility).
- [ ] Khong lap code; tao helper/composable khi can.
- [ ] Xu ly trang thai loading/error/success day du.
- [ ] Khong de console log debug trong code production.

## 3) API integration (FE -> BE)

- [ ] Khong hardcode URL API; dung `VITE_BACKEND_API_URL`.
- [ ] Request body/response mapping khop schema BE.
- [ ] Co xu ly loi API thong nhat (message fallback ro rang).
- [ ] Co validate input truoc khi goi API.
- [ ] Khong gui field thua/nhay cam len API.

## 4) Bao mat co ban

- [ ] Khong hardcode secret/password/token trong code.
- [ ] Khong luu app password vao localStorage/sessionStorage.
- [ ] Khong hien thi thong tin nhay cam trong UI/log.
- [ ] Kiem tra XSS co ban khi render noi dung tu API.

## 5) UI/UX va kha dung

- [ ] Form co label ro rang, thong bao loi de hieu.
- [ ] Nut thao tac co disabled state khi dang xu ly.
- [ ] Layout khong vo tren man hinh nho pho bien.
- [ ] Text/trang thai quan trong de nguoi dung nhan biet.

## 6) Hieu nang

- [ ] Khong goi API trung lap khong can thiet.
- [ ] Co debounce/throttle neu co input tim kiem real-time.
- [ ] Tach component de giam rerender khong can thiet.

## 7) Test va xac nhan truoc merge

- [ ] `npm run build` trong `FE` pass.
- [ ] `php artisan route:list` pass.
- [ ] Smoke test luong chinh:
  - [ ] Login Gmail
  - [ ] Fetch inbox
  - [ ] Compose preview
  - [ ] Send email
- [ ] Khong tao loi runtime moi tren browser console.

## 8) Quy tac review PR

- [ ] Mo ta PR co: muc tieu, pham vi, test plan.
- [ ] Co danh sach rui ro/anh huong va cach rollback neu can.
- [ ] Neu doi API contract, cap nhat tai lieu lien quan.
- [ ] Neu doi behavior UI, kem mo ta truoc/sau (text hoac screenshot).

## 9) Mapping voi Agent Skills Standard

- [ ] JavaScript files: tuan thu `.cursor/skills/javascript/*`.
- [ ] Laravel/PHP files: tuan thu `.cursor/skills/laravel/*` va `.cursor/skills/php/*`.
- [ ] Rule chung: tuan thu `.cursor/skills/common/*`.
- [ ] Thuc hien theo `AGENTS.md` (Zero-Trust skill loading truoc khi sua code).

