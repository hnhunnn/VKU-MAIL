<script setup>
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
</script>

<template>
  <div class="card compose-card border-0">
    <div class="card-body p-4">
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
          <button class="btn preview-btn" :disabled="loading || !auth.loggedIn" @click="$emit('preview-compose')">Preview</button>
        </div>
      </div>

      <div v-if="draft" class="mt-4 draft-box">
        <p><strong>To:</strong> {{ draft.to }}</p>
        <p><strong>Subject:</strong> {{ draft.subject }}</p>
        <label class="form-label"><strong>Body:</strong></label>
        <textarea class="form-control mb-3" rows="10" :value="draft.body" readonly></textarea>
        <button class="btn send-btn" :disabled="loading || !auth.loggedIn" @click="$emit('send-draft')">Send</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.compose-card {
  border-radius: 18px;
  box-shadow: 0 16px 34px rgba(15, 23, 42, 0.08);
}

.preview-btn {
  background: linear-gradient(90deg, #b9814e, #9a6d3f);
  color: #fff;
  border: none;
  border-radius: 8px;
  padding-inline: 1rem;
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
