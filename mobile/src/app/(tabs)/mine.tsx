import { useCallback } from 'react';
import { FlatList, StyleSheet } from 'react-native';
import { router } from 'expo-router';

import { ReportRow } from '../../components/ReportRow';
import { Placeholder } from '../../components/ui';
import type { Report } from '../../lib/domain';
import { useLanguage } from '../../lib/language';
import { useSession } from '../../lib/session';
import { useLoad } from '../../lib/useLoad';

export default function Mine() {
  const { t } = useLanguage();
  const { user } = useSession();
  if (!user) return <Placeholder text={t('signInForMine')} action={t('signIn')} onAction={() => router.push('/sign-in')} />;
  return <MyReports key={user.email} />;
}

function MyReports() {
  const { t, errorText } = useLanguage();
  const { call } = useSession();
  const { data, error, refreshing, refresh } = useLoad(useCallback(() => call<{ reports: Report[] }>('/my-reports'), [call]));

  if (!data) return error ? <Placeholder text={errorText(error)} action={t('retry')} onAction={refresh} /> : <Placeholder loading />;
  return (
    <FlatList data={data.reports} keyExtractor={(report) => report.id} renderItem={({ item }) => <ReportRow report={item} />}
      contentContainerStyle={styles.list} refreshing={refreshing} onRefresh={refresh}
      ListEmptyComponent={<Placeholder text={t('mineEmpty')} action={t('reportIssue')} onAction={() => router.push('/report')} />} />
  );
}

const styles = StyleSheet.create({ list: { gap: 10, padding: 16 } });
