<script setup>
import ComposePanel from '../components/ComposePanel.vue';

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
  <ComposePanel
    :template-entries="templateEntries"
    :compose-form="composeForm"
    :draft="draft"
    :auth="auth"
    :loading="loading"
    @preview-compose="$emit('preview-compose')"
    @send-draft="$emit('send-draft')"
  />
</template>
