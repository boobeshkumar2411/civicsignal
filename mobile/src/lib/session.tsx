import { createContext, type ReactNode, useCallback, useContext, useEffect, useMemo, useState } from 'react';

import { ApiError, request } from './api';
import { load, save } from './storage';

type User = { name: string; email: string };
type Session = { token: string; user: User };
type SessionContext = {
  ready: boolean;
  user: User | null;
  /** Calls the API as the signed-in person, and signs them out when the session has ended. */
  call: <T>(path: string, options?: { body?: object; timeout?: number }) => Promise<T>;
  signIn: (path: '/login' | '/register', body: object) => Promise<void>;
  signOut: () => void;
};
const Context = createContext<SessionContext | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [ready, setReady] = useState(false);

  const store = useCallback((next: Session | null) => {
    setSession(next);
    save('session', next && JSON.stringify(next));
  }, []);

  useEffect(() => {
    load('session').then((saved) => {
      try {
        if (saved) setSession(JSON.parse(saved));
      } catch { /* A damaged value only means signing in again. */ }
      setReady(true);
    });
  }, []);

  const token = session?.token ?? null;
  const call = useCallback(async <T,>(path: string, options: { body?: object; timeout?: number } = {}) => {
    try {
      return await request<T>(path, { ...options, token });
    } catch (error) {
      if (token && error instanceof ApiError && error.code === 'sign_in') store(null);
      throw error;
    }
  }, [token, store]);

  const value = useMemo(() => ({
    ready,
    user: session?.user ?? null,
    call,
    signIn: async (path: '/login' | '/register', body: object) => store(await request<Session>(path, { body })),
    signOut: () => {
      call('/logout', { body: {} }).catch(() => {}); // The phone forgets the session even when offline.
      store(null);
    },
  }), [ready, session, call, store]);
  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useSession() {
  const value = useContext(Context);
  if (!value) throw new Error('SessionProvider is missing');
  return value;
}
