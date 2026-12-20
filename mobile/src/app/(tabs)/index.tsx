import { useCallback, useState } from 'react';
import { Image, Pressable, RefreshControl, ScrollView, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { ReportRow } from '../../components/ReportRow';
import { Button, color, Field, Placeholder, shadow, T } from '../../components/ui';
import { request } from '../../lib/api';
import { ISSUE_TYPES, ISSUES, type IssueType, type Report } from '../../lib/domain';
import { useDraft } from '../../lib/draft';
import { useLanguage } from '../../lib/language';
import { useLoad } from '../../lib/useLoad';

export default function Home() {
  const { t, language, setLanguage, errorText } = useLanguage();
  const { change } = useDraft();
  const insets = useSafeAreaInsets();
  const [reference, setReference] = useState('');
  const { data, error, refreshing, refresh } = useLoad(useCallback(() => request<{ reports: Report[] }>('/reports'), []));

  const track = () => {
    const id = reference.trim().toUpperCase();
    if (!id) return;
    // "1042" is enough; the CS- part is added.
    router.push({ pathname: '/complaint/[id]', params: { id: /^\d+$/.test(id) ? `CS-${id}` : id } });
  };
  const start = (type: IssueType) => {
    change({ type });
    router.push('/report/location');
  };

  return (
    <ScrollView style={styles.page} contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled"
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} progressViewOffset={insets.top} />}>
      <View style={[styles.hero, { paddingTop: insets.top + 12 }]}>
        <View style={styles.bar}>
          <T size="heading" weight={700} tone={color.white}>CivicSignal</T>
          <Pressable accessibilityRole="button" onPress={() => setLanguage(language === 'ta' ? 'en' : 'ta')} style={styles.language}>
            <T size="small" weight={600} tone={color.white}>{language === 'ta' ? 'English' : 'தமிழ்'}</T>
          </Pressable>
        </View>
        <T weight={700} tone={color.white} style={language === 'ta' ? styles.titleTamil : styles.title}>{t('heroTitle')}</T>
        <Button kind="lamp" icon="add-location-alt" label={t('reportIssue')} onPress={() => router.push('/report')} />
        <Image source={require('../../../assets/street.png')} style={styles.street} resizeMode="cover" accessible={false} />
      </View>

      <View style={styles.sections}>
        <View style={[styles.track, shadow]}>
          <T weight={600}>{t('trackTitle')}</T>
          <View style={styles.trackRow}>
            <View style={styles.grow}>
              <Field placeholder={t('trackPlaceholder')} value={reference} onChangeText={setReference} autoCapitalize="characters"
                autoCorrect={false} maxLength={16} returnKeyType="search" onSubmitEditing={track} />
            </View>
            <Button label={t('trackButton')} onPress={track} />
          </View>
        </View>

        <T size="heading" weight={700}>{t('whatNeedsFixing')}</T>
        <View style={styles.issues}>
          {ISSUE_TYPES.map((type, index) => (
            <Pressable key={type} accessibilityRole="button" onPress={() => start(type)}
              style={({ pressed }) => [styles.issue, index < 2 && styles.issueWide, shadow, pressed && styles.pressed]}>
              <Image source={ISSUES[type].art} style={styles.art} resizeMode="cover" accessible={false} />
              <T size="small" weight={600} style={styles.issueName}>{t(ISSUES[type].label)}</T>
            </Pressable>
          ))}
        </View>

        <View style={styles.headingRow}>
          <T size="heading" weight={700} style={styles.grow}>{t('latestReports')}</T>
          <Pressable accessibilityRole="button" hitSlop={12} onPress={() => router.navigate('/board')}><T weight={600} tone={color.accent}>{t('seeAll')}</T></Pressable>
        </View>
        {data ? data.reports.slice(0, 3).map((report) => <ReportRow key={report.id} report={report} />)
          : error ? <Placeholder text={errorText(error)} action={t('retry')} onAction={refresh} /> : <Placeholder loading />}
        <T size="small" tone={color.text}>{t('demoNotice')}</T>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: color.page },
  content: { paddingBottom: 24 },
  hero: { gap: 18, paddingHorizontal: 20, paddingBottom: 176, backgroundColor: color.dusk, overflow: 'hidden' },
  bar: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  language: { justifyContent: 'center', minHeight: 44, paddingHorizontal: 16, backgroundColor: '#2b5a5c', borderRadius: 12 },
  title: { fontSize: 30, lineHeight: 37 },
  titleTamil: { fontSize: 25, lineHeight: 38 },
  street: { position: 'absolute', left: 0, right: 0, bottom: 0, width: '100%', height: 240, zIndex: -1 },
  sections: { gap: 14, padding: 16 },
  track: { gap: 10, padding: 18, backgroundColor: color.white, borderRadius: 20 },
  trackRow: { flexDirection: 'row', gap: 10 },
  grow: { flex: 1 },
  issues: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  issue: { flexGrow: 1, flexBasis: '30%', overflow: 'hidden', backgroundColor: color.white, borderRadius: 18 },
  issueWide: { flexBasis: '45%' },
  pressed: { opacity: 0.8 },
  art: { width: '100%', height: 92 },
  issueName: { paddingHorizontal: 10, paddingVertical: 11, textAlign: 'center' },
  headingRow: { flexDirection: 'row', alignItems: 'center', marginTop: 8 },
});
