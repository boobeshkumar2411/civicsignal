import { Tabs } from 'expo-router/js-tabs';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { color, Icon, useFont } from '../../components/ui';
import type { IconName } from '../../lib/domain';
import { useLanguage } from '../../lib/language';
import type { Key } from '../../lib/strings';

const TABS: { name: string; title: Key; icon: IconName }[] = [
  { name: 'index', title: 'tabHome', icon: 'home' },
  { name: 'board', title: 'tabBoard', icon: 'list-alt' },
  { name: 'mine', title: 'tabMine', icon: 'assignment' },
  { name: 'account', title: 'tabAccount', icon: 'person' },
];

export default function TabLayout() {
  const { t } = useLanguage();
  const titleFont = useFont(600);
  const insets = useSafeAreaInsets();
  return (
    <Tabs screenOptions={{
      headerStyle: { backgroundColor: color.dusk }, headerTintColor: color.white, headerTitleStyle: { ...titleFont, fontSize: 20 },
      headerTitleAlign: 'left', headerShadowVisible: false, sceneStyle: { backgroundColor: color.page },
      tabBarActiveTintColor: color.accent, tabBarInactiveTintColor: color.text, tabBarLabelStyle: { ...titleFont, fontSize: 12, lineHeight: 18 },
      tabBarStyle: { height: 64 + insets.bottom, paddingTop: 5, backgroundColor: color.white, borderTopWidth: 0, boxShadow: '0 -2px 14px rgba(20,40,43,0.07)' },
    }}>
      {TABS.map(({ name, title, icon }) => (
        <Tabs.Screen key={name} name={name} options={{
          title: t(title), headerShown: name !== 'index', tabBarIcon: ({ color: tone }) => <Icon name={icon} size={25} tone={String(tone)} />,
        }} />
      ))}
    </Tabs>
  );
}
