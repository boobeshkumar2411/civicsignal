import { StyleSheet, View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Button, color, Icon, T } from '../../components/ui';
import { useLanguage } from '../../lib/language';

export default function Done() {
  const { t } = useLanguage();
  const { id } = useLocalSearchParams<{ id: string }>();
  const insets = useSafeAreaInsets();
  return (
    <View style={[styles.page, { paddingTop: insets.top + 24, paddingBottom: insets.bottom + 20 }]}>
      <View style={styles.message}>
        <View style={styles.mark}><Icon name="check" size={48} tone="#155a3a" /></View>
        <T size="title" weight={700} tone={color.white} style={styles.center}>{t('submitted')}</T>
        <T tone="#d5e3e0">{t('yourReference')}</T>
        <T selectable weight={700} tone={color.lamp} style={styles.reference}>{id}</T>
        <T tone="#d5e3e0" style={styles.center}>{t('keepReference')}</T>
      </View>
      <Button kind="lamp" label={t('viewProgress')} onPress={() => router.replace({ pathname: '/complaint/[id]', params: { id } })} />
      <Button label={t('done')} onPress={() => router.dismissTo('/')} />
    </View>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, gap: 12, paddingHorizontal: 24, backgroundColor: color.dusk },
  message: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 10 },
  mark: { alignItems: 'center', justifyContent: 'center', width: 88, height: 88, marginBottom: 12, backgroundColor: '#dbf1e5', borderRadius: 44 },
  center: { textAlign: 'center' },
  reference: { fontSize: 44, lineHeight: 56 },
});
