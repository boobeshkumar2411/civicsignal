import { useState } from 'react';
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { router, Stack, useLocalSearchParams } from 'expo-router';

import { Button, color, Field, Notice, shadow, T } from '../components/ui';
import { useLanguage } from '../lib/language';
import { useSession } from '../lib/session';

export default function SignIn() {
  const { t, errorText } = useLanguage();
  const { signIn } = useSession();
  const { reason } = useLocalSearchParams<{ reason?: string }>();
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [problem, setProblem] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    if (creating && name.trim().length < 2) return setProblem(t('nameShort'));
    if (!email.includes('@')) return setProblem(t('errorBadEmail'));
    if (password.length < 8) return setProblem(t(creating ? 'passwordShort' : 'errorWrongLogin'));
    setProblem('');
    setBusy(true);
    try {
      await signIn(creating ? '/register' : '/login', creating ? { name, email, password } : { email, password });
      if (router.canGoBack()) router.back();
      else router.replace('/');
    } catch (error) {
      setProblem(errorText(error));
      setBusy(false);
    }
  };

  const action = t(creating ? 'createAccount' : 'signIn');
  return (
    <KeyboardAvoidingView style={styles.fill} behavior={Platform.OS === 'ios' ? 'padding' : 'height'} keyboardVerticalOffset={60}>
      <Stack.Screen options={{ title: action }} />
      <ScrollView contentContainerStyle={styles.page} keyboardShouldPersistTaps="handled">
        <T tone={color.text}>{t(reason === 'submit' ? 'signInToSubmit' : 'signInWhy')}</T>
        <View style={[styles.card, shadow]}>
          {creating && <Field label={t('name')} value={name} onChangeText={setName} autoComplete="name" textContentType="name" maxLength={120} />}
          <Field label={t('email')} value={email} onChangeText={setEmail} keyboardType="email-address" autoCapitalize="none" autoCorrect={false}
            autoComplete="email" textContentType="username" maxLength={190} />
          <Field label={t(creating ? 'passwordHint' : 'password')} value={password} onChangeText={setPassword} secureTextEntry autoCapitalize="none"
            autoComplete={creating ? 'new-password' : 'current-password'} textContentType={creating ? 'newPassword' : 'password'} maxLength={200} onSubmitEditing={submit} />
          {problem !== '' && <Notice text={problem} />}
          <Button label={action} busy={busy} onPress={submit} />
        </View>
        <Pressable accessibilityRole="button" style={styles.switch} onPress={() => {
          setCreating(!creating);
          setProblem('');
        }}>
          <T weight={600} tone={color.accent}>{t(creating ? 'haveAccount' : 'needAccount')}</T>
        </Pressable>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  page: { gap: 16, padding: 16 },
  card: { gap: 16, padding: 18, backgroundColor: color.white, borderRadius: 20 },
  switch: { alignItems: 'center', justifyContent: 'center', minHeight: 48 },
});
