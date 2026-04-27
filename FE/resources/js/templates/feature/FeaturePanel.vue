<script setup>
defineProps({
  loading: {
    type: Boolean,
    required: true,
  },
  message: {
    type: Object,
    required: true,
  },
  featureForm: {
    type: Object,
    required: true,
  },
});

defineEmits(['save']);
</script>

<template>
  <div class="card shadow-sm">
    <div class="card-body">
      <h5 class="card-title">Feature Panel</h5>

      <div v-if="message.text" :class="`alert alert-${message.type}`">
        {{ message.text }}
      </div>

      <div class="row g-3">
        <div class="col-md-6">
          <label class="form-label">Name</label>
          <input v-model="featureForm.name" type="text" class="form-control" />
        </div>
        <div class="col-12">
          <label class="form-label">Description</label>
          <textarea v-model="featureForm.description" rows="3" class="form-control"></textarea>
        </div>
      </div>

      <button class="btn btn-primary mt-3" :disabled="loading" @click="$emit('save')">
        Save
      </button>
    </div>
  </div>
</template>
