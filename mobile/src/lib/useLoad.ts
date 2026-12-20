import { useCallback, useRef, useState } from 'react';
import { useFocusEffect } from 'expo-router';

/** Loads data each time the screen is opened. `load` must be wrapped in useCallback. */
export function useLoad<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [refreshing, setRefreshing] = useState(false);
  const latest = useRef(0);

  const run = useCallback(async () => {
    const id = ++latest.current; // Ignores answers that arrive after a newer request.
    try {
      const result = await load();
      if (id !== latest.current) return;
      setData(result);
      setError(null);
    } catch (problem) {
      if (id === latest.current) setError(problem);
    }
  }, [load]);

  useFocusEffect(useCallback(() => {
    run();
    return () => { latest.current++; };
  }, [run]));

  const refresh = useCallback(async () => {
    setRefreshing(true);
    await run();
    setRefreshing(false);
  }, [run]);

  return { data, error, refreshing, refresh };
}
