<script setup>
import { onMounted, ref } from 'vue';
import { useI18n } from '../composables/useI18n';

const props = defineProps({
  auth: {
    type: Object,
    required: true,
  },
  loading: {
    type: Boolean,
    required: true,
  },
  googleLoginConfigured: {
    type: Boolean,
    default: false,
  },
});

defineEmits(['login', 'google-login']);

const { t } = useI18n();
const showPassword = ref(false);
const rememberMe = ref(false);
const REMEMBER_KEY = 'vku_login_email';
const vkuLogoUrl = '/images/vku-logo.png';

onMounted(() => {
  const saved = localStorage.getItem(REMEMBER_KEY);
  if (saved) {
    props.auth.email = saved;
    rememberMe.value = true;
  }
});

function persistEmail() {
  if (rememberMe.value && props.auth.email) {
    localStorage.setItem(REMEMBER_KEY, props.auth.email);
    return;
  }
  localStorage.removeItem(REMEMBER_KEY);
}

function handleLogin() {
  persistEmail();
}
</script>

<template>
  <div class="login-card">
    <div class="login-brand">
      <img
        class="vku-logo"
        :src="vkuLogoUrl"
        alt="VKU — Trường Đại học Công nghệ Thông tin và Truyền thông Việt Hàn"
        width="128"
        height="128"
      >
      <h1 class="login-title">
        <span class="login-title-line">VKU Student</span>
        <span class="login-title-line login-title-line--accent">Assistant</span>
      </h1>
      <p class="login-subtitle">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <circle cx="12" cy="8" r="3.5" stroke="currentColor" stroke-width="1.4" />
          <path d="M5 20c0-3.3 3.1-6 7-6s7 2.7 7 6" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" />
          <path d="M17 4l1 2 2 1-2 1-1 2-1-2-2-1 2-1 1-2z" fill="currentColor" opacity="0.85" />
        </svg>
        {{ t('auth.subtitle') }}
      </p>
    </div>

    <form class="login-form" @submit.prevent="$emit('login'); handleLogin()">
      <div class="field-wrap">
        <span class="field-icon" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
            <circle cx="12" cy="8" r="4" stroke="currentColor" stroke-width="1.5" />
            <path d="M4 20c0-3.3 3.6-6 8-6s8 2.7 8 6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
          </svg>
        </span>
        <input
          id="login-email"
          v-model="auth.email"
          type="email"
          class="field-input"
          :placeholder="t('auth.email')"
          autocomplete="username"
          required
        >
      </div>

      <div class="field-wrap">
        <span class="field-icon" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
            <rect x="5" y="11" width="14" height="10" rx="2" stroke="currentColor" stroke-width="1.5" />
            <path d="M8 11V8a4 4 0 118 0v3" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
          </svg>
        </span>
        <input
          id="login-password"
          v-model="auth.app_password"
          :type="showPassword ? 'text' : 'password'"
          class="field-input"
          :placeholder="t('auth.appPassword')"
          autocomplete="current-password"
          required
        >
        <button
          type="button"
          class="field-toggle"
          :aria-label="showPassword ? t('auth.hidePassword') : t('auth.showPassword')"
          @click="showPassword = !showPassword"
        >
          <svg v-if="showPassword" width="18" height="18" viewBox="0 0 24 24" fill="none">
            <path d="M3 3l18 18M10.6 10.6A2 2 0 0012 15a2 2 0 001.4-.6M6.7 6.7C4.6 8.1 3 10 3 10s3.5 6 9 6c1.5 0 2.9-.4 4.1-1M17.3 17.3C19.4 15.9 21 14 21 14s-3.5-6-9-6c-1 0-1.9.2-2.7.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
          </svg>
          <svg v-else width="18" height="18" viewBox="0 0 24 24" fill="none">
            <path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6z" stroke="currentColor" stroke-width="1.5" />
            <circle cx="12" cy="12" r="2.5" stroke="currentColor" stroke-width="1.5" />
          </svg>
        </button>
      </div>

      <div class="login-options">
        <label class="remember-label">
          <input v-model="rememberMe" type="checkbox">
          {{ t('auth.rememberMe') }}
        </label>
        <a
          class="forgot-link"
          href="https://myaccount.google.com/apppasswords"
          target="_blank"
          rel="noopener noreferrer"
        >
          {{ t('auth.forgotPassword') }}
        </a>
      </div>

      <button type="submit" class="btn-signin" :disabled="loading">
        <span class="btn-signin-text">{{ loading ? t('auth.pleaseWait') : t('auth.signIn') }}</span>
        <svg v-if="!loading" class="btn-signin-arrow" width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
      </button>
    </form>

    <div class="login-divider">
      <span />
      <small>{{ t('auth.orContinue') }}</small>
      <span />
    </div>

    <button
      type="button"
      class="btn-google"
      :disabled="loading || !googleLoginConfigured"
      :title="googleLoginConfigured ? '' : t('auth.googleNotConfigured')"
      @click="$emit('google-login'); handleLogin()"
    >
      <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
        <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 01-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z" />
        <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
        <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" />
        <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
      </svg>
      {{ t('auth.continueGoogle') }}
    </button>

    <div class="login-stats">
      <div class="stat-box">
        <span class="stat-icon" aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
            <rect x="3" y="5" width="18" height="14" rx="2" stroke="currentColor" stroke-width="1.5" />
            <path d="M3 9h18" stroke="currentColor" stroke-width="1.5" />
          </svg>
        </span>
        <span class="stat-value">1.2M+</span>
        <span class="stat-label">{{ t('auth.emailsProcessed') }}</span>
      </div>
      <div class="stat-box">
        <span class="stat-icon" aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
            <path d="M12 3l7 3v5c0 4.4-2.8 8.5-7 10-4.2-1.5-7-5.6-7-10V6l7-3z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" />
            <path d="M9 12l2 2 4-4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </span>
        <span class="stat-value">98.7%</span>
        <span class="stat-label">{{ t('auth.detectionAccuracy') }}</span>
      </div>
      <div class="stat-box">
        <span class="stat-icon" aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
            <circle cx="9" cy="8" r="3" stroke="currentColor" stroke-width="1.5" />
            <circle cx="17" cy="9" r="2.5" stroke="currentColor" stroke-width="1.5" />
            <path d="M3 20c0-3 2.7-5.5 6-5.5s6 2.5 6 5.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
          </svg>
        </span>
        <span class="stat-value">5,000+</span>
        <span class="stat-label">{{ t('auth.studentsUsing') }}</span>
      </div>
    </div>
  </div>
</template>
