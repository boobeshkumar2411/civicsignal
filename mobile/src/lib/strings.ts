// Every text in the app. `ta` must have the same keys as `en`; TypeScript checks it.
// {name} marks a value that is filled in.
export const en = {
  tabHome: 'Home', tabBoard: 'Reports', tabMine: 'My reports', tabAccount: 'Account',

  heroTitle: 'Report a street problem. Follow it until it is fixed.',
  reportIssue: 'Report an issue',
  trackTitle: 'Already reported?', trackPlaceholder: 'CS-1042', trackButton: 'Check',
  whatNeedsFixing: 'What needs fixing?', latestReports: 'Latest reports', seeAll: 'See all',
  demoNotice: 'Independent demo, not a government service. Reports are not sent to any department.',

  Pothole: 'Road damage', PotholeHint: 'Potholes and broken surfaces',
  Streetlight: 'Streetlight', StreetlightHint: 'Broken or not working',
  WaterSupply: 'Water supply', WaterSupplyHint: 'Pipe leaks or no water',
  Waste: 'Garbage', WasteHint: 'Overflowing or not collected',
  Drainage: 'Drainage', DrainageHint: 'Blocked drains and flooding',
  roads: 'Roads & Transport', electrical: 'Electrical Services', water: 'Water & Drainage', sanitation: 'Sanitation & Waste',

  all: 'All', Escalated: 'Escalated', Attention: 'Needs attention', Progress: 'In progress', Resolved: 'Resolved',
  list: 'List', map: 'Map', search: 'Search reference or place', noMatches: 'No reports match.', noReports: 'No reports yet.', sample: 'Sample',

  stepIssue: 'Choose the issue', stepLocation: 'Mark the spot', stepDetails: 'Add the details',
  district: 'District', chooseDistrict: 'Choose a district', useMyLocation: 'Use my location', locating: 'Finding you…',
  tapMap: 'Tap the map to mark the exact spot.', spotMarked: 'Spot marked. Check that the district is correct.',
  landmark: 'Street or landmark (shown publicly)', landmarkPlaceholder: 'Near the bus stand',
  continue: 'Continue',
  locationDenied: 'Location access is off. Allow it in your phone settings, or tap the map.',
  locationFailed: 'Your location could not be found. Tap the map instead.',

  description: 'What is wrong?', descriptionPlaceholder: 'Describe the problem and how it affects people', privateNote: 'Only you and the responsible staff can see the description and photo.',
  urgency: 'How urgent is it?', Standard: 'Standard', High: 'High', SafetyCritical: 'Danger', hours: '{n} hours',
  photo: 'Photo (optional)', takePhoto: 'Take photo', chooseImage: 'Choose photo', removePhoto: 'Remove photo',
  cameraDenied: 'Camera access is off. Allow it in your phone settings, or choose a photo.',
  goesTo: 'Goes to {department}', submit: 'Submit report', submitting: 'Submitting…', describeFirst: 'Describe the problem before submitting.',
  submitted: 'Report submitted', yourReference: 'Your reference number', keepReference: 'Keep it to follow the progress. It is also saved in My reports.',
  viewProgress: 'View progress', done: 'Done',

  reportDetails: 'Report details', reported: 'Reported', since: 'Since {date}', due: 'Due {date}', wasDue: 'Was due {date}',
  location: 'Location', department: 'Department', urgencyLabel: 'Urgency', photoAttached: 'Photo', yourDescription: 'Description',
  justNow: 'Just now', minutesAgo: '{n} min ago', hoursAgo: '{n}h ago', daysAgo: '{n}d ago',
  hoursLeft: '{n}h left', daysLeft: '{n}d left', pastDeadline: 'Past deadline', closed: 'Closed {date}',

  signIn: 'Sign in', createAccount: 'Create account', signOut: 'Sign out', name: 'Full name', email: 'Email', password: 'Password', passwordHint: 'Password (8 characters or more)',
  haveAccount: 'Already have an account? Sign in', needAccount: 'New here? Create an account',
  signInToSubmit: 'Sign in to submit your report. Your answers are kept.', signInForMine: 'Sign in to see the reports you submitted.', signInWhy: 'Sign in to submit reports and follow your own.',
  mineEmpty: 'You have not reported anything yet.', signedInAs: 'Signed in as',
  nameShort: 'Enter your full name.', passwordShort: 'Use a password of at least 8 characters.',
  language: 'Language', about: 'About',
  aboutText: 'CivicSignal is an independent demo. It is not operated or endorsed by the Government of Tamil Nadu, and reports made here are not sent to any department. For official services, visit tn.gov.in.',
  mapCredit: 'Map data © OpenStreetMap contributors',

  offline: 'Cannot reach CivicSignal. Check your connection and try again.', retry: 'Try again',
  errorUnknown: 'Something went wrong. Please try again.', errorInvalid: 'Some information is missing or not valid.',
  errorWrongLogin: 'Email or password is incorrect.', errorEmailTaken: 'An account with this email already exists.', errorBadEmail: 'Enter a valid email address.',
  errorStaff: 'Staff accounts work on the CivicSignal website. This app is for residents.', errorTooMany: 'Too many attempts. Wait a few minutes and try again.',
  errorDuplicate: 'This issue is already reported nearby as {reference}.', errorPhoto: 'That photo could not be used. Try another one.',
  errorNotFound: 'No report found with this reference.', errorReference: 'Enter a reference like CS-1042.', errorSession: 'You were signed out. Please sign in again.',
};

export type Key = keyof typeof en;

export const ta: Record<Key, string> = {
  tabHome: 'முகப்பு', tabBoard: 'புகார்கள்', tabMine: 'எனது', tabAccount: 'கணக்கு',

  heroTitle: 'தெருப் பிரச்சினையைப் புகாரளியுங்கள். சரியாகும் வரை பின்தொடருங்கள்.',
  reportIssue: 'புகார் அளிக்க',
  trackTitle: 'ஏற்கெனவே புகார் அளித்தீர்களா?', trackPlaceholder: 'CS-1042', trackButton: 'பார்க்க',
  whatNeedsFixing: 'எதைச் சரிசெய்ய வேண்டும்?', latestReports: 'சமீபத்திய புகார்கள்', seeAll: 'அனைத்தும்',
  demoNotice: 'இது சுயாதீன மாதிரிச் செயலி; அரசு சேவை அல்ல. புகார்கள் எந்தத் துறைக்கும் அனுப்பப்படுவதில்லை.',

  Pothole: 'சாலைச் சேதம்', PotholeHint: 'பள்ளங்கள், உடைந்த சாலை',
  Streetlight: 'தெருவிளக்கு', StreetlightHint: 'உடைந்தது அல்லது எரியவில்லை',
  WaterSupply: 'குடிநீர்', WaterSupplyHint: 'குழாய் கசிவு அல்லது நீர் வரவில்லை',
  Waste: 'குப்பை', WasteHint: 'நிரம்பி வழிகிறது அல்லது அகற்றப்படவில்லை',
  Drainage: 'வடிகால்', DrainageHint: 'அடைப்பு, நீர் தேக்கம்',
  roads: 'சாலை மற்றும் போக்குவரத்து', electrical: 'மின் சேவைகள்', water: 'குடிநீர் மற்றும் வடிகால்', sanitation: 'சுகாதாரம் மற்றும் கழிவு',

  all: 'அனைத்தும்', Escalated: 'காலம் கடந்தது', Attention: 'கவனம் தேவை', Progress: 'பணி நடைபெறுகிறது', Resolved: 'சரிசெய்யப்பட்டது',
  list: 'பட்டியல்', map: 'வரைபடம்', search: 'புகார்களைத் தேடுங்கள்', noMatches: 'பொருந்தும் புகார்கள் இல்லை.', noReports: 'இன்னும் புகார்கள் இல்லை.', sample: 'மாதிரி',

  stepIssue: 'பிரச்சினையைத் தேர்ந்தெடுங்கள்', stepLocation: 'இடத்தைக் குறியுங்கள்', stepDetails: 'விவரங்களைச் சேருங்கள்',
  district: 'மாவட்டம்', chooseDistrict: 'மாவட்டத்தைத் தேர்ந்தெடுங்கள்', useMyLocation: 'என் இருப்பிடம்', locating: 'தேடுகிறது…',
  tapMap: 'சரியான இடத்தைக் குறிக்க வரைபடத்தைத் தொடுங்கள்.', spotMarked: 'இடம் குறிக்கப்பட்டது. மாவட்டம் சரியா எனப் பாருங்கள்.',
  landmark: 'தெரு அல்லது அடையாளம் (அனைவருக்கும் தெரியும்)', landmarkPlaceholder: 'பேருந்து நிலையம் அருகில்',
  continue: 'தொடரவும்',
  locationDenied: 'இருப்பிட அனுமதி இல்லை. தொலைபேசி அமைப்புகளில் அனுமதியுங்கள் அல்லது வரைபடத்தைத் தொடுங்கள்.',
  locationFailed: 'உங்கள் இருப்பிடம் கிடைக்கவில்லை. வரைபடத்தைத் தொடுங்கள்.',

  description: 'என்ன பிரச்சினை?', descriptionPlaceholder: 'பிரச்சினையையும் அதனால் ஏற்படும் பாதிப்பையும் விவரியுங்கள்', privateNote: 'விவரத்தையும் படத்தையும் நீங்களும் பொறுப்பான ஊழியர்களும் மட்டுமே பார்க்க முடியும்.',
  urgency: 'எவ்வளவு அவசரம்?', Standard: 'இயல்பு', High: 'அவசரம்', SafetyCritical: 'ஆபத்து', hours: '{n} மணி நேரம்',
  photo: 'படம் (விருப்பம்)', takePhoto: 'படம் எடுக்க', chooseImage: 'படம் தேர்ந்தெடுக்க', removePhoto: 'படத்தை நீக்க',
  cameraDenied: 'கேமரா அனுமதி இல்லை. தொலைபேசி அமைப்புகளில் அனுமதியுங்கள் அல்லது படத்தைத் தேர்ந்தெடுங்கள்.',
  goesTo: 'செல்லும் துறை: {department}', submit: 'புகாரைச் சமர்ப்பிக்க', submitting: 'சமர்ப்பிக்கிறது…', describeFirst: 'சமர்ப்பிக்கும் முன் பிரச்சினையை விவரியுங்கள்.',
  submitted: 'புகார் சமர்ப்பிக்கப்பட்டது', yourReference: 'உங்கள் புகார் எண்', keepReference: 'நிலையை அறிய இதைக் குறித்து வைத்துக்கொள்ளுங்கள். இது "எனது" பகுதியிலும் உள்ளது.',
  viewProgress: 'நிலையைப் பார்க்க', done: 'முடிந்தது',

  reportDetails: 'புகார் விவரங்கள்', reported: 'புகார் அளிக்கப்பட்டது', since: '{date} முதல்', due: 'கெடு: {date}', wasDue: 'கெடு முடிந்தது: {date}',
  location: 'இடம்', department: 'துறை', urgencyLabel: 'அவசர நிலை', photoAttached: 'படம்', yourDescription: 'விவரம்',
  justNow: 'இப்போது', minutesAgo: '{n} நிமிடம் முன்', hoursAgo: '{n} மணி முன்', daysAgo: '{n} நாள் முன்',
  hoursLeft: '{n} மணி உள்ளது', daysLeft: '{n} நாள் உள்ளது', pastDeadline: 'கெடு முடிந்தது', closed: 'முடிந்தது: {date}',

  signIn: 'உள்நுழைய', createAccount: 'கணக்கு உருவாக்க', signOut: 'வெளியேற', name: 'முழுப் பெயர்', email: 'மின்னஞ்சல்', password: 'கடவுச்சொல்', passwordHint: 'கடவுச்சொல் (குறைந்தது 8 எழுத்துகள்)',
  haveAccount: 'கணக்கு உள்ளதா? உள்நுழையுங்கள்', needAccount: 'புதியவரா? கணக்கு உருவாக்குங்கள்',
  signInToSubmit: 'புகாரைச் சமர்ப்பிக்க உள்நுழையுங்கள். உங்கள் விவரங்கள் அப்படியே இருக்கும்.', signInForMine: 'நீங்கள் அளித்த புகார்களைப் பார்க்க உள்நுழையுங்கள்.', signInWhy: 'புகார் அளிக்கவும் பின்தொடரவும் உள்நுழையுங்கள்.',
  mineEmpty: 'நீங்கள் இன்னும் புகார் அளிக்கவில்லை.', signedInAs: 'உள்நுழைந்தவர்',
  nameShort: 'உங்கள் முழுப் பெயரை உள்ளிடுங்கள்.', passwordShort: 'கடவுச்சொல்லில் குறைந்தது 8 எழுத்துகள் வேண்டும்.',
  language: 'மொழி', about: 'செயலி பற்றி',
  aboutText: 'CivicSignal ஒரு சுயாதீன மாதிரிச் செயலி. இதைத் தமிழ்நாடு அரசு இயக்கவில்லை, அங்கீகரிக்கவும் இல்லை. இங்கு அளிக்கும் புகார்கள் எந்தத் துறைக்கும் அனுப்பப்படுவதில்லை. அதிகாரப்பூர்வ சேவைகளுக்கு tn.gov.in தளத்தைப் பாருங்கள்.',
  mapCredit: 'வரைபடத் தரவு © OpenStreetMap பங்களிப்பாளர்கள்',

  offline: 'CivicSignal உடன் இணைக்க முடியவில்லை. இணைப்பைச் சரிபார்த்து மீண்டும் முயலுங்கள்.', retry: 'மீண்டும் முயல',
  errorUnknown: 'ஏதோ தவறு நேர்ந்தது. மீண்டும் முயலுங்கள்.', errorInvalid: 'சில விவரங்கள் இல்லை அல்லது சரியாக இல்லை.',
  errorWrongLogin: 'மின்னஞ்சல் அல்லது கடவுச்சொல் தவறு.', errorEmailTaken: 'இந்த மின்னஞ்சலில் ஏற்கெனவே கணக்கு உள்ளது.', errorBadEmail: 'சரியான மின்னஞ்சலை உள்ளிடுங்கள்.',
  errorStaff: 'ஊழியர் கணக்குகள் CivicSignal இணையதளத்தில் மட்டுமே செயல்படும். இந்தச் செயலி பொதுமக்களுக்கானது.', errorTooMany: 'பல முறை முயன்றுவிட்டீர்கள். சில நிமிடங்கள் கழித்து முயலுங்கள்.',
  errorDuplicate: 'இந்தப் பிரச்சினை அருகிலேயே {reference} என்ற எண்ணில் ஏற்கெனவே பதிவாகியுள்ளது.', errorPhoto: 'அந்தப் படத்தைப் பயன்படுத்த முடியவில்லை. வேறு படத்தை முயலுங்கள்.',
  errorNotFound: 'இந்த எண்ணில் புகார் எதுவும் இல்லை.', errorReference: 'CS-1042 போன்ற எண்ணை உள்ளிடுங்கள்.', errorSession: 'நீங்கள் வெளியேற்றப்பட்டீர்கள். மீண்டும் உள்நுழையுங்கள்.',
};

export const MONTHS = {
  en: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
  ta: ['ஜன', 'பிப்', 'மார்ச்', 'ஏப்', 'மே', 'ஜூன்', 'ஜூலை', 'ஆக', 'செப்', 'அக்', 'நவ', 'டிச'],
};
