import { createContext, type ReactNode, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { getLocales } from 'expo-localization';

import { ApiError } from './api';
import { DISTRICTS, type Report } from './domain';
import { load, save } from './storage';
import { en, type Key, MONTHS, ta } from './strings';

export type Language = 'en' | 'ta';
type Values = Record<string, string | number>;

function build(language: Language) {
  const texts = language === 'ta' ? ta : en;
  const t = (key: Key, values: Values = {}) =>
    texts[key].replace(/\{(\w+)\}/g, (_, name: string) => String(values[name] ?? ''));

  const day = (date: Date) => `${date.getDate()} ${MONTHS[language][date.getMonth()]}`;
  const dateTime = (iso: string) => {
    const date = new Date(iso);
    const minutes = String(date.getMinutes()).padStart(2, '0');
    return `${day(date)}, ${date.getHours() % 12 || 12}:${minutes} ${date.getHours() < 12 ? 'am' : 'pm'}`;
  };

  return {
    t,
    dateTime,
    districtName: (name: string) => (language === 'ta' ? DISTRICTS[name]?.ta ?? name : name),
    errorText: (error: unknown) => (error instanceof ApiError ? t(error.messageKey, { reference: error.reference }) : t('errorUnknown')),
    reportedText(report: Report) {
      const minutes = Math.floor((Date.now() - Date.parse(report.createdAt)) / 60000);
      if (minutes < 1) return t('justNow');
      if (minutes < 60) return t('minutesAgo', { n: minutes });
      return minutes < 1440 ? t('hoursAgo', { n: Math.floor(minutes / 60) }) : t('daysAgo', { n: Math.floor(minutes / 1440) });
    },
    deadlineText(report: Report) {
      if (report.status === 'Escalated') return t('pastDeadline');
      if (report.status === 'Resolved') return t('closed', { date: day(new Date(report.updatedAt)) });
      const hours = Math.max(1, Math.ceil((Date.parse(report.dueAt) - Date.now()) / 3600000));
      return hours <= 24 ? t('hoursLeft', { n: hours }) : t('daysLeft', { n: Math.ceil(hours / 24) });
    },
  };
}

type LanguageContext = ReturnType<typeof build> & { language: Language; setLanguage: (language: Language) => void };
const Context = createContext<LanguageContext | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  // Starts in the phone's language until the saved choice is read.
  const [language, set] = useState<Language>(() => (getLocales()[0]?.languageCode === 'ta' ? 'ta' : 'en'));

  useEffect(() => {
    load('language').then((saved) => { if (saved === 'en' || saved === 'ta') set(saved); });
  }, []);
  const setLanguage = useCallback((next: Language) => {
    set(next);
    save('language', next);
  }, []);
  const value = useMemo(() => ({ ...build(language), language, setLanguage }), [language, setLanguage]);
  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useLanguage() {
  const value = useContext(Context);
  if (!value) throw new Error('LanguageProvider is missing');
  return value;
}
