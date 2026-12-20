import { useCallback, useEffect, useState } from 'react';
import { Image, RefreshControl, ScrollView, StyleSheet, View } from 'react-native';
import { useLocalSearchParams } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { color, Icon, Placeholder, shadow, StatusBadge, T, Tile } from '../../components/ui';
import { type IconName, ISSUES, type Report, URGENCIES } from '../../lib/domain';
import { useLanguage } from '../../lib/language';
import { useSession } from '../../lib/session';
import { useLoad } from '../../lib/useLoad';

export default function Complaint() {
  const { t, errorText, districtName } = useLanguage();
  const { call } = useSession();
  const { id } = useLocalSearchParams<{ id: string }>();
  const insets = useSafeAreaInsets();
  const { data, error, refreshing, refresh } = useLoad(useCallback(() => call<{ report: Report }>(`/reports/${encodeURIComponent(id)}`), [call, id]));

  if (!data) return error ? <Placeholder text={errorText(error)} action={t('retry')} onAction={refresh} /> : <Placeholder loading />;
  const { report } = data;
  const issue = ISSUES[report.type];
  const urgency = URGENCIES.find(({ value }) => value === report.urgency);
  return (
    <ScrollView contentContainerStyle={[styles.page, { paddingBottom: insets.bottom + 16 }]} refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} />}>
      <View style={[styles.card, shadow]}>
        <View style={styles.head}>
          <Tile icon={issue.icon} />
          <View style={styles.grow}>
            <T size="heading" weight={700}>{t(issue.label)}</T>
            <T selectable tone={color.text}>{report.id}{report.sample ? `  (${t('sample')})` : ''}</T>
          </View>
        </View>
        <StatusBadge status={report.status} />
        <Timeline report={report} />
      </View>

      {report.description && (
        <View style={[styles.card, shadow]}>
          <T size="small" tone={color.text}>{t('yourDescription')}</T>
          <T>{report.description}</T>
          {report.hasPhoto && <Photo id={report.id} />}
        </View>
      )}

      <View style={[styles.card, shadow]}>
        <Fact label={t('location')} value={report.place} />
        <Fact label={t('district')} value={districtName(report.district)} />
        <Fact label={t('department')} value={t(issue.department)} />
        {urgency && <Fact label={t('urgencyLabel')} value={t(urgency.label)} />}
      </View>
    </ScrollView>
  );
}

function Timeline({ report }: { report: Report }) {
  const { t, dateTime } = useLanguage();
  const { status } = report;
  const steps: { label: string; note: string; state: 'done' | 'late' | 'next' }[] = [
    { label: t('reported'), note: dateTime(report.createdAt), state: 'done' },
    status === 'Escalated'
      ? { label: t('Escalated'), note: t('wasDue', { date: dateTime(report.dueAt) }), state: 'late' }
      : { label: t('Progress'), note: status === 'Progress' ? t('since', { date: dateTime(report.updatedAt) }) : '', state: status === 'Attention' ? 'next' : 'done' },
    { label: t('Resolved'), note: status === 'Resolved' ? dateTime(report.updatedAt) : status === 'Escalated' ? '' : t('due', { date: dateTime(report.dueAt) }), state: status === 'Resolved' ? 'done' : 'next' },
  ];
  const look = { done: ['#23855a', '#155a3a', 'check'], late: ['#c93a2b', '#96281b', 'priority-high'], next: ['#d3dddd', color.text, null] } as const;
  return (
    <View style={styles.timeline}>
      {steps.map(({ label, note, state }) => {
        const [dot, text, icon] = look[state];
        return (
          <View key={label} style={styles.step}>
            <View style={[styles.dot, { backgroundColor: dot }]}>{icon && <Icon name={icon as IconName} size={17} tone={color.white} />}</View>
            <View style={styles.grow}>
              <T weight={600} tone={text}>{label}</T>
              {note !== '' && <T size="small" tone={color.text}>{note}</T>}
            </View>
          </View>
        );
      })}
    </View>
  );
}

function Photo({ id }: { id: string }) {
  const { t } = useLanguage();
  const { call } = useSession();
  const [uri, setUri] = useState<string | null>(null);
  useEffect(() => {
    let open = true;
    call<{ photo: string }>(`/reports/${id}/photo`, { timeout: 60000 }).then(({ photo }) => { if (open) setUri(photo); }).catch(() => {});
    return () => { open = false; };
  }, [call, id]);
  return <Image source={uri ? { uri } : undefined} style={styles.photo} resizeMode="cover" accessibilityLabel={t('photoAttached')} />;
}

function Fact({ label, value }: { label: string; value: string }) {
  return <View><T size="small" tone={color.text}>{label}</T><T weight={600}>{value}</T></View>;
}

const styles = StyleSheet.create({
  page: { gap: 12, padding: 16 },
  card: { gap: 14, padding: 18, backgroundColor: color.white, borderRadius: 20 },
  head: { flexDirection: 'row', alignItems: 'center', gap: 14 },
  grow: { flex: 1 },
  timeline: { gap: 8 },
  step: { flexDirection: 'row', alignItems: 'center', gap: 14, minHeight: 60, paddingHorizontal: 14, paddingVertical: 8, backgroundColor: color.page, borderRadius: 14 },
  dot: { alignItems: 'center', justifyContent: 'center', width: 28, height: 28, borderRadius: 14 },
  photo: { width: '100%', height: 220, backgroundColor: color.field, borderRadius: 14 },
});
