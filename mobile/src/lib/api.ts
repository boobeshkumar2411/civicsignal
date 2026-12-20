import Constants from 'expo-constants';

import type { Key } from './strings';

/**
 * Where api.py runs. Published builds set EXPO_PUBLIC_API_URL to an https address.
 * During development it is the computer that is running `npx expo start`.
 */
const developmentHost = Constants.expoConfig?.hostUri?.split(':')[0] ?? 'localhost';
export const API_URL = process.env.EXPO_PUBLIC_API_URL ?? `http://${developmentHost}:8000`;

const MESSAGES: Record<string, Key> = {
  offline: 'offline', invalid: 'errorInvalid', wrong_login: 'errorWrongLogin', email_taken: 'errorEmailTaken',
  bad_email: 'errorBadEmail', staff_account: 'errorStaff', too_many: 'errorTooMany', duplicate: 'errorDuplicate',
  bad_photo: 'errorPhoto', not_found: 'errorNotFound', bad_reference: 'errorReference', sign_in: 'errorSession',
};

export class ApiError extends Error {
  constructor(readonly code: string, readonly reference = '') {
    super(code);
  }
  get messageKey(): Key {
    return MESSAGES[this.code] ?? 'errorUnknown';
  }
}

export async function request<T>(path: string, options: { token?: string | null; body?: object; timeout?: number } = {}): Promise<T> {
  const { token, body, timeout = 15000 } = options;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const response = await fetch(`${API_URL}/api${path}`, {
      method: body ? 'POST' : 'GET',
      headers: {
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(body ? { 'Content-Type': 'application/json' } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new ApiError(data.code ?? 'unknown', data.reference ?? '');
    return data as T;
  } catch (error) {
    throw error instanceof ApiError ? error : new ApiError('offline');
  } finally {
    clearTimeout(timer);
  }
}
