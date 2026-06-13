<script setup>
import { computed, reactive, ref, watch } from 'vue';

import { useI18n } from '../composables/useI18n';

const props = defineProps({
  templateEntries: {
    type: Array,
    required: true,
  },
  composeForm: {
    type: Object,
    required: true,
  },
  draft: {
    type: Object,
    default: null,
  },
  auth: {
    type: Object,
    required: true,
  },
  loading: {
    type: Boolean,
    required: true,
  },
});

const emit = defineEmits(['preview-compose', 'send-draft', 'update-draft', 'discard-draft']);

const { t } = useI18n();

const showTemplates = ref(false);
const showCc = ref(false);
const showBcc = ref(false);

const fields = reactive({
  to: '',
  cc: '',
  bcc: '',
  subject: '',
  body: '',
});

let syncingFromDraft = false;

function syncFromDraft(source) {
  syncingFromDraft = true;
  fields.to = source?.to || '';
  fields.cc = source?.cc || '';
  fields.bcc = source?.bcc || '';
  fields.subject = source?.subject || '';
  fields.body = source?.body || '';
  syncingFromDraft = false;
}

watch(
  () => props.draft,
  (value) => {
    syncFromDraft(value);
    if (value?.cc) showCc.value = true;
    if (value?.bcc) showBcc.value = true;
  },
  { immediate: true, deep: true },
);

function pushDraftUpdate() {
  emit('update-draft', {
    to: fields.to.trim(),
    cc: fields.cc.trim(),
    bcc: fields.bcc.trim(),
    subject: fields.subject.trim(),
    body: fields.body,
  });
}

watch(fields, () => {
  if (syncingFromDraft) return;
  pushDraftUpdate();
}, { deep: true });

const canSend = computed(
  () => props.auth.loggedIn && fields.to.trim().length > 0 && !props.loading,
);

function handleSend() {
  pushDraftUpdate();
  emit('send-draft');
}

function handleDiscard() {
  fields.to = '';
  fields.cc = '';
  fields.bcc = '';
  fields.subject = '';
  fields.body = '';
  showCc.value = false;
  showBcc.value = false;
  emit('discard-draft');
}

function handleApplyTemplate() {
  emit('preview-compose');
}
</script>

<template>
  <section class="gmail-compose">
    <header class="gmail-compose__titlebar">
      <h2 class="gmail-compose__title">{{ t('compose.newMessage') }}</h2>
      <div class="gmail-compose__titlebar-actions">
        <button
          type="button"
          class="gmail-compose__text-btn"
          :class="{ 'gmail-compose__text-btn--active': showTemplates }"
          @click="showTemplates = !showTemplates"
        >
          {{ t('compose.templates') }}
        </button>
        <button
          type="button"
          class="gmail-compose__icon-btn"
          :title="t('compose.discard')"
          @click="handleDiscard"
        >
          {{ t('compose.discard') }}
        </button>
      </div>
    </header>

    <div v-if="templateEntries.length === 0" class="gmail-compose__empty">
      {{ t('compose.emptyTemplates') }}
    </div>

    <div v-else-if="showTemplates" class="gmail-compose__templates">
      <div class="gmail-compose__templates-grid">
        <div class="field-full">
          <label>{{ t('compose.template') }}</label>
          <select v-model="composeForm.template_key">
            <option v-for="[key, item] in templateEntries" :key="key" :value="key">
              {{ item.name }}
            </option>
          </select>
        </div>
        <div>
          <label>{{ t('compose.lecturerEmail') }}</label>
          <input v-model="composeForm.lecturer_email" type="email" />
        </div>
        <div>
          <label>{{ t('compose.lecturerName') }}</label>
          <input v-model="composeForm.lecturer_name" type="text" />
        </div>
        <div>
          <label>{{ t('compose.studentName') }}</label>
          <input v-model="composeForm.student_name" type="text" />
        </div>
        <div>
          <label>{{ t('compose.studentId') }}</label>
          <input v-model="composeForm.student_id" type="text" />
        </div>
        <div>
          <label>{{ t('compose.homeClass') }}</label>
          <input v-model="composeForm.home_class" type="text" />
        </div>
        <div>
          <label>{{ t('compose.courseName') }}</label>
          <input v-model="composeForm.course_name" type="text" />
        </div>
        <div>
          <label>{{ t('compose.classModule') }}</label>
          <input v-model="composeForm.class_module" type="text" />
        </div>
        <div class="field-full">
          <label>{{ t('compose.reason') }}</label>
          <textarea v-model="composeForm.reason" rows="2" />
        </div>
      </div>
      <button
        type="button"
        class="gmail-compose__apply-template"
        :disabled="loading || !auth.loggedIn"
        @click="handleApplyTemplate"
      >
        {{ loading ? t('compose.working') : t('compose.applyTemplate') }}
      </button>
    </div>

    <div class="gmail-compose__fields">
      <div class="gmail-field gmail-field--from">
        <span class="gmail-field__label">{{ t('compose.from') }}</span>
        <span class="gmail-field__value">{{ auth.email || t('compose.fromPlaceholder') }}</span>
      </div>

      <div class="gmail-field">
        <span class="gmail-field__label">{{ t('compose.to') }}</span>
        <input
          v-model="fields.to"
          type="email"
          class="gmail-field__input"
          :placeholder="t('compose.toPlaceholder')"
          autocomplete="off"
        />
        <div class="gmail-field__links">
          <button
            type="button"
            class="gmail-field__link"
            :class="{ 'is-active': showCc }"
            @click="showCc = !showCc"
          >
            {{ t('compose.cc') }}
          </button>
          <button
            type="button"
            class="gmail-field__link"
            :class="{ 'is-active': showBcc }"
            @click="showBcc = !showBcc"
          >
            {{ t('compose.bcc') }}
          </button>
        </div>
      </div>

      <div v-if="showCc" class="gmail-field">
        <span class="gmail-field__label">{{ t('compose.cc') }}</span>
        <input
          v-model="fields.cc"
          type="email"
          class="gmail-field__input"
          :placeholder="t('compose.ccPlaceholder')"
          autocomplete="off"
        />
      </div>

      <div v-if="showBcc" class="gmail-field">
        <span class="gmail-field__label">{{ t('compose.bcc') }}</span>
        <input
          v-model="fields.bcc"
          type="email"
          class="gmail-field__input"
          :placeholder="t('compose.bccPlaceholder')"
          autocomplete="off"
        />
      </div>

      <div class="gmail-field gmail-field--subject">
        <input
          v-model="fields.subject"
          type="text"
          class="gmail-field__input"
          :placeholder="t('compose.subjectPlaceholder')"
        />
      </div>

      <textarea
        v-model="fields.body"
        class="gmail-compose__body"
        :placeholder="t('compose.bodyPlaceholder')"
      />
    </div>

    <footer class="gmail-compose__footer">
      <button
        type="button"
        class="gmail-send-btn"
        :disabled="!canSend"
        @click="handleSend"
      >
        {{ t('compose.send') }}
      </button>
      <span class="gmail-compose__footer-hint">{{ t('compose.footerHint') }}</span>
    </footer>
  </section>
</template>
