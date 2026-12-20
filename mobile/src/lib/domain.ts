// Mirrors civicsignal/domain.py. The server decides routing and deadlines.
import type { ComponentProps } from 'react';
import type { ImageSourcePropType } from 'react-native';
import type MaterialIcons from '@expo/vector-icons/MaterialIcons';

import type { Key } from './strings';

export type IconName = ComponentProps<typeof MaterialIcons>['name'];
export type IssueType = 'Pothole' | 'Streetlight' | 'Water Supply' | 'Waste' | 'Drainage';
export type Status = 'Escalated' | 'Attention' | 'Progress' | 'Resolved';
export type Urgency = 'Standard' | 'High' | 'Safety critical';

export type Report = {
  id: string;
  type: IssueType;
  district: string;
  place: string;
  department: string;
  urgency: Urgency;
  latitude: number;
  longitude: number;
  status: Status;
  sample: boolean;
  description: string | null;
  hasPhoto: boolean;
  createdAt: string;
  updatedAt: string;
  dueAt: string;
};

export const ISSUES: Record<IssueType, { label: Key; hint: Key; department: Key; icon: IconName; art: ImageSourcePropType }> = {
  'Pothole': { label: 'Pothole', hint: 'PotholeHint', department: 'roads', icon: 'edit-road', art: require('../../assets/issue-pothole.png') },
  'Streetlight': { label: 'Streetlight', hint: 'StreetlightHint', department: 'electrical', icon: 'lightbulb', art: require('../../assets/issue-streetlight.png') },
  'Water Supply': { label: 'WaterSupply', hint: 'WaterSupplyHint', department: 'water', icon: 'water-drop', art: require('../../assets/issue-water.png') },
  'Waste': { label: 'Waste', hint: 'WasteHint', department: 'sanitation', icon: 'delete', art: require('../../assets/issue-waste.png') },
  'Drainage': { label: 'Drainage', hint: 'DrainageHint', department: 'water', icon: 'flood', art: require('../../assets/issue-drainage.png') },
};
export const ISSUE_TYPES = Object.keys(ISSUES) as IssueType[];

export const URGENCIES: { value: Urgency; label: Key; hours: number }[] = [
  { value: 'Standard', label: 'Standard', hours: 24 },
  { value: 'High', label: 'High', hours: 12 },
  { value: 'Safety critical', label: 'SafetyCritical', hours: 4 },
];

export const STATUSES: Status[] = ['Escalated', 'Attention', 'Progress', 'Resolved'];
export const STATUS_STYLE: Record<Status, { dot: string; background: string; text: string }> = {
  Escalated: { dot: '#c93a2b', background: '#fce3df', text: '#96281b' },
  Attention: { dot: '#d98e14', background: '#fdeed2', text: '#714703' },
  Progress: { dot: '#2673b8', background: '#deecf9', text: '#174f82' },
  Resolved: { dot: '#23855a', background: '#dbf1e5', text: '#155a3a' },
};

// Tamil name and the approximate position of the headquarters, used to centre the map.
export const DISTRICTS: Record<string, { ta: string; center: [number, number] }> = {
  'Ariyalur': { ta: 'அரியலூர்', center: [11.14, 79.08] },
  'Chengalpattu': { ta: 'செங்கல்பட்டு', center: [12.69, 79.98] },
  'Chennai': { ta: 'சென்னை', center: [13.08, 80.27] },
  'Coimbatore': { ta: 'கோயம்புத்தூர்', center: [11.01, 76.96] },
  'Cuddalore': { ta: 'கடலூர்', center: [11.75, 79.76] },
  'Dharmapuri': { ta: 'தர்மபுரி', center: [12.13, 78.16] },
  'Dindigul': { ta: 'திண்டுக்கல்', center: [10.37, 77.98] },
  'Erode': { ta: 'ஈரோடு', center: [11.34, 77.72] },
  'Kallakurichi': { ta: 'கள்ளக்குறிச்சி', center: [11.74, 78.96] },
  'Kancheepuram': { ta: 'காஞ்சிபுரம்', center: [12.83, 79.70] },
  'Kanniyakumari': { ta: 'கன்னியாகுமரி', center: [8.18, 77.41] },
  'Karur': { ta: 'கரூர்', center: [10.96, 78.08] },
  'Krishnagiri': { ta: 'கிருஷ்ணகிரி', center: [12.52, 78.21] },
  'Madurai': { ta: 'மதுரை', center: [9.92, 78.12] },
  'Mayiladuthurai': { ta: 'மயிலாடுதுறை', center: [11.10, 79.65] },
  'Nagapattinam': { ta: 'நாகப்பட்டினம்', center: [10.77, 79.84] },
  'Namakkal': { ta: 'நாமக்கல்', center: [11.22, 78.17] },
  'Perambalur': { ta: 'பெரம்பலூர்', center: [11.23, 78.88] },
  'Pudukkottai': { ta: 'புதுக்கோட்டை', center: [10.38, 78.82] },
  'Ramanathapuram': { ta: 'இராமநாதபுரம்', center: [9.37, 78.83] },
  'Ranipet': { ta: 'இராணிப்பேட்டை', center: [12.93, 79.33] },
  'Salem': { ta: 'சேலம்', center: [11.66, 78.15] },
  'Sivaganga': { ta: 'சிவகங்கை', center: [9.85, 78.48] },
  'Tenkasi': { ta: 'தென்காசி', center: [8.96, 77.32] },
  'Thanjavur': { ta: 'தஞ்சாவூர்', center: [10.79, 79.14] },
  'The Nilgiris': { ta: 'நீலகிரி', center: [11.41, 76.70] },
  'Theni': { ta: 'தேனி', center: [10.01, 77.48] },
  'Thoothukudi': { ta: 'தூத்துக்குடி', center: [8.76, 78.13] },
  'Tiruchirappalli': { ta: 'திருச்சிராப்பள்ளி', center: [10.79, 78.70] },
  'Tirunelveli': { ta: 'திருநெல்வேலி', center: [8.71, 77.76] },
  'Tirupathur': { ta: 'திருப்பத்தூர்', center: [12.50, 78.57] },
  'Tiruppur': { ta: 'திருப்பூர்', center: [11.11, 77.34] },
  'Tiruvallur': { ta: 'திருவள்ளூர்', center: [13.14, 79.91] },
  'Tiruvannamalai': { ta: 'திருவண்ணாமலை', center: [12.23, 79.07] },
  'Tiruvarur': { ta: 'திருவாரூர்', center: [10.77, 79.64] },
  'Vellore': { ta: 'வேலூர்', center: [12.92, 79.13] },
  'Viluppuram': { ta: 'விழுப்புரம்', center: [11.94, 79.49] },
  'Virudhunagar': { ta: 'விருதுநகர்', center: [9.58, 77.95] },
};
export const DEFAULT_DISTRICT = 'Namakkal';

/** A suggestion only: the nearest headquarters is not always in the same district. */
export function nearestDistrict(latitude: number, longitude: number) {
  const distance = ([lat, lng]: [number, number]) => Math.hypot(lat - latitude, lng - longitude);
  return Object.keys(DISTRICTS).reduce((best, name) =>
    (distance(DISTRICTS[name].center) < distance(DISTRICTS[best].center) ? name : best));
}
