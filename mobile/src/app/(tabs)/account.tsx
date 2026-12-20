import { ScrollView, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';

import { Button, Choice, color, shadow, T } from '../../components/ui';
import { useDraft } from '../../lib/draft';
import { useLanguage } from '../../lib/language';
import { useSession } from '../../lib/session';

export default function Account() {
  const { t, language, setLanguage } = useLanguage();
  const { user, signOut } = useSession();
  const { clear } = useDraft();
  const leave = () => {
    clear(); // The next person on this phone must not see an unfinished report.
    signOut();
  };

  return (
    <ScrollView contentContainerStyle={styles.page}>
      <View style={[styles.card, shadow]}>
        {user ? (
          <>
            <View>
              <T size="small" tone={color.text}>{t('signedInAs')}</T>
              <T size="heading" weight={700}>{user.name}</T>
              <T tone={color.text}>{user.email}</T>
            </View>
            <Button kind="soft" icon="logout" label={t('signOut')} onPress={leave} />
          </>
        ) : (
          <>
            <T>{t('signInWhy')}</T>
            <Button label={t('signIn')} onPress={() => router.push('/sign-in')} />
          </>
        )}
      </View>

      <View style={[styles.card, shadow]}>
        <T weight={700}>{t('language')}</T>
        <View style={styles.languages}>
          <Choice label="தமிழ்" selected={language === 'ta'} onPress={() => setLanguage('ta')} />
          <Choice label="English" selected={language === 'en'} onPress={() => setLanguage('en')} />
        </View>
      </View>

      <View style={[styles.card, shadow]}>
        <T weight={700}>{t('about')}</T>
        <T tone={color.text}>{t('aboutText')}</T>
        <T size="small" tone={color.text}>{t('mapCredit')}</T>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { gap: 14, padding: 16 },
  card: { gap: 14, padding: 20, backgroundColor: color.white, borderRadius: 20 },
  languages: { flexDirection: 'row', gap: 8, alignSelf: 'flex-start', padding: 4, backgroundColor: color.field, borderRadius: 16 },
});
