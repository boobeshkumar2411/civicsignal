// Small saved values: the sign-in token and the language.
import { Platform } from 'react-native';
import * as SecureStore from 'expo-secure-store';

// SecureStore does not exist in browsers; the web build is only a development preview.
const web = Platform.OS === 'web';

export async function load(key: string) {
  try {
    return web ? localStorage.getItem(key) : await SecureStore.getItemAsync(key);
  } catch {
    return null;
  }
}

export async function save(key: string, value: string | null) {
  try {
    if (web) {
      if (value === null) localStorage.removeItem(key);
      else localStorage.setItem(key, value);
    } else if (value === null) await SecureStore.deleteItemAsync(key);
    else await SecureStore.setItemAsync(key, value);
  } catch { /* The app still works; the value is just not remembered. */ }
}
