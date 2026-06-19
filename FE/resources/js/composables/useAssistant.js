import { computed, onMounted, onUnmounted, reactive, ref } from 'vue';

import { useCalendar } from './useCalendar';
import { useI18n } from './useI18n';
import { setSessionExpiredHandler } from '../services/apiClient';
import {
  fetchChatComposeDraftRequest,
  fetchChatCalendarDraftRequest,
  fetchChatEmailsRequest,
  fetchChatStatusRequest,
  fetchEmailBodyRequest,
  fetchEmailsRequest,
  fetchGoogleAuthConfigRequest,
  fetchTemplatesRequest,
  loadProfileRequest,
  loginRequest,
  logoutRequest,
  previewComposeRequest,
  saveProfileRequest,
  sendChatRequest,
  sendComposeRequest,
  startGoogleLoginRequest,
  validateSessionRequest,
} from '../services/assistantService';

const SESSION_KEY = 'vku_session_token';
const INBOX_DAYS_KEY = 'vku_inbox_days';
const INBOX_POLL_MS = 3 * 60 * 1000;
const INBOX_DAY_OPTIONS = [1, 3, 5];

function readStoredInboxDays() {
  const stored = Number(localStorage.getItem(INBOX_DAYS_KEY));
  return INBOX_DAY_OPTIONS.includes(stored) ? stored : 5;
}

function emailKey(email) {
  return email.imap_id || `${email.subject}|${email.time}|${email.sender_email}`;
}

const WEEK_LIST_INTENT_RE = /(danh\s*s[aá]ch|li[eê]t\s*k[eê]|xem|hi[eê]n|show|list).{0,24}(mail|email|th[uư])|(mail|email).{0,24}(tu[aầ]n|week|7\s*ng[aà]y)|t[aấ]t\s*c[aả]\s*(mail|email)/iu;
const CHAT_INFO_QUESTION_RE = /ai\s+(là\s+|la\s+)?(người|nguoi)?\s*(gửi|gui|sender|from)|(người|nguoi)\s*(gửi|gui|sender|from)|(mail|email|th[uư])\s*n[aà]y\s*(ai|là\s*g[iì]|noi\s*gi)|t[oó]m\s*t[aắ]t|tom\s*tat|n[oộ]i\s*dung|noi\s*dung|hỏi\s*về|deadline|hạn\s*nào/iu;
const COMPOSE_INTENT_RE = /(?:viết|vi[eê]t|soạn|so[aạ]n|t[aạ]o|draft|compose|nhờ).{0,40}(?:mail|email|th[uư])|(?:mail|email|th[uư]).{0,30}(?:cho|đến|tr[aả]\s*lời|reply)|(?:^|\s)(?:hãy\s+|giúp\s+(?:em\s+)?|muốn\s+)?g[uử]i\s+(?:mail|email)/iu;
const CANCEL_DRAFT_RE = /h[uủ]y\s*nh[aá]p|bỏ\s*nh[aá]p|xóa\s*nh[aá]p/i;
const NEW_DRAFT_RE = /so[aạ]n\s*mail\s*mới|vi[eê]t\s*mail\s*kh[aá]c|mail\s*mới/i;
const CALENDAR_INTENT_RE = /(?:ghi|th[eê]m|đặt|dat|tạo|tao|nhắc|nhac|lưu|luu).{0,28}(?:lịch|lich|calendar|sự\s*kiện)|(?:lịch|lich|calendar).{0,28}(?:ghi|th[eê]m|đặt|dat|tạo|tao|nhắc|nhac)|deadline.{0,32}(?:lịch|lich|calendar)|(?:nhắc|nhac)\s+tôi/iu;
const CALENDAR_QUESTION_RE = /(?:xem|ki[eể]m\s*tra|li[eê]t\s*k[eê]|có).{0,24}(?:lịch|lich|calendar|sự\s*kiện)|(?:lịch|lich|calendar).{0,24}(?:hôm\s*nay|tu[aầ]n|tháng).{0,20}(?:có|gì)|(?:sự\s*kiện).{0,20}(?:nào|nao)/iu;
const CANCEL_CALENDAR_DRAFT_RE = /h[uủ]y\s*(?:lịch|lich|sự\s*kiện|nhắc)|bỏ\s*(?:lịch|lich|sự\s*kiện)/i;
const NEW_CALENDAR_DRAFT_RE = /(?:lịch|lich|calendar)\s*mới/i;

function isCalendarIntent(text) {
  const cleaned = (text || '').trim();
  if (!cleaned || CALENDAR_QUESTION_RE.test(cleaned)) {
    return false;
  }
  return CALENDAR_INTENT_RE.test(cleaned);
}

function isWeekListIntent(text) {
  return WEEK_LIST_INTENT_RE.test((text || '').trim());
}

function isComposeIntent(text) {
  const cleaned = (text || '').trim();
  if (!cleaned || CHAT_INFO_QUESTION_RE.test(cleaned)) {
    return false;
  }
  return COMPOSE_INTENT_RE.test(cleaned);
}

export function useAssistant() {
  const { t } = useI18n();
  const activeTab = ref('dashboard');
  const loading = ref(false);
  const googleLoginConfigured = ref(false);
  const chatConfigured = ref(false);
  const chatLoading = ref(false);
  const chatMessages = ref([]);
  const chatSelectedEmail = ref(null);
  const chatPendingDraft = ref(null);
  const chatPendingCalendarEvent = ref(null);
  const inboxFocusImapId = ref('');
  const message = reactive({ type: '', text: '' });

  const auth = reactive({
    email: '',
    app_password: '',
    session_token: '',
    loggedIn: false,
  });

  const inbox = reactive({
    emails: [],
    days: readStoredInboxDays(),
    limit: 50,
    lastSyncedAt: null,
    refreshing: false,
  });

  let inboxPollTimer = null;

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

  const studentProfile = reactive({
    student_name: '',
    student_id: '',
    home_class: '',
    class_module: '',
    course_name: '',
    phone: '',
    default_lecturer_email: '',
    default_lecturer_name: '',
  });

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
    if (!error?.response) {
      if (error?.code === 'ECONNABORTED') {
        return t('auth.serverTimeout');
      }
      return t('auth.serverUnreachable');
    }
    return error.response.data?.detail || fallback;
  }

  function clearAuthState() {
    auth.loggedIn = false;
    auth.session_token = '';
    auth.app_password = '';
    sessionStorage.removeItem(SESSION_KEY);
    inbox.emails = [];
    inbox.lastSyncedAt = null;
    inbox.refreshing = false;
    draft.value = null;
    chatMessages.value = [];
    chatSelectedEmail.value = null;
    chatPendingDraft.value = null;
    chatPendingCalendarEvent.value = null;
    stopInboxPolling();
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

  function stopInboxPolling() {
    if (inboxPollTimer) {
      clearInterval(inboxPollTimer);
      inboxPollTimer = null;
    }
  }

  function startInboxPolling() {
    stopInboxPolling();
    inboxPollTimer = setInterval(() => {
      if (auth.loggedIn) {
        fetchInbox({ silent: true, background: true });
      }
    }, INBOX_POLL_MS);
  }

  function handleVisibilityChange() {
    if (document.visibilityState === 'visible' && auth.loggedIn) {
      fetchInbox({ silent: true, background: true });
    }
  }

  async function fetchInbox({ silent = false, background = false } = {}) {
    if (!silent) {
      clearMessage();
    }
    if (!auth.loggedIn) {
      if (!silent) {
        setMessage('danger', t('auth.needLogin'));
      }
      return;
    }

    const previousKeys = new Set(inbox.emails.map(emailKey));

    if (background) {
      inbox.refreshing = true;
    } else {
      loading.value = true;
    }

    try {
      const { data } = await fetchEmailsRequest({
        session_token: auth.session_token,
        days: inbox.days,
        limit: inbox.limit,
      });
      const nextEmails = data.emails || [];

      if (background && previousKeys.size > 0) {
        const newCount = nextEmails.filter((email) => !previousKeys.has(emailKey(email))).length;
        if (newCount > 0) {
          setMessage('success', t('inbox.newMail', { count: newCount }));
        }
      }

      inbox.emails = nextEmails;
      inbox.lastSyncedAt = new Date().toISOString();

      if (!silent && !background) {
        const messageKey = inbox.days === 1 ? 'auth.loadInboxOkToday' : 'auth.loadInboxOk';
        setMessage(
          'success',
          t(messageKey, { count: inbox.emails.length, days: inbox.days }),
        );
      }
    } catch (error) {
      if (!background) {
        setMessage('danger', getApiError(error, t('auth.loadInboxFail')));
      }
    } finally {
      if (background) {
        inbox.refreshing = false;
      } else {
        loading.value = false;
      }
    }
  }

  async function setInboxDays(days) {
    if (!INBOX_DAY_OPTIONS.includes(days) || inbox.days === days) {
      return;
    }

    inbox.days = days;
    localStorage.setItem(INBOX_DAYS_KEY, String(days));
    await fetchInbox({ silent: false });
  }

  async function loadEmailBody(imapId) {
    if (!auth.session_token || !imapId) {
      throw new Error('Missing session or email id');
    }
    const { data } = await fetchEmailBodyRequest({
      session_token: auth.session_token,
      imap_id: imapId,
    });
    return data.body || '';
  }

  function applyProfileToComposeForm(profile = studentProfile) {
    composeForm.student_name = profile.student_name || '';
    composeForm.student_id = profile.student_id || '';
    composeForm.home_class = profile.home_class || '';
    composeForm.class_module = profile.class_module || '';
    composeForm.course_name = profile.course_name || '';
    composeForm.lecturer_email = profile.default_lecturer_email || composeForm.lecturer_email;
    composeForm.lecturer_name = profile.default_lecturer_name || composeForm.lecturer_name;
  }

  function applyProfilePayload(profile) {
    studentProfile.student_name = profile.student_name || '';
    studentProfile.student_id = profile.student_id || '';
    studentProfile.home_class = profile.home_class || '';
    studentProfile.class_module = profile.class_module || '';
    studentProfile.course_name = profile.course_name || '';
    studentProfile.phone = profile.phone || '';
    studentProfile.default_lecturer_email = profile.default_lecturer_email || '';
    studentProfile.default_lecturer_name = profile.default_lecturer_name || '';
    applyProfileToComposeForm(studentProfile);
  }

  async function loadProfile() {
    if (!auth.loggedIn || !auth.session_token) {
      return;
    }

    try {
      const { data } = await loadProfileRequest({ session_token: auth.session_token });
      applyProfilePayload(data.profile || {});
    } catch {
      // Profile is optional; ignore load errors here.
    }
  }

  async function saveProfile(profilePayload) {
    if (!auth.loggedIn || !auth.session_token) {
      setMessage('danger', t('auth.needLogin'));
      return;
    }

    clearMessage();
    loading.value = true;
    try {
      const { data } = await saveProfileRequest({
        session_token: auth.session_token,
        ...profilePayload,
      });
      applyProfilePayload(data.profile || profilePayload);
      setMessage('success', t('profile.saved'));
    } catch (error) {
      setMessage('danger', getApiError(error, t('profile.saveFailed')));
    } finally {
      loading.value = false;
    }
  }

  async function bootstrapSessionData({ silentInbox = true } = {}) {
    if (!auth.loggedIn || !auth.session_token) {
      return;
    }

    await loadProfile();
    await fetchInbox({ silent: silentInbox });
    await calendarApi.refreshStatus();
    if (calendarApi.calendar.connected) {
      await calendarApi.loadCalendarEvents();
    }
  }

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
      await bootstrapSessionData({ silentInbox: true });
      startInboxPolling();
      setMessage('success', t('auth.loginSuccess'));
    } catch (error) {
      setMessage('danger', getApiError(error, t('auth.loginFailed')));
    } finally {
      loading.value = false;
    }
  }

  async function loginWithGoogle() {
    clearMessage();
    if (!googleLoginConfigured.value) {
      setMessage('danger', t('auth.googleNotConfigured'));
      return;
    }

    loading.value = true;
    try {
      const { data } = await startGoogleLoginRequest();
      window.location.href = data.auth_url;
    } catch (error) {
      setMessage('danger', getApiError(error, t('auth.googleLoginFailed')));
      loading.value = false;
    }
  }

  async function handleGoogleLoginReturn() {
    const params = new URLSearchParams(window.location.search);
    const status = params.get('login');
    if (!status) {
      return false;
    }

    if (status === 'success') {
      const token = params.get('session_token');
      if (token) {
        auth.session_token = token;
        sessionStorage.setItem(SESSION_KEY, token);
        auth.loggedIn = true;
        await validateSession();
        activeTab.value = 'dashboard';
        await bootstrapSessionData({ silentInbox: true });
        startInboxPolling();
        setMessage('success', t('auth.googleLoginSuccess'));
      }
    } else if (status === 'error') {
      const detail = params.get('detail');
      setMessage(
        'danger',
        detail ? decodeURIComponent(detail) : t('auth.googleLoginFailed'),
      );
    }

    params.delete('login');
    params.delete('session_token');
    params.delete('reason');
    params.delete('detail');
    const next = `${window.location.pathname}${params.toString() ? `?${params}` : ''}`;
    window.history.replaceState({}, '', next);
    return status === 'success';
  }

  function logout() {
    if (auth.session_token) {
      logoutRequest({ session_token: auth.session_token }).catch(() => {});
    }
    clearAuthState();
    auth.email = '';
    setMessage('success', t('auth.loggedOut'));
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
    if (!draft.value?.to?.trim()) {
      setMessage('danger', t('chat.composeMissingTo'));
      return;
    }

    loading.value = true;
    try {
      await sendComposeRequest({
        session_token: auth.session_token,
        to_email: draft.value.to.trim(),
        subject: draft.value.subject || '',
        body: draft.value.body || '',
      });
      draft.value = { to: '', cc: '', bcc: '', subject: '', body: '' };
      setMessage('success', t('auth.sendOk'));
    } catch (error) {
      setMessage('danger', getApiError(error, t('auth.sendFail')));
    } finally {
      loading.value = false;
    }
  }

  function ensureComposeDraft() {
    if (!draft.value) {
      draft.value = { to: '', cc: '', bcc: '', subject: '', body: '' };
    }
  }

  function updateComposeDraft(payload) {
    draft.value = {
      to: payload?.to ?? draft.value?.to ?? '',
      cc: payload?.cc ?? draft.value?.cc ?? '',
      bcc: payload?.bcc ?? draft.value?.bcc ?? '',
      subject: payload?.subject ?? draft.value?.subject ?? '',
      body: payload?.body ?? draft.value?.body ?? '',
    };
  }

  function discardComposeDraft() {
    draft.value = { to: '', cc: '', bcc: '', subject: '', body: '' };
  }

  function pushChatAssistantMessage(data) {
    chatMessages.value.push({
      role: 'assistant',
      text: data.answer,
      sources: data.sources || [],
      pickableEmails: data.pickable_emails || data.pickableEmails || [],
    });
  }

  function buildReplyMeta(replyTo) {
    if (!replyTo) return null;
    return {
      role: replyTo.role,
      label: replyTo.label,
      snippet: replyTo.snippet,
    };
  }

  function buildMessageWithReply(text, replyTo) {
    if (!replyTo?.text && !replyTo?.snippet) return text;
    const quoted = replyTo.text || replyTo.snippet;
    return `[Trả lời: "${quoted}"]\n${text}`;
  }

  function findPickableEmailById(imapId) {
    if (!imapId) return null;
    for (let i = chatMessages.value.length - 1; i >= 0; i -= 1) {
      const emails = chatMessages.value[i].pickableEmails;
      if (!emails?.length) continue;
      const match = emails.find((item) => item.imap_id === imapId);
      if (match) return match;
    }
    return null;
  }

  function resolveReplyToImapId(replyTo = null) {
    if (chatSelectedEmail.value?.imap_id) {
      return chatSelectedEmail.value.imap_id;
    }
    if (replyTo?.pickableEmails?.length === 1 && replyTo.pickableEmails[0]?.imap_id) {
      return replyTo.pickableEmails[0].imap_id;
    }
    for (let i = chatMessages.value.length - 1; i >= 0; i -= 1) {
      const msg = chatMessages.value[i];
      if (msg.role === 'assistant' && msg.pickableEmails?.length === 1 && msg.pickableEmails[0]?.imap_id) {
        return msg.pickableEmails[0].imap_id;
      }
      if (msg.role === 'user') {
        break;
      }
    }
    return null;
  }

  function focusChatEmail(email) {
    if (!email?.imap_id) return;
    chatSelectedEmail.value = email;
    inboxFocusImapId.value = email.imap_id;
  }

  async function sendChat(payload) {
    const text = typeof payload === 'string' ? payload : payload?.text;
    const replyTo = typeof payload === 'object' ? payload?.replyTo : null;
    const cleaned = (text || '').trim();
    if (!cleaned) return;

    if (!auth.loggedIn || !auth.session_token) {
      setMessage('danger', t('auth.needLogin'));
      return;
    }

    const replyMeta = buildReplyMeta(replyTo);

    if (replyTo?.emailDraft) {
      chatPendingDraft.value = {
        ...replyTo.emailDraft,
        draftId: replyTo.draftId || chatPendingDraft.value?.draftId,
      };
    }
    if (replyTo?.calendarDraft) {
      chatPendingCalendarEvent.value = {
        ...replyTo.calendarDraft,
        draftId: replyTo.draftId || chatPendingCalendarEvent.value?.draftId,
      };
    }

    if (CANCEL_CALENDAR_DRAFT_RE.test(cleaned) && chatPendingCalendarEvent.value) {
      chatMessages.value.push({ role: 'user', text: cleaned, replyTo: replyMeta });
      clearChatPendingCalendar(true);
      return;
    }

    if (CANCEL_DRAFT_RE.test(cleaned) && chatPendingDraft.value) {
      chatMessages.value.push({ role: 'user', text: cleaned, replyTo: replyMeta });
      clearChatPendingDraft(true);
      return;
    }

    if (!chatSelectedEmail.value?.imap_id && isWeekListIntent(cleaned)) {
      await loadChatWeekEmails(cleaned);
      return;
    }

    if (
      chatPendingCalendarEvent.value
      && !NEW_CALENDAR_DRAFT_RE.test(cleaned)
      && !CANCEL_CALENDAR_DRAFT_RE.test(cleaned)
      && !isCalendarIntent(cleaned)
    ) {
      await reviseChatCalendarDraft(cleaned, replyMeta);
      return;
    }

    if (
      chatPendingDraft.value
      && !NEW_DRAFT_RE.test(cleaned)
      && !CANCEL_DRAFT_RE.test(cleaned)
      && !(!chatSelectedEmail.value?.imap_id && isWeekListIntent(cleaned))
    ) {
      await reviseChatEmailDraft(cleaned, replyMeta);
      return;
    }

    if (isCalendarIntent(cleaned) && !chatPendingCalendarEvent.value) {
      await requestChatCalendarDraft(cleaned, { reset: true });
      return;
    }

    if (isComposeIntent(cleaned) && !chatPendingDraft.value) {
      await requestChatEmailDraft(cleaned, { reset: true, replyTo });
      return;
    }

    chatMessages.value.push({ role: 'user', text: cleaned, replyTo: replyMeta });
    chatLoading.value = true;

    try {
      const payload = {
        session_token: auth.session_token,
        message: buildMessageWithReply(cleaned, replyTo),
      };
      if (chatSelectedEmail.value?.imap_id) {
        payload.focus_imap_id = chatSelectedEmail.value.imap_id;
      }
      const { data } = await sendChatRequest(payload);
      pushChatAssistantMessage(data);
    } catch (error) {
      const detail = getApiError(error, t('chat.failed'));
      chatMessages.value.push({
        role: 'assistant',
        text: detail,
        sources: [],
      });
    } finally {
      chatLoading.value = false;
    }
  }

  async function loadChatWeekEmails(displayText = '') {
    if (!auth.loggedIn || !auth.session_token) {
      setMessage('danger', t('auth.needLogin'));
      return;
    }

    const userText = (displayText || t('chat.weekListRequest')).trim();
    chatMessages.value.push({ role: 'user', text: userText });
    chatLoading.value = true;

    try {
      const { data } = await fetchChatEmailsRequest({
        session_token: auth.session_token,
        days: 7,
      });
      const emails = data?.emails || [];
      pushChatAssistantMessage({
        answer: emails.length
          ? t('chat.weekListIntro', { count: emails.length, days: data?.days || 7 })
          : t('chat.weekListEmpty'),
        sources: [],
        pickable_emails: emails,
      });
    } catch (error) {
      chatMessages.value.push({
        role: 'assistant',
        text: getApiError(error, t('chat.weekListFailed')),
        sources: [],
      });
    } finally {
      chatLoading.value = false;
    }
  }

  function selectChatEmail(email) {
    focusChatEmail(email);
  }

  function clearInboxFocus() {
    inboxFocusImapId.value = '';
  }

  function clearChatEmailFocus() {
    chatSelectedEmail.value = null;
  }

  function buildEmailDraftFromApi(draft) {
    return {
      to: draft?.to_email || '',
      to_name: draft?.to_name || '',
      subject: draft?.subject || '',
      body: draft?.body || '',
    };
  }

  function buildApiDraftFromEmail(emailDraft) {
    return {
      to_email: emailDraft?.to || '',
      to_name: emailDraft?.to_name || '',
      subject: emailDraft?.subject || '',
      body: emailDraft?.body || '',
    };
  }

  function pushDraftAssistantMessage(summary, emailDraft) {
    const draftId = `draft-${Date.now()}`;
    chatPendingDraft.value = { ...emailDraft, draftId };
    chatPendingCalendarEvent.value = null;
    chatMessages.value.push({
      role: 'assistant',
      text: summary,
      emailDraft: { ...emailDraft },
      draftId,
      awaitingConfirm: true,
      sources: [],
    });
  }

  function clearChatPendingDraft(notify = false) {
    chatPendingDraft.value = null;
    if (notify) {
      chatMessages.value.push({
        role: 'assistant',
        text: t('chat.draftCancelled'),
        sources: [],
      });
    }
  }

  function selectChatDraft(payload) {
    if (!payload?.emailDraft) return;
    chatPendingDraft.value = {
      ...payload.emailDraft,
      draftId: payload.draftId,
    };
    chatMessages.value.push({
      role: 'assistant',
      text: t('chat.draftSelected', { subject: payload.emailDraft.subject || t('chat.draftUntitled') }),
      sources: [],
    });
  }

  function promptDraftAddRecipient(payload) {
    selectChatDraft(payload);
    chatMessages.value.push({
      role: 'assistant',
      text: t('chat.askRecipient'),
      sources: [],
    });
  }

  function promptDraftRevise(payload) {
    selectChatDraft(payload);
    chatMessages.value.push({
      role: 'assistant',
      text: t('chat.askRevision'),
      sources: [],
    });
  }

  function buildCalendarDraftFromApi(draft) {
    return {
      title: draft?.title || '',
      description: draft?.description || '',
      start: draft?.start || '',
      end: draft?.end || '',
      all_day: draft?.all_day !== false,
    };
  }

  function buildApiDraftFromCalendar(calendarDraft) {
    return {
      title: calendarDraft?.title || '',
      description: calendarDraft?.description || '',
      start: calendarDraft?.start || '',
      end: calendarDraft?.end || '',
      all_day: calendarDraft?.all_day !== false,
    };
  }

  function formatCalendarWhen(calendarDraft) {
    if (!calendarDraft?.start) return '';
    if (calendarDraft.all_day) {
      return calendarDraft.start.slice(0, 10);
    }
    return calendarDraft.start.replace('T', ' ').slice(0, 16);
  }

  function pushCalendarAssistantMessage(summary, calendarDraft, options = {}) {
    const draftId = `cal-${Date.now()}`;
    chatPendingCalendarEvent.value = { ...calendarDraft, draftId };
    chatPendingDraft.value = null;
    chatMessages.value.push({
      role: 'assistant',
      text: summary,
      calendarDraft: { ...calendarDraft },
      draftId,
      awaitingConfirm: true,
      calendarConnected: options.calendarConnected !== false,
      sources: [],
    });
  }

  function clearChatPendingCalendar(notify = false) {
    chatPendingCalendarEvent.value = null;
    if (notify) {
      chatMessages.value.push({
        role: 'assistant',
        text: t('chat.calendarDraftCancelled'),
        sources: [],
      });
    }
  }

  function selectChatCalendarDraft(payload) {
    if (!payload?.calendarDraft) return;
    chatPendingCalendarEvent.value = {
      ...payload.calendarDraft,
      draftId: payload.draftId,
    };
    chatMessages.value.push({
      role: 'assistant',
      text: t('chat.calendarDraftSelected', { title: payload.calendarDraft.title || t('chat.calendarUntitled') }),
      sources: [],
    });
  }

  function promptCalendarRevise(payload) {
    selectChatCalendarDraft(payload);
    chatMessages.value.push({
      role: 'assistant',
      text: t('chat.calendarAskRevision'),
      sources: [],
    });
  }

  async function requestChatCalendarDraft(instruction, options = {}) {
    const cleaned = instruction.trim();
    if (!cleaned) return;

    if (!auth.loggedIn || !auth.session_token) {
      setMessage('danger', t('auth.needLogin'));
      return;
    }

    if (!chatConfigured.value) {
      chatMessages.value.push({ role: 'user', text: cleaned });
      chatMessages.value.push({
        role: 'assistant',
        text: t('chat.calendarNeedsAi'),
        sources: [],
      });
      return;
    }

    if (options.reset) {
      chatPendingCalendarEvent.value = null;
      chatPendingDraft.value = null;
    }

    chatMessages.value.push({ role: 'user', text: cleaned });
    chatLoading.value = true;

    try {
      const payload = {
        session_token: auth.session_token,
        instruction: cleaned,
      };
      if (chatSelectedEmail.value?.imap_id) {
        payload.focus_imap_id = chatSelectedEmail.value.imap_id;
      }
      const { data } = await fetchChatCalendarDraftRequest(payload);
      const calendarDraft = buildCalendarDraftFromApi(data.draft);
      let summary = data.summary || t('chat.calendarDraftReady');
      if (!data.calendar_connected) {
        summary = `${summary}\n\n${t('chat.calendarNotConnected')}`;
      }
      pushCalendarAssistantMessage(summary, calendarDraft, {
        calendarConnected: data.calendar_connected,
      });
    } catch (error) {
      chatMessages.value.push({
        role: 'assistant',
        text: getApiError(error, t('chat.calendarDraftFailed')),
        sources: [],
      });
    } finally {
      chatLoading.value = false;
    }
  }

  async function reviseChatCalendarDraft(instruction, replyMeta = null) {
    const cleaned = instruction.trim();
    if (!cleaned || !chatPendingCalendarEvent.value) return;

    if (!auth.loggedIn || !auth.session_token) {
      setMessage('danger', t('auth.needLogin'));
      return;
    }

    chatMessages.value.push({ role: 'user', text: cleaned, replyTo: replyMeta });
    chatLoading.value = true;

    try {
      const current = chatPendingCalendarEvent.value;
      const { data } = await fetchChatCalendarDraftRequest({
        session_token: auth.session_token,
        instruction: buildMessageWithReply(cleaned, replyMeta ? { snippet: replyMeta.snippet, text: replyMeta.snippet } : null),
        previous_draft: buildApiDraftFromCalendar(current),
      });
      const calendarDraft = buildCalendarDraftFromApi(data.draft);
      let summary = data.summary || t('chat.calendarDraftRevised');
      if (!data.calendar_connected) {
        summary = `${summary}\n\n${t('chat.calendarNotConnected')}`;
      }
      pushCalendarAssistantMessage(summary, calendarDraft, {
        calendarConnected: data.calendar_connected,
      });
    } catch (error) {
      chatMessages.value.push({
        role: 'assistant',
        text: getApiError(error, t('chat.calendarDraftFailed')),
        sources: [],
      });
    } finally {
      chatLoading.value = false;
    }
  }

  async function confirmChatCalendarEvent(calendarDraft) {
    if (!calendarDraft?.title?.trim() || !calendarDraft?.start?.trim()) {
      setMessage('danger', t('chat.calendarMissingFields'));
      return;
    }

    if (!calendarApi.calendar.connected) {
      setMessage('danger', t('chat.calendarNotConnected'));
      activeTab.value = 'calendar';
      return;
    }

    if (!auth.loggedIn || !auth.session_token) {
      setMessage('danger', t('auth.needLogin'));
      return;
    }

    chatLoading.value = true;
    try {
      const created = await calendarApi.createCalendarEvent(
        {
          title: calendarDraft.title,
          description: calendarDraft.description || '',
          start: calendarDraft.start,
          end: calendarDraft.end || '',
          all_day: calendarDraft.all_day !== false,
        },
        { notify: false },
      );
      if (created) {
        chatMessages.value.push({
          role: 'assistant',
          text: t('chat.calendarAdded', { title: calendarDraft.title }),
          sources: [],
        });
        clearChatPendingCalendar(false);
        setMessage('success', t('chat.calendarAdded', { title: calendarDraft.title }));
      } else {
        chatMessages.value.push({
          role: 'assistant',
          text: t('chat.calendarAddFailed'),
          sources: [],
        });
      }
    } catch (error) {
      chatMessages.value.push({
        role: 'assistant',
        text: getApiError(error, t('chat.calendarAddFailed')),
        sources: [],
      });
    } finally {
      chatLoading.value = false;
    }
  }

  async function requestChatEmailDraft(instruction, options = {}) {
    const cleaned = instruction.trim();
    if (!cleaned) return;

    if (!auth.loggedIn || !auth.session_token) {
      setMessage('danger', t('auth.needLogin'));
      return;
    }

    if (!chatConfigured.value) {
      chatMessages.value.push({ role: 'user', text: cleaned });
      chatMessages.value.push({
        role: 'assistant',
        text: t('chat.composeNeedsAi'),
        sources: [],
      });
      return;
    }

    if (options.reset) {
      chatPendingDraft.value = null;
      chatPendingCalendarEvent.value = null;
    }

    chatMessages.value.push({ role: 'user', text: cleaned });
    chatLoading.value = true;

    try {
      const payload = {
        session_token: auth.session_token,
        instruction: cleaned,
      };
      const replyImapId = options.replyToImapId || resolveReplyToImapId(options.replyTo);
      if (replyImapId) {
        payload.reply_to_imap_id = replyImapId;
        if (!chatSelectedEmail.value?.imap_id) {
          const email = findPickableEmailById(replyImapId);
          if (email) {
            focusChatEmail(email);
          }
        }
      }
      const { data } = await fetchChatComposeDraftRequest(payload);
      const emailDraft = buildEmailDraftFromApi(data.draft);
      const summary = data.summary || t('chat.composeDraftReady');
      pushDraftAssistantMessage(
        emailDraft.to ? summary : `${summary}\n\n${t('chat.draftAwaitingRecipient')}`,
        emailDraft,
      );
    } catch (error) {
      chatMessages.value.push({
        role: 'assistant',
        text: getApiError(error, t('chat.composeDraftFailed')),
        sources: [],
      });
    } finally {
      chatLoading.value = false;
    }
  }

  async function reviseChatEmailDraft(instruction, replyMeta = null) {
    const cleaned = instruction.trim();
    if (!cleaned || !chatPendingDraft.value) return;

    if (!auth.loggedIn || !auth.session_token) {
      setMessage('danger', t('auth.needLogin'));
      return;
    }

    chatMessages.value.push({ role: 'user', text: cleaned, replyTo: replyMeta });
    chatLoading.value = true;

    try {
      const current = chatPendingDraft.value;
      const { data } = await fetchChatComposeDraftRequest({
        session_token: auth.session_token,
        instruction: buildMessageWithReply(cleaned, replyMeta ? { snippet: replyMeta.snippet, text: replyMeta.snippet } : null),
        previous_draft: buildApiDraftFromEmail(current),
      });
      const emailDraft = buildEmailDraftFromApi(data.draft);
      pushDraftAssistantMessage(data.summary || t('chat.draftRevised'), emailDraft);
    } catch (error) {
      chatMessages.value.push({
        role: 'assistant',
        text: getApiError(error, t('chat.composeDraftFailed')),
        sources: [],
      });
    } finally {
      chatLoading.value = false;
    }
  }

  function openChatDraftInCompose(emailDraft) {
    if (!emailDraft) return;
    draft.value = {
      to: emailDraft.to || '',
      subject: emailDraft.subject || '',
      body: emailDraft.body || '',
    };
    activeTab.value = 'compose';
    setMessage('success', t('chat.composeOpened'));
  }

  async function sendChatDraft(emailDraft) {
    if (!emailDraft?.to?.trim()) {
      setMessage('danger', t('chat.composeMissingTo'));
      return;
    }
    draft.value = {
      to: emailDraft.to.trim(),
      subject: emailDraft.subject || '',
      body: emailDraft.body || '',
    };
    await sendDraft();
    clearChatPendingDraft(false);
    chatMessages.value.push({
      role: 'assistant',
      text: t('chat.composeSent'),
      sources: [],
    });
  }

  async function syncInboxForChat() {
    await fetchInbox({ silent: true });
    setMessage('success', t('chat.inboxSynced'));
  }

  async function switchTab(tab) {
    activeTab.value = tab;
    if (tab === 'compose') {
      if (Object.keys(templates.value).length === 0) {
        await loadTemplates();
      }
      ensureComposeDraft();
    }
    if (tab === 'inbox' && auth.loggedIn) {
      await fetchInbox({ silent: true, background: true });
    } else if (tab === 'dashboard' && auth.loggedIn && inbox.emails.length === 0) {
      await fetchInbox({ silent: true });
    }
    if ((tab === 'dashboard' || tab === 'calendar') && auth.loggedIn) {
      await calendarApi.refreshStatus();
      if (calendarApi.calendar.connected) {
        await calendarApi.loadCalendarEvents();
      }
    }
  }

  onMounted(async () => {
    document.addEventListener('visibilitychange', handleVisibilityChange);

    try {
      const { data } = await fetchGoogleAuthConfigRequest();
      googleLoginConfigured.value = Boolean(data?.configured);
    } catch {
      googleLoginConfigured.value = false;
    }

    try {
      const { data } = await fetchChatStatusRequest();
      chatConfigured.value = Boolean(data?.configured);
    } catch {
      chatConfigured.value = false;
    }

    await calendarApi.fetchConfig();
    await handleGoogleLoginReturn();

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
      await bootstrapSessionData({ silentInbox: true });
      startInboxPolling();
    }
  });

  onUnmounted(() => {
    document.removeEventListener('visibilitychange', handleVisibilityChange);
    stopInboxPolling();
  });

  return {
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
    requestChatEmailDraft,
    reviseChatEmailDraft,
    selectChatDraft,
    promptDraftAddRecipient,
    promptDraftRevise,
    clearChatPendingDraft,
    requestChatCalendarDraft,
    reviseChatCalendarDraft,
    confirmChatCalendarEvent,
    clearChatPendingCalendar,
    selectChatCalendarDraft,
    promptCalendarRevise,
    openChatDraftInCompose,
    sendChatDraft,
    syncInboxForChat,
    logout,
    fetchInbox,
    loadEmailBody,
    setInboxDays,
    inboxDayOptions: INBOX_DAY_OPTIONS,
    previewCompose,
    sendDraft,
    updateComposeDraft,
    discardComposeDraft,
    loadProfile,
    saveProfile,
    switchTab,
    clearMessage,
    calendar: calendarApi.calendar,
    connectGoogleCalendar: calendarApi.connectGoogleCalendar,
    disconnectGoogleCalendar: calendarApi.disconnectGoogleCalendar,
    syncCalendar: calendarApi.syncCalendar,
    createCalendarEvent: calendarApi.createCalendarEvent,
    deleteCalendarEvent: calendarApi.deleteCalendarEvent,
  };
}
