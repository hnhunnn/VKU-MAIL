<script setup>
import { useAssistant } from './composables/useAssistant';
import ComposePage from './pages/ComposePage.vue';
import InboxPage from './pages/InboxPage.vue';
import LoginPage from './pages/LoginPage.vue';
import { apiBaseUrl } from './services/apiClient';

const {
  activeTab,
  loading,
  message,
  auth,
  inbox,
  composeForm,
  draft,
  templateEntries,
  login,
  register,
  logout,
  fetchInbox,
  previewCompose,
  sendDraft,
  switchTab,
} = useAssistant();
</script>

<template>
  <LoginPage
    v-if="!auth.loggedIn"
    :auth="auth"
    :loading="loading"
    :message="message"
    :api-base-url="apiBaseUrl"
    @login="login"
    @register="register"
  />

  <div v-else class="app-shell container py-4">
    <div class="app-topbar">
      <div>
        <h3 class="mb-0 app-title">VKU Student Assistant</h3>
        <span class="app-subtitle">Signed in as {{ auth.email }}</span>
      </div>
      <div class="d-flex align-items-center gap-2">
        <span class="api-chip">Connected</span>
        <button class="btn btn-outline-danger btn-sm px-3" :disabled="loading" @click="logout">Logout</button>
      </div>
    </div>

    <div v-if="message.text" :class="`alert alert-${message.type} app-alert`">{{ message.text }}</div>

    <ul class="nav nav-pills app-tabs mb-3">
      <li class="nav-item">
        <button class="nav-link" :class="{ active: activeTab === 'inbox' }" @click="switchTab('inbox')">Inbox</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{ active: activeTab === 'compose' }" @click="switchTab('compose')">Compose</button>
      </li>
    </ul>

    <InboxPage
      v-if="activeTab === 'inbox'"
      :inbox="inbox"
      :auth="auth"
      :loading="loading"
      @fetch-inbox="fetchInbox"
    />

    <ComposePage
      v-else
      :template-entries="templateEntries"
      :compose-form="composeForm"
      :draft="draft"
      :auth="auth"
      :loading="loading"
      @preview-compose="previewCompose"
      @send-draft="sendDraft"
    />
  </div>
</template>

<style scoped>
.app-shell {
  max-width: 1160px;
}

.app-topbar {
  margin-bottom: 1rem;
  border-radius: 18px;
  border: 1px solid #e5e7eb;
  background: #ffffff;
  padding: 1rem 1.15rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  box-shadow: 0 10px 24px rgba(15, 23, 42, 0.06);
}

.app-title {
  font-weight: 700;
  letter-spacing: -0.01em;
  color: #111827;
}

.app-subtitle {
  color: #6b7280;
  font-size: 0.85rem;
}

.api-chip {
  display: inline-flex;
  align-items: center;
  padding: 0.23rem 0.7rem;
  border-radius: 999px;
  background: #ecfdf3;
  color: #047857;
  font-size: 0.76rem;
  font-weight: 600;
  border: 1px solid #bbf7d0;
}

.app-alert {
  border-radius: 14px;
}

.app-tabs {
  padding: 0.35rem;
  border-radius: 14px;
  border: 1px solid #e5e7eb;
  background: #ffffff;
  box-shadow: 0 8px 22px rgba(15, 23, 42, 0.04);
}

.app-tabs .nav-link {
  border-radius: 10px;
  color: #4b5563;
  font-weight: 600;
}

.app-tabs .nav-link.active {
  background: #9a6d3f;
  color: #ffffff;
}

@media (max-width: 768px) {
  .app-topbar {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
