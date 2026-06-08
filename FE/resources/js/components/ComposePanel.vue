<script setup>
import { useI18n } from '../composables/useI18n';

defineProps({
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

defineEmits(['preview-compose', 'send-draft']);

const { t } = useI18n();
</script>

<template>
  <section class="compose-shell">
    <header class="compose-toolbar">
      <span class="range-chip">Template-based draft</span>
      <button
        type="button"
        class="preview-btn"
        :disabled="loading || !auth.loggedIn"
        @click="$emit('preview-compose')"
      >
        {{ loading ? 'Working…' : 'Preview email' }}
      </button>
    </header>

    <div v-if="templateEntries.length === 0" class="empty-compose">
      Templates are not loaded yet. Switch to this tab again to retry.
    </div>

      <div class="row g-3">
        <div class="col-md-6">
          <label class="form-label">{{ t('compose.template') }}</label>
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
      </div>

      <div v-if="draft" class="draft-box">
        <p><strong>{{ t('compose.to') }}</strong> {{ draft.to }}</p>
        <p><strong>{{ t('compose.subject') }}</strong> {{ draft.subject }}</p>
        <label class="form-label"><strong>{{ t('compose.body') }}</strong></label>
        <textarea class="form-control mb-3" rows="10" :value="draft.body" readonly></textarea>
        <button class="btn send-btn" :disabled="loading || !auth.loggedIn" @click="$emit('send-draft')">{{ t('compose.send') }}</button>
      </div>
  </section>
</template>

<style scoped>
.compose-shell {
  border-radius: 22px;
  border: 1px solid #e8ecf1;
  background: #ffffff;
  padding: clamp(1.1rem, 2.5vw, 1.6rem);
  box-shadow: 0 18px 40px rgba(15, 23, 42, 0.07);
}

.compose-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.range-chip {
  display: inline-flex;
  align-items: center;
  padding: 0.32rem 0.75rem;
  border-radius: 999px;
  background: #f8fafc;
  border: 1px solid #e5e7eb;
  color: #4b5563;
  font-size: 0.78rem;
  font-weight: 600;
}

.empty-compose {
  margin-bottom: 1rem;
  padding: 0.85rem 1rem;
  border-radius: 12px;
  background: #f8fafc;
  border: 1px dashed #d1d5db;
  color: #6b7280;
  font-size: 0.88rem;
}

.preview-btn {
  background: linear-gradient(90deg, #b9814e, #9a6d3f);
  color: #fff;
  border: none;
  border-radius: 10px;
  padding: 0.55rem 1rem;
  font-size: 0.84rem;
  font-weight: 600;
}

.preview-btn:disabled {
  opacity: 0.72;
}

.draft-box {
  border: 1px solid #e5e7eb;
  border-radius: 14px;
  padding: 1rem;
  background: #f8fafc;
}

.send-btn {
  background: #047857;
  color: #fff;
  border: none;
  border-radius: 8px;
  padding-inline: 1rem;
}

.send-btn:disabled {
  opacity: 0.72;
}
</style>
