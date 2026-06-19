<script setup>
import { nextTick, onMounted, onUnmounted, ref, watch } from 'vue';
import { useI18n } from '../composables/useI18n';

const props = defineProps({
  messages: {
    type: Array,
    required: true,
  },
  loading: {
    type: Boolean,
    required: true,
  },
  configured: {
    type: Boolean,
    default: false,
  },
  auth: {
    type: Object,
    required: true,
  },
  selectedEmail: {
    type: Object,
    default: null,
  },
  pendingDraftId: {
    type: String,
    default: '',
  },
  pendingCalendarDraftId: {
    type: String,
    default: '',
  },
});

const emit = defineEmits([
  'send',
  'sync-inbox',
  'list-week-emails',
  'select-email',
  'clear-email-focus',
  'open-compose-draft',
  'send-compose-draft',
  'select-draft',
  'draft-add-recipient',
  'draft-revise',
  'cancel-draft',
  'select-calendar-draft',
  'calendar-revise',
  'confirm-calendar-draft',
  'cancel-calendar-draft',
  'connect-calendar',
]);

const { t } = useI18n();

const chatbotIconUrl = '/images/chatbot-robot.png';
const POSITION_KEY = 'vku_chat_bubble_pos';
const ICON_WIDTH = 54;
const ICON_HEIGHT = 74;
const CORNER_MARGIN = 20;
const PANEL_WIDTH = 380;
const PANEL_HEIGHT = 520;

const isOpen = ref(false);
const input = ref('');
const inputRef = ref(null);
const listRef = ref(null);
const widgetRef = ref(null);
const replyTo = ref(null);
const contextMenu = ref(null);

const pos = ref({ x: 0, y: 0 });
const dragState = ref(null);
const didDrag = ref(false);

const suggestions = [
  { type: 'today', labelKey: 'chat.todayBriefAction' },
  { type: 'list', labelKey: 'chat.weekListAction' },
  { type: 'compose', labelKey: 'chat.composeAction' },
  { type: 'calendar', labelKey: 'chat.calendarAction' },
  { type: 'text', text: 'Tuần này có email khẩn nào không?' },
];

function formatCalendarWhen(calendarDraft) {
  if (!calendarDraft?.start) return '';
  if (calendarDraft.all_day) return calendarDraft.start.slice(0, 10);
  return calendarDraft.start.replace('T', ' ').slice(0, 16);
}

function cornerBounds() {
  return {
    minX: CORNER_MARGIN,
    minY: CORNER_MARGIN,
    maxX: Math.max(CORNER_MARGIN, window.innerWidth - ICON_WIDTH - CORNER_MARGIN),
    maxY: Math.max(CORNER_MARGIN, window.innerHeight - ICON_HEIGHT - CORNER_MARGIN),
  };
}

function snapToNearestCorner(nextX, nextY) {
  const { minX, minY, maxX, maxY } = cornerBounds();
  const centerX = nextX + ICON_WIDTH / 2;
  const centerY = nextY + ICON_HEIGHT / 2;
  const midX = window.innerWidth / 2;
  const midY = window.innerHeight / 2;

  return {
    x: centerX < midX ? minX : maxX,
    y: centerY < midY ? minY : maxY,
  };
}

function defaultPosition() {
  const { maxX, maxY } = cornerBounds();
  return { x: maxX, y: maxY };
}

function loadPosition() {
  try {
    const raw = localStorage.getItem(POSITION_KEY);
    if (!raw) return defaultPosition();
    const parsed = JSON.parse(raw);
    if (typeof parsed.x === 'number' && typeof parsed.y === 'number') {
      return snapToNearestCorner(parsed.x, parsed.y);
    }
  } catch {
    // ignore invalid saved position
  }
  return defaultPosition();
}

function savePosition() {
  localStorage.setItem(POSITION_KEY, JSON.stringify(pos.value));
}

const ANCHOR_OFFSET = 24;

function anchorPanelStyle() {
  return {
    right: `${ANCHOR_OFFSET}px`,
    bottom: `${ICON_HEIGHT + ANCHOR_OFFSET + 8}px`,
    left: 'auto',
    top: 'auto',
    width: `${PANEL_WIDTH}px`,
    height: `${PANEL_HEIGHT}px`,
  };
}

function anchorBubbleStyle() {
  return {
    right: `${ANCHOR_OFFSET}px`,
    bottom: `${ANCHOR_OFFSET}px`,
    left: 'auto',
    top: 'auto',
    width: `${ICON_WIDTH}px`,
    height: `${ICON_HEIGHT}px`,
  };
}

function panelStyle() {
  if (isOpen.value) {
    return anchorPanelStyle();
  }
  const panelLeft = Math.min(
    Math.max(12, pos.value.x + ICON_WIDTH - PANEL_WIDTH),
    window.innerWidth - PANEL_WIDTH - 12,
  );
  const panelTop = Math.max(12, pos.value.y - PANEL_HEIGHT - 12);
  return {
    left: `${panelLeft}px`,
    top: `${panelTop}px`,
    right: 'auto',
    bottom: 'auto',
    width: `${PANEL_WIDTH}px`,
    height: `${PANEL_HEIGHT}px`,
  };
}

function bubbleStyle() {
  if (isOpen.value) {
    return anchorBubbleStyle();
  }
  return {
    left: `${pos.value.x}px`,
    top: `${pos.value.y}px`,
    right: 'auto',
    bottom: 'auto',
    width: `${ICON_WIDTH}px`,
    height: `${ICON_HEIGHT}px`,
  };
}

function onResize() {
  pos.value = snapToNearestCorner(pos.value.x, pos.value.y);
}

function startDrag(event) {
  if (isOpen.value) return;
  const point = event.touches?.[0] ?? event;
  dragState.value = {
    startX: point.clientX,
    startY: point.clientY,
    originX: pos.value.x,
    originY: pos.value.y,
  };
  didDrag.value = false;
  document.body.style.userSelect = 'none';
}

function onPointerMove(event) {
  if (!dragState.value) return;
  const point = event.touches?.[0] ?? event;
  const deltaX = point.clientX - dragState.value.startX;
  const deltaY = point.clientY - dragState.value.startY;
  if (Math.abs(deltaX) > 4 || Math.abs(deltaY) > 4) {
    didDrag.value = true;
  }
  const { minX, minY, maxX, maxY } = cornerBounds();
  pos.value = {
    x: Math.min(Math.max(minX, dragState.value.originX + deltaX), maxX),
    y: Math.min(Math.max(minY, dragState.value.originY + deltaY), maxY),
  };
}

function endDrag() {
  if (!dragState.value) return;
  dragState.value = null;
  document.body.style.userSelect = '';
  pos.value = snapToNearestCorner(pos.value.x, pos.value.y);
  savePosition();
}

function toggleOpen() {
  if (didDrag.value) {
    didDrag.value = false;
    return;
  }
  if (isOpen.value) {
    closePanel();
    return;
  }
  isOpen.value = true;
}

function closePanel() {
  isOpen.value = false;
  pos.value = snapToNearestCorner(pos.value.x, pos.value.y);
  savePosition();
}

async function scrollToBottom() {
  await nextTick();
  if (listRef.value) {
    listRef.value.scrollTop = listRef.value.scrollHeight;
  }
}

watch(
  () => props.messages.length,
  () => scrollToBottom(),
);

watch(isOpen, (open) => {
  if (open) scrollToBottom();
});

function truncateSnippet(text, max = 96) {
  const cleaned = (text || '').replace(/\s+/g, ' ').trim();
  if (cleaned.length <= max) return cleaned;
  return `${cleaned.slice(0, max)}…`;
}

function replyLabel(role) {
  return role === 'user' ? (props.auth.email || t('chat.you')) : t('chat.assistantName');
}

function openContextMenu(event, message, index) {
  contextMenu.value = {
    x: event.clientX,
    y: event.clientY,
    message,
    index,
  };
}

function closeContextMenu() {
  contextMenu.value = null;
}

async function replyToMessage() {
  if (!contextMenu.value?.message) return;
  const message = contextMenu.value.message;
  replyTo.value = {
    index: contextMenu.value.index,
    role: message.role,
    label: replyLabel(message.role),
    snippet: truncateSnippet(message.text || message.emailDraft?.subject || ''),
    text: message.text || '',
    draftId: message.draftId || null,
    emailDraft: message.emailDraft || null,
    calendarDraft: message.calendarDraft || null,
    pickableEmails: message.pickableEmails || [],
  };
  closeContextMenu();
  await nextTick();
  inputRef.value?.focus();
}

function clearReply() {
  replyTo.value = null;
}

function submit() {
  const text = input.value.trim();
  if (!text || props.loading) return;
  emit('send', { text, replyTo: replyTo.value });
  input.value = '';
  replyTo.value = null;
}

function onDocumentClick(event) {
  if (event.target?.closest?.('.chat-context-menu')) return;
  closeContextMenu();
}

function onDocumentKeydown(event) {
  if (event.key === 'Escape') {
    closeContextMenu();
    if (replyTo.value) clearReply();
  }
}

function useSuggestion(item) {
  if (item.type === 'today') {
    emit('send', t('chat.todayBriefRequest'));
    return;
  }
  if (item.type === 'list') {
    emit('list-week-emails');
    return;
  }
  if (item.type === 'compose') {
    emit('send', t('chat.composeAction'));
    return;
  }
  if (item.type === 'calendar') {
    emit('send', t('chat.calendarAction'));
    return;
  }
  input.value = item.text;
  submit();
}

function pickEmail(email) {
  emit('select-email', email);
}

function selectDraft(message) {
  emit('select-draft', { emailDraft: message.emailDraft, draftId: message.draftId });
}

function addRecipient(message, event) {
  event.stopPropagation();
  emit('draft-add-recipient', { emailDraft: message.emailDraft, draftId: message.draftId });
}

function reviseDraft(message, event) {
  event.stopPropagation();
  emit('draft-revise', { emailDraft: message.emailDraft, draftId: message.draftId });
}

function selectCalendarDraft(message) {
  emit('select-calendar-draft', { calendarDraft: message.calendarDraft, draftId: message.draftId });
}

function reviseCalendarDraft(message, event) {
  event.stopPropagation();
  emit('calendar-revise', { calendarDraft: message.calendarDraft, draftId: message.draftId });
}

onMounted(() => {
  pos.value = loadPosition();
  window.addEventListener('resize', onResize);
  window.addEventListener('mousemove', onPointerMove);
  window.addEventListener('mouseup', endDrag);
  window.addEventListener('touchmove', onPointerMove, { passive: false });
  window.addEventListener('touchend', endDrag);
  document.addEventListener('click', onDocumentClick);
  document.addEventListener('keydown', onDocumentKeydown);
});

onUnmounted(() => {
  window.removeEventListener('resize', onResize);
  window.removeEventListener('mousemove', onPointerMove);
  window.removeEventListener('mouseup', endDrag);
  window.removeEventListener('touchmove', onPointerMove);
  window.removeEventListener('touchend', endDrag);
  document.removeEventListener('click', onDocumentClick);
  document.removeEventListener('keydown', onDocumentKeydown);
  document.body.style.userSelect = '';
});
</script>

<template>
  <div ref="widgetRef" class="chat-float" :class="{ 'chat-float--open': isOpen, 'chat-float--locked': isOpen }">
    <section
      v-if="isOpen"
      class="chat-float-panel"
      :style="panelStyle()"
      role="dialog"
      aria-label="VKU chat assistant"
    >
      <header class="chat-float-head">
        <div class="chat-float-head-main">
          <img class="chat-float-avatar" :src="chatbotIconUrl" alt="" width="34" height="34">
          <div>
            <h2 class="chat-float-title">{{ t('chat.assistantName') }}</h2>
            <p class="chat-float-sub">
              {{ configured ? t('chat.modeGemini') : t('chat.modeMetadata') }}
            </p>
          </div>
        </div>
        <div class="chat-float-head-actions">
          <button type="button" class="chat-float-icon-btn" :disabled="loading" :title="t('chat.syncInbox')" @mousedown.stop @click="emit('sync-inbox')">
            ↻
          </button>
          <button type="button" class="chat-float-icon-btn" :title="t('chat.close')" @mousedown.stop @click="closePanel">
            ✕
          </button>
        </div>
      </header>

      <p class="chat-float-privacy">{{ t('chat.privacyNote') }}</p>

      <div ref="listRef" class="chat-float-messages" role="log" aria-live="polite">
        <div v-if="messages.length === 0" class="chat-float-empty">
          <p>{{ t('chat.empty') }}</p>
          <div class="chat-float-suggestions">
            <button
              v-for="(item, suggestionIndex) in suggestions"
              :key="item.type === 'today' ? 'today-brief' : item.type === 'list' ? 'week-list' : item.type === 'compose' ? 'compose-draft' : item.type === 'calendar' ? 'calendar-draft' : item.text"
              type="button"
              class="chat-float-suggestion"
              :disabled="loading"
              @click="useSuggestion(item)"
            >
              {{ item.labelKey ? t(item.labelKey) : item.text }}
            </button>
          </div>
        </div>

        <article
          v-for="(message, index) in messages"
          :key="index"
          class="chat-bubble-wrap"
          :class="[message.role, { 'chat-bubble-wrap--highlight': replyTo?.index === index }]"
          @contextmenu.prevent="openContextMenu($event, message, index)"
        >
          <div class="chat-bubble-label">
            {{ message.role === 'user' ? (auth.email || t('chat.you')) : t('chat.assistantName') }}
          </div>
          <div class="chat-bubble" :class="message.role">
            <div v-if="message.replyTo" class="chat-reply-quote">
              <span class="chat-reply-author">{{ message.replyTo.label }}</span>
              <span class="chat-reply-snippet">{{ message.replyTo.snippet }}</span>
            </div>
            <p class="chat-bubble-text">{{ message.text }}</p>
            <div
              v-if="message.emailDraft"
              class="chat-draft-card"
              :class="{ 'chat-draft-card--active': pendingDraftId === message.draftId }"
              role="button"
              tabindex="0"
              @click="selectDraft(message)"
              @keydown.enter.prevent="selectDraft(message)"
            >
              <p v-if="message.awaitingConfirm" class="chat-draft-hint">{{ t('chat.draftTapHint') }}</p>
              <p class="chat-draft-row"><strong>{{ t('chat.draftTo') }}</strong> {{ message.emailDraft.to || t('chat.draftToMissing') }}</p>
              <p v-if="message.emailDraft.to_name" class="chat-draft-row"><strong>{{ t('chat.draftToName') }}</strong> {{ message.emailDraft.to_name }}</p>
              <p class="chat-draft-row"><strong>{{ t('chat.draftSubject') }}</strong> {{ message.emailDraft.subject }}</p>
              <pre class="chat-draft-body">{{ message.emailDraft.body }}</pre>
              <div class="chat-draft-actions">
                <button
                  type="button"
                  class="chat-draft-btn chat-draft-btn--secondary"
                  :disabled="loading"
                  @click="addRecipient(message, $event)"
                >
                  {{ t('chat.addRecipient') }}
                </button>
                <button
                  type="button"
                  class="chat-draft-btn chat-draft-btn--secondary"
                  :disabled="loading"
                  @click="reviseDraft(message, $event)"
                >
                  {{ t('chat.reviseDraft') }}
                </button>
                <button
                  type="button"
                  class="chat-draft-btn chat-draft-btn--secondary"
                  :disabled="loading"
                  @click.stop="emit('open-compose-draft', message.emailDraft)"
                >
                  {{ t('chat.openInCompose') }}
                </button>
                <button
                  type="button"
                  class="chat-draft-btn"
                  :disabled="loading || !message.emailDraft.to"
                  @click.stop="emit('send-compose-draft', message.emailDraft)"
                >
                  {{ t('chat.sendDraft') }}
                </button>
              </div>
            </div>
            <div
              v-if="message.calendarDraft"
              class="chat-calendar-card"
              :class="{ 'chat-calendar-card--active': pendingCalendarDraftId === message.draftId }"
              role="button"
              tabindex="0"
              @click="selectCalendarDraft(message)"
              @keydown.enter.prevent="selectCalendarDraft(message)"
            >
              <p v-if="message.awaitingConfirm" class="chat-calendar-hint">{{ t('chat.calendarTapHint') }}</p>
              <p class="chat-calendar-row">
                <strong>{{ t('chat.calendarTitle') }}</strong>
                {{ message.calendarDraft.title || t('chat.calendarUntitled') }}
              </p>
              <p v-if="formatCalendarWhen(message.calendarDraft)" class="chat-calendar-row">
                <strong>{{ t('chat.calendarWhen') }}</strong>
                {{ formatCalendarWhen(message.calendarDraft) }}
              </p>
              <p v-if="message.calendarDraft.description" class="chat-calendar-row">
                <strong>{{ t('chat.calendarDescription') }}</strong>
                {{ message.calendarDraft.description }}
              </p>
              <div class="chat-calendar-actions">
                <button
                  v-if="message.calendarConnected === false"
                  type="button"
                  class="chat-calendar-btn chat-calendar-btn--secondary"
                  :disabled="loading"
                  @click.stop="emit('connect-calendar')"
                >
                  {{ t('chat.connectCalendar') }}
                </button>
                <button
                  type="button"
                  class="chat-calendar-btn chat-calendar-btn--secondary"
                  :disabled="loading"
                  @click="reviseCalendarDraft(message, $event)"
                >
                  {{ t('chat.calendarRevise') }}
                </button>
                <button
                  type="button"
                  class="chat-calendar-btn chat-calendar-btn--secondary"
                  :disabled="loading"
                  @click.stop="emit('cancel-calendar-draft')"
                >
                  {{ t('chat.cancelCalendarDraft') }}
                </button>
                <button
                  type="button"
                  class="chat-calendar-btn"
                  :disabled="loading || !message.calendarDraft.title || !message.calendarDraft.start"
                  @click.stop="emit('confirm-calendar-draft', message.calendarDraft)"
                >
                  {{ t('chat.addToCalendar') }}
                </button>
              </div>
            </div>
            <div v-if="message.pickableEmails?.length" class="chat-pickable-list">
              <button
                v-for="email in message.pickableEmails"
                :key="email.imap_id"
                type="button"
                class="chat-pickable-item"
                :class="{ 'chat-pickable-item--active': selectedEmail?.imap_id === email.imap_id }"
                :disabled="loading"
                :title="t('chat.openInInbox')"
                :aria-label="t('chat.openInInbox')"
                @click="pickEmail(email)"
              >
                <span class="chat-source-label" :data-label="email.label">{{ email.label }}</span>
                <span class="chat-pickable-subject">{{ email.subject }}</span>
                <span class="chat-pickable-meta">{{ email.sender_name || email.time }}</span>
              </button>
            </div>
            <div v-if="message.sources?.length" class="chat-sources-wrap">
              <p class="chat-sources-title">{{ t('chat.sourcesTitle') }}</p>
              <ul class="chat-sources">
              <li v-for="source in message.sources" :key="source.imap_id">
                <span class="chat-source-label" :data-label="source.label">{{ source.label }}</span>
                {{ source.subject }}
              </li>
              </ul>
            </div>
          </div>
        </article>

        <div v-if="loading" class="chat-bubble-wrap assistant">
          <div class="chat-bubble assistant chat-bubble--typing">
            <span class="chat-typing-dot" />
            <span class="chat-typing-dot" />
            <span class="chat-typing-dot" />
          </div>
        </div>
      </div>

      <div v-if="pendingDraftId" class="chat-float-focus chat-float-focus--draft">
        <div class="chat-float-focus-main">
          <span class="chat-float-focus-label">{{ t('chat.draftFocusLabel') }}</span>
          <span class="chat-float-focus-subject">{{ t('chat.draftFocusHint') }}</span>
        </div>
        <button type="button" class="chat-float-focus-clear" :title="t('chat.cancelDraft')" @click="emit('cancel-draft')">
          ✕
        </button>
      </div>

      <div v-if="pendingCalendarDraftId" class="chat-float-focus chat-float-focus--calendar">
        <div class="chat-float-focus-main">
          <span class="chat-float-focus-label">{{ t('chat.calendarFocusLabel') }}</span>
          <span class="chat-float-focus-subject">{{ t('chat.calendarFocusHint') }}</span>
        </div>
        <button type="button" class="chat-float-focus-clear" :title="t('chat.cancelCalendarDraft')" @click="emit('cancel-calendar-draft')">
          ✕
        </button>
      </div>

      <div v-if="selectedEmail" class="chat-float-focus">
        <div class="chat-float-focus-main">
          <span class="chat-float-focus-label">{{ t('chat.focusLabel') }}</span>
          <span class="chat-float-focus-subject">{{ selectedEmail.subject }}</span>
        </div>
        <button type="button" class="chat-float-focus-clear" :title="t('chat.clearFocus')" @click="emit('clear-email-focus')">
          ✕
        </button>
      </div>

      <div v-if="replyTo" class="chat-float-reply-bar">
        <div class="chat-float-reply-main">
          <span class="chat-float-reply-label">{{ t('chat.replyingTo', { name: replyTo.label }) }}</span>
          <span class="chat-float-reply-snippet">{{ replyTo.snippet }}</span>
        </div>
        <button type="button" class="chat-float-focus-clear" :title="t('chat.cancelReply')" @click="clearReply">
          ✕
        </button>
      </div>

      <form class="chat-float-input-row" @submit.prevent="submit">
        <input
          ref="inputRef"
          v-model="input"
          class="chat-float-input"
          type="text"
          :placeholder="replyTo ? t('chat.placeholderReply') : selectedEmail ? t('chat.placeholderFocused') : t('chat.placeholder')"
          :disabled="loading"
          maxlength="2000"
          autocomplete="off"
        >
        <button type="submit" class="chat-float-send" :disabled="loading || !input.trim()">
          {{ t('chat.send') }}
        </button>
      </form>
    </section>

    <div
      v-if="contextMenu"
      class="chat-context-menu"
      :style="{ left: `${contextMenu.x}px`, top: `${contextMenu.y}px` }"
      @mousedown.stop
      @contextmenu.prevent
    >
      <button
        type="button"
        class="chat-context-item"
        @mousedown.prevent.stop="replyToMessage"
      >
        {{ t('chat.replyAction') }}
      </button>
    </div>

    <button
      type="button"
      class="chat-float-bubble"
      :style="bubbleStyle()"
      :aria-label="isOpen ? t('chat.close') : t('chat.open')"
      :aria-expanded="isOpen"
      @mousedown.prevent="startDrag"
      @touchstart.prevent="startDrag"
      @click="toggleOpen"
      @dragstart.prevent
    >
      <img class="chat-float-bubble-img" :src="chatbotIconUrl" alt="">
    </button>
  </div>
</template>
