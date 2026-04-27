<script setup>
defineProps({
  auth: {
    type: Object,
    required: true,
  },
  loading: {
    type: Boolean,
    required: true,
  },
});

defineEmits(['login', 'switch-register']);
</script>

<template>
  <div class="login-card">
    <div class="login-header">
      <h2 class="login-title">Welcome back</h2>
      <p class="login-subtitle">Sign in to access VKU Auto Email Assistant</p>
    </div>

    <div class="login-form-grid">
      <div>
        <input
          v-model="auth.email"
          type="email"
          class="form-control"
          placeholder="Email"
          autocomplete="username"
        />
      </div>
      <div>
        <input
          v-model="auth.password"
          type="password"
          class="form-control"
          placeholder="Password"
          autocomplete="current-password"
        />
      </div>
    </div>

    <div class="login-meta-row">
      <span class="meta-label">&nbsp;</span>
      <a class="meta-link" href="https://myaccount.google.com/apppasswords" target="_blank">Forgot password ?</a>
    </div>

    <div class="divider-row">
      <span></span>
      <small>or</small>
      <span></span>
    </div>

    <button type="button" class="google-button">
      Login with Google
    </button>

    <div class="login-actions">
      <button class="btn btn-login" :disabled="loading" @click="$emit('login')">
        {{ loading ? 'Please wait...' : 'Login' }}
      </button>
    </div>

    <p class="login-footnote">
      Don't have an account?
      <button type="button" class="switch-link" @click="$emit('switch-register')">Sign up</button>
    </p>
    <div class="social-row">
      <span class="social-icon">f</span>
      <span class="social-icon">x</span>
      <span class="social-icon">in</span>
      <span class="social-icon">ig</span>
    </div>
  </div>
</template>

<style scoped>
.login-card {
  background: transparent;
  border: none;
  padding: 0;
  box-shadow: none;
}

.login-header {
  margin-bottom: 1.15rem;
}

.login-title {
  margin: 0 0 0.2rem;
  font-size: clamp(2.15rem, 3.2vw, 3rem);
  line-height: 1.06;
  letter-spacing: -0.02em;
  font-weight: 700;
  color: #111827;
}

.login-subtitle {
  margin: 0;
  color: #6b7280;
  font-size: 0.96rem;
}

.login-form-grid {
  display: grid;
  gap: 0.72rem;
}

.form-control {
  border-radius: 9px;
  border: 1px solid #e3e5ea;
  min-height: 46px;
  padding: 0.65rem 0.9rem;
  font-size: 0.92rem;
}

.form-control:focus {
  border-color: #d2d7e0;
  box-shadow: 0 0 0 0.14rem rgba(148, 163, 184, 0.14);
}

.login-meta-row {
  margin-top: 0.62rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
}

.meta-label {
  font-size: 0.78rem;
  color: transparent;
}

.meta-link {
  font-size: 0.78rem;
  color: #9a6d3f;
  text-decoration: none;
}

.meta-link:hover {
  text-decoration: underline;
}

.divider-row {
  margin: 0.95rem 0 0.85rem;
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  gap: 0.6rem;
  align-items: center;
  color: #9ca3af;
}

.divider-row span {
  height: 1px;
  background: #e5e7eb;
}

.google-button {
  width: 100%;
  border-radius: 10px;
  min-height: 46px;
  border: 1px solid #e3e5ea;
  background: #ffffff;
  color: #4b5563;
  font-weight: 500;
}

.google-button:hover {
  background: #f9fafb;
}

.login-actions {
  margin-top: 1rem;
}

.btn-login {
  width: 100%;
  border: none;
  min-height: 50px;
  border-radius: 999px;
  color: #ffffff;
  font-weight: 600;
  background: linear-gradient(90deg, #b9814e, #9a6d3f);
}

.btn-login:hover {
  filter: brightness(0.97);
}

.btn-login:disabled {
  opacity: 0.75;
}

.login-footnote {
  margin: 1rem 0 0;
  text-align: center;
  color: #8b93a7;
  font-size: 0.76rem;
}

.switch-link {
  border: none;
  background: transparent;
  color: #9a6d3f;
  font-weight: 600;
  margin-left: 0.2rem;
  padding: 0;
}

.social-row {
  margin-top: 0.9rem;
  display: flex;
  justify-content: center;
  gap: 0.7rem;
}

.social-icon {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 1px solid #d9dee8;
  display: grid;
  place-items: center;
  font-size: 0.74rem;
  font-weight: 700;
  color: #4b5563;
  background: #ffffff;
  box-shadow: 0 6px 14px rgba(15, 23, 42, 0.08);
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}

.social-icon:nth-child(1) {
  color: #1877f2;
}

.social-icon:nth-child(2) {
  color: #111827;
}

.social-icon:nth-child(3) {
  color: #0a66c2;
}

.social-icon:nth-child(4) {
  color: #e4405f;
}

.social-icon:hover {
  transform: translateY(-1px);
  box-shadow: 0 10px 18px rgba(15, 23, 42, 0.12);
}
</style>
