import { computed, onMounted, reactive, ref } from 'vue';

import { useCalendar } from './useCalendar';
import { useI18n } from './useI18n';
import { setSessionExpiredHandler } from '../services/apiClient';
import {
  fetchEmailsRequest,
  fetchTemplatesRequest,
  loginRequest,
  logoutRequest,
  previewComposeRequest,
  sendComposeRequest,
  validateSessionRequest,
} from '../services/assistantService';

const SESSION_KEY = 'vku_session_token';

export function useAssistant() {
  const { t } = useI18n();
  const activeTab = ref('dashboard');
  const loading = ref(false);
  const message = reactive({ type: '', text: '' });

  const auth = reactive({
    email: '',
    app_password: '',
    session_token: '',
    loggedIn: false,
  });

  const inbox = reactive({
    emails: [],
    days: 7,
    limit: 50,
  });

  const templates = ref({});
  const composeForm = reactive({
    template_key: '',
    lecturer_email: '',
    lecturer_name: '',
    student_name: '',
    student_id: '',
    home_class: '',
    course_name: '',
    class_module: '',
    reason: '',
  });
  const draft = ref(null);

  const templateEntries = computed(() => Object.entries(templates.value));

  function setMessage(type, text) {
    message.type = type;
    message.text = text;
  }

  function clearMessage() {
    message.type = '';
    message.text = '';
  }

  function getApiError(error, fallback) {
    return error?.response?.data?.detail || fallback;
  }

  function clearAuthState() {
    auth.loggedIn = false;
    auth.session_token = '';
    auth.app_password = '';
    sessionStorage.removeItem(SESSION_KEY);
    inbox.emails = [];
    draft.value = null;
    calendarApi.calendar.connected = false;
    calendarApi.calendar.events = [];
    calendarApi.calendar.lastSyncedAt = null;
  }

  function handleSessionExpired() {
    clearAuthState();
    setMessage('danger', t('auth.sessionExpired'));
  }

  async function validateSession() {
    if (!auth.session_token) {
      clearAuthState();
      return false;
    }

    try {
      const { data } = await validateSessionRequest({ session_token: auth.session_token });
      auth.email = data.email || auth.email;
      auth.loggedIn = true;
      return true;
    } catch {
      clearAuthState();
      return false;
    }
  }

  setSessionExpiredHandler(handleSessionExpired);

  const calendarApi = useCalendar(
    () => auth,
    () => inbox,
    setMessage,
    getApiError,
    () => loading,
  );

  async function login() {
    clearMessage();
    loading.value = true;
    try {
      const { data } = await loginRequest({
        email: auth.email,
        app_password: auth.app_password,
      });
      auth.loggedIn = true;
      auth.session_token = data.session_token;
      sessionStorage.setItem(SESSION_KEY, data.session_token);
      activeTab.value = 'dashboard';
      await calendarApi.refreshStatus();
      if (calendarApi.calendar.connected) {
        await calendarApi.loadCalendarEvents();
      }
      setMessage('success', t('auth.loginSuccess'));
    } catch (error) {
      setMessage('danger', getApiError(error, t('auth.loginFailed')));
    } finally {
      loading.value = false;
    }
  }

  function logout() {
    if (auth.session_token) {
      logoutRequest({ session_token: auth.session_token }).catch(() => {});
    }
    clearAuthState();
    auth.email = '';
    setMessage('success', t('auth.loggedOut'));
  }

  async function fetchInbox() {
    clearMessage();
    if (!auth.loggedIn) {
      setMessage('danger', t('auth.needLogin'));
      return;
    }

    loading.value = true;
    try {
      const { data } = await fetchEmailsRequest({
        session_token: auth.session_token,
        days: inbox.days,
        limit: inbox.limit,
      });
      inbox.emails = data.emails || [];
      setMessage('success', t('auth.loadInboxOk', { count: inbox.emails.length, days: inbox.days }));
    } catch (error) {
      setMessage('danger', getApiError(error, t('auth.loadInboxFail')));
    } finally {
      loading.value = false;
    }
  }

  async function loadTemplates() {
    clearMessage();
    loading.value = true;
    try {
      const { data } = await fetchTemplatesRequest();
      templates.value = data.templates || {};
      const keys = Object.keys(templates.value);
      if (keys.length > 0 && !composeForm.template_key) {
        composeForm.template_key = keys[0];
      }
    } catch (error) {
      setMessage('danger', getApiError(error, t('auth.loadTemplatesFail')));
    } finally {
      loading.value = false;
    }
  }

  async function previewCompose() {
    clearMessage();
    if (!auth.loggedIn) {
      setMessage('danger', t('auth.needLogin'));
      return;
    }

    loading.value = true;
    try {
      const { data } = await previewComposeRequest(composeForm);
      draft.value = data;
      setMessage('success', t('auth.draftCreated'));
    } catch (error) {
      setMessage('danger', getApiError(error, t('auth.draftCreateFail')));
    } finally {
      loading.value = false;
    }
  }

  async function sendDraft() {
    clearMessage();
    if (!draft.value) {
      setMessage('danger', t('auth.noDraft'));
      return;
    }

    loading.value = true;
    try {
      await sendComposeRequest({
        session_token: auth.session_token,
        to_email: draft.value.to,
        subject: draft.value.subject,
        body: draft.value.body,
      });
      draft.value = null;
      setMessage('success', t('auth.sendOk'));
    } catch (error) {
      setMessage('danger', getApiError(error, t('auth.sendFail')));
    } finally {
      loading.value = false;
    }
  }

  async function switchTab(tab) {
    activeTab.value = tab;
    if (tab === 'compose' && Object.keys(templates.value).length === 0) {
      await loadTemplates();
    }
    if (tab === 'dashboard' && auth.loggedIn) {
      if (inbox.emails.length === 0) {
        await fetchInbox();
      }
      await calendarApi.refreshStatus();
      if (calendarApi.calendar.connected) {
        await calendarApi.loadCalendarEvents();
      }
    }
    if (tab === 'calendar' && auth.loggedIn) {
      await calendarApi.refreshStatus();
      if (calendarApi.calendar.connected) {
        await calendarApi.loadCalendarEvents();
      }
    }
  }

  onMounted(async () => {
    await calendarApi.fetchConfig();

    const savedToken = sessionStorage.getItem(SESSION_KEY);
    if (savedToken) {
      auth.session_token = savedToken;
      const valid = await validateSession();
      if (!valid) {
        setMessage('danger', t('auth.sessionExpired'));
        return;
      }
    }

    const oauthHandled = await calendarApi.handleOAuthReturn();
    if (oauthHandled) {
      activeTab.value = 'calendar';
    }
    if (auth.loggedIn && auth.session_token) {
      await calendarApi.refreshStatus();
      if (calendarApi.calendar.connected) {
        await calendarApi.loadCalendarEvents();
      }
    }
  });

  return {
    activeTab,
    loading,
    message,
    auth,
    inbox,
    composeForm,
    draft,
    templateEntries,
    login,
    logout,
    fetchInbox,
    previewCompose,
    sendDraft,
    switchTab,
    clearMessage,
    calendar: calendarApi.calendar,
    connectGoogleCalendar: calendarApi.connectGoogleCalendar,
    disconnectGoogleCalendar: calendarApi.disconnectGoogleCalendar,
    syncCalendar: calendarApi.syncCalendar,
    deleteCalendarEvent: calendarApi.deleteCalendarEvent,
  };
}
