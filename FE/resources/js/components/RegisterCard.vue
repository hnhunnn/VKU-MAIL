<script setup>
import { reactive } from 'vue';

const form = reactive({
  fullName: '',
  studentId: '',
  email: '',
  appPassword: '',
  accountPassword: '',
  confirmAccountPassword: '',
});

const errorMessage = reactive({
  text: '',
});

const props = defineProps({
  loading: {
    type: Boolean,
    required: true,
  },
});

const emit = defineEmits(['register', 'switch-login']);

function submitRegister() {
  errorMessage.text = '';
  if (!form.email || !form.appPassword || !form.accountPassword) {
    errorMessage.text = 'Email, app password and account password are required.';
    return;
  }
  if (form.accountPassword !== form.confirmAccountPassword) {
    errorMessage.text = 'Account password confirmation does not match.';
    return;
  }

  emit('register', {
    fullName: form.fullName,
    studentId: form.studentId,
    email: form.email,
    appPassword: form.appPassword,
    accountPassword: form.accountPassword,
  });
}
</script>

<template>
  <div class="login-card">
    <div class="login-header">
      <h2 class="login-title">Create account</h2>
      <p class="login-subtitle">Register to start using VKU Auto Email Assistant</p>
    </div>

    <div class="login-form-grid">
      <input v-model="form.fullName" type="text" class="form-control" placeholder="Full name" autocomplete="name" />
      <input v-model="form.studentId" type="text" class="form-control" placeholder="Student ID" />
      <input v-model="form.email" type="email" class="form-control" placeholder="Email" autocomplete="username" />
      <input v-model="form.appPassword" type="password" class="form-control" placeholder="Gmail app password" autocomplete="new-password" />
      <input v-model="form.accountPassword" type="password" class="form-control" placeholder="Create your password" autocomplete="new-password" />
      <input v-model="form.confirmAccountPassword" type="password" class="form-control" placeholder="Confirm your password" autocomplete="new-password" />
    </div>

    <p v-if="errorMessage.text" class="register-error">{{ errorMessage.text }}</p>

    <div class="login-actions">
      <button class="btn btn-login" :disabled="props.loading" @click="submitRegister">
        {{ props.loading ? 'Please wait...' : 'Register' }}
      </button>
    </div>

    <p class="login-footnote">
      Already have an account?
      <button type="button" class="switch-link" @click="emit('switch-login')">Sign in</button>
    </p>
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
  font-size: clamp(2.05rem, 3.2vw, 2.8rem);
  line-height: 1.06;
  letter-spacing: -0.02em;
  font-weight: 700;
  color: #111827;
}

.login-subtitle {
  margin: 0;
  color: #6b7280;
  font-size: 0.95rem;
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

.register-error {
  margin: 0.65rem 0 0;
  color: #dc2626;
  font-size: 0.8rem;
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
  padding: 0;
  margin-left: 0.2rem;
}
</style>
