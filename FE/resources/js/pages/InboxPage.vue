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
});

defineEmits(['fetch-inbox']);
</script>

<template>
  <InboxPanel
    :inbox="inbox"
    :auth="auth"
    :loading="loading"
    @fetch-inbox="$emit('fetch-inbox')"
  />
</template>
