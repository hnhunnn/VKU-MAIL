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
  focusImapId: {
    type: String,
    default: '',
  },
});

defineEmits(['fetch-inbox', 'change-days', 'focus-handled']);
</script>

<template>
  <InboxPanel
    :inbox="inbox"
    :auth="auth"
    :loading="loading"
    :load-email-body="loadEmailBody"
    :focus-imap-id="focusImapId"
    @fetch-inbox="$emit('fetch-inbox')"
    @change-days="$emit('change-days', $event)"
    @focus-handled="$emit('focus-handled')"
  />
</template>
