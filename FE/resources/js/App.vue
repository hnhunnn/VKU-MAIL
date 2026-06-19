<script setup>
import { computed, ref } from 'vue';
import AppAlertModal from './components/AppAlertModal.vue';
import { useAssistant } from './composables/useAssistant';
import { useI18n } from './composables/useI18n';
import FloatingChatWidget from './components/FloatingChatWidget.vue';
import CalendarPage from './pages/CalendarPage.vue';
import ComposePage from './pages/ComposePage.vue';
import DashboardPage from './pages/DashboardPage.vue';
import InboxPage from './pages/InboxPage.vue';
import LoginPage from './pages/LoginPage.vue';
import ProfilePage from './pages/ProfilePage.vue';
import SystemIntroPage from './pages/SystemIntroPage.vue';
import { apiBaseUrl } from './services/apiClient';
import '../css/app-alert.css';
import '../css/dashboard-shell.css';
import '../css/dashboard-panels.css';
import '../css/compose-gmail.css';
import '../css/floating-chat.css';

const { locale, t, toggleLocale } = useI18n();

const guestView = ref('intro');
const THEME_KEY = 'vku_dashboard_theme';
const isDayMode = ref(localStorage.getItem(THEME_KEY) === 'day');

function toggleTheme() {
  isDayMode.value = !isDayMode.value;
  localStorage.setItem(THEME_KEY, isDayMode.value ? 'day' : 'night');
}

const {
  activeTab,
  loading,
  message,
  auth,
  inbox,
  inboxFocusImapId,
  composeForm,
  draft,
  studentProfile,
  templateEntries,
  login,
  loginWithGoogle,
  googleLoginConfigured,
  chatConfigured,
  chatLoading,
  chatMessages,
  chatSelectedEmail,
  chatPendingDraft,
  chatPendingCalendarEvent,
  sendChat,
  loadChatWeekEmails,
  selectChatEmail,
  clearInboxFocus,
  clearChatEmailFocus,
  openChatDraftInCompose,
  sendChatDraft,
  selectChatDraft,
  promptDraftAddRecipient,
  promptDraftRevise,
  clearChatPendingDraft,
  selectChatCalendarDraft,
  promptCalendarRevise,
  confirmChatCalendarEvent,
  clearChatPendingCalendar,
  syncInboxForChat,
  logout,
  fetchInbox,
  loadEmailBody,
  setInboxDays,
  previewCompose,
  sendDraft,
  updateComposeDraft,
  discardComposeDraft,
  saveProfile,
  switchTab,
  clearMessage,
  calendar,
  connectGoogleCalendar,
  disconnectGoogleCalendar,
  syncCalendar,
  createCalendarEvent,
  deleteCalendarEvent,
} = useAssistant();

const navItems = computed(() => [
  { key: 'dashboard', label: t('nav.home'), icon: 'home' },
  { key: 'calendar', label: t('nav.calendar'), icon: 'calendar' },
  { key: 'inbox', label: t('nav.inbox'), icon: 'inbox' },
  { key: 'compose', label: t('nav.compose'), icon: 'compose' },
]);

const pageMeta = computed(() => {
  if (activeTab.value === 'compose') {
    return {
      title: t('pages.composeTitle'),
      subtitle: t('pages.composeSub'),
    };
  }
  if (activeTab.value === 'inbox') {
    return {
      title: t('pages.inboxTitle'),
      subtitle: t('pages.inboxSub'),
    };
  }
  if (activeTab.value === 'calendar') {
    return {
      title: t('pages.calendarTitle'),
      subtitle: t('pages.calendarSub'),
    };
  }
  if (activeTab.value === 'profile') {
    return {
      title: t('pages.profileTitle'),
      subtitle: t('pages.profileSub'),
    };
  }
  return null;
});

const langToggleLabel = computed(() => (locale.value === 'vi' ? 'EN' : 'VI'));

const inboxCount = computed(() => inbox.emails.length);
const dashBrandLogoUrl = '/images/dash-brand-logo.png';
</script>

<template>
  <SystemIntroPage
    v-if="!auth.loggedIn && guestView === 'intro'"
    @go-login="guestView = 'login'"
  />

  <LoginPage
    v-else-if="!auth.loggedIn"
    :auth="auth"
    :loading="loading"
    :message="message"
    :api-base-url="apiBaseUrl"
    :google-login-configured="googleLoginConfigured"
    @login="login"
    @google-login="loginWithGoogle"
    @back-to-intro="guestView = 'intro'"
  />

  <div v-else class="vku-app" :class="{ 'vku-app--day': isDayMode }">
    <aside class="dash-sidebar">
      <div class="dash-brand" aria-hidden="true">
        <img
          class="dash-brand-logo"
          :src="dashBrandLogoUrl"
          alt=""
          width="46"
          height="46"
        >
      </div>

      <nav class="dash-nav" aria-label="Main navigation">
        <button
          v-for="item in navItems"
          :key="item.key"
          type="button"
          class="dash-nav-btn"
          :class="{ active: activeTab === item.key }"
          :title="item.label"
          @click="switchTab(item.key)"
        >
          <svg v-if="item.icon === 'home'" width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path d="M4 10.5L12 4l8 6.5V20a1 1 0 01-1 1h-5v-6H10v6H5a1 1 0 01-1-1v-9.5z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" />
          </svg>
          <svg v-else-if="item.icon === 'calendar'" width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <rect x="4" y="5" width="16" height="15" rx="2" stroke="currentColor" stroke-width="1.5" />
            <path d="M8 3v4M16 3v4M4 10h16" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
          </svg>
          <svg v-else-if="item.icon === 'inbox'" width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <rect x="3" y="5" width="18" height="14" rx="2" stroke="currentColor" stroke-width="1.5" />
            <path d="M3 9l9 6 9-6" stroke="currentColor" stroke-width="1.5" />
          </svg>
          <svg v-else width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path d="M4 6h16M4 12h10M4 18h14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
          </svg>
          <span v-if="item.key === 'inbox' && inboxCount > 0" class="dash-nav-badge">{{ inboxCount }}</span>
        </button>
      </nav>

      <div class="dash-sidebar-foot">
        <button
          type="button"
          class="dash-nav-btn"
          :class="{ active: activeTab === 'profile' }"
          :title="t('nav.profile')"
          @click="switchTab('profile')"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <circle cx="12" cy="8" r="3.5" stroke="currentColor" stroke-width="1.5" />
            <path d="M5 20c1.2-3 3.6-4.5 7-4.5s5.8 1.5 7 4.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
          </svg>
        </button>
        <button
          type="button"
          class="dash-nav-btn dash-lang-btn"
          :title="t('common.language')"
          @click="toggleLocale"
        >
          <span class="dash-lang-label">{{ langToggleLabel }}</span>
        </button>
        <button
          type="button"
          class="dash-nav-btn"
          :title="isDayMode ? t('common.switchNight') : t('common.switchDay')"
          @click="toggleTheme"
        >
          <svg v-if="isDayMode" width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <circle cx="12" cy="12" r="4.5" stroke="currentColor" stroke-width="1.6" />
            <path
              d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
            />
          </svg>
          <svg v-else width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path
              d="M20 14.5A8.5 8.5 0 019.5 4 7 7 0 1020 14.5z"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linejoin="round"
            />
          </svg>
        </button>
        <button
          type="button"
          class="dash-nav-btn"
          :title="t('common.signOut')"
          :disabled="loading"
          @click="logout"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
            <path d="M16 17l5-5-5-5M21 12H9" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </button>
      </div>
    </aside>

    <main class="dash-main">
      <header v-if="pageMeta" class="dash-page-head">
        <h1 class="dash-page-title">{{ pageMeta.title }}</h1>
        <p class="dash-page-sub">{{ pageMeta.subtitle }}</p>
      </header>

      <AppAlertModal :message="message" @close="clearMessage" />

      <DashboardPage
        v-if="activeTab === 'dashboard'"
        :inbox="inbox"
        :auth="auth"
        :calendar="calendar"
        :loading="loading"
        :is-day-mode="isDayMode"
        @fetch-inbox="fetchInbox"
        @switch-tab="switchTab"
      />

      <CalendarPage
        v-else-if="activeTab === 'calendar'"
        :inbox="inbox"
        :calendar="calendar"
        :loading="loading"
        :is-day-mode="isDayMode"
        @connect-google="connectGoogleCalendar"
        @disconnect-google="disconnectGoogleCalendar"
        @sync-calendar="syncCalendar"
        @create-event="createCalendarEvent"
        @delete-event="deleteCalendarEvent"
      />

      <InboxPage
        v-else-if="activeTab === 'inbox'"
        :inbox="inbox"
        :auth="auth"
        :loading="loading"
        :load-email-body="loadEmailBody"
        :focus-imap-id="inboxFocusImapId"
        @fetch-inbox="fetchInbox"
        @change-days="setInboxDays"
        @focus-handled="clearInboxFocus"
      />

      <ComposePage
        v-else-if="activeTab === 'compose'"
        :template-entries="templateEntries"
        :compose-form="composeForm"
        :draft="draft"
        :auth="auth"
        :loading="loading"
        @preview-compose="previewCompose"
        @send-draft="sendDraft"
        @update-draft="updateComposeDraft"
        @discard-draft="discardComposeDraft"
      />

      <ProfilePage
        v-else-if="activeTab === 'profile'"
        :profile="studentProfile"
        :auth="auth"
        :loading="loading"
        @save-profile="saveProfile"
      />
    </main>

    <FloatingChatWidget
      :messages="chatMessages"
      :loading="chatLoading"
      :configured="chatConfigured"
      :auth="auth"
      :selected-email="chatSelectedEmail"
      :pending-draft-id="chatPendingDraft?.draftId || ''"
      :pending-calendar-draft-id="chatPendingCalendarEvent?.draftId || ''"
      @send="sendChat"
      @sync-inbox="syncInboxForChat"
      @list-week-emails="loadChatWeekEmails"
      @select-email="selectChatEmail"
      @clear-email-focus="clearChatEmailFocus"
      @open-compose-draft="openChatDraftInCompose"
      @send-compose-draft="sendChatDraft"
      @select-draft="selectChatDraft"
      @draft-add-recipient="promptDraftAddRecipient"
      @draft-revise="promptDraftRevise"
      @cancel-draft="clearChatPendingDraft(true)"
      @select-calendar-draft="selectChatCalendarDraft"
      @calendar-revise="promptCalendarRevise"
      @confirm-calendar-draft="confirmChatCalendarEvent"
      @cancel-calendar-draft="clearChatPendingCalendar(true)"
      @connect-calendar="connectGoogleCalendar"
    />
  </div>
</template>
