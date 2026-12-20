// Browser preview of the map; phones use ReportMap.tsx.
import { useEffect, useRef, useState } from 'react';

import { API_URL } from '../lib/api';
import { handleMessage, MAP_URL, type MapProps, mapState } from './mapState';

export function ReportMap(props: MapProps) {
  const frame = useRef<HTMLIFrameElement>(null);
  const [ready, setReady] = useState(false);
  const state = mapState(props);

  useEffect(() => {
    const listen = (event: MessageEvent) => {
      if (event.source === frame.current?.contentWindow) handleMessage(event.data, props, () => setReady(true));
    };
    window.addEventListener('message', listen);
    return () => window.removeEventListener('message', listen);
  }, [props]);
  useEffect(() => {
    if (ready) frame.current?.contentWindow?.postMessage(state, API_URL);
  }, [ready, state]);

  return <iframe ref={frame} src={MAP_URL} title="Map" style={{ flex: 1, width: '100%', border: 0 }} />;
}
