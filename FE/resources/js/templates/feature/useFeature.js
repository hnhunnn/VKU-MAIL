import { reactive, ref } from 'vue';
import { getFeatureDataRequest, saveFeatureDataRequest } from './featureService';

export function useFeature() {
  const loading = ref(false);
  const message = reactive({ type: '', text: '' });

  const featureForm = reactive({
    name: '',
    description: '',
  });

  function setMessage(type, text) {
    message.type = type;
    message.text = text;
  }

  function clearMessage() {
    message.type = '';
    message.text = '';
  }

  function getApiError(error, fallback) {
    return error?.response?.data?.detail || fallback;
  }

  async function loadFeatureData() {
    clearMessage();
    loading.value = true;
    try {
      const { data } = await getFeatureDataRequest();
      featureForm.name = data?.name || '';
      featureForm.description = data?.description || '';
    } catch (error) {
      setMessage('danger', getApiError(error, 'Cannot load feature data.'));
    } finally {
      loading.value = false;
    }
  }

  async function saveFeatureData() {
    clearMessage();
    loading.value = true;
    try {
      await saveFeatureDataRequest({
        name: featureForm.name,
        description: featureForm.description,
      });
      setMessage('success', 'Feature data saved successfully.');
    } catch (error) {
      setMessage('danger', getApiError(error, 'Cannot save feature data.'));
    } finally {
      loading.value = false;
    }
  }

  return {
    loading,
    message,
    featureForm,
    loadFeatureData,
    saveFeatureData,
  };
}
