// Design tokens and basic controls. Surfaces are separated by tone and space, not outlines.
import type { ReactNode } from 'react';
import {
  ActivityIndicator, Platform, Pressable, StyleSheet, Text, type TextInputProps, TextInput, type TextProps, View, type ViewStyle,
} from 'react-native';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';

import type { IconName, Status } from '../lib/domain';
import { STATUS_STYLE } from '../lib/domain';
import { useLanguage } from '../lib/language';

export const color = {
  ink: '#14282b', text: '#52666a', accent: '#0b655d', tint: '#e4efed', page: '#f3f6f6', field: '#eaf0f0',
  white: '#ffffff', dusk: '#0f3236', lamp: '#ffce85', danger: '#96281b', dangerTint: '#fce3df',
};
export const shadow: ViewStyle = { boxShadow: '0 1px 2px rgba(20,40,43,0.05), 0 4px 14px rgba(20,40,43,0.05)' };

const SIZES = {
  title: { fontSize: 24, lineHeight: 32 },
  heading: { fontSize: 19, lineHeight: 27 },
  body: { fontSize: 16, lineHeight: 24 },
  small: { fontSize: 14, lineHeight: 21 },
};
const FONTS = { 400: 'PublicSans_400Regular', 600: 'PublicSans_600SemiBold', 700: 'PublicSans_700Bold' } as const;
type Weight = keyof typeof FONTS;

/** Public Sans has no Tamil letters, so Tamil uses the phone's own font. */
export function useFont(weight: Weight = 400) {
  const { language } = useLanguage();
  return language === 'ta' ? { fontWeight: String(weight) as '400' } : { fontFamily: FONTS[weight] };
}

export function T({ size = 'body', weight = 400, tone = color.ink, style, ...props }:
TextProps & { size?: keyof typeof SIZES; weight?: Weight; tone?: string }) {
  return <Text {...props} style={[SIZES[size], useFont(weight), { color: tone }, style]} />;
}

export function Icon({ name, size = 22, tone = color.accent }: { name: IconName; size?: number; tone?: string }) {
  return <MaterialIcons name={name} size={size} color={tone} />;
}

export function Button({ label, onPress, kind = 'primary', icon, busy, disabled, style }: {
  label: string; onPress: () => void; kind?: 'primary' | 'soft' | 'lamp'; icon?: IconName; busy?: boolean; disabled?: boolean; style?: ViewStyle;
}) {
  const [background, text] = { primary: [color.accent, color.white], soft: [color.tint, color.accent], lamp: [color.lamp, color.ink] }[kind];
  const off = disabled || busy;
  return (
    <Pressable accessibilityRole="button" accessibilityState={{ disabled: off, busy }} disabled={off} onPress={onPress}
      style={({ pressed }) => [styles.button, { backgroundColor: background, opacity: disabled ? 0.45 : pressed ? 0.8 : 1 }, style]}>
      {busy ? <ActivityIndicator color={text} /> : icon && <Icon name={icon} tone={text} />}
      <T weight={600} tone={text} style={styles.buttonText}>{label}</T>
    </Pressable>
  );
}

export function Field({ label, style, ...props }: TextInputProps & { label?: string }) {
  const font = useFont();
  return (
    <View style={styles.fieldBox}>
      {label && <T size="small" weight={600}>{label}</T>}
      <TextInput accessibilityLabel={label ?? props.placeholder} placeholderTextColor="#64787b" {...props}
        style={[styles.field, font, props.multiline && styles.multiline, style]} />
    </View>
  );
}

/** A row of choices where one is selected. */
export function Choice({ label, selected, onPress, dark, children }: {
  label: string; selected: boolean; onPress: () => void; dark?: boolean; children?: ReactNode;
}) {
  const background = selected ? (dark ? color.ink : color.accent) : color.white;
  return (
    <Pressable accessibilityRole="button" accessibilityState={{ selected }} onPress={onPress} style={[styles.choice, { backgroundColor: background }]}>
      <T size="small" weight={600} tone={selected ? color.white : color.text}>{label}</T>
      {children}
    </Pressable>
  );
}

export function StatusBadge({ status }: { status: Status }) {
  const { t } = useLanguage();
  const look = STATUS_STYLE[status];
  return <View style={[styles.badge, { backgroundColor: look.background }]}><T size="small" weight={600} tone={look.text}>{t(status)}</T></View>;
}

export function Tile({ icon }: { icon: IconName }) {
  return <View style={styles.tile}><Icon name={icon} size={24} /></View>;
}

export function Notice({ text }: { text: string }) {
  return <View accessibilityRole="alert" style={styles.notice}><T size="small" tone={color.danger}>{text}</T></View>;
}

/** Fills a screen area while loading, after a failure, or when there is nothing to show. */
export function Placeholder({ text, action, onAction, loading }: { text?: string; action?: string; onAction?: () => void; loading?: boolean }) {
  return (
    <View style={styles.placeholder}>
      {loading && <ActivityIndicator size="large" color={color.accent} />}
      {text && <T tone={color.text} style={styles.center}>{text}</T>}
      {action && onAction && <Button kind="soft" label={action} onPress={onAction} />}
    </View>
  );
}

const styles = StyleSheet.create({
  button: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8, minHeight: 52, paddingHorizontal: 20, paddingVertical: 10, borderRadius: 14 },
  buttonText: { flexShrink: 1, textAlign: 'center' },
  fieldBox: { gap: 6 },
  field: { minHeight: 52, paddingHorizontal: 16, paddingVertical: 12, backgroundColor: color.field, borderRadius: 14, color: color.ink, fontSize: 16, ...(Platform.OS === 'web' ? { width: '100%' } : {}) },
  multiline: { minHeight: 120, textAlignVertical: 'top' },
  choice: { justifyContent: 'center', minHeight: 44, paddingHorizontal: 16, paddingVertical: 8, borderRadius: 12 },
  badge: { alignSelf: 'flex-start', paddingHorizontal: 10, paddingVertical: 2, borderRadius: 7 },
  tile: { alignItems: 'center', justifyContent: 'center', width: 46, height: 46, backgroundColor: color.tint, borderRadius: 13 },
  notice: { padding: 14, backgroundColor: color.dangerTint, borderRadius: 12 },
  placeholder: { alignItems: 'center', justifyContent: 'center', gap: 16, paddingHorizontal: 24, paddingVertical: 56 },
  center: { textAlign: 'center' },
});
