import { useState } from 'react';
import { Image, KeyboardAvoidingView, Platform, ScrollView, StyleSheet, View } from 'react-native';
import { ImageManipulator, SaveFormat } from 'expo-image-manipulator';
import * as ImagePicker from 'expo-image-picker';
import { Redirect, router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Steps } from '../../components/Steps';
import { Button, color, Field, Notice, shadow, T } from '../../components/ui';
import { ApiError } from '../../lib/api';
import { ISSUES, type Report, URGENCIES } from '../../lib/domain';
import { useDraft } from '../../lib/draft';
import { useLanguage } from '../../lib/language';
import { useSession } from '../../lib/session';
import { UrgencyChoice } from '../../components/UrgencyChoice';

const PHOTO_SIZE = 1600; // The server uses the same limit.

/** Makes the photo smaller before sending, which matters on mobile data. */
async function shrink({ uri, width, height }: ImagePicker.ImagePickerAsset) {
  const context = ImageManipulator.manipulate(uri);
  if (Math.max(width, height) > PHOTO_SIZE) context.resize(width > height ? { width: PHOTO_SIZE } : { height: PHOTO_SIZE });
  const image = await context.renderAsync();
  const saved = await image.saveAsync({ format: SaveFormat.JPEG, compress: 0.75, base64: true });
  // Browsers include a "data:" prefix; phones do not.
  return { uri: saved.uri, base64: (saved.base64 ?? '').replace(/^data:[^,]*,/, '') };
}

export default function DetailsStep() {
  const { t, errorText } = useLanguage();
  const { draft, change, clear } = useDraft();
  const { user, call } = useSession();
  const insets = useSafeAreaInsets();
  const [busy, setBusy] = useState(false);
  const [preparing, setPreparing] = useState(false);
  const [problem, setProblem] = useState('');

  const addPhoto = async (camera: boolean) => {
    setProblem('');
    try {
      if (camera && !(await ImagePicker.requestCameraPermissionsAsync()).granted) {
        setProblem(t('cameraDenied'));
        return;
      }
      const options: ImagePicker.ImagePickerOptions = { mediaTypes: ['images'], quality: 1 };
      const result = await (camera ? ImagePicker.launchCameraAsync(options) : ImagePicker.launchImageLibraryAsync(options));
      if (result.canceled) return;
      setPreparing(true);
      change({ photo: await shrink(result.assets[0]) });
    } catch {
      setProblem(t('errorPhoto'));
    } finally {
      setPreparing(false);
    }
  };

  const submit = async () => {
    setProblem('');
    if (!draft.description.trim()) {
      setProblem(t('describeFirst'));
      return;
    }
    if (!user) {
      router.push({ pathname: '/sign-in', params: { reason: 'submit' } });
      return;
    }
    setBusy(true);
    try {
      const { type, district, spot, description, urgency, place, photo } = draft;
      const { report } = await call<{ report: Report }>('/reports', {
        timeout: 60000,
        body: { type, district, latitude: spot![0], longitude: spot![1], description, urgency, place, photo: photo?.base64 ?? null },
      });
      router.dismissAll();
      router.push({ pathname: '/report/done', params: { id: report.id } });
      clear();
    } catch (error) {
      setProblem(errorText(error));
      if (error instanceof ApiError && error.code === 'sign_in') router.push({ pathname: '/sign-in', params: { reason: 'submit' } });
    } finally {
      setBusy(false);
    }
  };

  if (!draft.type || !draft.spot) {
    // After submitting, the draft is empty while this screen closes.
    return busy ? null : <Redirect href="/report" />;
  }
  return (
    <KeyboardAvoidingView style={styles.fill} behavior={Platform.OS === 'ios' ? 'padding' : 'height'} keyboardVerticalOffset={insets.top + 44}>
      <ScrollView contentContainerStyle={styles.page} keyboardShouldPersistTaps="handled">
        <Steps now={3} />
        <View style={[styles.card, shadow]}>
          <Field label={t('description')} placeholder={t('descriptionPlaceholder')} multiline maxLength={1000}
            value={draft.description} onChangeText={(description) => change({ description })} />
          <T size="small" tone={color.text}>{t('privateNote')}</T>
        </View>

        <View style={[styles.card, shadow]}>
          <T size="small" weight={600}>{t('urgency')}</T>
          <View style={styles.row}>
            {URGENCIES.map((urgency) => (
              <UrgencyChoice key={urgency.value} urgency={urgency} selected={draft.urgency === urgency.value} onPress={() => change({ urgency: urgency.value })} />
            ))}
          </View>
        </View>

        <View style={[styles.card, shadow]}>
          <T size="small" weight={600}>{t('photo')}</T>
          {draft.photo ? (
            <>
              <Image source={{ uri: draft.photo.uri }} style={styles.photo} resizeMode="cover" accessibilityLabel={t('photoAttached')} />
              <Button kind="soft" icon="delete" label={t('removePhoto')} onPress={() => change({ photo: null })} />
            </>
          ) : (
            <View style={styles.row}>
              <Button kind="soft" icon="photo-camera" label={t('takePhoto')} busy={preparing} style={styles.half} onPress={() => addPhoto(true)} />
              <Button kind="soft" icon="photo-library" label={t('chooseImage')} disabled={preparing} style={styles.half} onPress={() => addPhoto(false)} />
            </View>
          )}
        </View>
      </ScrollView>
      <View style={[styles.bottom, { paddingBottom: insets.bottom + 16 }]}>
        {problem ? <Notice text={problem} /> : <T size="small" tone={color.text}>{t('goesTo', { department: t(ISSUES[draft.type].department) })}</T>}
        <Button label={t(busy ? 'submitting' : 'submit')} busy={busy} disabled={preparing} onPress={submit} />
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  page: { gap: 12, padding: 16 },
  card: { gap: 10, padding: 18, backgroundColor: color.white, borderRadius: 20 },
  row: { flexDirection: 'row', gap: 8 },
  half: { flex: 1, paddingHorizontal: 10 },
  photo: { width: '100%', height: 200, backgroundColor: color.field, borderRadius: 14 },
  bottom: { gap: 10, paddingHorizontal: 16, paddingTop: 14, backgroundColor: color.white },
});
