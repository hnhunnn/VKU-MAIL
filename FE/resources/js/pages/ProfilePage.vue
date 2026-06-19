<script setup>
import { reactive, watch } from 'vue';
import { useI18n } from '../composables/useI18n';
import '../../css/profile-page.css';

const props = defineProps({
  profile: {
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

const emit = defineEmits(['save-profile']);

const { t } = useI18n();

const form = reactive({
  student_name: props.profile.student_name || '',
  student_id: props.profile.student_id || '',
  home_class: props.profile.home_class || '',
  phone: props.profile.phone || '',
});

watch(
  () => props.profile,
  (value) => {
    form.student_name = value.student_name || '';
    form.student_id = value.student_id || '';
    form.home_class = value.home_class || '';
    form.phone = value.phone || '';
  },
  { deep: true },
);

function handleSubmit() {
  emit('save-profile', {
    ...props.profile,
    ...form,
  });
}
</script>

<template>
  <section class="profile-shell">
    <form class="profile-form" @submit.prevent="handleSubmit">
      <div class="profile-grid">
        <div class="profile-field profile-field--full">
          <label for="profile-email">{{ t('profile.email') }}</label>
          <input
            id="profile-email"
            type="email"
            :value="auth.email"
            readonly
            disabled
          />
        </div>
        <div class="profile-field">
          <label for="profile-student-name">{{ t('compose.studentName') }}</label>
          <input id="profile-student-name" v-model="form.student_name" type="text" autocomplete="name" />
        </div>
        <div class="profile-field">
          <label for="profile-student-id">{{ t('compose.studentId') }}</label>
          <input id="profile-student-id" v-model="form.student_id" type="text" />
        </div>
        <div class="profile-field">
          <label for="profile-home-class">{{ t('compose.homeClass') }}</label>
          <input id="profile-home-class" v-model="form.home_class" type="text" />
        </div>
        <div class="profile-field">
          <label for="profile-phone">{{ t('profile.phone') }}</label>
          <input id="profile-phone" v-model="form.phone" type="tel" autocomplete="tel" />
        </div>
      </div>

      <p class="profile-persist-note">{{ t('profile.persistNote') }}</p>

      <button type="submit" class="profile-save-btn" :disabled="loading || !auth.loggedIn">
        {{ loading ? t('profile.saving') : t('profile.save') }}
      </button>
    </form>
  </section>
</template>
