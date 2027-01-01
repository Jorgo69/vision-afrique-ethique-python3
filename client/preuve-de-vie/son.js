/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Vendredi 01 Janvier 2027 18:22
 * @ Description: Voix, sons et vibrations, pour guider une personne qui ne voit plus l'écran
 *
 * @ Modified by: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Modified time: Vendredi 01 Janvier 2027 19:58
 */
let contexte = null, active = true;

/** Coupe ou remet la voix. Les sons courts restent : ils disent que la photo est prise. */
export function activerVoix(oui) { active = oui; if (!oui) globalThis.speechSynthesis?.cancel(); }

/** À appeler pendant un appui : les téléphones refusent tout son avant. */
export function preparer() {
  contexte ??= new AudioContext();
  contexte.resume();
  // Une phrase vide débloque la voix sur iPhone
  if (globalThis.speechSynthesis) speechSynthesis.speak(new SpeechSynthesisUtterance(""));
}

/** Choisit une voix française installée sur l'appareil : les autres passent par internet. */
function voixLocale() {
  return speechSynthesis.getVoices().find(v => v.lang.startsWith("fr") && v.localService);
}

/** Dit si la voix peut guider seule, sans l'écran. */
export const voixPossible = () => active && !!globalThis.speechSynthesis && !!voixLocale();

/** Dit une phrase et attend sa fin. Sans voix, laisse le temps de la lire. */
export function dire(texte) {
  const lecture = new Promise(suite => setTimeout(suite, 900 + texte.length * 35));
  const voix = active && globalThis.speechSynthesis ? voixLocale() : null;
  if (!voix) return lecture;
  speechSynthesis.cancel();
  const phrase = Object.assign(new SpeechSynthesisUtterance(texte), { voice: voix, lang: voix.lang });
  const fin = new Promise(suite => { phrase.onend = phrase.onerror = suite; });
  speechSynthesis.speak(phrase);
  // Certains téléphones ne disent jamais que la phrase est finie
  return Promise.race([fin, new Promise(suite => setTimeout(suite, 6000))]);
}

/** Joue une note. */
function note(frequence, debut, duree) {
  const source = contexte.createOscillator(), volume = contexte.createGain(), t = contexte.currentTime + debut;
  source.frequency.value = frequence;
  volume.gain.setValueAtTime(0.18, t); volume.gain.exponentialRampToValueAtTime(0.001, t + duree);
  source.connect(volume).connect(contexte.destination);
  source.start(t); source.stop(t + duree);
}

/** Deux notes qui montent et une vibration : la photo est prise, et elle est bonne. */
export function reussi() {
  if (contexte) { note(660, 0, 0.15); note(990, 0.12, 0.3); }
  navigator.vibrate?.(120);
}
