// The report being written, shared by the three report screens.
import { createContext, type ReactNode, useCallback, useContext, useMemo, useState } from 'react';

import { DEFAULT_DISTRICT, type IssueType, type Urgency } from './domain';

export type Draft = {
  type: IssueType | null;
  district: string;
  spot: [number, number] | null;
  place: string;
  description: string;
  urgency: Urgency;
  photo: { uri: string; base64: string } | null;
};
const EMPTY: Draft = { type: null, district: DEFAULT_DISTRICT, spot: null, place: '', description: '', urgency: 'Standard', photo: null };

type DraftContext = { draft: Draft; change: (changes: Partial<Draft>) => void; clear: () => void };
const Context = createContext<DraftContext | null>(null);

export function DraftProvider({ children }: { children: ReactNode }) {
  const [draft, setDraft] = useState(EMPTY);
  const change = useCallback((changes: Partial<Draft>) => setDraft((current) => ({ ...current, ...changes })), []);
  const clear = useCallback(() => setDraft(EMPTY), []);
  const value = useMemo(() => ({ draft, change, clear }), [draft, change, clear]);
  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useDraft() {
  const value = useContext(Context);
  if (!value) throw new Error('DraftProvider is missing');
  return value;
}
