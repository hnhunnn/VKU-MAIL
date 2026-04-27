<script setup>
defineProps({
  inbox: {
    type: Object,
    required: true,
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

defineEmits(['fetch-inbox']);
</script>

<template>
  <div class="card inbox-card border-0">
    <div class="card-body p-4">
      <div class="d-flex justify-content-between align-items-center mb-3 gap-2 flex-wrap">
        <h5 class="card-title mb-0">Inbox</h5>
        <div class="d-flex gap-2">
          <input v-model.number="inbox.limit" type="number" class="form-control form-control-sm limit-input" min="1" max="20" />
          <button class="btn btn-sm fetch-btn" :disabled="loading || !auth.loggedIn" @click="$emit('fetch-inbox')">Fetch</button>
        </div>
      </div>

      <div v-if="inbox.emails.length === 0" class="empty-inbox">
        <p class="mb-1">No emails loaded yet.</p>
        <small>Click Fetch to get the latest inbox updates.</small>
      </div>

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
</template>

<style scoped>
.inbox-card {
  border-radius: 18px;
  box-shadow: 0 16px 34px rgba(15, 23, 42, 0.08);
}

.limit-input {
  width: 84px;
  border-radius: 8px;
}

.fetch-btn {
  background: linear-gradient(90deg, #b9814e, #9a6d3f);
  color: #fff;
  border: none;
  border-radius: 8px;
  padding-inline: 0.95rem;
}

.fetch-btn:disabled {
  opacity: 0.72;
}

.empty-inbox {
  border-radius: 12px;
  border: 1px dashed #d1d5db;
  padding: 1rem;
  color: #6b7280;
}
</style>
