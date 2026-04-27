<script setup>
import { onMounted } from 'vue';
import FeaturePanel from './FeaturePanel.vue';
import { useFeature } from './useFeature';

const {
  loading,
  message,
  featureForm,
  loadFeatureData,
  saveFeatureData,
} = useFeature();

onMounted(() => {
  loadFeatureData();
});
</script>

<template>
  <FeaturePanel
    :loading="loading"
    :message="message"
    :feature-form="featureForm"
    @save="saveFeatureData"
  />
</template>
