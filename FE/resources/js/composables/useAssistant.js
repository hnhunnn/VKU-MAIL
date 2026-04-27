import { computed, reactive, ref } from 'vue';

import {
  fetchEmailsRequest,
  fetchTemplatesRequest,
  loginRequest,
  logoutRequest,
  previewComposeRequest,
  registerRequest,
  sendComposeRequest,
} from '../services/assistantService';

export function useAssistant() {
  const activeTab = ref('inbox');
  const loading = ref(false);
  const message = reactive({ type: '', text: '' });

  const auth = reactive({
    email: '',
    password: '',
    session_token: '',
    loggedIn: false,
  });

  const inbox = reactive({
    emails: [],
    limit: 5,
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

  async function login() {
    clearMessage();
    loading.value = true;
    try {
      const { data } = await loginRequest({
        email: auth.email,
        account_password: auth.password,
      });
      auth.loggedIn = true;
      auth.session_token = data.session_token;
      setMessage('success', 'Dang nhap thanh cong.');
    } catch (error) {
      setMessage('danger', getApiError(error, 'Dang nhap that bai.'));
    } finally {
      loading.value = false;
    }
  }

  async function register(payload) {
    clearMessage();
    loading.value = true;
    try {
      await registerRequest({
        email: payload.email,
        account_password: payload.accountPassword,
        gmail_app_password: payload.appPassword,
        full_name: payload.fullName || '',
        student_id: payload.studentId || '',
      });
      auth.email = payload.email;
      auth.password = payload.accountPassword;
      const { data } = await loginRequest({
        email: auth.email,
        account_password: auth.password,
      });
      auth.loggedIn = true;
      auth.session_token = data.session_token;
      setMessage('success', 'Dang ky va dang nhap thanh cong.');
    } catch (error) {
      setMessage('danger', getApiError(error, 'Dang ky that bai.'));
    } finally {
      loading.value = false;
    }
  }

  function logout() {
    if (auth.session_token) {
      logoutRequest({ session_token: auth.session_token }).catch(() => {});
    }
    auth.loggedIn = false;
    auth.email = '';
    auth.password = '';
    auth.session_token = '';
    inbox.emails = [];
    draft.value = null;
    setMessage('success', 'Da dang xuat.');
  }

  async function fetchInbox() {
    clearMessage();
    if (!auth.loggedIn) {
      setMessage('danger', 'Ban can dang nhap truoc.');
      return;
    }

    loading.value = true;
    try {
      const { data } = await fetchEmailsRequest({
        session_token: auth.session_token,
        limit: inbox.limit,
      });
      inbox.emails = data.emails || [];
      setMessage('success', 'Da cap nhat hop thu.');
    } catch (error) {
      setMessage('danger', getApiError(error, 'Khong the tai hop thu.'));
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
      setMessage('danger', getApiError(error, 'Khong the tai danh sach mau email.'));
    } finally {
      loading.value = false;
    }
  }

  async function previewCompose() {
    clearMessage();
    if (!auth.loggedIn) {
      setMessage('danger', 'Ban can dang nhap truoc.');
      return;
    }

    loading.value = true;
    try {
      const { data } = await previewComposeRequest(composeForm);
      draft.value = data;
      setMessage('success', 'Da tao ban nhap email.');
    } catch (error) {
      setMessage('danger', getApiError(error, 'Khong tao duoc ban nhap.'));
    } finally {
      loading.value = false;
    }
  }

  async function sendDraft() {
    clearMessage();
    if (!draft.value) {
      setMessage('danger', 'Chua co ban nhap de gui.');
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
      setMessage('success', 'Gui email thanh cong.');
    } catch (error) {
      setMessage('danger', getApiError(error, 'Gui email that bai.'));
    } finally {
      loading.value = false;
    }
  }

  async function switchTab(tab) {
    activeTab.value = tab;
    if (tab === 'compose' && Object.keys(templates.value).length === 0) {
      await loadTemplates();
    }
  }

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
    register,
    logout,
    fetchInbox,
    previewCompose,
    sendDraft,
    switchTab,
  };
}
