import { apiClient } from './apiClient';

export function fetchCalendarConfigRequest() {
  return apiClient.get('/calendar/config');
}

export function startCalendarOAuthRequest(payload) {
  return apiClient.post('/calendar/oauth/start', payload);
}

export function fetchCalendarStatusRequest(payload) {
  return apiClient.post('/calendar/status', payload);
}

export function disconnectCalendarRequest(payload) {
  return apiClient.post('/calendar/disconnect', payload);
}

export function listCalendarEventsRequest(payload) {
  return apiClient.post('/calendar/events/list', payload);
}

export function syncCalendarRequest(payload) {
  return apiClient.post('/calendar/sync', payload);
}

export function createCalendarEventRequest(payload) {
  return apiClient.post('/calendar/events/create', payload);
}

export function updateCalendarEventRequest(payload) {
  return apiClient.post('/calendar/events/update', payload);
}

export function deleteCalendarEventRequest(payload) {
  return apiClient.post('/calendar/events/delete', payload);
}
