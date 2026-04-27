# FE Standard Guide

Voi project hien tai, co the chot chuan FE nhu sau de de lam va de review lau dai.

## 1) FE dang dung cong cu gi

Theo cau hinh hien tai:

- Framework shell: Laravel 9 (serve app, route, config env)
- UI: Vue 3 (`vue`)
- Build tool: Vite 4 (`vite`, `@vitejs/plugin-vue`, `laravel-vite-plugin`)
- HTTP client: Axios
- Entry point FE: `FE/resources/js/app.js` mount `App.vue`
- View host: `FE/resources/views/app.blade.php`
- Route FE: `FE/routes/web.php` hien tra 1 trang SPA `app`

## 2) FE dang theo mo hinh nao

Ban dang di theo mo hinh **Laravel + Vue SPA (single-page app) tach rieng BE API**:

- FE chi render UI, goi API qua `VITE_BACKEND_API_URL`
- BE FastAPI xu ly nghiep vu email/AI
- Laravel phia FE dong vai tro host + build pipeline + env quan ly

Noi ngan: **SPA frontend + API backend tach lop ro rang**.

## 3) Thu muc FE nen to chuc nhu nao (de xuat chuan de maintain)

Giu Laravel core mac dinh, nhung chuan hoa phan Vue nhu sau:

- `FE/resources/js/app.js` (bootstrap Vue)
- `FE/resources/js/App.vue` (root app)
- `FE/resources/js/components/` (component tai su dung)
- `FE/resources/js/pages/`
  - `InboxPage.vue`
  - `ComposePage.vue`
- `FE/resources/js/services/`
  - `apiClient.js` (axios instance)
  - `emailService.js`
  - `authService.js`
- `FE/resources/js/composables/`
  - `useAuth.js`
  - `useInbox.js`
  - `useCompose.js`
- `FE/resources/js/stores/` (neu them Pinia sau nay)
- `FE/resources/css/` (style chung)
- `FE/resources/views/app.blade.php` (container duy nhat)

Luat don gian:

- UI o `pages/components`
- Call API o `services`
- State/logic dung `composables`
- Khong nhet het logic vao `App.vue`

## 4) Du an dang tuan thu rule nao de review

Da sync `agent-skills-standard` voi:

- `common`
- `laravel`
- `php`
- `javascript`
- workflows:
  - `code-review`
  - `codebase-review`
  - `pentest`
  - `plan-feature`
  - `skill-benchmark`

Va co `AGENTS.md` ap dung co che **Zero-Trust**:

- truoc khi code/review phai doc skill tuong ung theo loai file (`*.php`, `*.js`, keyword task...)
- skill rules override thoi quen mac dinh

## 5) Checklist review moi lan viet code

### Kien truc

- Co tach UI / service / state ro chua?
- Co tranh business logic nam trong component lon khong?

### API contract

- Ten field request/response khop BE chua?
- Co xu ly loi API thong nhat chua?

### Code quality

- Component nho, de doc, khong lap code
- Ten bien/ham ro nghia

### Security co ban

- Khong hardcode secret
- Khong log app password/token
- Validate du lieu vao truoc khi goi API

### Regression check

- `npm run build` pass
- `php artisan route:list` pass
- Test nhanh flow:
  - login -> fetch inbox -> compose preview -> send
