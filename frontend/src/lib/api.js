import { parseApiError } from './bookingRules.js';

export const TOKEN_KEY = 'ticket-booking-token';

export class ApiError extends Error {
  constructor(message, status, body) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

export async function api(path, options = {}) {
  const { token = localStorage.getItem(TOKEN_KEY), ...requestOptions } = options;
  const headers = new Headers(requestOptions.headers || {});

  if (token) headers.set('Authorization', `Bearer ${token}`);
  if (requestOptions.body && !(requestOptions.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(path, { ...requestOptions, headers });

  if (response.status === 401) {
    localStorage.removeItem(TOKEN_KEY);
    window.dispatchEvent(new Event('ticket-session-expired'));
    if (window.location.pathname !== '/login') window.location.assign('/login');
  }

  if (response.status === 204) return null;

  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(parseApiError(body), response.status, body);
  }
  return body;
}

export function getValidationErrors(error) {
  const details = error?.body?.detail;
  if (!Array.isArray(details)) return {};

  return details.reduce((errors, item) => {
    const location = Array.isArray(item.loc) ? item.loc : [];
    const field = [...location].reverse().find((part) => typeof part === 'string');
    if (field && !['body', 'query', 'path'].includes(field)) {
      errors[field] = item.msg;
    }
    return errors;
  }, {});
}