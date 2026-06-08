<script setup>
import { computed, ref, watch } from 'vue';

const props = defineProps({
  name: {
    type: String,
    default: '',
  },
  email: {
    type: String,
    default: '',
  },
  avatarUrl: {
    type: String,
    default: '',
  },
  size: {
    type: Number,
    default: 36,
  },
});

const showImage = ref(Boolean(props.avatarUrl));

watch(
  () => props.avatarUrl,
  (url) => {
    showImage.value = Boolean(url);
  },
);

const initial = computed(() => {
  const source = props.name || props.email || '?';
  const cleaned = source.replace(/[^a-zA-Z0-9À-ỹ\s]/g, ' ').trim();
  const parts = cleaned.split(/\s+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return (parts[0]?.[0] || '?').toUpperCase();
});

const hue = computed(() => {
  const seed = props.email || props.name || 'vku';
  let hash = 0;
  for (let i = 0; i < seed.length; i += 1) {
    hash = seed.charCodeAt(i) + ((hash << 5) - hash);
  }
  return Math.abs(hash) % 360;
});

function onImageError() {
  showImage.value = false;
}
</script>

<template>
  <span
    class="sender-avatar"
    :style="{ width: `${size}px`, height: `${size}px` }"
    :title="name || email"
  >
    <img
      v-if="showImage && avatarUrl"
      :src="avatarUrl"
      :alt="name || email || 'Sender avatar'"
      loading="lazy"
      @error="onImageError"
    >
    <span
      v-else
      class="sender-avatar-fallback"
      :style="{ background: `hsl(${hue} 58% 46%)` }"
    >
      {{ initial }}
    </span>
  </span>
</template>

<style scoped>
.sender-avatar {
  display: inline-flex;
  flex-shrink: 0;
  border-radius: 50%;
  overflow: hidden;
}

.sender-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.sender-avatar-fallback {
  width: 100%;
  height: 100%;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.02em;
}
</style>
