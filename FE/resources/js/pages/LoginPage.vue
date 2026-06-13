<script setup>
import { computed } from 'vue';
import LoginCard from '../components/LoginCard.vue';
import { useI18n } from '../composables/useI18n';
import '../../css/login-page.css';

const { locale, t, toggleLocale } = useI18n();
const langToggleLabel = computed(() => (locale.value === 'vi' ? 'EN' : 'VI'));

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
  googleLoginConfigured: {
    type: Boolean,
    default: false,
  },
});

defineEmits(['login', 'google-login', 'back-to-intro']);
</script>

<template>
  <section class="vku-login">
    <div class="login-bg" aria-hidden="true" />

    <button type="button" class="login-back" @click="$emit('back-to-intro')">
      {{ t('auth.backIntro') }}
    </button>

    <button
      type="button"
      class="login-lang-btn"
      :title="t('common.language')"
      @click="toggleLocale"
    >
      {{ langToggleLabel }}
    </button>

    <div class="login-center">
      <div
        v-if="message.text"
        :class="['login-alert', `login-alert--${message.type === 'danger' ? 'danger' : 'success'}`]"
        role="alert"
      >
        {{ message.text }}
      </div>

      <LoginCard
        :auth="auth"
        :loading="loading"
        :google-login-configured="googleLoginConfigured"
        @login="$emit('login')"
        @google-login="$emit('google-login')"
      />
    </div>

    <footer class="login-page-footer">
      <p>{{ t('auth.footer') }}</p>
      <p class="footer-links">
        <a href="#privacy">{{ t('auth.privacy') }}</a>
        <span>|</span>
        <a href="#terms">{{ t('auth.terms') }}</a>
      </p>
    </footer>
  </section>
</template>
