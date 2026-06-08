import { computed, ref } from 'vue';

import { messages } from '../i18n/messages';

const LOCALE_KEY = 'vku_locale';
const locale = ref(localStorage.getItem(LOCALE_KEY) || 'vi');

function resolve(path, lang) {
  return path.split('.').reduce((node, key) => node?.[key], messages[lang]);
}

function format(template, params = {}) {
  if (!template) return '';
  return template.replace(/\{(\w+)\}/g, (_, key) => String(params[key] ?? ''));
}

export function useI18n() {
  const isVietnamese = computed(() => locale.value === 'vi');

  function t(key, params) {
    const value = resolve(key, locale.value) ?? resolve(key, 'en') ?? key;
    return typeof value === 'string' ? format(value, params) : key;
  }

  function setLocale(next) {
    locale.value = next;
    localStorage.setItem(LOCALE_KEY, next);
  }

  function toggleLocale() {
    setLocale(locale.value === 'vi' ? 'en' : 'vi');
  }

  return {
    locale,
    isVietnamese,
    t,
    setLocale,
    toggleLocale,
  };
}
