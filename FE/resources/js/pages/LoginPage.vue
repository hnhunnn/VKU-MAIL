<script setup>
import { ref } from 'vue';
import LoginCard from '../components/LoginCard.vue';
import RegisterCard from '../components/RegisterCard.vue';

defineProps({
  auth: {
    type: Object,
    required: true,
  },
  loading: {
    type: Boolean,
    required: true,
  },
  message: {
    type: Object,
    required: true,
  },
  apiBaseUrl: {
    type: String,
    required: true,
  },
});

const emit = defineEmits(['login', 'register']);
const authMode = ref('login');
</script>

<template>
  <section class="login-page">
    <div class="login-shell">
      <aside class="hero-panel">
        <div class="hero-frame">
          <div class="hero-topbar">
            <span>Selected Works</span>
            <div class="hero-top-actions">
              <button type="button" class="hero-pill ghost">Sign Up</button>
              <button type="button" class="hero-pill filled">Join Us</button>
            </div>
          </div>
          <div class="hero-art"></div>
          <div class="hero-footer">
            <div class="hero-author-avatar">A</div>
            <div>
              <p class="hero-author-name">Andrew.ui</p>
              <p class="hero-author-role">UI & Illustration</p>
            </div>
            <div class="hero-nav">
              <button type="button">&#8592;</button>
              <button type="button">&#8594;</button>
            </div>
          </div>
        </div>
      </aside>

      <div class="form-panel">
        <div class="form-panel-head">
          <p class="brand-mark">VKU Auto Email</p>
          <div class="lang-chip">
            <span>EN</span>
            <span class="lang-arrow">&#709;</span>
          </div>
        </div>
        <div v-if="message.text" :class="`alert alert-${message.type} mt-3`">
          {{ message.text }}
        </div>
        <LoginCard
          v-if="authMode === 'login'"
          :auth="auth"
          :loading="loading"
          @login="emit('login')"
          @switch-register="authMode = 'register'"
        />
        <RegisterCard
          v-else
          :loading="loading"
          @register="emit('register', $event)"
          @switch-login="authMode = 'login'"
        />
      </div>
    </div>
  </section>
</template>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 2rem;
  background-image:
    linear-gradient(135deg, rgba(6, 15, 22, 0.76), rgba(12, 20, 28, 0.5)),
    url('/images/login-visual-system.png');
  background-size: cover;
  background-position: center center;
  background-repeat: no-repeat;
}

.login-shell {
  width: min(1080px, 100%);
  border-radius: 34px;
  overflow: hidden;
  display: grid;
  grid-template-columns: minmax(330px, 47%) 1fr;
  background: linear-gradient(90deg, #0b1d24 0%, #0b1d24 47%, #ffffff 47%);
  box-shadow: 0 34px 80px rgba(15, 23, 42, 0.2);
}

.hero-panel {
  min-height: 640px;
  padding: 1.4rem;
  display: flex;
  color: #f9fafb;
}

.hero-frame {
  width: 100%;
  height: 100%;
  border-radius: 28px;
  border: 1px solid rgba(248, 250, 252, 0.24);
  overflow: hidden;
  position: relative;
  background: rgba(11, 29, 36, 0.28);
}

.hero-topbar {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  z-index: 3;
  padding: 1rem 1rem 0.8rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.83rem;
  font-weight: 600;
}

.hero-top-actions {
  display: inline-flex;
  gap: 0.45rem;
}

.hero-pill {
  border: 1px solid rgba(248, 250, 252, 0.34);
  color: #f8fafc;
  border-radius: 999px;
  padding: 0.25rem 0.8rem;
  font-size: 0.72rem;
  background: transparent;
}

.hero-pill.filled {
  background: rgba(248, 250, 252, 0.2);
}

.hero-art {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(180deg, rgba(6, 20, 28, 0.26), rgba(6, 20, 28, 0.62)),
    url('/images/login-visual-system.png');
  background-size: cover;
  background-position: center center;
}

.hero-footer {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 3;
  padding: 0.8rem 1rem 1rem;
  display: flex;
  align-items: center;
  gap: 0.65rem;
  background: linear-gradient(180deg, rgba(6, 20, 28, 0) 0%, rgba(6, 20, 28, 0.55) 58%);
}

.hero-author-avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 0.78rem;
  font-weight: 700;
  background: linear-gradient(135deg, #ddb178, #8f6c43);
}

.hero-author-name {
  margin: 0;
  font-size: 0.93rem;
  font-weight: 600;
}

.hero-author-role {
  margin: 0;
  font-size: 0.74rem;
  color: rgba(241, 245, 249, 0.74);
}

.hero-nav {
  margin-left: auto;
  display: inline-flex;
  gap: 0.42rem;
}

.hero-nav button {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  border: 1px solid rgba(248, 250, 252, 0.32);
  color: #e2e8f0;
  background: transparent;
}

.form-panel {
  min-height: 640px;
  background: #ffffff;
  padding: clamp(1.8rem, 3.4vw, 3rem);
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.form-panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 1rem;
}

.brand-mark {
  margin: 0;
  font-size: 1.8rem;
  font-weight: 700;
  letter-spacing: 0.02em;
  color: #121826;
}

.lang-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  border: 1px solid #e5e7eb;
  border-radius: 999px;
  padding: 0.26rem 0.7rem;
  color: #4b5563;
  font-size: 0.78rem;
}

.lang-arrow {
  font-size: 0.65rem;
}

@media (max-width: 980px) {
  .login-shell {
    grid-template-columns: 1fr;
  }

  .hero-panel {
    min-height: 360px;
  }

  .form-panel {
    min-height: auto;
  }
}
</style>
