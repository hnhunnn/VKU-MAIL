<script setup>
import { computed, reactive, ref } from 'vue';
import axios from 'axios';

const apiBaseUrl = (import.meta.env.VITE_BACKEND_API_URL || 'http://127.0.0.1:8000/api').replace(/\/$/, '');

const activeTab = ref('inbox');
const loading = ref(false);
const message = reactive({ type: '', text: '' });

const auth = reactive({
  email: '',
  app_password: '',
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
    await axios.post(`${apiBaseUrl}/auth/login`, {
      email: auth.email,
      app_password: auth.app_password,
    });
    auth.loggedIn = true;
    setMessage('success', 'Dang nhap thanh cong.');
  } catch (error) {
    setMessage('danger', getApiError(error, 'Dang nhap that bai.'));
  } finally {
    loading.value = false;
  }
}

function logout() {
  auth.loggedIn = false;
  auth.email = '';
  auth.app_password = '';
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
    const { data } = await axios.post(`${apiBaseUrl}/emails/fetch`, {
      email: auth.email,
      app_password: auth.app_password,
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
    const { data } = await axios.get(`${apiBaseUrl}/templates`);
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
    const { data } = await axios.post(`${apiBaseUrl}/compose/preview`, composeForm);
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
    await axios.post(`${apiBaseUrl}/compose/send`, {
      email: auth.email,
      app_password: auth.app_password,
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

const templateEntries = computed(() => Object.entries(templates.value));
</script>

<template>
  <div class="container py-4">
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <h3 class="mb-0">VKU Student Assistant (Vue)</h3>
      <span class="text-muted small">API: {{ apiBaseUrl }}</span>
    </div>

    <div v-if="message.text" :class="`alert alert-${message.type}`">{{ message.text }}</div>

    <div class="card shadow-sm mb-3">
      <div class="card-body">
        <h5 class="card-title">Gmail Login</h5>
        <div class="row g-3">
          <div class="col-md-5">
            <label class="form-label">Gmail</label>
            <input v-model="auth.email" type="email" class="form-control" :disabled="auth.loggedIn" />
          </div>
          <div class="col-md-5">
            <label class="form-label">App Password</label>
            <input v-model="auth.app_password" type="password" class="form-control" :disabled="auth.loggedIn" />
          </div>
          <div class="col-md-2 d-flex align-items-end">
            <button v-if="!auth.loggedIn" class="btn btn-primary w-100" :disabled="loading" @click="login">Login</button>
            <button v-else class="btn btn-outline-danger w-100" :disabled="loading" @click="logout">Logout</button>
          </div>
        </div>
      </div>
    </div>

    <ul class="nav nav-tabs mb-3">
      <li class="nav-item">
        <button class="nav-link" :class="{ active: activeTab === 'inbox' }" @click="switchTab('inbox')">Inbox</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{ active: activeTab === 'compose' }" @click="switchTab('compose')">Compose</button>
      </li>
    </ul>

    <div v-if="activeTab === 'inbox'" class="card shadow-sm">
      <div class="card-body">
        <div class="d-flex justify-content-between align-items-center mb-3">
          <h5 class="card-title mb-0">Inbox</h5>
          <div class="d-flex gap-2">
            <input v-model.number="inbox.limit" type="number" class="form-control form-control-sm" style="width: 80px" min="1" max="20" />
            <button class="btn btn-sm btn-primary" :disabled="loading || !auth.loggedIn" @click="fetchInbox">Fetch</button>
          </div>
        </div>

        <p v-if="inbox.emails.length === 0" class="text-muted mb-0">Chua co email. Bam Fetch de cap nhat.</p>

        <div v-else class="accordion" id="inbox-accordion">
          <div v-for="(email, idx) in inbox.emails" :key="idx" class="accordion-item">
            <h2 class="accordion-header">
              <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" :data-bs-target="`#email-${idx}`">
                [{{ email.label }} {{ Number(email.confidence).toFixed(1) }}%] {{ email.subject }}
              </button>
            </h2>
            <div :id="`email-${idx}`" class="accordion-collapse collapse" data-bs-parent="#inbox-accordion">
              <div class="accordion-body">
                <p><strong>Time:</strong> {{ email.time }}</p>
                <p><strong>Body:</strong></p>
                <pre class="bg-light p-2 rounded pre-wrap">{{ email.body }}</pre>
                <p><a :href="email.gmail_link" target="_blank">Open in Gmail</a></p>

                <div class="row">
                  <div class="col-md-6">
                    <p class="mb-1"><strong>Deadline</strong></p>
                    <ul>
                      <li v-for="(item, i) in email.deadline" :key="`d-${i}`">{{ item }}</li>
                      <li v-if="!email.deadline || email.deadline.length === 0">None</li>
                    </ul>
                  </div>
                  <div class="col-md-6">
                    <p class="mb-1"><strong>Money</strong></p>
                    <ul>
                      <li v-for="(item, i) in email.money" :key="`m-${i}`">{{ item }}</li>
                      <li v-if="!email.money || email.money.length === 0">None</li>
                    </ul>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="card shadow-sm">
      <div class="card-body">
        <h5 class="card-title">Compose By Template</h5>

        <div v-if="templateEntries.length === 0" class="text-muted mb-3">
          Chua tai duoc templates. Chuyen qua tab nay de thu tai lai.
        </div>

        <div class="row g-3">
          <div class="col-md-6">
            <label class="form-label">Template</label>
            <select v-model="composeForm.template_key" class="form-select">
              <option v-for="[key, item] in templateEntries" :key="key" :value="key">{{ item.name }}</option>
            </select>
          </div>
          <div class="col-md-6">
            <label class="form-label">Lecturer Email</label>
            <input v-model="composeForm.lecturer_email" type="email" class="form-control" />
          </div>
          <div class="col-md-4">
            <label class="form-label">Student Name</label>
            <input v-model="composeForm.student_name" type="text" class="form-control" />
          </div>
          <div class="col-md-4">
            <label class="form-label">Student ID</label>
            <input v-model="composeForm.student_id" type="text" class="form-control" />
          </div>
          <div class="col-md-4">
            <label class="form-label">Lecturer Name</label>
            <input v-model="composeForm.lecturer_name" type="text" class="form-control" />
          </div>
          <div class="col-md-4">
            <label class="form-label">Home Class</label>
            <input v-model="composeForm.home_class" type="text" class="form-control" />
          </div>
          <div class="col-md-4">
            <label class="form-label">Course Name</label>
            <input v-model="composeForm.course_name" type="text" class="form-control" />
          </div>
          <div class="col-md-4">
            <label class="form-label">Class Module</label>
            <input v-model="composeForm.class_module" type="text" class="form-control" />
          </div>
          <div class="col-12">
            <label class="form-label">Reason</label>
            <textarea v-model="composeForm.reason" rows="3" class="form-control"></textarea>
          </div>
          <div class="col-12">
            <button class="btn btn-primary" :disabled="loading || !auth.loggedIn" @click="previewCompose">Preview</button>
          </div>
        </div>

        <div v-if="draft" class="mt-4 border rounded p-3 bg-light">
          <p><strong>To:</strong> {{ draft.to }}</p>
          <p><strong>Subject:</strong> {{ draft.subject }}</p>
          <label class="form-label"><strong>Body:</strong></label>
          <textarea class="form-control mb-3" rows="10" :value="draft.body" readonly></textarea>
          <button class="btn btn-success" :disabled="loading || !auth.loggedIn" @click="sendDraft">Send</button>
        </div>
      </div>
    </div>
  </div>
</template>
