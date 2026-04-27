import { apiClient } from './apiClient';

export function registerRequest(payload) {
  return apiClient.post('/auth/register', payload);
}

export function loginRequest(payload) {
  return apiClient.post('/auth/login', payload);
}

export function logoutRequest(payload) {
  return apiClient.post('/auth/logout', payload);
}

export function fetchEmailsRequest(payload) {
  return apiClient.post('/emails/fetch', payload);
}

export function fetchTemplatesRequest() {
  return apiClient.get('/templates');
}

export function previewComposeRequest(payload) {
  return apiClient.post('/compose/preview', payload);
}

export function sendComposeRequest(payload) {
  return apiClient.post('/compose/send', payload);
}
