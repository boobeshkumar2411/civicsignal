import { useState } from 'react';
import { FlatList, Modal, Pressable, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { DISTRICTS } from '../lib/domain';
import { useLanguage } from '../lib/language';
import { color, Icon, T } from './ui';

export function DistrictPicker({ value, onChange }: { value: string; onChange: (district: string) => void }) {
  const { t, districtName } = useLanguage();
  const insets = useSafeAreaInsets();
  const [open, setOpen] = useState(false);
  const choose = (district: string) => {
    setOpen(false);
    onChange(district);
  };

  return (
    <>
      <Pressable accessibilityRole="button" accessibilityLabel={`${t('district')}: ${districtName(value)}`} onPress={() => setOpen(true)} style={styles.button}>
        <View style={styles.text}>
          <T size="small" tone={color.text}>{t('district')}</T>
          <T weight={600}>{districtName(value)}</T>
        </View>
        <Icon name="expand-more" size={26} />
      </Pressable>
      <Modal visible={open} animationType="slide" transparent onRequestClose={() => setOpen(false)}>
        <Pressable style={styles.shade} accessibilityLabel={t('done')} onPress={() => setOpen(false)} />
        <View style={[styles.sheet, { paddingBottom: insets.bottom }]}>
          <T size="heading" weight={700} style={styles.title}>{t('chooseDistrict')}</T>
          <FlatList data={Object.keys(DISTRICTS)} keyExtractor={(name) => name} renderItem={({ item }) => (
            <Pressable accessibilityRole="button" accessibilityState={{ selected: item === value }} onPress={() => choose(item)}
              style={[styles.option, item === value && styles.selected]}>
              <T weight={item === value ? 600 : 400} style={styles.text}>{districtName(item)}</T>
              {item === value && <Icon name="check" />}
            </Pressable>
          )} />
        </View>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  button: { flexDirection: 'row', alignItems: 'center', minHeight: 58, paddingHorizontal: 16, paddingVertical: 8, backgroundColor: color.white, borderRadius: 14 },
  text: { flex: 1 },
  shade: { flex: 1, backgroundColor: 'rgba(10,35,38,0.5)' },
  sheet: { height: '70%', backgroundColor: color.white },
  title: { paddingHorizontal: 20, paddingTop: 20, paddingBottom: 10 },
  option: { flexDirection: 'row', alignItems: 'center', minHeight: 52, marginHorizontal: 10, paddingHorizontal: 12, borderRadius: 12 },
  selected: { backgroundColor: color.tint },
});
