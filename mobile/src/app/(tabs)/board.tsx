import { useCallback, useMemo, useState } from 'react';
import { FlatList, ScrollView, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';

import { DistrictPicker } from '../../components/DistrictPicker';
import { ReportMap } from '../../components/ReportMap';
import { ReportRow } from '../../components/ReportRow';
import { Choice, color, Field, Placeholder } from '../../components/ui';
import { request } from '../../lib/api';
import { DEFAULT_DISTRICT, DISTRICTS, type Report, type Status, STATUSES } from '../../lib/domain';
import { useLanguage } from '../../lib/language';
import { useLoad } from '../../lib/useLoad';

export default function Board() {
  const { t, districtName, errorText } = useLanguage();
  const { data, error, refreshing, refresh } = useLoad(useCallback(() => request<{ reports: Report[] }>('/reports'), []));
  const [asMap, setAsMap] = useState(false);
  const [district, setDistrict] = useState(DEFAULT_DISTRICT);
  const [status, setStatus] = useState<Status | 'all'>('all');
  const [search, setSearch] = useState('');

  const found = useMemo(() => {
    const text = search.trim().toLowerCase();
    return (data?.reports ?? []).filter((report) =>
      `${report.id} ${report.place} ${report.district} ${districtName(report.district)}`.toLowerCase().includes(text));
  }, [data, search, districtName]);
  const shown = status === 'all' ? found : found.filter((report) => report.status === status);

  if (!data) return error ? <Placeholder text={errorText(error)} action={t('retry')} onAction={refresh} /> : <Placeholder loading />;

  const views = (
    <View style={styles.views}>
      <Choice label={t('list')} selected={!asMap} onPress={() => setAsMap(false)} />
      <Choice label={t('map')} selected={asMap} onPress={() => setAsMap(true)} />
    </View>
  );
  if (asMap) {
    return (
      <View style={styles.page}>
        <View style={styles.mapTools}>{views}<DistrictPicker value={district} onChange={setDistrict} /></View>
        <ReportMap reports={data.reports} view={{ center: DISTRICTS[district].center, zoom: 13 }}
          onOpen={(id) => router.push({ pathname: '/complaint/[id]', params: { id } })} />
      </View>
    );
  }
  return (
    <FlatList data={shown} keyExtractor={(report) => report.id} renderItem={({ item }) => <ReportRow report={item} />}
      style={styles.page} contentContainerStyle={styles.list} refreshing={refreshing} onRefresh={refresh} keyboardShouldPersistTaps="handled"
      ListHeaderComponent={(
        <View style={styles.tools}>
          {views}
          <Field placeholder={t('search')} value={search} onChangeText={setSearch} autoCorrect={false} returnKeyType="search" style={styles.search} />
          <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.chipScroll} contentContainerStyle={styles.chips} keyboardShouldPersistTaps="handled">
            {(['all', ...STATUSES] as const).map((value) => (
              <Choice key={value} dark selected={status === value} onPress={() => setStatus(value)}
                label={`${t(value)}  ${value === 'all' ? found.length : found.filter((report) => report.status === value).length}`} />
            ))}
          </ScrollView>
        </View>
      )}
      ListEmptyComponent={<Placeholder text={t(data.reports.length ? 'noMatches' : 'noReports')} />} />
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: color.page },
  list: { gap: 10, padding: 16 },
  tools: { gap: 12, marginBottom: 4 },
  mapTools: { gap: 12, padding: 16 },
  views: { flexDirection: 'row', gap: 8 },
  search: { backgroundColor: color.white },
  chipScroll: { marginHorizontal: -16 },
  chips: { gap: 8, paddingHorizontal: 16 },
});
