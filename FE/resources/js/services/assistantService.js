import { apiClient } from './apiClient';

export function fetchGoogleAuthConfigRequest() {
  return apiClient.get('/auth/google/config');
}

export function startGoogleLoginRequest() {
  return apiClient.post('/auth/google/start');
}

export function loginRequest(payload) {
  return apiClient.post('/auth/login', payload);
}

export function logoutRequest(payload) {
  return apiClient.post('/auth/logout', payload);
}

export function validateSessionRequest(payload) {
  return apiClient.post('/auth/validate', payload);
}

export function fetchEmailsRequest(payload) {
  return apiClient.post('/emails/fetch', payload);
}

export function fetchEmailBodyRequest(payload) {
  return apiClient.post('/emails/body', payload);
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

export function fetchChatStatusRequest() {
  return apiClient.get('/chat/status');
}

export function sendChatRequest(payload) {
  return apiClient.post('/chat', payload, { timeout: 90000 });
}

export function fetchChatEmailsRequest(payload) {
  return apiClient.post('/chat/emails', payload);
}

export function fetchChatComposeDraftRequest(payload) {
  return apiClient.post('/chat/compose-draft', payload, { timeout: 90000 });
}

export function fetchChatCalendarDraftRequest(payload) {
  return apiClient.post('/chat/calendar-draft', payload, { timeout: 90000 });
}

export function loadProfileRequest(payload) {
  return apiClient.post('/profile/load', payload);
}

export function saveProfileRequest(payload) {
  return apiClient.post('/profile/save', payload);
}

export function fetchModelEvalFiguresRequest() {
  return apiClient.get('/model/eval-figures');
}

export function regenerateModelFiguresRequest() {
  return apiClient.post('/model/regenerate-figures', null, { timeout: 300000 });
}
