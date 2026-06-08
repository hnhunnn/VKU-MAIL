import { reactive } from 'vue';

import { useI18n } from './useI18n';
import {
  disconnectCalendarRequest,
  fetchCalendarConfigRequest,
  fetchCalendarStatusRequest,
  listCalendarEventsRequest,
  startCalendarOAuthRequest,
  syncCalendarRequest,
  deleteCalendarEventRequest,
} from '../services/calendarService';

const SESSION_KEY = 'vku_session_token';

export function collectEmailDeadlines(emails) {
  const items = [];
  for (const mail of emails) {
    if (mail.label !== 'Urgent' || !Array.isArray(mail.deadline)) continue;
    for (const deadline of mail.deadline) {
      items.push({
        subject: mail.subject,
        deadline,
        sender_name: mail.sender_name || '',
        sender_email: mail.sender_email || '',
        gmail_link: mail.gmail_link || '',
      });
    }
  }
  return items;
}

export function useCalendar(getAuth, getInbox, setMessage, getApiError, getLoadingRef) {
  const { t } = useI18n();

  const calendar = reactive({
    configured: true,
    connected: false,
    email: '',
    lastSyncedAt: null,
    events: [],
    syncing: false,
  });

  async function fetchConfig() {
    try {
      const { data } = await fetchCalendarConfigRequest();
      calendar.configured = Boolean(data?.configured);
    } catch {
      calendar.configured = false;
    }
  }

  async function refreshStatus() {
    await fetchConfig();

    const auth = getAuth();
    if (!auth.loggedIn || !auth.session_token) {
      calendar.connected = false;
      return;
    }

    try {
      const { data } = await fetchCalendarStatusRequest({ session_token: auth.session_token });
      calendar.configured = Boolean(data?.configured);
      calendar.connected = data.connected;
      calendar.email = data.email || auth.email;
      calendar.lastSyncedAt = data.last_synced_at;
    } catch {
      calendar.connected = false;
    }
  }

  async function connectGoogleCalendar() {
    const auth = getAuth();
    if (!auth.loggedIn || !auth.session_token) {
      setMessage('danger', t('auth.needLogin'));
      return;
    }

    sessionStorage.setItem(SESSION_KEY, auth.session_token);

    try {
      const { data } = await startCalendarOAuthRequest({ session_token: auth.session_token });
      window.location.href = data.auth_url;
    } catch (error) {
      const detail = getApiError(error, '');
      setMessage('danger', detail || t('calendar.connectFail'));
    }
  }

  async function disconnectGoogleCalendar() {
    const auth = getAuth();
    if (!auth.session_token) return;

    try {
      await disconnectCalendarRequest({ session_token: auth.session_token });
      calendar.connected = false;
      calendar.events = [];
      calendar.lastSyncedAt = null;
      setMessage('success', t('calendar.disconnected'));
    } catch (error) {
      setMessage('danger', getApiError(error, t('calendar.disconnectFail')));
    }
  }

  async function loadCalendarEvents() {
    const auth = getAuth();
    if (!auth.session_token || !calendar.connected) return;

    const loading = getLoadingRef();
    loading.value = true;
    try {
      const { data } = await listCalendarEventsRequest({
        session_token: auth.session_token,
        days: 90,
      });
      calendar.events = data.events || [];
    } catch (error) {
      setMessage('danger', getApiError(error, t('calendar.loadFail')));
    } finally {
      loading.value = false;
    }
  }

  async function syncCalendar() {
    const auth = getAuth();
    const inbox = getInbox();
    if (!auth.session_token || !calendar.connected) {
      setMessage('danger', t('calendar.notConnected'));
      return;
    }

    calendar.syncing = true;
    const loading = getLoadingRef();
    loading.value = true;
    try {
      const { data } = await syncCalendarRequest({
        session_token: auth.session_token,
        emails: collectEmailDeadlines(inbox.emails),
      });
      calendar.events = data.events || [];
      calendar.lastSyncedAt = data.last_synced_at;
      setMessage(
        'success',
        t('calendar.syncOk', { pushed: data.pushed_count, pulled: data.pulled_count }),
      );
    } catch (error) {
      setMessage('danger', getApiError(error, t('calendar.syncFail')));
    } finally {
      calendar.syncing = false;
      loading.value = false;
    }
  }

  async function deleteCalendarEvent(eventId) {
    const auth = getAuth();
    if (!auth.session_token) return;

    const loading = getLoadingRef();
    loading.value = true;
    try {
      await deleteCalendarEventRequest({
        session_token: auth.session_token,
        event_id: eventId,
      });
      calendar.events = calendar.events.filter((event) => event.id !== eventId);
      setMessage('success', t('calendar.deleteOk'));
    } catch (error) {
      setMessage('danger', getApiError(error, t('calendar.deleteFail')));
    } finally {
      loading.value = false;
    }
  }

  async function handleOAuthReturn() {
    const params = new URLSearchParams(window.location.search);
    const status = params.get('calendar');
    if (!status) return false;

    if (status === 'connected') {
      const token = sessionStorage.getItem(SESSION_KEY);
      const auth = getAuth();
      if (token && !auth.session_token) {
        auth.session_token = token;
        auth.loggedIn = true;
      }
      await refreshStatus();
      if (calendar.connected) {
        try {
          await loadCalendarEvents();
        } catch {
          // Connected is enough; events can be loaded manually via sync.
        }
        setMessage('success', t('calendar.connected'));
      } else {
        setMessage('danger', t('calendar.connectFail'));
      }
    } else if (status === 'error') {
      const detail = params.get('detail');
      if (detail) {
        setMessage('danger', decodeURIComponent(detail));
      } else {
        setMessage('danger', t('calendar.connectFail'));
      }
    }

    params.delete('calendar');
    params.delete('reason');
    params.delete('detail');
    const next = `${window.location.pathname}${params.toString() ? `?${params}` : ''}`;
    window.history.replaceState({}, '', next);
    return status === 'connected';
  }

  return {
    calendar,
    fetchConfig,
    refreshStatus,
    connectGoogleCalendar,
    disconnectGoogleCalendar,
    loadCalendarEvents,
    syncCalendar,
    deleteCalendarEvent,
    handleOAuthReturn,
  };
}
