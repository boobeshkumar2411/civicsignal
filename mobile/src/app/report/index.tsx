import { Image, Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Steps } from '../../components/Steps';
import { color, Icon, shadow, T } from '../../components/ui';
import { ISSUE_TYPES, ISSUES } from '../../lib/domain';
import { useDraft } from '../../lib/draft';
import { useLanguage } from '../../lib/language';

export default function IssueStep() {
  const { t } = useLanguage();
  const { draft, change } = useDraft();
  const insets = useSafeAreaInsets();
  return (
    <ScrollView contentContainerStyle={[styles.page, { paddingBottom: insets.bottom + 16 }]}>
      <Steps now={1} />
      {ISSUE_TYPES.map((type) => {
        const selected = draft.type === type;
        return (
          <Pressable key={type} accessibilityRole="button" accessibilityState={{ selected }}
            style={({ pressed }) => [styles.card, shadow, selected && styles.selected, pressed && styles.pressed]}
            onPress={() => {
              change({ type });
              router.push('/report/location');
            }}>
            <Image source={ISSUES[type].art} style={styles.art} resizeMode="cover" accessible={false} />
            <View style={styles.text}>
              <T weight={700}>{t(ISSUES[type].label)}</T>
              <T size="small" tone={color.text}>{t(ISSUES[type].hint)}</T>
            </View>
            <Icon name={selected ? 'check-circle' : 'chevron-right'} tone={selected ? color.accent : '#8b9c9e'} />
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { gap: 12, padding: 16 },
  card: { flexDirection: 'row', alignItems: 'center', gap: 14, minHeight: 98, paddingRight: 14, overflow: 'hidden', backgroundColor: color.white, borderRadius: 20 },
  selected: { backgroundColor: color.tint },
  pressed: { opacity: 0.8 },
  art: { alignSelf: 'stretch', width: 128, height: 'auto', minHeight: 98 },
  text: { flex: 1, paddingVertical: 12 },
});
