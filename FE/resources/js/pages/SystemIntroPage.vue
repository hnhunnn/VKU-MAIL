<script setup>
import { nextTick, onMounted, onUnmounted, ref } from 'vue';
import '../../css/intro-page.css';

defineProps({
  showAuthActions: {
    type: Boolean,
    default: true,
  },
});

const emit = defineEmits(['go-login']);

const rootRef = ref(null);
const cursorRef = ref(null);
const ringRef = ref(null);
const waveBRef = ref(null);
const hasCustomCursor = ref(false);
const navScrolled = ref(false);

const images = {
  brandLogo: '/images/dash-brand-logo.png',
  heroBg: '/images/intro/hero-bg.png',
  problem: '/images/intro/problem-visual.png',
  showcase: '/images/intro/showcase-scene.png',
};

const navLinks = [
  { href: '#problem', label: 'Vấn đề' },
  { href: '#features', label: 'Tính năng' },
  { href: '#pipeline', label: 'Kiến trúc AI' },
  { href: '#chatbot', label: 'Chatbot AI' },
  { href: '#security', label: 'Bảo mật' },
];

const features = [
  {
    num: '01',
    icon: '📊',
    title: 'Dashboard Học vụ Thống nhất',
    body: 'Đồng bộ hòm thư Gmail qua IMAP bảo mật hoặc Google API. Giao diện web tập trung, phân loại trực quan theo mức độ ưu tiên.',
    tech: ['IMAP', 'Google API', 'Web Dashboard'],
    delay: 'd1',
  },
  {
    num: '02',
    icon: '🧠',
    title: 'Phân loại AI Tiếng Việt',
    body: 'Mô hình PhoBERT với cơ chế Self-Attention phân loại email thành 3 nhãn chính xác: Urgent, Info, Spam — hiểu sâu ngữ cảnh học đường.',
    tech: ['PhoBERT', 'Transformer', 'Softmax'],
    delay: 'd2',
  },
  {
    num: '03',
    icon: '💬',
    title: 'Chatbot AI thông minh',
    body: 'Trợ lý hỏi đáp trên metadata email đã đồng bộ và nội dung Gmail lấy theo yêu cầu. OpenRouter (LLM) tổng hợp câu trả lời từ ngữ cảnh thực — không bịa đặt ngoài email của bạn.',
    tech: ['OpenRouter', 'Neon PostgreSQL', 'IMAP'],
    delay: 'd3',
  },
  {
    num: '04',
    icon: '📅',
    title: 'Đồng bộ Google Calendar',
    body: 'Tự động trích xuất sự kiện, deadline từ email học vụ và đồng bộ trực tiếp vào Google Calendar của sinh viên.',
    tech: ['Google Calendar API', 'NLP Extraction'],
    delay: 'd4',
  },
  {
    num: '05',
    icon: '📄',
    title: 'Tạo Đơn từ tự động',
    body: 'Hội thoại tự nhiên để soạn đơn hành chính. AI nhận diện thông tin, điền biểu mẫu chuẩn VKU và xuất file PDF hoàn chỉnh.',
    tech: ['Few-shot Prompting', 'LLM API', 'PDF Export'],
    delay: 'd5',
  },
  {
    num: '06',
    icon: '🔒',
    title: 'Bảo mật & Quyền riêng tư',
    body: 'Metadata email lưu trên Neon PostgreSQL; mật khẩu ứng dụng được mã hóa. Nội dung thư chỉ tải từ Gmail khi cần và không lưu vào database.',
    tech: ['Neon PostgreSQL', 'App Password', 'No body store'],
    delay: 'd6',
  },
];

const pipelineSteps = [
  { icon: '📧', num: 'Bước 01', title: 'Thu thập Email', body: 'Kết nối IMAP bảo mật hoặc Gmail API để tải email về hệ thống', model: 'IMAP / OAuth', delay: 'd1' },
  { icon: '✂️', num: 'Bước 02', title: 'Tách từ Tiếng Việt', body: 'VnCoreNLP / underthesea nhận diện từ ghép "sinh_viên", "học_vụ"', model: 'RDRSegmenter', delay: 'd2' },
  { icon: '🔤', num: 'Bước 03', title: 'Trích xuất đặc trưng', body: 'PhoBERT mã hóa toàn bộ câu văn thành vector ngữ nghĩa sâu', model: 'PhoBERT + Self-Attention', delay: 'd3' },
  { icon: '🏷️', num: 'Bước 04', title: 'Phân loại & Gán nhãn', body: 'Linear Layer + Softmax đưa ra nhãn Urgent / Info / Spam', model: 'AdamW + Cross-Entropy', delay: 'd4' },
];

const emailItems = [
  { type: 'urgent', from: 'Phòng Đào tạo VKU', subject: '[Khẩn] Hạn cuối đóng học phí HK2 — 15/01/2025' },
  { type: 'urgent', from: 'Ban Giám hiệu', subject: 'Cảnh báo học vụ — Nguy cơ bị đình chỉ học tập' },
  { type: 'info', from: 'Đoàn Thanh niên VKU', subject: 'Thư mời tham gia hội thảo Kỹ năng mềm T1/2025' },
  { type: 'info', from: 'Ban cán sự lớp', subject: 'Lịch sinh hoạt CLB AI — tuần này' },
  { type: 'spam', from: 'noreply@promo-xxx.com', subject: '🎁 Bạn đã trúng thưởng! Click ngay để nhận quà' },
  { type: 'spam', from: 'invest-now@finance.net', subject: 'Cơ hội đầu tư sinh lời 300% — Ưu đãi hôm nay' },
];

const labelCards = [
  { type: 'urgent', icon: '🔴', label: 'Urgent', desc: 'Yêu cầu hành động ngay, hạn chót dưới 24h', delay: 'd2' },
  { type: 'info', icon: '🔵', label: 'Info', desc: 'Thông báo tham khảo, không cần phản hồi gấp', delay: 'd3' },
  { type: 'spam', icon: '⚪', label: 'Spam', desc: 'Quảng cáo, lừa đảo, không liên quan học tập', delay: 'd4' },
];

const chatFlowSteps = [
  { icon: '📦', label: 'Bước 1 — Cache metadata', desc: 'Sau đồng bộ Inbox, tiêu đề, người gửi và nhãn PhoBERT được lưu trên Neon PostgreSQL', delay: 'd1' },
  { icon: '🔍', label: 'Bước 2 — Chọn email liên quan', desc: 'Hệ thống khớp câu hỏi với email trong phiên (từ khóa, nhãn Urgent, email đang chọn)', delay: 'd2' },
  { icon: '🤖', label: 'Bước 3 — Generation', desc: 'OpenRouter tổng hợp câu trả lời từ metadata + nội dung Gmail vừa tải (body không persist)', delay: 'd3' },
];

const chatMessages = [
  { speaker: 'Sinh viên', role: 'user', text: 'Hạn đóng học phí học kỳ này của mình là khi nào vậy?' },
  {
    speaker: 'VKU Assistant',
    role: 'bot',
    html: 'Dựa trên email từ Phòng Đào tạo ngày 02/01/2025, hạn cuối đóng học phí Học kỳ 2 là <strong>15/01/2025</strong>. Bạn còn khoảng 13 ngày. Bạn có muốn tôi tạo nhắc nhở trên Google Calendar không?',
  },
  { speaker: 'Sinh viên', role: 'user', text: 'Giúp mình soạn đơn xin nghỉ học ngày mai vì đi khám bệnh.' },
  {
    speaker: 'VKU Assistant',
    role: 'bot',
    html: 'Tôi đã trích xuất: Họ tên, MSSV, Lớp từ hồ sơ của bạn. Xác nhận lý do: <em>Khám bệnh — 20/01/2025</em>. Đơn PDF chuẩn VKU đã sẵn sàng để tải xuống! 📄',
  },
];

const securityCards = [
  {
    icon: '🔑',
    title: 'App Password — Không lộ mật khẩu chính',
    body: 'Hệ thống chỉ dùng "App Password" — cơ chế cấp quyền IMAP độc lập của Google. Sinh viên có thể thu hồi quyền truy cập bất cứ lúc nào trong cài đặt Google.',
    delay: 'd1',
  },
  {
    icon: '🛡️',
    title: 'Google OAuth 2.0 — Xác thực chính thống',
    body: 'Đăng nhập qua luồng OAuth 2.0 chính thức. Hệ thống chỉ nhận Access Token bảo mật từ Google để gọi Gmail API — không xử lý mật khẩu trực tiếp.',
    delay: 'd2',
  },
  {
    icon: '🗑️',
    title: 'Chính sách No-Store — Không lưu dữ liệu nhạy cảm',
    body: 'Mật khẩu ứng dụng chỉ dùng để kết nối IMAP và được mã hóa trong phiên trên Neon. Đăng xuất xóa phiên; metadata email không chứa nội dung thư.',
    delay: 'd3',
  },
];

const impactItems = [
  {
    icon: '📬',
    title: 'Hòm thư được quản lý thông minh',
    body: 'Dashboard tập trung thay thế hòm thư hỗn độn, ưu tiên đúng email cần xử lý ngay',
    delay: 'd1',
  },
  {
    icon: '🤖',
    title: 'Tiên phong ứng dụng AI Tiếng Việt',
    body: 'PhoBERT + OpenRouter + Neon PostgreSQL — bộ ba phù hợp phân loại và hỏi đáp email học vụ tiếng Việt',
    delay: 'd2',
  },
  {
    icon: '🛡️',
    title: 'An toàn thông tin sinh viên',
    body: 'Tự động phát hiện và cảnh báo email lừa đảo, spam tài chính nhắm vào sinh viên trường học',
    delay: 'd3',
  },
];

const infoChips = [
  { value: 3, label: 'Nhãn phân loại' },
  { value: 5, label: 'Tính năng cốt lõi' },
  { value: 3, label: 'Lớp bảo mật' },
  { value: null, symbol: '∞', label: 'Tiềm năng mở rộng' },
];

const chipsRef = ref(null);
const chipDisplay = ref(infoChips.map(() => '0'));
const chipsCounting = ref(false);
let chipsAnimated = false;
let chipCountFrame = null;
let chipObserver = null;

let observer = null;
let ringFrame = null;
let waveFrame = null;
let mx = 0;
let my = 0;
let rx = 0;
let ry = 0;
let waveT = 0;

function onMouseMove(event) {
  mx = event.clientX;
  my = event.clientY;

  if (cursorRef.value) {
    cursorRef.value.style.left = `${mx}px`;
    cursorRef.value.style.top = `${my}px`;
  }

}

function animateRing() {
  if (hasCustomCursor.value && ringRef.value) {
    rx += (mx - rx) * 0.14;
    ry += (my - ry) * 0.14;
    ringRef.value.style.left = `${rx}px`;
    ringRef.value.style.top = `${ry}px`;
    ringFrame = requestAnimationFrame(animateRing);
  }
}

function animateWave() {
  waveT += 0.007;
  const s = Math.sin;
  if (waveBRef.value) {
    const d = `M0,0 L0,${50 + s(waveT + 0.5) * 10} C200,${20 + s(waveT + 1) * 12} 400,${70 + s(waveT + 2) * 8} 600,${40 + s(waveT + 1.5) * 10} C800,${10 + s(waveT + 3) * 12} 1000,${60 + s(waveT + 0.5) * 8} 1200,${35 + s(waveT + 1) * 10} C1320,${20 + s(waveT + 2) * 8} 1380,${50 + s(waveT + 3) * 6} 1440,${38 + s(waveT) * 8} L1440,0 Z`;
    waveBRef.value.setAttribute('d', d);
  }
  waveFrame = requestAnimationFrame(animateWave);
}

function bindHoverTargets() {
  const ring = ringRef.value;
  if (!ring || !rootRef.value || !hasCustomCursor.value) return () => {};
  const onEnter = () => ring.classList.add('is-hover');
  const onLeave = () => ring.classList.remove('is-hover');
  const targets = rootRef.value.querySelectorAll('a, button, .feature-card, .email-item, .sec-card');
  targets.forEach((el) => {
    el.addEventListener('mouseenter', onEnter);
    el.addEventListener('mouseleave', onLeave);
  });
  return () => {
    targets.forEach((el) => {
      el.removeEventListener('mouseenter', onEnter);
      el.removeEventListener('mouseleave', onLeave);
    });
  };
}

let unbindHover = () => {};

function onScroll() {
  navScrolled.value = window.scrollY > 24;
}

function formatChipValue(chip, progress) {
  if (chip.symbol) {
    return progress >= 0.88 ? chip.symbol : String(Math.min(9, Math.floor(progress * 12)));
  }
  return String(Math.round(chip.value * progress));
}

function startChipCounter(reduceMotion) {
  if (chipsAnimated) return;
  chipsAnimated = true;

  if (reduceMotion) {
    chipDisplay.value = infoChips.map((chip) => (chip.symbol ?? String(chip.value)));
    return;
  }

  chipsCounting.value = true;
  const duration = 1500;
  const start = performance.now();

  const tick = (now) => {
    const elapsed = now - start;
    const t = Math.min(elapsed / duration, 1);
    const eased = 1 - (1 - t) ** 3;
    chipDisplay.value = infoChips.map((chip) => formatChipValue(chip, eased));

    if (t < 1) {
      chipCountFrame = requestAnimationFrame(tick);
    } else {
      chipsCounting.value = false;
      chipDisplay.value = infoChips.map((chip) => (chip.symbol ?? String(chip.value)));
    }
  };

  chipCountFrame = requestAnimationFrame(tick);
}

onMounted(async () => {
  const finePointer = window.matchMedia('(pointer: fine)').matches;
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  hasCustomCursor.value = finePointer && !reduceMotion;
  document.addEventListener('mousemove', onMouseMove);
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  if (!reduceMotion) {
    waveFrame = requestAnimationFrame(animateWave);
  }
  await nextTick();
  if (hasCustomCursor.value) {
    ringFrame = requestAnimationFrame(animateRing);
  }
  unbindHover = bindHoverTargets();

  observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) entry.target.classList.add('visible');
      });
    },
    { threshold: 0.1, rootMargin: '0px 0px -50px 0px' },
  );

  rootRef.value?.querySelectorAll('.reveal, .reveal-left, .reveal-right, .reveal-scale').forEach((el) => {
    observer.observe(el);
  });

  if (chipsRef.value) {
    chipObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add('visible');
          startChipCounter(reduceMotion);
          chipObserver?.disconnect();
        });
      },
      { threshold: 0.4, rootMargin: '0px 0px -40px 0px' },
    );
    chipObserver.observe(chipsRef.value);
  }
});

onUnmounted(() => {
  document.removeEventListener('mousemove', onMouseMove);
  window.removeEventListener('scroll', onScroll);
  if (ringFrame) cancelAnimationFrame(ringFrame);
  if (waveFrame) cancelAnimationFrame(waveFrame);
  if (chipCountFrame) cancelAnimationFrame(chipCountFrame);
  observer?.disconnect();
  chipObserver?.disconnect();
  unbindHover();
});

function goLogin() {
  emit('go-login');
}
</script>

<template>
  <div ref="rootRef" class="vku-intro" :class="{ 'has-custom-cursor': hasCustomCursor }">
    <div v-show="hasCustomCursor" ref="cursorRef" class="cursor" />
    <div v-show="hasCustomCursor" ref="ringRef" class="cursor-ring" />

    <header class="intro-nav" :class="{ 'intro-nav--scrolled': navScrolled }">
      <div class="intro-nav-shell">
        <a href="#hero" class="nav-logo">
          <div class="nav-logo-icon">
            <img
              class="nav-logo-img"
              :src="images.brandLogo"
              alt=""
              width="38"
              height="38"
            >
          </div>
          <div class="nav-logo-text">
            <span class="nav-logo-title">VKU Auto Email</span>
            <span class="nav-logo-sub">Student Assistant</span>
          </div>
        </a>

        <div class="nav-links">
          <a
            v-for="link in navLinks"
            :key="link.href"
            :href="link.href"
            class="nav-link"
          >
            {{ link.label }}
          </a>
        </div>

        <button v-if="showAuthActions" type="button" class="nav-cta" @click="goLogin">
          Đăng nhập
        </button>
        <a v-else href="#cta" class="nav-cta">Xem demo</a>
      </div>
    </header>

    <section id="hero">
      <div class="hero-bg" :style="{ backgroundImage: `url(${images.heroBg})` }" />
      <div class="hero-content">
        <div class="hero-badge">
          <span class="hero-badge-dot" aria-hidden="true" />
          <span class="hero-badge-text">Đề tài Nghiên cứu & Phát triển</span>
          <span class="hero-badge-year">VKU 2025</span>
        </div>
        <h1 class="hero-title">
          <span class="hero-title-line hero-title-line--1 small">Hệ thống Trợ lý ảo</span>
          <span class="hero-title-line hero-title-line--2"><em>Quản lý</em></span>
          <span class="hero-title-line hero-title-line--3">Email</span>
          <span class="hero-title-line hero-title-line--4">Học vụ</span>
        </h1>
        <p class="hero-sub">
          Tự động phân loại, tóm tắt và hỗ trợ sinh viên VKU quản lý thông tin học tập thông minh —
          sử dụng PhoBERT, OpenRouter và Neon PostgreSQL.
        </p>
        <div class="hero-tags">
          <span class="tag urgent">🔴 Urgent</span>
          <span class="tag info">🔵 Info</span>
          <span class="tag spam">⚪ Spam</span>
          <span class="tag">PhoBERT</span>
          <span class="tag">OpenRouter</span>
          <span class="tag">Neon PostgreSQL</span>
        </div>
        <div class="hero-cta-row">
          <a href="#problem" class="btn-primary">Khám phá hệ thống</a>
          <a href="#pipeline" class="btn-ghost">Kiến trúc kỹ thuật →</a>
        </div>
      </div>
      <div class="scroll-ind">
        <div class="scroll-line" />
        Cuộn xuống
      </div>
    </section>

    <section id="problem">
      <div class="problem-shell">
        <div class="problem-intro reveal">
          <div class="section-label">Bài toán đặt ra</div>
          <h2 class="section-title">Vì sao cần <em>VKU Auto Email</em>?</h2>
          <p class="section-body">
            Email là kênh chính thức giữa nhà trường và sinh viên — nhưng hòm thư cá nhân đang bị ngập
            spam, quảng cáo và thông báo không quan trọng. Kết quả: lịch thi, học phí, cảnh báo học vụ
            dễ bị bỏ sót giữa hàng trăm email rác.
          </p>
        </div>
        <div class="problem-infographic reveal-scale">
          <img
            :src="images.problem"
            alt="Infographic: Sinh viên đang mất kiểm soát hòm thư học vụ"
          >
        </div>
      </div>
    </section>

    <div class="wave-sep" style="background: var(--cream)">
      <svg viewBox="0 0 1440 80" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none" style="height: 80px">
        <path ref="waveBRef" d="M0,0 L0,50 C200,20 400,70 600,40 C800,10 1000,60 1200,35 C1320,20 1380,50 1440,38 L1440,0 Z" fill="var(--char)" />
      </svg>
    </div>

    <section id="features">
      <div class="features-header reveal">
        <div class="section-label" style="color: var(--sage-l); justify-content: center">
          <span>5 tính năng cốt lõi</span>
        </div>
        <h2 class="section-title" style="color: var(--cream)">
          Giải Pháp <em style="color: var(--sage-l)">Toàn Diện</em>
        </h2>
      </div>
      <div class="features-grid">
        <div
          v-for="feature in features"
          :key="feature.num"
          class="feature-card reveal"
          :class="feature.delay"
        >
          <div class="feature-num">{{ feature.num }}</div>
          <span class="feature-icon">{{ feature.icon }}</span>
          <div class="feature-title">{{ feature.title }}</div>
          <p class="feature-body">{{ feature.body }}</p>
          <div class="feature-tech">
            <span v-for="tag in feature.tech" :key="tag" class="tech-tag">{{ tag }}</span>
          </div>
        </div>
      </div>
    </section>

    <div class="wave-sep" style="background: var(--char)">
      <svg viewBox="0 0 1440 80" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none" style="height: 80px">
        <path d="M0,0 L0,45 C240,75 480,15 720,48 C960,80 1200,20 1440,45 L1440,0 Z" fill="var(--warm)" />
      </svg>
    </div>

    <section id="pipeline">
      <div class="pipeline-header reveal">
        <div class="section-label">Kiến trúc AI</div>
        <h2 class="section-title">Pipeline Xử lý <em>Email Thông minh</em></h2>
        <p class="section-body" style="max-width: 560px; margin-top: 8px">
          Từ lúc email đến hòm thư cho đến khi phân loại và phản hồi — toàn bộ tự động hóa theo pipeline kỹ thuật chặt chẽ.
        </p>
      </div>
      <div class="pipeline-steps">
        <div
          v-for="step in pipelineSteps"
          :key="step.num"
          class="pipeline-step reveal"
          :class="step.delay"
        >
          <div class="step-dot">{{ step.icon }}</div>
          <div class="step-num">{{ step.num }}</div>
          <div class="step-title">{{ step.title }}</div>
          <p class="step-body">{{ step.body }}</p>
          <span class="step-model">{{ step.model }}</span>
        </div>
      </div>
    </section>

    <section id="classifier">
      <div class="classifier-grid">
        <div class="email-demo reveal-left">
          <div class="email-demo-header">
            <div class="demo-dots">
              <div class="demo-dot" style="background: #ff5f57" />
              <div class="demo-dot" style="background: #febc2e" />
              <div class="demo-dot" style="background: #28c840" />
            </div>
            <span class="email-demo-title">VKU Mail Dashboard</span>
          </div>
          <div class="email-items">
            <div v-for="(email, index) in emailItems" :key="index" class="email-item">
              <div class="email-dot" :class="email.type" />
              <div class="email-content">
                <div class="email-from">{{ email.from }}</div>
                <div class="email-subject">{{ email.subject }}</div>
              </div>
              <span class="email-label" :class="email.type">{{ email.type.charAt(0).toUpperCase() + email.type.slice(1) }}</span>
            </div>
          </div>
        </div>
        <div class="classifier-text reveal-right">
          <div class="section-label">Bộ phân loại AI</div>
          <h2 class="section-title">Ba Nhãn — <em>Một Quyết định</em> Chính xác</h2>
          <p class="section-body">
            Thay vì Naive Bayes dễ nhầm lẫn ngữ cảnh, hệ thống dùng PhoBERT — mô hình Transformer tiên tiến nhất cho Tiếng Việt,
            hiểu được cả câu phủ định và ngữ cảnh phức tạp.
          </p>
          <div class="accuracy-row">
            <div
              v-for="card in labelCards"
              :key="card.label"
              class="acc-item reveal"
              :class="card.delay"
            >
              <span class="acc-num" :style="{ color: `var(--${card.type})` }">{{ card.icon }}</span>
              <span class="acc-label" :style="{ color: `var(--${card.type})` }">{{ card.label }}</span>
              <p style="font-size: 11px; color: var(--muted); margin-top: 8px; line-height: 1.6">{{ card.desc }}</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="chatbot">
      <div class="chatbot-grid">
        <div class="chatbot-text reveal-left">
          <div class="section-label">Trợ lý ảo thông minh</div>
          <h2 class="section-title">Chatbot AI — <em>Hỏi Gì Cũng Biết</em></h2>
          <p class="section-body">
            Không hallucination. Chatbot trả lời dựa trên metadata đã đồng bộ và nội dung Gmail lấy theo yêu cầu — không bịa đặt thông tin.
          </p>
          <div class="rag-steps">
            <div
              v-for="step in chatFlowSteps"
              :key="step.label"
              class="rag-step reveal"
              :class="step.delay"
            >
              <div class="rag-icon">{{ step.icon }}</div>
              <div>
                <div class="rag-label">{{ step.label }}</div>
                <div class="rag-desc">{{ step.desc }}</div>
              </div>
            </div>
          </div>
        </div>
        <div class="chat-ui reveal-right">
          <div class="chat-header">
            <div class="chat-avatar">🤖</div>
            <div>
              <div class="chat-name">VKU Assistant</div>
              <div class="chat-status">Đang hoạt động</div>
            </div>
          </div>
          <div class="chat-messages">
            <div v-for="(message, index) in chatMessages" :key="index">
              <div class="msg-label" :style="message.role === 'user' ? { color: 'var(--sage-l)' } : { color: 'rgba(168,197,160,.6)' }">
                {{ message.speaker }}
              </div>
              <div class="msg" :class="message.role">
                <span v-if="message.html" v-html="message.html" />
                <span v-else>{{ message.text }}</span>
              </div>
            </div>
          </div>
          <div class="chat-input-row">
            <input class="chat-input" type="text" placeholder="Hỏi về email của bạn..." readonly>
            <button class="chat-send" type="button">Gửi</button>
          </div>
        </div>
      </div>
    </section>

    <div class="wave-sep" style="background: var(--char)">
      <svg viewBox="0 0 1440 80" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none" style="height: 80px">
        <path d="M0,0 L0,40 C300,70 600,10 900,45 C1100,65 1300,20 1440,50 L1440,0 Z" fill="var(--warm)" />
      </svg>
    </div>

    <section id="security">
      <div class="reveal" style="max-width: 1100px; margin: 0 auto">
        <div class="section-label">Bảo mật & Tin cậy</div>
        <h2 class="section-title">Bảo Vệ Hòm Thư <em>Sinh Viên</em> Tối Đa</h2>
        <p class="section-body" style="max-width: 560px">
          Không bao giờ yêu cầu mật khẩu chính. Hệ thống tuân theo 3 lớp bảo mật tiêu chuẩn Google.
        </p>
      </div>
      <div class="security-grid">
        <div
          v-for="card in securityCards"
          :key="card.title"
          class="sec-card reveal"
          :class="card.delay"
        >
          <span class="sec-icon">{{ card.icon }}</span>
          <div class="sec-title">{{ card.title }}</div>
          <p class="sec-body">{{ card.body }}</p>
        </div>
      </div>
    </section>

    <section id="showcase">
      <div class="showcase-inner">
        <div class="reveal-scale">
          <div class="scene-3d">
            <img :src="images.showcase" alt="VKU System Overview">
          </div>
        </div>
        <div class="showcase-text reveal-right">
          <div class="section-label">Ý nghĩa thực tiễn</div>
          <h2 class="section-title">Tác Động <em>Đến Sinh Viên</em> VKU</h2>
          <p class="section-body">
            Dự án không chỉ là nghiên cứu lý thuyết — đây là hệ thống sẵn sàng triển khai thực tế trên nền tảng Web của Trường.
          </p>
          <ul class="impact-list">
            <li
              v-for="item in impactItems"
              :key="item.title"
              class="impact-item reveal"
              :class="item.delay"
            >
              <span class="impact-icon">{{ item.icon }}</span>
              <div>
                <div class="impact-content-title">{{ item.title }}</div>
                <div class="impact-content-body">{{ item.body }}</div>
              </div>
            </li>
          </ul>
        </div>
      </div>
    </section>

    <section id="cta">
      <h2 class="cta-title reveal">
        VKU<br>
        <em>Student</em><br>
        Assistant
      </h2>
      <p class="cta-sub reveal d2">
        Hệ thống Trợ lý ảo Quản lý Email Học vụ Thông minh — ứng dụng PhoBERT, OpenRouter và Neon PostgreSQL cho sinh viên
        Trường Đại học Công nghệ Thông tin và Truyền thông Việt - Hàn
      </p>
      <div class="cta-btn-row reveal d3">
        <button v-if="showAuthActions" type="button" class="btn-light" @click="goLogin">Bắt đầu ngay</button>
        <a v-else href="#features" class="btn-light">Xem Demo hệ thống</a>
        <a href="#pipeline" class="btn-ghost" style="color: rgba(245,242,237,.5); border-bottom-color: rgba(245,242,237,.3)">
          Đọc báo cáo đầy đủ
        </a>
      </div>
      <div ref="chipsRef" class="info-chips reveal d4">
        <div v-for="(chip, index) in infoChips" :key="chip.label" class="chip">
          <span class="chip-num" :class="{ 'chip-num--counting': chipsCounting }">{{ chipDisplay[index] }}</span>
          <span class="chip-label">{{ chip.label }}</span>
        </div>
      </div>
    </section>

    <footer>
      <div class="footer-logo">VKU <span>Student Assistant</span></div>
      <div class="footer-links">
        <a v-for="link in navLinks" :key="`footer-${link.href}`" :href="link.href">{{ link.label }}</a>
      </div>
      <div class="footer-copy">VKU Research & Development · 2025</div>
    </footer>
  </div>
</template>

<style scoped>
.vku-intro button.nav-cta,
.vku-intro button.btn-light,
.vku-intro button.chat-send {
  cursor: pointer;
  font-family: inherit;
}
</style>
