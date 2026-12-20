import { Pressable, StyleSheet } from 'react-native';

import type { URGENCIES } from '../lib/domain';
import { useLanguage } from '../lib/language';
import { color, T } from './ui';

export function UrgencyChoice({ urgency, selected, onPress }: { urgency: (typeof URGENCIES)[number]; selected: boolean; onPress: () => void }) {
  const { t } = useLanguage();
  return (
    <Pressable accessibilityRole="button" accessibilityState={{ selected }} onPress={onPress} style={[styles.box, selected && styles.selected]}>
      <T size="small" weight={600} tone={selected ? color.white : color.ink}>{t(urgency.label)}</T>
      <T size="small" tone={selected ? color.white : color.text} style={styles.center}>{t('hours', { n: urgency.hours })}</T>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  box: { flex: 1, alignItems: 'center', justifyContent: 'center', minHeight: 66, paddingHorizontal: 4, paddingVertical: 8, backgroundColor: color.field, borderRadius: 14 },
  selected: { backgroundColor: color.accent },
  center: { textAlign: 'center' },
});
