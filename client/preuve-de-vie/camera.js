/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Vendredi 01 Janvier 2027 18:22
 * @ Description: Guide les mouvements de la tête et prend chaque photo au bon moment
 *
 * @ Modified by: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Modified time: Vendredi 01 Janvier 2027 21:34
 */
import { conseiller, QUOI_FAIRE } from "./api.js";
import { dire, reussi } from "./son.js";

const $ = id => document.getElementById(id);
const video = $("video");
const pause = ms => new Promise(suite => setTimeout(suite, ms));
// Au plus 200 images par minute : l'API en accepte 240
const RYTHME = 300;
// Images comparées pour chaque mouvement : moins d'une seconde de plus
const ESSAIS_NETS = 3;
// Une tête tournée met quelques secondes. Chercher plus longtemps aide surtout une photo qu'on incline (E-026)
const DUREE_MOUVEMENT = 20_000;
// Temps gardé à la fin du défi pour dire que c'est fini et envoyer les photos
const DUREE_ENVOI = 5000;
// Assez pour reconnaître un visage, assez léger pour être envoyé plusieurs fois par seconde
const COTE = 960;
const COTES = { gauche: "gauche", droite: "droite" };
// arriere : la personne ne voit pas l'écran, et l'image n'est pas en miroir
let numero = 0, arriere = false;

/** L'essai a été arrêté par la personne. */
export class Arret extends Error {}

/** Arrête l'essai en cours et éteint la caméra. */
export function arreter() {
  numero++;
  globalThis.speechSynthesis?.cancel();
  video.srcObject?.getTracks().forEach(piste => piste.stop());
  video.srcObject = null;
}

/** Ouvre la caméra choisie, et explique quoi faire si c'est refusé. */
async function ouvrir() {
  if (!navigator.mediaDevices) throw new Error("La caméra ne marche qu'en HTTPS. Sur un téléphone, lancez l'outil avec --telephone.");
  try {
    video.srcObject = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: arriere ? "environment" : "user", width: { ideal: 1280 }, height: { ideal: 960 } }, audio: false });
  } catch (e) {
    throw new Error(e.name === "NotAllowedError"
      ? "La caméra est refusée. Autorisez-la dans les réglages du navigateur pour cette page, puis recommencez."
      : "La caméra est introuvable, ou une autre application l'utilise. Fermez-la, puis recommencez.");
  }
  // Un ordinateur ou une tablette peut n'avoir qu'une caméra : se fier à celle qui s'est ouverte
  const ouverte = video.srcObject.getVideoTracks()[0].getSettings().facingMode;
  if (ouverte) arriere = ouverte === "environment";
  $("camera").classList.toggle("arriere", arriere);
  await video.play();
}

/** Prend une image, dans le vrai sens. */
function photographier() {
  const f = Math.min(1, COTE / Math.max(video.videoWidth, video.videoHeight));
  const toile = Object.assign(document.createElement("canvas"), { width: Math.round(video.videoWidth * f), height: Math.round(video.videoHeight * f) });
  toile.getContext("2d").drawImage(video, 0, 0, toile.width, toile.height);
  return new Promise(suite => toile.toBlob(suite, "image/jpeg", 0.92));
}

/** Choisit la phrase à dire avant un mouvement, selon celui d'avant. */
function phrase(sens, avant) {
  const cible = arriere ? "la caméra" : "l'écran";
  if (sens === "face") return avant ? `Revenez face à ${cible}` : `Regardez ${cible}`;
  return avant && avant !== "face" ? `Maintenant, tournez vers la ${COTES[sens]}` : `Tournez doucement la tête vers la ${COTES[sens]}`;
}

/** Côté de l'écran où la personne se voit tourner. En miroir, sa gauche est à gauche. */
const cote = sens => arriere ? { gauche: "droite", droite: "gauche" }[sens] : sens;

/** Remplit l'arc du côté demandé, de 0 à 1. */
function remplir(sens, part) {
  for (const bord of Object.keys(COTES)) {
    const arc = $(`arc-${bord}`), plein = bord === cote(sens) ? Math.max(0, Math.min(1, part)) * 100 : 0;
    arc.style.strokeDasharray = `${plein} 200`; arc.style.opacity = plein > 2 ? 1 : 0;
  }
}

/** Dit ce qu'il faut changer, ou rien si la personne est en bonne voie. */
function conseil(avis, sens, avance) {
  if (!avis) return "Connexion lente, patientez";
  if (avis.problem === "absent") return avance > 0.6 ? "Un peu trop : revenez doucement" : arriere ? "Placez votre visage devant la caméra" : "Placez votre visage dans l'ovale";
  if (avis.problem === "plusieurs") return "Restez seul devant la caméra";
  if (avis.problem === "loin") return "Approchez le téléphone";
  if (sens === "face") return Math.abs(avis.turn) > 0.43 ? "Regardez bien en face" : avis.problem ? "Image floue : plus de lumière, et ne bougez plus" : "";
  const part = avis.turn * (sens === "gauche" ? 1 : -1);
  if (part < -0.43) return `De l'autre côté : vers la ${COTES[sens]}`;
  if (part >= 1) return "Image floue : restez comme ça, sans bouger";
  return part > 0.5 ? "Encore un peu" : "";
}

/**
 * Après une première bonne image, en juge d'autres et garde la plus nette : elle est mieux reconnue.
 * Rend null si aucune ne confirme le mouvement : une photo inclinée paraît parfois tournée, le temps d'une image.
 */
async function meilleure(image, nettete, sens, essai) {
  let confirme = false;
  for (let i = 1; i < ESSAIS_NETS; i++) {
    await pause(RYTHME / 2);
    const autre = await photographier();
    const avis = autre && await conseiller(autre);
    if (essai !== numero) throw new Arret();
    if (!avis || avis.problem || avis.direction !== sens) continue;
    confirme = true;
    if (avis.sharpness > nettete) { image = autre; nettete = avis.sharpness; }
  }
  return confirme ? image : null;
}

/** Attend que la tête soit bien placée et l'image nette, puis rend l'image la plus nette. S'arrête à la fin du défi. */
async function attendre(sens, essai, finDefi) {
  // De face, la personne s'installe encore : lui laisser tout le défi
  const finMouvement = sens === "face" ? Infinity : performance.now() + DUREE_MOUVEMENT;
  // Sans écran, la voix est le seul repère : la faire parler plus souvent
  const silence = arriere ? 3000 : 5000;
  let avance = 0, precedent = "", ditA = performance.now(), floues = 0;
  for (;;) {
    const debut = performance.now();
    if (debut > finDefi) throw new Error(QUOI_FAIRE.CHALLENGE_EXPIRED);
    if (debut > finMouvement) throw new Error(`Le mouvement vers la ${COTES[sens]} n'a pas été vu à temps. Recommencez, en tournant un peu la tête.`);
    const image = await photographier();
    const avis = image && await conseiller(image);
    if (essai !== numero) throw new Arret();
    if (avis && !avis.problem && avis.direction === sens) {
      const choisie = await meilleure(image, avis.sharpness, sens, essai);
      if (choisie) return choisie;
      continue;
    }
    // Visage perdu : garder le dernier avancement, qui dit s'il a trop tourné
    if (avis && avis.problem !== "absent") avance = avis.turn * (sens === "gauche" ? 1 : -1);
    remplir(sens, avance);
    if (avis?.problem === "flou") floues++;
    // Une dizaine de secondes de flou : la caméra avant de ce téléphone ne suffit sans doute pas
    const texte = !arriere && floues > 30 ? "Toujours flou : touchez Arrêter, puis choisissez la caméra arrière" : conseil(avis, sens, sens === "face" ? 0 : avance);
    // Attendre deux avis semblables : sinon le texte clignote
    if (texte === precedent) $("conseil").textContent = texte;
    precedent = texte;
    // Redire à voix haute de temps en temps : la personne ne voit peut-être pas l'écran
    if (texte && performance.now() - ditA > silence) { ditA = performance.now(); dire(texte); }
    await pause(Math.max(0, RYTHME - (performance.now() - debut)));
  }
}

/** Joue tous les mouvements du défi, avec la caméra avant ou arrière. Renvoie une photo par mouvement. */
export async function suivre(demander, parArriere = false) {
  const essai = ++numero;
  arriere = parArriere;
  $("consigne").textContent = "Ouverture de la caméra"; $("conseil").textContent = ""; $("points").replaceChildren();
  $("fleche").className = ""; remplir("", 0);
  await ouvrir();
  if (essai !== numero) { arreter(); throw new Arret(); }
  // Le défi ne dure que 90 secondes : ne le demander qu'une fois la caméra autorisée
  const demande = performance.now(), defi = await demander(), photos = [];
  const finDefi = demande + defi.expires_in * 1000 - DUREE_ENVOI;
  $("points").replaceChildren(...defi.moves.map(() => document.createElement("i")));
  for (const [i, sens] of defi.moves.entries()) {
    const texte = phrase(sens, defi.moves[i - 1]);
    $("consigne").textContent = texte; $("conseil").textContent = ""; $("anneau").classList.remove("bon");
    $("fleche").className = COTES[sens] ? cote(sens) : "";
    // Annoncer avant de regarder : la personne sait quoi faire avant de bouger
    await dire(texte);
    photos.push(await attendre(sens, essai, finDefi));
    $("points").children[i].className = "fait"; $("points").ariaLabel = `${i + 1} mouvements faits sur ${defi.moves.length}`;
    $("anneau").classList.add("bon"); $("fleche").className = ""; remplir("", 0); $("conseil").textContent = "";
    $("consigne").textContent = "C'est bon";
    reussi();
    await dire(i + 1 < defi.moves.length ? "C'est bon" : arriere ? "C'est fini. Regardez l'écran" : "C'est fini, merci");
    if (essai !== numero) throw new Arret();
  }
  arreter();
  return { defi, photos };
}
