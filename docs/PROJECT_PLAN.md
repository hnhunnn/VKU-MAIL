# Project Plan - VKU Auto Email

## 1. Muc tieu du an

- Xay dung he thong ho tro sinh vien quan ly email hoc vu tu dong.
- Tach he thong thanh 2 phan:
  - `BE`: FastAPI xu ly nghiep vu, AI classify, Gmail IMAP/SMTP.
  - `FE`: Laravel + Vue.js cho giao dien nguoi dung.
- Dam bao de mo rong va de bao tri (clean architecture, tieu chuan code, quy trinh ro rang).

## 2. Pham vi chuc nang

### Da co

- Dang nhap Gmail bang app password.
- Lay inbox va phan loai email: `Urgent`, `Info`, `Spam`.
- Trich xuat thong tin uu tien (deadline, money) tu noi dung email.
- Soan email theo template, xem truoc va gui.
- FE Vue giao tiep BE qua REST API.

### Se bo sung

- Dinh kem file trong luong gui email tu FE.
- Quan ly session/login an toan hon (khong luu app password tren browser memory lau).
- Logging va monitoring co cau truc.
- Test tu dong cho API va FE.

## 3. Kien truc va cong nghe

- `BE`: Python, FastAPI, Pydantic, Transformers, IMAP/SMTP.
- `FE`: Laravel 9, Vue 3, Vite, Axios.
- AI model runtime: thu muc `model/`.
- Tieu chuan code: dang dong bo qua `agent-skills-standard`.

## 4. Milestone de xuat

## M1 - On dinh nen tang (1-2 ngay)
- [ ] Chuan hoa cau truc thu muc runtime/train.
- [ ] Dung README tong + huong dan run nhanh.
- [ ] Don dep file legacy khong con su dung.

## M2 - Hoan thien nghiep vu chinh (2-4 ngay)
- [ ] Ho tro upload attachment tu FE -> BE -> Gmail.
- [ ] Validate input day du cho compose/inbox APIs.
- [ ] Xu ly loi than thien va thong diep ro rang cho nguoi dung.

## M3 - Chat luong va bao mat (2-3 ngay)
- [ ] Them unit/integration test cho BE (auth, emails, compose).
- [ ] Them FE smoke test cho flow login/fetch/compose.
- [ ] Bo sung rate-limit va hardening CORS.

## M4 - San sang demo/ban giao (1-2 ngay)
- [ ] Viet tai lieu su dung cho giang vien/sinh vien.
- [ ] Chot checklist demo end-to-end.
- [ ] Tao phien ban release tag dau tien.

## 5. Backlog uu tien cao

1. Ho tro upload file dinh kem tren giao dien Vue.
2. Bo sung endpoint xoa/chinh sua ban nhap email.
3. Toi uu toc do classify (cache model + warm-up startup).
4. Refactor `App.vue` thanh nhieu component.
5. Them env profile cho local/dev/prod.

## 6. Quy trinh lam viec de xuat

- Moi task tao 1 branch rieng.
- Lam xong 1 task phai:
  - Run BE check: compile/test endpoint.
  - Run FE check: build + smoke run.
  - Update muc tien do trong file nay.
- PR can co:
  - Mo ta muc tieu.
  - Test plan.
  - Danh sach rui ro/anh huong.

## 7. Dinh nghia hoan thanh (Definition of Done)

- Chuc nang chay duoc end-to-end tren local.
- Khong pha vo flow cu.
- Khong con loi lint/runtime tren phan code vua sua.
- Co tai lieu cap nhat tuong ung.

## 8. Cap nhat tien do

> Quy uoc:
> - `[ ]` Chua lam
> - `[~]` Dang lam
> - `[x]` Da xong

- [x] Tach FE/BE, FE dung Vue.js, BE dung FastAPI.
- [x] Hoan thanh API nen tang cho auth, inbox, templates, compose.
- [ ] Ho tro attachment tu FE.
- [ ] Bo sung test tu dong.
- [ ] Don dep hoan toan legacy training/runtime files.
