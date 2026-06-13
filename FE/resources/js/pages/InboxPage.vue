<script setup>
import InboxPanel from '../components/InboxPanel.vue';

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
  loadEmailBody: {
    type: Function,
    required: true,
  },
});

defineEmits(['fetch-inbox', 'change-days']);
</script>

<template>
  <InboxPanel
    :inbox="inbox"
    :auth="auth"
    :loading="loading"
    :load-email-body="loadEmailBody"
    @fetch-inbox="$emit('fetch-inbox')"
    @change-days="$emit('change-days', $event)"
  />
</template>
