import { StyleSheet, View } from 'react-native';

import { color } from './ui';

/** Progress through the three report screens. */
export function Steps({ now }: { now: 1 | 2 | 3 }) {
  return (
    <View style={styles.row} accessible accessibilityRole="progressbar" accessibilityValue={{ min: 1, max: 3, now }}>
      {[1, 2, 3].map((step) => <View key={step} style={[styles.bar, step <= now && styles.reached]} />)}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', gap: 6 },
  bar: { flex: 1, height: 6, backgroundColor: '#d6e0e0', borderRadius: 3 },
  reached: { backgroundColor: color.accent },
});
