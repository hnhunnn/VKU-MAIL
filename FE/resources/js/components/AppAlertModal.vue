<script setup>
import { computed, onUnmounted, watch } from 'vue';
import { useI18n } from '../composables/useI18n';

const props = defineProps({
  message: {
    type: Object,
    required: true,
  },
});

const emit = defineEmits(['close']);
const { t } = useI18n();

let dismissTimer = null;

const isError = computed(() => props.message.type === 'danger');

const title = computed(() => (isError.value ? t('common.error') : t('common.success')));

watch(
  () => props.message.text,
  (text) => {
    if (dismissTimer) {
      clearTimeout(dismissTimer);
      dismissTimer = null;
    }
    if (text) {
      dismissTimer = setTimeout(() => emit('close'), 4500);
    }
  },
  { immediate: true },
);

onUnmounted(() => {
  if (dismissTimer) clearTimeout(dismissTimer);
});

function handleKeydown(event) {
  if (event.key === 'Escape') emit('close');
}
</script>

<template>
  <Teleport to="body">
    <Transition name="vku-alert-fade">
      <div
        v-if="message.text"
        class="vku-alert-overlay"
        role="presentation"
        @click.self="emit('close')"
        @keydown="handleKeydown"
      >
        <div
          class="vku-alert-modal"
          :class="isError ? 'vku-alert-modal--error' : 'vku-alert-modal--success'"
          role="alertdialog"
          aria-modal="true"
          :aria-labelledby="'vku-alert-title'"
          :aria-describedby="'vku-alert-desc'"
        >
          <div class="vku-alert-icon" aria-hidden="true">
            <svg v-if="isError" width="28" height="28" viewBox="0 0 24 24" fill="none">
              <circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="1.5" />
              <path d="M12 8v5M12 16h.01" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
            </svg>
            <svg v-else width="28" height="28" viewBox="0 0 24 24" fill="none">
              <circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="1.5" />
              <path d="M8 12l3 3 5-6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </div>

          <h2 id="vku-alert-title" class="vku-alert-title">{{ title }}</h2>
          <p id="vku-alert-desc" class="vku-alert-text">{{ message.text }}</p>

          <button type="button" class="vku-alert-btn" @click="emit('close')">
            {{ t('common.ok') }}
          </button>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
