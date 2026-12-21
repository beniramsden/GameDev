// Local-only presentation language. Never transmit this setting to the other player.
const strings={
  'Host expedition':'Expedition starten','Resume expedition':'Expedition fortsetzen',
  'Join a friend':'Freund beitreten','Practice alone':'Alleine üben',
  'Field guide':'Handbuch','Connection':'Verbindung',
  'Online · peer to peer':'Online · Direktverbindung','Two tabs':'Zwei Tabs',
  'Your friend’s invitation code':'Einladungscode deines Freundes',
  'Join expedition':'Expedition beitreten','Back':'Zurück','Cancel':'Abbrechen',
  'Reaching the pass...':'Der Pass wird erreicht …',
  'Two-player co-op':'Koop für zwei Spieler',
  'Copy invite':'Einladung kopieren','Map & journal':'Karte & Tagebuch',
  'Signal':'Signal','Menu':'Menü','The watch register':'Wächterbuch',
  'Close':'Schließen','Townsfolk':'Stadtbewohner','Complete':'Abgeschlossen',
  'Select a site to track it':'Wähle einen Ort als Ziel',
  'Sound on':'Ton an','Sound off':'Ton aus','Look':'Blick',
  'Copy invitation':'Einladung kopieren','Return':'Zurück',
  'Leave expedition':'Expedition verlassen','Opening Vespera':'Vespera wird geladen',
  'The Last Crossing':'Die letzte Überfahrt',
  'Three cable cars hang above the gorge. The register lists twenty-six passengers. From the far side, twenty-seven voices answer.':'Drei Seilbahnen hängen über der Schlucht. Im Register stehen sechsundzwanzig Fahrgäste. Von der anderen Seite antworten siebenundzwanzig Stimmen.',
  'The crossing is safe':'Die Überfahrt ist gesichert',
  'Take the twin brakes':'Bediene die Zwillingsbremsen',
  'Speak to Steward Mara':'Sprich mit Verwalterin Mara',
  'Waiting':'Warten','Together':'Zusammen',
  'Switch wardens':'Wächter wechseln',
  'Click to look around · WASD to move':'Klicken zum Umsehen · WASD zum Bewegen',
  'Click to look · P for menu':'Klicken zum Umsehen · P für Menü',
  'The watch begins':'Die Wache beginnt',
  'The watch':'Die Wache',
  'The crossing':'Die Überfahrt',
  'Look north. The cars are coming home.':'Sieh nach Norden. Die Wagen kehren zurück.',
  'Copy a link for your friend':'Link für deinen Freund kopiert',
  'Copied the room code':'Raumcode kopiert',
  'Enter the six characters your friend sees.':'Gib die sechs Zeichen ein, die dein Freund sieht.',
  'Expedition menu':'Expeditionsmenü','Watch handbook':'Wächterhandbuch',
  'Two wardens':'Zwei Wächter','Twenty-seven voices':'Siebenundzwanzig Stimmen',
  'Explore Vespera':'Vespera erkunden','Return to town':'Zurück in die Stadt',
  'Close guide':'Handbuch schließen','End for both wardens':'Für beide Wächter beenden',
  'Opening the watch…':'Die Wache beginnt …'
};
let language='en';
try{language=localStorage.getItem('frostwake-language')==='de'?'de':'en'}catch{}
export const getLanguage=()=>language;
export function translate(value){
  if(language!=='de'||typeof value!=='string')return value;
  return strings[value]??value
    .replace(/^(\\d+) of 12 complete$/,'$1 von 12 abgeschlossen')
    .replace(/^Room ([A-Z0-9]+) · /,'Raum $1 · ')
    .replace(/^Share code /,'Teile den Code ')
    .replace(/^Waiting   ·/,'Warten   ·')
    .replace(/^Together   ·/,'Zusammen   ·')
    .replace(/^V   ·   Switch wardens$/,'V   ·   Wächter wechseln');
}
export function setLanguage(next){
  language=next==='de'?'de':'en';
  document.documentElement.lang=language;
  try{localStorage.setItem('frostwake-language',language)}catch{}
  document.querySelectorAll('[data-i18n]').forEach(el=>{
    const key=el.dataset.i18n;
    el.textContent=translate(key);
  });
}
export function initLanguage(){
  document.querySelectorAll('[data-i18n]').forEach(el=>{
    el.dataset.i18n=el.textContent.trim();
  });
  const selector=document.getElementById('language');
  selector.value=language;
  selector.addEventListener('change',()=>setLanguage(selector.value));
  setLanguage(language);
}
