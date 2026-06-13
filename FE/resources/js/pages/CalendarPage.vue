<script setup>

import { computed, ref } from 'vue';

import SenderAvatar from '../components/SenderAvatar.vue';

import { useI18n } from '../composables/useI18n';

import {

  addDays,

  buildCalendarEvents,

  buildDayTimeline,

  buildMonthView,

  buildTimelineFromGoogleEvents,

  buildWeekView,

  filterEventsInRange,

  formatDateLabel,

  formatEventDateTime,

  formatMonthYear,

  formatWeekRange,

  isSameDay,

  mapGoogleEvents,

  mergeDisplayEvents,

  startOfDay,

  startOfMonth,

  startOfWeek,

} from '../utils/calendarEvents';



const props = defineProps({

  inbox: {

    type: Object,

    required: true,

  },

  calendar: {

    type: Object,

    required: true,

  },

  loading: {

    type: Boolean,

    default: false,

  },

  isDayMode: {

    type: Boolean,

    default: false,

  },

});



const emit = defineEmits(['connect-google', 'disconnect-google', 'sync-calendar', 'create-event', 'delete-event']);



const { locale, t } = useI18n();



const viewMode = ref('day');

const focusDate = ref(startOfDay(new Date()));

const showAddForm = ref(false);

const formSlotLabel = ref('');

const eventForm = ref({

  title: '',

  date: '',

  time: '',

  description: '',

});



function formatIsoDate(date) {

  const year = date.getFullYear();

  const month = String(date.getMonth() + 1).padStart(2, '0');

  const day = String(date.getDate()).padStart(2, '0');

  return `${year}-${month}-${day}`;

}



function formatHourValue(hour) {

  return `${String(hour).padStart(2, '0')}:00`;

}



function openAddForm(options = {}) {

  const { hour = null, allDay = false } = options;

  eventForm.value = {

    title: '',

    date: formatIsoDate(focusDate.value),

    time: allDay || hour === null ? '' : formatHourValue(hour),

    description: '',

  };

  if (allDay) {

    formSlotLabel.value = t('calendar.allDayOn', { date: formatDateLabel(focusDate.value, locale.value) });

  } else if (hour !== null) {

    formSlotLabel.value = t('calendar.addAtTime', {

      time: formatHourValue(hour),

      date: formatDateLabel(focusDate.value, locale.value),

    });

  } else {

    formSlotLabel.value = '';

  }

  showAddForm.value = true;

}



function openAddFormFromSlot(slot) {

  if (!props.calendar.connected) return;

  if (slot.allDay) {

    openAddForm({ allDay: true });

    return;

  }

  openAddForm({ hour: slot.hour ?? 0 });

}



function closeAddForm() {

  showAddForm.value = false;

  formSlotLabel.value = '';

}



function submitAddForm() {

  const title = eventForm.value.title.trim();

  const date = eventForm.value.date;

  const time = eventForm.value.time.trim();

  if (!title || !date) return;

  const payload = time

    ? { title, description: eventForm.value.description, start: `${date}T${time}:00`, end: '', all_day: false }

    : { title, description: eventForm.value.description, start: date, end: '', all_day: true };

  emit('create-event', payload);

  closeAddForm();

}



const viewModes = [

  { key: 'day', labelKey: 'calendar.viewDay' },

  { key: 'week', labelKey: 'calendar.viewWeek' },

  { key: 'month', labelKey: 'calendar.viewMonth' },

];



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



const eventLabels = computed(() => ({

  unknown: t('inbox.unknown'),

  urgentMail: t('calendar.urgentMail'),

  reviewInbox: t('calendar.reviewInbox'),

  checkLabels: t('calendar.checkLabels'),

  courseRegReminder: t('calendar.courseRegReminder'),

  regReminder: t('calendar.regReminder'),

  composeEmail: t('calendar.composeEmail'),

  composeTemplate: t('calendar.composeTemplate'),

  academicOffice: t('calendar.academicOffice'),

  assistant: t('calendar.assistant'),

}));



const emailEvents = computed(() => buildCalendarEvents(props.inbox.emails, eventLabels.value));



const allDisplayEvents = computed(() =>

  mergeDisplayEvents(props.calendar.events, emailEvents.value, props.calendar.connected),

);



const periodRange = computed(() => {

  if (viewMode.value === 'week') {

    const start = startOfWeek(focusDate.value);

    return { start, end: addDays(start, 7) };

  }

  if (viewMode.value === 'month') {

    const start = startOfMonth(focusDate.value);

    const end = new Date(start.getFullYear(), start.getMonth() + 1, 1);

    return { start, end };

  }

  const start = startOfDay(focusDate.value);

  return { start, end: addDays(start, 1) };

});



const displayEvents = computed(() => {

  if (!props.calendar.connected) return allDisplayEvents.value;

  const mapped = mapGoogleEvents(props.calendar.events);

  const filtered = filterEventsInRange(mapped, periodRange.value.start, periodRange.value.end);

  return filtered.sort((a, b) => {

    const da = new Date(a.start).getTime() || 0;

    const db = new Date(b.start).getTime() || 0;

    return da - db;

  });

});



const timeline = computed(() => {

  if (props.calendar.connected) {

    return buildTimelineFromGoogleEvents(props.calendar.events, focusDate.value, locale.value);

  }

  if (!isSameDay(focusDate.value, new Date())) {

    return [];

  }

  return buildDayTimeline(props.inbox.emails, false, timelineLabels.value);

});



const weekView = computed(() => buildWeekView(props.calendar.events, focusDate.value, locale.value));



const monthView = computed(() => buildMonthView(props.calendar.events, focusDate.value, locale.value));



const isToday = computed(() => isSameDay(focusDate.value, new Date()));



const headerKicker = computed(() => {

  if (viewMode.value === 'week') return t('calendar.kickerWeek');

  if (viewMode.value === 'month') return t('calendar.kickerMonth');

  return isToday.value ? t('calendar.kicker') : t('calendar.kickerDay');

});



const headerDate = computed(() => {

  if (viewMode.value === 'week') return formatWeekRange(startOfWeek(focusDate.value), locale.value);

  if (viewMode.value === 'month') return formatMonthYear(focusDate.value, locale.value);

  return formatDateLabel(focusDate.value, locale.value);

});



const timelineMeta = computed(() => {

  if (!props.calendar.connected) return t('calendar.hoursMock');

  if (viewMode.value !== 'day') return '';

  return t('calendar.hoursFullDay');

});



const stats = computed(() => {

  const urgent = props.inbox.emails.filter((e) => e.label === 'Urgent').length;

  return { urgent, total: displayEvents.value.length };

});



const lastSyncedLabel = computed(() => {

  if (!props.calendar.lastSyncedAt) return '';

  const parsed = new Date(props.calendar.lastSyncedAt);

  if (Number.isNaN(parsed.getTime())) return props.calendar.lastSyncedAt;

  return parsed.toLocaleString(locale.value === 'vi' ? 'vi-VN' : 'en-US');

});



function sourceLabel(event) {

  return event.source === 'email' ? t('calendar.sourceEmail') : t('calendar.sourceGoogle');

}



function setViewMode(mode) {

  viewMode.value = mode;

}



function goToday() {

  focusDate.value = startOfDay(new Date());

}



function shiftFocus(step) {

  if (viewMode.value === 'week') {

    focusDate.value = addDays(focusDate.value, step * 7);

    return;

  }

  if (viewMode.value === 'month') {

    const next = new Date(focusDate.value);

    next.setMonth(next.getMonth() + step);

    focusDate.value = startOfDay(next);

    return;

  }

  focusDate.value = addDays(focusDate.value, step);

}



function selectDay(date) {

  focusDate.value = startOfDay(date);

  viewMode.value = 'day';

}

</script>



<template>

  <div class="calendar-page">

    <section class="dash-card calendar-connect-card">

      <div class="calendar-connect-row">

        <div class="calendar-connect-copy">

          <p v-if="!calendar.configured" class="calendar-connect-hint calendar-connect-hint--warn">

            {{ t('calendar.notConfigured') }}

          </p>

          <p v-else-if="calendar.connected" class="calendar-connect-hint">

            {{ t('calendar.connectedAs', { email: calendar.email }) }}

          </p>

          <p v-else class="calendar-connect-hint">

            {{ t('calendar.notConnected') }}

          </p>

          <p v-if="calendar.connected && lastSyncedLabel" class="calendar-connect-meta">

            {{ t('calendar.lastSynced', { time: lastSyncedLabel }) }}

          </p>

        </div>

        <div class="calendar-connect-actions">

          <button

            v-if="!calendar.connected"

            type="button"

            class="calendar-btn calendar-btn--primary"

            :disabled="loading || !calendar.configured"

            @click="$emit('connect-google')"

          >

            {{ t('calendar.connectGoogle') }}

          </button>

          <template v-else>

            <button

              type="button"

              class="calendar-btn calendar-btn--primary"

              :disabled="loading"

              @click="openAddForm"

            >

              {{ t('calendar.addEvent') }}

            </button>

            <button

              type="button"

              class="calendar-btn calendar-btn--primary"

              :disabled="loading || calendar.syncing"

              @click="$emit('sync-calendar')"

            >

              {{ calendar.syncing ? t('calendar.syncing') : t('calendar.syncNow') }}

            </button>

            <button

              type="button"

              class="calendar-btn calendar-btn--ghost"

              :disabled="loading"

              @click="$emit('disconnect-google')"

            >

              {{ t('calendar.disconnect') }}

            </button>

          </template>

        </div>

      </div>

    </section>



    <section class="dash-card calendar-page-head-card">

      <div class="calendar-page-head">

        <div class="calendar-page-head-main">

          <p class="calendar-page-kicker">{{ headerKicker }}</p>

          <div class="calendar-nav-row">

            <button type="button" class="calendar-nav-btn" :aria-label="t('calendar.prev')" @click="shiftFocus(-1)">

              ‹

            </button>

            <h2 class="calendar-page-date">{{ headerDate }}</h2>

            <button type="button" class="calendar-nav-btn" :aria-label="t('calendar.next')" @click="shiftFocus(1)">

              ›

            </button>

          </div>

          <button

            v-if="!isToday || viewMode !== 'day'"

            type="button"

            class="calendar-today-btn"

            @click="goToday"

          >

            {{ t('calendar.today') }}

          </button>

        </div>

        <div class="calendar-page-head-side">

          <div class="calendar-view-tabs" role="tablist" :aria-label="t('calendar.viewSwitcher')">

            <button

              v-for="mode in viewModes"

              :key="mode.key"

              type="button"

              role="tab"

              class="calendar-view-tab"

              :class="{ 'calendar-view-tab--active': viewMode === mode.key }"

              :aria-selected="viewMode === mode.key"

              @click="setViewMode(mode.key)"

            >

              {{ t(mode.labelKey) }}

            </button>

          </div>

          <div class="calendar-page-stats">

            <span class="calendar-stat-pill">{{ t('calendar.urgent', { count: stats.urgent }) }}</span>

            <span class="calendar-stat-pill calendar-stat-pill--soft">{{ t('calendar.events', { count: stats.total }) }}</span>

          </div>

        </div>

      </div>

    </section>



    <div class="calendar-page-grid">

      <section class="dash-card calendar-timeline-card">

        <div class="dash-card-head">

          <h2 class="dash-card-title">

            {{

              viewMode === 'day'

                ? t('calendar.dayTimeline')

                : viewMode === 'week'

                  ? t('calendar.weekView')

                  : t('calendar.monthView')

            }}

          </h2>

          <span v-if="timelineMeta" class="dash-card-meta">{{ timelineMeta }}</span>

          <span v-else-if="viewMode === 'day' && calendar.connected" class="dash-card-meta">{{ t('calendar.clickTimelineHint') }}</span>

        </div>



        <div v-if="viewMode === 'day'" class="dash-calendar dash-calendar--full dash-calendar--scroll">

          <p v-if="!calendar.connected && timeline.length === 0" class="calendar-empty">{{ t('calendar.noEventsThisDay') }}</p>

          <div v-for="slot in timeline" :key="`${slot.time}-${slot.hour ?? 'allday'}`" class="dash-cal-row" :class="{ 'dash-cal-row--allday': slot.allDay }">

            <span class="dash-cal-label">{{ slot.time }}</span>

            <div

              class="dash-cal-track"

              :class="{ 'dash-cal-track--interactive': calendar.connected }"

              :title="calendar.connected ? t('calendar.clickToAdd') : ''"

              @click="openAddFormFromSlot(slot)"

            >

              <span
                v-for="(event, idx) in slot.events"
                :key="idx"
                class="dash-cal-block"
                :class="`dash-cal-block--${event.tone}`"
                :style="{ left: event.left, width: event.width }"
                :title="event.title"
                @click.stop
              >
                <span class="dash-cal-block-label">{{ event.title }}</span>
              </span>

            </div>

          </div>

        </div>



        <div v-else-if="viewMode === 'week'" class="calendar-week-grid">

          <div

            v-for="day in weekView"

            :key="day.date.toISOString()"

            class="calendar-week-day"

            :class="{

              'calendar-week-day--today': day.isToday,

              'calendar-week-day--selected': isSameDay(day.date, focusDate),

            }"

            @click="selectDay(day.date)"

          >

            <p class="calendar-week-day-label">{{ day.label }}</p>

            <p v-if="day.events.length === 0" class="calendar-week-empty">—</p>

            <ul v-else class="calendar-week-events">

              <li

                v-for="event in day.events"

                :key="event.id || `${event.title}-${event.start}`"

                class="calendar-week-event"

                :class="`calendar-week-event--${event.tone}`"

              >

                {{ event.title }}

              </li>

            </ul>

          </div>

        </div>



        <div v-else class="calendar-month-wrap">

          <div class="calendar-month-weekdays">

            <span v-for="(label, idx) in monthView.weekHeaders" :key="idx">{{ label }}</span>

          </div>

          <div class="calendar-month-grid">

            <button

              v-for="cell in monthView.cells"

              :key="cell.date.toISOString()"

              type="button"

              class="calendar-month-cell"

              :class="{

                'calendar-month-cell--outside': !cell.inMonth,

                'calendar-month-cell--today': cell.isToday,

                'calendar-month-cell--selected': isSameDay(cell.date, focusDate),

                'calendar-month-cell--has-events': cell.events.length > 0 || cell.moreCount > 0,

              }"

              @click="selectDay(cell.date)"

            >

              <span class="calendar-month-day">{{ cell.day }}</span>

              <span v-if="cell.events.length > 0 || cell.moreCount > 0" class="calendar-month-dots">

                <span

                  v-for="event in cell.events"

                  :key="event.id || event.title"

                  class="calendar-month-dot"

                  :class="`calendar-month-dot--${event.tone}`"

                />

                <span v-if="cell.moreCount > 0" class="calendar-month-more">+{{ cell.moreCount }}</span>

              </span>

            </button>

          </div>

        </div>

      </section>



      <section class="dash-card calendar-events-card">

        <div class="dash-card-head">

          <h2 class="dash-card-title">{{ t('calendar.upcoming') }}</h2>

          <span class="dash-card-meta">

            {{ calendar.connected ? t('calendar.fromGoogle') : t('calendar.fromUrgent') }}

          </span>

        </div>



        <p v-if="displayEvents.length === 0" class="calendar-empty">

          {{ calendar.connected ? t('calendar.noEventsInPeriod') : t('calendar.noEvents') }}

        </p>



        <ul v-else class="calendar-event-list">

          <li

            v-for="(event, idx) in displayEvents"

            :key="event.id || `${event.title}-${idx}`"

            class="calendar-event-item"

          >

            <span class="calendar-event-dot" :class="`calendar-event-dot--${event.tone}`" />

            <div class="calendar-event-body">

              <p class="calendar-event-title">{{ event.title }}</p>

              <p class="calendar-event-detail">

                <template v-if="event.start">

                  {{ formatEventDateTime(event.start, locale, event.allDay) }}

                  <span v-if="event.detail"> · {{ event.detail }}</span>

                </template>

                <template v-else>{{ event.detail }}</template>

              </p>

              <p class="calendar-event-sender">

                {{ event.sender }}

                <span v-if="event.source" class="calendar-source-pill">{{ sourceLabel(event) }}</span>

              </p>

            </div>

            <div class="calendar-event-actions">

              <SenderAvatar :name="event.sender" :size="34" />

              <button

                v-if="calendar.connected && event.id"

                type="button"

                class="calendar-delete-btn"

                :disabled="loading"

                @click="$emit('delete-event', event.id)"

              >

                {{ t('calendar.deleteEvent') }}

              </button>

            </div>

          </li>

        </ul>

      </section>

    </div>

    <Teleport to="body">

      <Transition name="cal-modal-fade">

        <div

          v-if="showAddForm"

          class="cal-modal-overlay"

          :class="{ 'cal-modal-overlay--day': isDayMode }"

          role="presentation"

          @click.self="closeAddForm"

          @keydown.esc="closeAddForm"

        >

          <form class="cal-modal" @submit.prevent="submitAddForm">

            <header class="cal-modal-head">

              <div class="cal-modal-head-accent" aria-hidden="true" />

              <div class="cal-modal-head-main">

                <div class="cal-modal-icon" aria-hidden="true">

                  <svg width="22" height="22" viewBox="0 0 24 24" fill="none">

                    <rect x="3" y="4" width="18" height="18" rx="3" stroke="currentColor" stroke-width="1.6" />

                    <path d="M3 9h18M8 2v4M16 2v4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />

                    <path d="M12 13v4M10 15h4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />

                  </svg>

                </div>

                <div>

                  <h2 class="cal-modal-title">{{ t('calendar.addEventTitle') }}</h2>

                  <p class="cal-modal-sub">

                    {{ formSlotLabel || formatDateLabel(focusDate, locale) }}

                  </p>

                </div>

              </div>

              <button type="button" class="cal-modal-close" :aria-label="t('calendar.cancel')" @click="closeAddForm">

                ✕

              </button>

            </header>



            <div class="cal-modal-body">

              <label class="cal-field cal-field--full">

                <span class="cal-field-label">{{ t('calendar.eventTitle') }}</span>

                <input

                  v-model="eventForm.title"

                  class="cal-input"

                  type="text"

                  required

                  maxlength="200"

                  autocomplete="off"

                  :placeholder="t('calendar.eventTitlePlaceholder')"

                >

              </label>



              <div class="cal-field-row">

                <label class="cal-field">

                  <span class="cal-field-label">{{ t('calendar.eventDate') }}</span>

                  <input v-model="eventForm.date" class="cal-input" type="date" required>

                </label>

                <label class="cal-field">

                  <span class="cal-field-label">{{ t('calendar.eventTime') }}</span>

                  <input v-model="eventForm.time" class="cal-input" type="time" step="60">

                </label>

              </div>

              <p class="cal-field-hint">{{ t('calendar.eventTimeHint') }}</p>



              <label class="cal-field cal-field--full">

                <span class="cal-field-label">{{ t('calendar.eventNotes') }}</span>

                <textarea

                  v-model="eventForm.description"

                  class="cal-input cal-input--area"

                  rows="3"

                  maxlength="2000"

                  :placeholder="t('calendar.eventNotesPlaceholder')"

                />

              </label>

            </div>



            <footer class="cal-modal-foot">

              <button type="button" class="cal-modal-btn cal-modal-btn--ghost" @click="closeAddForm">

                {{ t('calendar.cancel') }}

              </button>

              <button

                type="submit"

                class="cal-modal-btn cal-modal-btn--primary"

                :disabled="loading || !eventForm.title.trim() || !eventForm.date"

              >

                {{ t('calendar.saveEvent') }}

              </button>

            </footer>

          </form>

        </div>

      </Transition>

    </Teleport>

  </div>

</template>


