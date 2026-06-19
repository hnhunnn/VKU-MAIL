<script setup>

import { computed, onMounted, ref } from 'vue';

import SenderAvatar from '../components/SenderAvatar.vue';

import { useI18n } from '../composables/useI18n';
import { apiBaseUrl } from '../services/apiClient';
import { fetchModelEvalFiguresRequest, regenerateModelFiguresRequest } from '../services/assistantService';

import {
  buildCompactTimelineFromGoogleEvents,
  buildDayTimeline,
  truncateText,
} from '../utils/calendarEvents';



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

  isDayMode: {

    type: Boolean,

    default: false,

  },

  calendar: {

    type: Object,

    required: true,

  },

});



const emit = defineEmits(['fetch-inbox', 'switch-tab']);

const { locale, t } = useI18n();

const mplFigures = ref([]);
const mplDataset = ref('data_synthetic_4000.csv');
const mplLoading = ref(false);
const mplRegenerating = ref(false);
const mplError = ref('');

const mplApiOrigin = apiBaseUrl.replace(/\/api\/?$/, '');

function figureSrc(figure) {
  if (!figure?.available) {
    return '';
  }
  const version = figure.updated_at ? encodeURIComponent(figure.updated_at) : Date.now();
  return `${mplApiOrigin}${figure.url}?v=${version}`;
}

async function loadMatplotlibFigures() {
  mplLoading.value = true;
  mplError.value = '';
  try {
    const { data } = await fetchModelEvalFiguresRequest();
    mplDataset.value = data?.dataset || mplDataset.value;
    mplFigures.value = data?.figures || [];
  } catch {
    mplError.value = t('dashboard.matplotlibUnavailable');
    mplFigures.value = [];
  } finally {
    mplLoading.value = false;
  }
}

async function regenerateMatplotlibFigures() {
  mplRegenerating.value = true;
  mplError.value = '';
  try {
    await regenerateModelFiguresRequest();
    await loadMatplotlibFigures();
  } catch {
    mplError.value = t('dashboard.matplotlibUnavailable');
  } finally {
    mplRegenerating.value = false;
  }
}

onMounted(() => {
  loadMatplotlibFigures();
});



const greeting = computed(() => {

  if (props.isDayMode) return t('dashboard.greetingMorning');



  const hour = new Date().getHours();

  if (hour < 12) return t('dashboard.greetingMorning');

  if (hour < 18) return t('dashboard.greetingAfternoon');

  return t('dashboard.greetingEvening');

});



const stats = computed(() => {

  const counts = { Urgent: 0, Info: 0, Spam: 0 };

  for (const email of props.inbox.emails) {

    if (counts[email.label] !== undefined) {

      counts[email.label] += 1;

    }

  }

  return counts;

});



const unreadCount = computed(() => props.inbox.emails.length);

const recentEmails = computed(() => props.inbox.emails.slice(0, 3));



const chartData = computed(() => {

  const total = props.inbox.emails.length;

  const items = [

    { key: 'Urgent', label: t('inbox.urgent'), value: stats.value.Urgent, color: '#ef4444', barClass: 'urgent' },

    { key: 'Info', label: t('inbox.info'), value: stats.value.Info, color: '#6366f1', barClass: 'info' },

    { key: 'Spam', label: t('inbox.spam'), value: stats.value.Spam, color: '#94a3b8', barClass: 'spam' },

  ];

  const max = Math.max(...items.map((i) => i.value), 1);



  let cursor = 0;

  const gradientStops = items

    .filter((i) => i.value > 0)

    .map((i) => {

      const pct = total > 0 ? (i.value / total) * 100 : 0;

      const start = cursor;

      cursor += pct;

      return `${i.color} ${start}% ${cursor}%`;

    })

    .join(', ');



  const confidenceValues = props.inbox.emails
    .map((email) => Number(email.confidence))
    .filter((value) => Number.isFinite(value));

  const avgConfidence =
    confidenceValues.length > 0
      ? confidenceValues.reduce((sum, value) => sum + value, 0) / confidenceValues.length
      : null;

  return {

    total,

    items: items.map((i) => ({

      ...i,

      pct: total > 0 ? Math.round((i.value / total) * 100) : 0,

      barWidth: `${Math.max(6, (i.value / max) * 100)}%`,

    })),

    donutGradient: gradientStops || '#64748b 0% 100%',

    avgConfidence,
    accuracyLabel:
      avgConfidence !== null ? `${(Math.round(avgConfidence * 10) / 10).toFixed(1)}%` : '—',

  };

});



const automations = computed(() => [

  { title: t('automation.sort'), schedule: t('automation.sortSchedule'), icon: 'mail' },

  { title: t('automation.phobert'), schedule: t('automation.phobertSchedule'), icon: 'ai' },

  { title: t('automation.deadline'), schedule: t('automation.deadlineSchedule'), icon: 'clock' },

  { title: t('automation.compose'), schedule: t('automation.composeSchedule'), icon: 'edit' },

]);



const timelineLabels = computed(() => ({

  reviewInbox: t('calendar.reviewInbox'),

  courseReg: t('calendar.courseReg'),

  tuition: t('calendar.tuition'),

  composeEmail: t('calendar.composeEmail'),

  morningReview: t('calendar.morningReview'),

  lunch: t('calendar.lunch'),

  advisor: t('calendar.advisor'),

  prepareEmail: t('calendar.prepareEmail'),

  syncInbox: t('calendar.syncInbox'),

}));



const calendarSlots = computed(() => {
  if (props.calendar.connected) {
    return buildCompactTimelineFromGoogleEvents(
      props.calendar.events,
      new Date(),
      locale.value,
    );
  }
  return buildDayTimeline(props.inbox.emails, true, timelineLabels.value);
});

const calendarMeta = computed(() => {
  if (props.calendar.connected) return t('dashboard.calendarFromGoogle');
  return t('dashboard.calendarDemo');
});



const userEmailLabel = computed(() => props.auth.email?.trim() || '');

const inboxSummaryTitle = computed(() => {
  const primary = t('dashboard.inboxSummary');
  if (primary !== 'dashboard.inboxSummary') return primary;
  const legacy = t('dashboard.researchBrief');
  if (legacy !== 'dashboard.researchBrief') return legacy;
  return locale.value === 'vi' ? 'Tóm tắt hộp thư' : 'Inbox summary';
});

const briefPoints = computed(() => {

  if (props.inbox.emails.length === 0) {

    return [

      t('dashboard.briefSync'),

      t('dashboard.briefPhobert'),

      t('dashboard.briefRag'),

    ];

  }

  return [

    t('dashboard.briefUrgent', { count: stats.value.Urgent }),

    t('dashboard.briefInfo', { count: stats.value.Info }),

    t('dashboard.briefSpam', { count: stats.value.Spam }),

  ];

});



function emailPreviewLine(email) {
  if (email.deadline?.length) {
    return truncateText(email.deadline[0], 48);
  }
  const sender = email.sender_name || email.sender_email;
  if (sender) {
    return truncateText(sender, 48);
  }
  return '';
}



</script>



<template>

  <div class="dashboard-home">

    <header class="dash-hero">

      <div>

        <h1 class="dash-greeting">{{ greeting }} ✨</h1>

        <p class="dash-greeting-sub">

          {{ t('dashboard.greetingSub') }}

        </p>

      </div>

      <div class="dash-orb" aria-hidden="true" />

    </header>



    <div class="dash-grid">

      <section class="dash-card dash-card--span-4">

        <div class="dash-card-head">

          <h2 class="dash-card-title">{{ t('dashboard.emailSummary') }}</h2>

          <span class="dash-card-meta">{{ t('dashboard.loaded', { count: unreadCount }) }}</span>

        </div>



        <div v-if="recentEmails.length === 0 && !loading" class="dash-empty">

          <p>{{ t('dashboard.noEmails') }}</p>

          <button type="button" :disabled="loading" @click="$emit('fetch-inbox')">

            {{ t('dashboard.syncInbox') }}

          </button>

        </div>



        <ul v-else class="dash-email-list">

          <li v-for="(email, idx) in recentEmails" :key="email.imap_id || `${email.subject}-${idx}`" class="dash-email-item">

            <SenderAvatar

              :name="email.sender_name"

              :email="email.sender_email"

              :avatar-url="email.avatar_url"

              :size="36"

            />

            <div class="dash-email-lines">

              <p class="dash-email-subject" :title="email.subject">{{ truncateText(email.subject, 72) }}</p>

              <p v-if="emailPreviewLine(email)" class="dash-email-preview">{{ emailPreviewLine(email) }}</p>

            </div>

          </li>

          <li v-for="n in Math.max(0, 3 - recentEmails.length)" :key="`placeholder-${n}`" class="dash-email-item">

            <SenderAvatar name="?" :size="36" />

            <div class="dash-email-lines">

              <div class="dash-line dash-line--mid" />

              <div class="dash-line dash-line--short" />

            </div>

          </li>

        </ul>



        <div v-if="unreadCount > 0" class="dash-ai-banner">

          {{ t('dashboard.aiSummary', { count: unreadCount }) }}

        </div>

      </section>



      <section class="dash-card dash-card--span-5">

        <div class="dash-card-head">

          <h2 class="dash-card-title">{{ t('dashboard.calendarToday') }}</h2>

          <span class="dash-card-meta">{{ calendarMeta }}</span>

        </div>

        <p v-if="calendar.connected && calendarSlots.length === 0" class="dash-empty">
          {{ t('dashboard.calendarNoEventsToday') }}
        </p>

        <div v-else class="dash-calendar" :class="{ 'dash-calendar--scroll': calendar.connected }">

          <div v-for="slot in calendarSlots" :key="slot.time" class="dash-cal-row">

            <span class="dash-cal-label">{{ slot.time }}</span>

            <div class="dash-cal-track">

              <span
                v-for="(event, idx) in slot.events"
                :key="idx"
                class="dash-cal-block"
                :class="`dash-cal-block--${event.tone}`"
                :style="{ left: event.left, width: event.width }"
                :title="event.title"
              >
                <span class="dash-cal-block-label">{{ event.title }}</span>
              </span>

            </div>

          </div>

        </div>

        <button
          v-if="calendar.connected"
          type="button"
          class="dash-link-btn"
          @click="$emit('switch-tab', 'calendar')"
        >
          {{ t('dashboard.viewCalendar') }}
        </button>

        <button
          v-else
          type="button"
          class="dash-link-btn"
          @click="$emit('switch-tab', 'calendar')"
        >
          {{ t('dashboard.connectCalendar') }}
        </button>

      </section>



      <section class="dash-card dash-card--span-3">

        <div class="dash-card-head">

          <h2 class="dash-card-title">{{ inboxSummaryTitle }}</h2>

        </div>

        <div class="dash-brief-visual">
          <div class="dash-brief-user">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M4 6h16v12H4V6z" stroke="currentColor" stroke-width="1.5" />
              <path d="M4 7l8 6 8-6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
            </svg>
            <p class="dash-brief-email" :title="userEmailLabel">{{ userEmailLabel }}</p>
          </div>
        </div>

        <ul class="dash-brief-list">

          <li v-for="(point, idx) in briefPoints" :key="idx">{{ point }}</li>

        </ul>

        <button type="button" class="dash-link-btn" @click="$emit('switch-tab', 'inbox')">

          {{ t('dashboard.viewInbox') }}

        </button>

      </section>



      <section class="dash-card dash-card--span-7">

        <div class="dash-card-head">

          <h2 class="dash-card-title">{{ t('dashboard.automations') }}</h2>

        </div>

        <ul class="dash-auto-list">

          <li v-for="(item, idx) in automations" :key="idx" class="dash-auto-item">

            <span class="dash-auto-icon" aria-hidden="true">

              <svg v-if="item.icon === 'mail'" width="18" height="18" viewBox="0 0 24 24" fill="none">

                <rect x="3" y="5" width="18" height="14" rx="2" stroke="currentColor" stroke-width="1.5" />

                <path d="M3 9l9 6 9-6" stroke="currentColor" stroke-width="1.5" />

              </svg>

              <svg v-else-if="item.icon === 'ai'" width="18" height="18" viewBox="0 0 24 24" fill="none">

                <path d="M12 2l2 4 4 1-3 3 1 4-4-2-4 2-1-4-3-3 4-1 2-4z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" />

              </svg>

              <svg v-else-if="item.icon === 'clock'" width="18" height="18" viewBox="0 0 24 24" fill="none">

                <circle cx="12" cy="12" r="8" stroke="currentColor" stroke-width="1.5" />

                <path d="M12 8v4l3 2" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />

              </svg>

              <svg v-else width="18" height="18" viewBox="0 0 24 24" fill="none">

                <path d="M4 6h16M4 12h10M4 18h14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />

              </svg>

            </span>

            <div class="dash-auto-body">

              <p class="dash-auto-title">{{ item.title }}</p>

              <p class="dash-auto-schedule">{{ item.schedule }}</p>

            </div>

            <span class="dash-pill">{{ t('dashboard.active') }}</span>

          </li>

        </ul>

      </section>



      <section class="dash-card dash-card--span-5b">

        <div class="dash-card-head">

          <h2 class="dash-card-title">{{ t('dashboard.classificationChart') }}</h2>

          <span class="dash-card-meta">{{ t('dashboard.emails', { count: chartData.total }) }}</span>

        </div>



        <div class="dash-chart-layout">

          <div class="dash-donut-wrap">

            <div

              class="dash-donut"

              :style="{ background: `conic-gradient(${chartData.donutGradient})` }"

              role="img"

              :aria-label="`${t('dashboard.classificationChart')}: ${chartData.total}, ${t('dashboard.avgConfidence')} ${chartData.accuracyLabel}`"

            >

              <div class="dash-donut-hole">

                <span class="dash-donut-value">{{ chartData.accuracyLabel }}</span>

                <span class="dash-donut-label">{{ t('dashboard.avgConfidence') }}</span>

              </div>

            </div>

          </div>



          <div class="dash-chart-bars">

            <div v-for="item in chartData.items" :key="item.key" class="dash-bar-row">

              <div class="dash-bar-head">

                <span class="dash-bar-label">

                  <span class="dash-bar-dot" :style="{ background: item.color }" />

                  {{ item.label }}

                </span>

                <span class="dash-bar-count">{{ item.value }} · {{ item.pct }}%</span>

              </div>

              <div class="dash-bar-track">

                <span

                  class="dash-bar-fill"

                  :class="`dash-bar-fill--${item.barClass}`"

                  :style="{ width: item.barWidth }"

                />

              </div>

            </div>

          </div>

        </div>

      </section>

      <section class="dash-card dash-card--span-12 dash-mpl-section">

        <div class="dash-card-head">

          <div>

            <h2 class="dash-card-title">{{ t('dashboard.matplotlibEval') }}</h2>

            <p class="dash-mpl-sub">{{ t('dashboard.matplotlibSub', { dataset: mplDataset }) }}</p>

          </div>

          <button
            type="button"
            class="dash-link-btn dash-mpl-regen-btn"
            :disabled="mplRegenerating || mplLoading"
            @click="regenerateMatplotlibFigures"
          >
            {{ mplRegenerating ? t('dashboard.matplotlibRegenerating') : t('dashboard.matplotlibRegenerate') }}
          </button>

        </div>

        <p v-if="mplError" class="dash-mpl-error">{{ mplError }}</p>

        <p v-else-if="mplLoading" class="dash-mpl-meta">{{ t('dashboard.matplotlibRegenerating') }}</p>

        <div v-else class="dash-mpl-grid">

          <figure
            v-for="figure in mplFigures"
            :key="figure.id"
            class="dash-mpl-figure"
          >
            <img
              v-if="figure.available"
              :src="figureSrc(figure)"
              :alt="figure.title"
              class="dash-mpl-img"
              loading="lazy"
            >
            <p v-else class="dash-mpl-placeholder">{{ t('dashboard.matplotlibUnavailable') }}</p>
            <figcaption class="dash-mpl-caption">{{ figure.title }}</figcaption>
          </figure>

        </div>

        <p class="dash-mpl-meta">{{ t('dashboard.matplotlibTool') }}</p>

      </section>

    </div>

  </div>

</template>


