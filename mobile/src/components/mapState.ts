// What the app tells the map page (mobile/map/index.html), and what the map answers.
import { API_URL } from '../lib/api';
import { type Report, STATUS_STYLE } from '../lib/domain';

export const MAP_URL = `${API_URL}/map/`;

export type MapProps = {
  reports: Report[];
  view: { center: [number, number]; zoom: number };
  pin?: [number, number] | null;
  onPick?: (latitude: number, longitude: number) => void;
  onOpen: (id: string) => void;
};

/** `markers` must stay first: the map page recognises messages by it. */
export const mapState = ({ reports, view, pin, onPick }: MapProps) => JSON.stringify({
  markers: reports.map(({ id, latitude, longitude, status }) => ({ id, latitude, longitude, color: STATUS_STYLE[status].dot })),
  pin: pin ?? null,
  canPick: Boolean(onPick),
  view,
});

export function handleMessage(text: string, { onPick, onOpen }: MapProps, onReady: () => void) {
  let message;
  try {
    message = JSON.parse(text);
  } catch {
    return;
  }
  if (message.type === 'ready') onReady();
  else if (message.type === 'pick') onPick?.(message.latitude, message.longitude);
  else if (message.type === 'open') onOpen(message.id);
}
