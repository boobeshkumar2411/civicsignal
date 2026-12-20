import { useEffect } from 'react';
import { PublicSans_400Regular } from '@expo-google-fonts/public-sans/400Regular';
import { PublicSans_600SemiBold } from '@expo-google-fonts/public-sans/600SemiBold';
import { PublicSans_700Bold } from '@expo-google-fonts/public-sans/700Bold';
import { useFonts } from 'expo-font';
import { Stack } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';

import { color, useFont } from '../components/ui';
import { DraftProvider } from '../lib/draft';
import { LanguageProvider, useLanguage } from '../lib/language';
import { SessionProvider, useSession } from '../lib/session';

SplashScreen.preventAutoHideAsync();

export const unstable_settings = { anchor: '(tabs)' };

export default function RootLayout() {
  return (
    <LanguageProvider>
      <SessionProvider>
        <DraftProvider>
          <Screens />
        </DraftProvider>
      </SessionProvider>
    </LanguageProvider>
  );
}

function Screens() {
  const { t } = useLanguage();
  const { ready } = useSession();
  const titleFont = useFont(600);
  const [fontsLoaded, fontError] = useFonts({ PublicSans_400Regular, PublicSans_600SemiBold, PublicSans_700Bold });
  const canShow = ready && (fontsLoaded || Boolean(fontError));

  useEffect(() => {
    if (canShow) SplashScreen.hideAsync();
  }, [canShow]);
  if (!canShow) return null;

  return (
    <>
      <StatusBar style="light" />
      <Stack screenOptions={{
        headerStyle: { backgroundColor: color.dusk }, headerTintColor: color.white, headerTitleStyle: { ...titleFont, fontSize: 18 },
        headerShadowVisible: false, headerBackButtonDisplayMode: 'minimal', contentStyle: { backgroundColor: color.page },
      }}>
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen name="report/index" options={{ title: t('stepIssue') }} />
        <Stack.Screen name="report/location" options={{ title: t('stepLocation') }} />
        <Stack.Screen name="report/details" options={{ title: t('stepDetails') }} />
        <Stack.Screen name="report/done" options={{ headerShown: false, gestureEnabled: false }} />
        <Stack.Screen name="complaint/[id]" options={{ title: t('reportDetails') }} />
        <Stack.Screen name="sign-in" options={{ title: t('signIn'), presentation: 'modal' }} />
      </Stack>
    </>
  );
}
