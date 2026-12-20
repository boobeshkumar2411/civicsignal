import { Pressable, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';

import { ISSUES, type Report } from '../lib/domain';
import { useLanguage } from '../lib/language';
import { color, Icon, shadow, StatusBadge, T, Tile } from './ui';

export function ReportRow({ report }: { report: Report }) {
  const { t, districtName, reportedText, deadlineText } = useLanguage();
  const issue = ISSUES[report.type];
  return (
    <Pressable accessibilityRole="button" style={({ pressed }) => [styles.row, shadow, pressed && styles.pressed]}
      onPress={() => router.push({ pathname: '/complaint/[id]', params: { id: report.id } })}>
      <Tile icon={issue.icon} />
      <View style={styles.main}>
        <T weight={600}>{t(issue.label)}</T>
        <T size="small" tone={color.text} numberOfLines={2}>{report.place}, {districtName(report.district)}</T>
        <T size="small" tone={color.text}><T size="small" weight={600}>{report.id}</T>  {reportedText(report)}{report.sample ? `  (${t('sample')})` : ''}</T>
        <View style={styles.status}><StatusBadge status={report.status} /><T size="small" tone={color.text}>{deadlineText(report)}</T></View>
      </View>
      <Icon name="chevron-right" tone="#8b9c9e" />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: 14, padding: 16, backgroundColor: color.white, borderRadius: 18 },
  pressed: { backgroundColor: '#f8fafa' },
  main: { flex: 1, gap: 2 },
  status: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: 8, marginTop: 6 },
});
