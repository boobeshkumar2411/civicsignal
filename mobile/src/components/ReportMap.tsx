import { useEffect, useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { WebView } from 'react-native-webview';

import { API_URL } from '../lib/api';
import { useLanguage } from '../lib/language';
import { handleMessage, MAP_URL, type MapProps, mapState } from './mapState';
import { color, Placeholder } from './ui';

export function ReportMap(props: MapProps) {
  const { t } = useLanguage();
  const web = useRef<WebView<object>>(null);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);
  const state = mapState(props);

  useEffect(() => {
    if (ready) web.current?.injectJavaScript(`update(${state}); true;`);
  }, [ready, state]);

  if (failed) return <Placeholder text={t('offline')} action={t('retry')} onAction={() => setFailed(false)} />;
  return (
    <View style={styles.fill}>
      <WebView<object> ref={web} source={{ uri: MAP_URL }} style={styles.map} originWhitelist={[API_URL]} applicationNameForUserAgent="CivicSignal/1.0"
        onLoadStart={() => setReady(false)} onMessage={({ nativeEvent }) => handleMessage(nativeEvent.data, props, () => setReady(true))}
        onError={() => setFailed(true)} onHttpError={() => setFailed(true)} nestedScrollEnabled overScrollMode="never" bounces={false} />
    </View>
  );
}

const styles = StyleSheet.create({ fill: { flex: 1 }, map: { flex: 1, backgroundColor: color.field } });
