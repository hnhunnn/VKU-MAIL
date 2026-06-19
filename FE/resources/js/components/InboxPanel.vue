<script setup>
import { computed, nextTick, ref, watch } from 'vue';
import { useI18n } from '../composables/useI18n';
import SenderAvatar from './SenderAvatar.vue';

const props = defineProps({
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
  loadEmailBody: {
    type: Function,
    required: true,
  },
  focusImapId: {
    type: String,
    default: '',
  },
});

const emit = defineEmits(['fetch-inbox', 'change-days', 'focus-handled']);

const dayOptions = computed(() => [
  { days: 1, label: t('inbox.today') },
  { days: 3, label: t('inbox.daysShort', { days: 3 }) },
  { days: 5, label: t('inbox.daysShort', { days: 5 }) },
]);

const rangeLabel = computed(() => {
  if (props.inbox.days === 1) {
    return t('inbox.today');
  }
  return t('inbox.lastDays', { days: props.inbox.days });
});

function selectDays(days) {
  if (props.inbox.days === days || props.loading || props.inbox.refreshing) {
    return;
  }
  emit('change-days', days);
}

const { t } = useI18n();
const activeFilter = ref('all');
const expandedIndex = ref(null);
const bodyById = ref({});
const bodyLoadingId = ref('');
const bodyErrors = ref({});

const labelMeta = {
  Urgent: { tone: 'urgent', icon: '!' },
  Info: { tone: 'info', icon: 'i' },
  Spam: { tone: 'spam', icon: '×' },
};

const stats = computed(() => {
  const counts = { Urgent: 0, Info: 0, Spam: 0 };
  for (const email of props.inbox.emails) {
    if (counts[email.label] !== undefined) {
      counts[email.label] += 1;
    }
  }
  return counts;
});

const filters = computed(() => [
  { key: 'all', label: t('inbox.all'), count: props.inbox.emails.length },
  { key: 'Urgent', label: t('inbox.urgent'), count: stats.value.Urgent },
  { key: 'Info', label: t('inbox.info'), count: stats.value.Info },
  { key: 'Spam', label: t('inbox.spam'), count: stats.value.Spam },
]);

const activeFilterLabel = computed(() => {
  const match = filters.value.find((f) => f.key === activeFilter.value);
  return match?.label || activeFilter.value;
});

const filteredEmails = computed(() => {
  if (activeFilter.value === 'all') {
    return props.inbox.emails;
  }
  return props.inbox.emails.filter((email) => email.label === activeFilter.value);
});

function listPreview(email) {
  if (email.deadline?.length) {
    return email.deadline[0];
  }
  const sender = email.sender_name || email.sender_email;
  if (sender) {
    return sender;
  }
  return t('inbox.previewHint');
}

async function focusEmailById(imapId) {
  if (!imapId) {
    return;
  }

  const exists = props.inbox.emails.some((email) => email.imap_id === imapId);
  if (!exists) {
    emit('focus-handled');
    return;
  }

  activeFilter.value = 'all';
  await nextTick();

  const idx = filteredEmails.value.findIndex((email) => email.imap_id === imapId);
  if (idx < 0) {
    emit('focus-handled');
    return;
  }

  await toggleExpand(idx);
  await nextTick();

  const target = document.querySelector(`[data-imap-id="${imapId}"]`);
  target?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  emit('focus-handled');
}

watch(
  () => props.focusImapId,
  (imapId) => {
    if (imapId) {
      focusEmailById(imapId);
    }
  },
  { immediate: true },
);

async function toggleExpand(idx) {
  if (expandedIndex.value === idx) {
    expandedIndex.value = null;
    return;
  }

  expandedIndex.value = idx;
  const email = filteredEmails.value[idx];
  if (!email?.imap_id || bodyById.value[email.imap_id]) {
    return;
  }

  bodyLoadingId.value = email.imap_id;
  delete bodyErrors.value[email.imap_id];
  try {
    bodyById.value[email.imap_id] = await props.loadEmailBody(email.imap_id);
  } catch {
    bodyErrors.value[email.imap_id] = t('inbox.bodyLoadFail');
  } finally {
    bodyLoadingId.value = '';
  }
}

function labelTone(label) {
  return labelMeta[label]?.tone || 'info';
}

function formatConfidence(value) {
  return `${Number(value).toFixed(1)}%`;
}

</script>

<template>
  <section class="inbox-shell">
    <header class="inbox-header">
      <div class="inbox-day-range" role="group" :aria-label="t('inbox.rangeLabel')">
        <button
          v-for="option in dayOptions"
          :key="option.days"
          type="button"
          class="day-range-btn"
          :class="{ 'day-range-btn--active': inbox.days === option.days }"
          :disabled="loading || inbox.refreshing || !auth.loggedIn"
          @click="selectDays(option.days)"
        >
          {{ option.label }}
        </button>
      </div>
      <div class="inbox-actions">
        <span class="range-chip">{{ rangeLabel }}</span>
        <span v-if="inbox.refreshing" class="range-chip range-chip--sync">{{ t('inbox.fetching') }}</span>
        <button
          type="button"
          class="fetch-btn"
          :disabled="loading || inbox.refreshing || !auth.loggedIn"
          @click="$emit('fetch-inbox')"
        >
          {{ loading ? t('inbox.fetching') : t('inbox.refresh') }}
        </button>
      </div>
      <p class="inbox-auto-sync-hint">{{ t('inbox.autoSync') }} · {{ t('inbox.privacyNote') }}</p>
    </header>

    <div v-if="inbox.emails.length > 0" class="stats-row">
      <article class="stat-card stat-card--urgent">
        <span class="stat-value">{{ stats.Urgent }}</span>
        <span class="stat-label">{{ t('inbox.urgent') }}</span>
      </article>
      <article class="stat-card stat-card--info">
        <span class="stat-value">{{ stats.Info }}</span>
        <span class="stat-label">{{ t('inbox.info') }}</span>
      </article>
      <article class="stat-card stat-card--spam">
        <span class="stat-value">{{ stats.Spam }}</span>
        <span class="stat-label">{{ t('inbox.spam') }}</span>
      </article>
    </div>

    <div v-if="inbox.emails.length > 0" class="filter-row">
      <button
        v-for="filter in filters"
        :key="filter.key"
        type="button"
        class="filter-chip"
        :class="{ active: activeFilter === filter.key }"
        @click="activeFilter = filter.key"
      >
        {{ filter.label }}
        <span class="filter-count">{{ filter.count }}</span>
      </button>
    </div>

    <div v-if="inbox.emails.length === 0" class="empty-inbox">
      <p class="empty-title">{{ t('inbox.emptyTitle') }}</p>
      <p class="empty-desc">{{ t('inbox.emptyDesc') }}</p>
      <button
        type="button"
        class="fetch-btn fetch-btn--inline"
        :disabled="loading || !auth.loggedIn"
        @click="$emit('fetch-inbox')"
      >
        {{ loading ? t('inbox.fetching') : t('inbox.load') }}
      </button>
    </div>

    <div v-else-if="filteredEmails.length === 0" class="empty-inbox empty-inbox--compact">
      <p class="empty-title">{{ t('inbox.emptyFilter', { filter: activeFilterLabel }) }}</p>
      <p class="empty-desc">{{ t('inbox.emptyFilterDesc') }}</p>
    </div>

    <ul v-else class="email-list">
      <li
        v-for="(email, idx) in filteredEmails"
        :key="email.imap_id || `${email.subject}-${idx}`"
        class="email-item"
        :class="{
          expanded: expandedIndex === idx,
          'email-item--focused': focusImapId && email.imap_id === focusImapId,
        }"
        :data-imap-id="email.imap_id"
      >
        <button type="button" class="email-summary" @click="toggleExpand(idx)">
          <div class="email-summary-main">
            <SenderAvatar
              :name="email.sender_name"
              :email="email.sender_email"
              :avatar-url="email.avatar_url"
              :size="40"
            />
            <span class="label-badge" :class="`label-badge--${labelTone(email.label)}`">
              {{ email.label }}
            </span>
            <div class="email-text">
              <h3 class="email-subject">{{ email.subject }}</h3>
              <p class="email-preview">{{ listPreview(email) }}</p>
            </div>
          </div>
          <div class="email-summary-meta">
            <span class="confidence-pill">{{ formatConfidence(email.confidence) }}</span>
            <span class="expand-icon">{{ expandedIndex === idx ? '−' : '+' }}</span>
          </div>
        </button>

        <div v-if="expandedIndex === idx" class="email-detail">
          <div class="detail-grid">
            <div class="detail-block">
              <p class="detail-label">{{ t('inbox.received') }}</p>
              <p class="detail-value">{{ email.time || t('inbox.unknown') }}</p>
            </div>
            <div class="detail-block">
              <p class="detail-label">{{ t('inbox.classification') }}</p>
              <p class="detail-value">{{ email.label }} · {{ formatConfidence(email.confidence) }} {{ t('inbox.confidence') }}</p>
            </div>
          </div>

          <div class="detail-body">
            <p class="detail-label">{{ t('inbox.message') }}</p>
            <p v-if="bodyLoadingId === email.imap_id" class="body-status">{{ t('inbox.bodyLoading') }}</p>
            <p v-else-if="bodyErrors[email.imap_id]" class="body-status body-status--error">{{ bodyErrors[email.imap_id] }}</p>
            <pre v-else-if="bodyById[email.imap_id]" class="body-content">{{ bodyById[email.imap_id] }}</pre>
            <p v-else class="body-status">{{ t('inbox.previewHint') }}</p>
          </div>

          <div v-if="email.label === 'Urgent'" class="insight-grid">
            <div class="insight-card">
              <p class="detail-label">{{ t('inbox.deadlines') }}</p>
              <ul v-if="email.deadline?.length" class="insight-list">
                <li v-for="(item, i) in email.deadline" :key="`d-${i}`">{{ item }}</li>
              </ul>
              <p v-else class="insight-empty">{{ t('inbox.none') }}</p>
            </div>
            <div class="insight-card">
              <p class="detail-label">{{ t('inbox.money') }}</p>
              <ul v-if="email.money?.length" class="insight-list">
                <li v-for="(item, i) in email.money" :key="`m-${i}`">{{ item }}</li>
              </ul>
              <p v-else class="insight-empty">{{ t('inbox.none') }}</p>
            </div>
          </div>

          <a :href="email.gmail_link" target="_blank" rel="noopener noreferrer" class="gmail-link">
            {{ t('inbox.openGmail') }}
          </a>
        </div>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.inbox-shell {
  border-radius: 22px;
  border: 1px solid #e8ecf1;
  background: #ffffff;
  padding: clamp(1.1rem, 2.5vw, 1.6rem);
  box-shadow: 0 18px 40px rgba(15, 23, 42, 0.07);
}

.inbox-header {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 0.55rem;
  margin-bottom: 1.25rem;
}

.inbox-day-range {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.day-range-btn {
  border: 1px solid #e5e7eb;
  border-radius: 999px;
  padding: 0.35rem 0.8rem;
  background: #fff;
  color: #4b5563;
  font-size: 0.76rem;
  font-weight: 600;
  cursor: pointer;
}

.day-range-btn--active {
  border-color: transparent;
  color: #fff;
  background: linear-gradient(90deg, #b9814e, #9a6d3f);
}

.day-range-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.inbox-auto-sync-hint {
  margin: 0;
  font-size: 0.72rem;
  color: #94a3b8;
}

.range-chip--sync {
  background: #eff6ff;
  border-color: #bfdbfe;
  color: #1d4ed8;
}

.inbox-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.55rem;
  flex-shrink: 0;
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

.fetch-btn {
  border: none;
  border-radius: 10px;
  padding: 0.55rem 1rem;
  font-size: 0.84rem;
  font-weight: 600;
  color: #fff;
  background: linear-gradient(90deg, #b9814e, #9a6d3f);
}

.fetch-btn:hover:not(:disabled) {
  filter: brightness(1.03);
}

.fetch-btn:disabled {
  opacity: 0.7;
}

.fetch-btn--inline {
  margin-top: 0.75rem;
}

.stats-row {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.stat-card {
  border-radius: 14px;
  padding: 0.85rem 1rem;
  border: 1px solid #e8ecf1;
  background: #f8fafc;
}

.stat-card--urgent {
  border-color: #fecaca;
  background: #fef2f2;
}

.stat-card--info {
  border-color: #bfdbfe;
  background: #eff6ff;
}

.stat-card--spam {
  border-color: #e5e7eb;
  background: #f3f4f6;
}

.stat-value {
  display: block;
  font-size: 1.35rem;
  font-weight: 700;
  line-height: 1.1;
  color: #111827;
}

.stat-label {
  font-size: 0.78rem;
  font-weight: 600;
  color: #6b7280;
}

.filter-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.filter-chip {
  border: 1px solid #e5e7eb;
  background: #fff;
  color: #4b5563;
  border-radius: 999px;
  padding: 0.38rem 0.8rem;
  font-size: 0.8rem;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}

.filter-chip.active {
  border-color: #9a6d3f;
  background: #9a6d3f;
  color: #fff;
}

.filter-count {
  display: inline-grid;
  place-items: center;
  min-width: 1.25rem;
  height: 1.25rem;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.22);
  font-size: 0.72rem;
}

.filter-chip:not(.active) .filter-count {
  background: #f1f5f9;
  color: #64748b;
}

.empty-inbox {
  border-radius: 16px;
  border: 1px dashed #d1d5db;
  padding: 2rem 1.25rem;
  text-align: center;
  color: #6b7280;
}

.empty-inbox--compact {
  padding: 1.25rem;
}

.empty-title {
  margin: 0 0 0.35rem;
  font-size: 1rem;
  font-weight: 700;
  color: #374151;
}

.empty-desc {
  margin: 0;
  font-size: 0.88rem;
}

.email-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 0.75rem;
}

.email-item {
  border: 1px solid #e8ecf1;
  border-radius: 16px;
  overflow: hidden;
  background: #fff;
  transition: box-shadow 0.2s ease, border-color 0.2s ease;
}

.email-item:hover {
  border-color: #d8dee8;
  box-shadow: 0 8px 22px rgba(15, 23, 42, 0.05);
}

.email-item.expanded {
  border-color: #d4b896;
  box-shadow: 0 12px 28px rgba(154, 109, 63, 0.1);
}

.email-summary {
  width: 100%;
  border: none;
  background: transparent;
  text-align: left;
  padding: 1rem 1.05rem;
  display: flex;
  justify-content: space-between;
  gap: 0.85rem;
  align-items: flex-start;
}

.email-summary-main {
  display: flex;
  gap: 0.75rem;
  align-items: flex-start;
  min-width: 0;
  flex: 1;
}

.label-badge {
  flex-shrink: 0;
  border-radius: 999px;
  padding: 0.28rem 0.62rem;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.label-badge--urgent {
  background: #fee2e2;
  color: #b91c1c;
}

.label-badge--info {
  background: #dbeafe;
  color: #1d4ed8;
}

.label-badge--spam {
  background: #e5e7eb;
  color: #4b5563;
}

.email-text {
  min-width: 0;
}

.email-subject {
  margin: 0 0 0.3rem;
  font-size: 0.98rem;
  font-weight: 700;
  color: #111827;
  line-height: 1.35;
}

.email-preview {
  margin: 0;
  color: #6b7280;
  font-size: 0.84rem;
  line-height: 1.45;
}

.email-summary-meta {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.45rem;
  flex-shrink: 0;
}

.confidence-pill {
  border-radius: 999px;
  padding: 0.2rem 0.55rem;
  background: #f8fafc;
  border: 1px solid #e5e7eb;
  color: #475569;
  font-size: 0.72rem;
  font-weight: 600;
}

.expand-icon {
  width: 1.5rem;
  height: 1.5rem;
  border-radius: 8px;
  display: grid;
  place-items: center;
  background: #f1f5f9;
  color: #475569;
  font-size: 1rem;
  line-height: 1;
  font-weight: 600;
}

.email-detail {
  padding: 0 1.05rem 1.05rem;
  border-top: 1px solid #f1f5f9;
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
  padding-top: 0.9rem;
}

.detail-block {
  padding: 0.7rem 0.8rem;
  border-radius: 10px;
  background: #f8fafc;
}

.detail-label {
  margin: 0 0 0.25rem;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: #94a3b8;
}

.detail-value {
  margin: 0;
  font-size: 0.86rem;
  color: #334155;
  line-height: 1.45;
}

.detail-body {
  margin-top: 0.85rem;
}

.body-status {
  margin: 0.35rem 0 0;
  font-size: 0.84rem;
  color: #64748b;
}

.body-status--error {
  color: #b42318;
}

.body-content {
  margin: 0.35rem 0 0;
  padding: 0.85rem;
  border-radius: 12px;
  background: #f8fafc;
  border: 1px solid #e8ecf1;
  white-space: pre-wrap;
  word-break: break-word;
  font-size: 0.84rem;
  line-height: 1.55;
  color: #334155;
  max-height: 280px;
  overflow: auto;
}

.insight-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
  margin-top: 0.85rem;
}

.insight-card {
  padding: 0.75rem 0.85rem;
  border-radius: 12px;
  border: 1px solid #fde68a;
  background: #fffbeb;
}

.insight-list {
  margin: 0.35rem 0 0;
  padding-left: 1.1rem;
  color: #78350f;
  font-size: 0.84rem;
}

.insight-empty {
  margin: 0.35rem 0 0;
  color: #a8a29e;
  font-size: 0.84rem;
}

.gmail-link {
  display: inline-flex;
  margin-top: 0.9rem;
  padding: 0.45rem 0.9rem;
  border-radius: 8px;
  background: #111827;
  color: #fff;
  text-decoration: none;
  font-size: 0.82rem;
  font-weight: 600;
}

.gmail-link:hover {
  background: #1f2937;
  color: #fff;
}

@media (max-width: 768px) {
  .inbox-header {
    flex-direction: column;
  }

  .inbox-actions {
    width: 100%;
    justify-content: space-between;
  }

  .stats-row,
  .detail-grid,
  .insight-grid {
    grid-template-columns: 1fr;
  }

  .email-summary {
    flex-direction: column;
  }

  .email-summary-meta {
    flex-direction: row;
    width: 100%;
    justify-content: space-between;
  }
}
</style>
