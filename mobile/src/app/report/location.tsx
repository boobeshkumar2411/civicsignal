import { useCallback, useState } from 'react';
import { KeyboardAvoidingView, Platform, StyleSheet, View } from 'react-native';
import * as Location from 'expo-location';
import { Redirect, router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { DistrictPicker } from '../../components/DistrictPicker';
import { ReportMap } from '../../components/ReportMap';
import { Steps } from '../../components/Steps';
import { Button, color, Field, Icon, Notice, T } from '../../components/ui';
import { request } from '../../lib/api';
import { DISTRICTS, nearestDistrict, type Report } from '../../lib/domain';
import { useDraft } from '../../lib/draft';
import { useLanguage } from '../../lib/language';
import type { Key } from '../../lib/strings';
import { useLoad } from '../../lib/useLoad';

export default function LocationStep() {
  const { t } = useLanguage();
  const { draft, change } = useDraft();
  const insets = useSafeAreaInsets();
  // Nearby reports help people notice that an issue is already known.
  const { data } = useLoad(useCallback(() => request<{ reports: Report[] }>('/reports'), []));
  const [view, setView] = useState({ center: draft.spot ?? DISTRICTS[draft.district].center, zoom: draft.spot ? 17 : 13 });
  const [locating, setLocating] = useState(false);
  const [problem, setProblem] = useState<Key | null>(null);

  const locate = async () => {
    setLocating(true);
    setProblem(null);
    try {
      const { granted } = await Location.requestForegroundPermissionsAsync();
      if (!granted) {
        setProblem('locationDenied');
        return;
      }
      const { coords } = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High });
      const spot: [number, number] = [coords.latitude, coords.longitude];
      change({ spot, district: nearestDistrict(...spot) });
      setView({ center: spot, zoom: 17 });
    } catch {
      setProblem('locationFailed');
    } finally {
      setLocating(false);
    }
  };

  if (!draft.type) return <Redirect href="/report" />;
  return (
    <KeyboardAvoidingView style={styles.page} behavior={Platform.OS === 'ios' ? 'padding' : 'height'} keyboardVerticalOffset={insets.top + 44}>
      <View style={styles.top}>
        <Steps now={2} />
        <DistrictPicker value={draft.district} onChange={(district) => {
          if (district === draft.district) return;
          change({ district });
          // Keep a marked spot: this is often someone correcting the suggested district.
          if (!draft.spot) setView({ center: DISTRICTS[district].center, zoom: 13 });
        }} />
      </View>
      <View style={styles.map}>
        <ReportMap reports={data?.reports ?? []} view={view} pin={draft.spot}
          onPick={(latitude, longitude) => {
            setProblem(null);
            change({ spot: [latitude, longitude] });
          }}
          onOpen={(id) => router.push({ pathname: '/complaint/[id]', params: { id } })} />
        <View style={styles.locate}><Button kind="lamp" icon="my-location" label={t(locating ? 'locating' : 'useMyLocation')} busy={locating} onPress={locate} /></View>
      </View>
      <View style={[styles.bottom, { paddingBottom: insets.bottom + 16 }]}>
        {problem ? <Notice text={t(problem)} /> : (
          <View style={styles.state}>
            <Icon name={draft.spot ? 'check-circle' : 'touch-app'} tone={draft.spot ? '#23855a' : color.text} />
            <T size="small" weight={600} tone={draft.spot ? '#155a3a' : color.text} style={styles.stateText}>{t(draft.spot ? 'spotMarked' : 'tapMap')}</T>
          </View>
        )}
        <Field label={t('landmark')} placeholder={t('landmarkPlaceholder')} value={draft.place} maxLength={200} onChangeText={(place) => change({ place })} />
        <Button label={t('continue')} disabled={!draft.spot} onPress={() => router.push('/report/details')} />
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1 },
  top: { gap: 12, padding: 16 },
  map: { flex: 1, minHeight: 120 },
  locate: { position: 'absolute', left: 12, bottom: 34 },
  bottom: { gap: 12, paddingHorizontal: 16, paddingTop: 14, backgroundColor: color.white },
  state: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  stateText: { flex: 1 },
});
