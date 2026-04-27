import { apiClient } from '../../services/apiClient';

const FEATURE_BASE_PATH = '/feature';

export function getFeatureDataRequest() {
  return apiClient.get(FEATURE_BASE_PATH);
}

export function saveFeatureDataRequest(payload) {
  return apiClient.post(FEATURE_BASE_PATH, payload);
}
