/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 11:03
 * @ Description: Appels à l'API : clé, numéro d'appareil, envois répétés sans doublon
 */
const STOCKAGE = "cahier";
// Nouveaux essais après une coupure, en millisecondes
const ATTENTES = [800, 2500];

/** Ce que le téléphone retient : cahier, clé, appareil, accord pour le suivi. */
export const memoire = JSON.parse(localStorage.getItem(STOCKAGE) || "{}");
/** Change la mémoire du téléphone. Une valeur `undefined` efface. */
export function retenir(changements) {
  Object.assign(memoire, changements);
  localStorage.setItem(STOCKAGE, JSON.stringify(memoire));
}

/** Refus de l'API, avec son code et ses détails. */
export class Refus extends Error {
  constructor(statut, erreur) {
    super(erreur?.details ? `${erreur.message}. ${erreur.details}` : erreur?.message || "Ces informations ne sont pas acceptées. Vérifiez chaque case.");
    this.statut = statut;
    this.code = erreur?.code;
    this.erreur = erreur || {};
  }
}

/** Identifiant au hasard. randomUUID n'existe pas sur une adresse sans HTTPS. */
const hasard = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), o => o.toString(16).padStart(2, "0")).join("");
const attendre = duree => new Promise(suite => setTimeout(suite, duree));

/** Demande un numéro d'appareil au premier lancement, ou s'il n'est plus valable. */
async function numeroter() {
  const reponse = await fetch("/appareils", { method: "POST" });
  if (reponse.ok) retenir({ appareil: (await reponse.json()).device_id });
}

/**
 * Envoie une demande, et recommence seule après une coupure.
 * @param {string} methode
 * @param {string} adresse
 * @param {object} options - corps JSON ou formulaire, en-têtes, cle: false sans la clé du cahier
 * @returns {Promise<Response>}
 */
async function demander(methode, adresse, { corps, entetes = {}, cle = true } = {}) {
  if (!memoire.appareil) await numeroter().catch(() => {});
  for (let essai = 0; ; essai++) {
    const tous = { ...entetes };
    if (memoire.appareil) tous["X-Device-ID"] = memoire.appareil;
    if (memoire.suivi) tous["X-Suivi-Parcours"] = "oui";
    if (cle && memoire.cle) tous.Authorization = `Bearer ${memoire.cle}`;
    const formulaire = corps instanceof FormData;
    if (corps && !formulaire) tous["Content-Type"] = "application/json";
    let reponse;
    try {
      reponse = await fetch(adresse, { method: methode, headers: tous, body: formulaire || !corps ? corps : JSON.stringify(corps) });
    } catch {
      // Sans Idempotency-Key, recommencer seul pourrait créer deux cahiers
      if (essai < ATTENTES.length && (methode === "GET" || tous["Idempotency-Key"])) { await attendre(ATTENTES[essai]); continue; }
      throw new Error("Pas de réseau. Rien n'est perdu : réessayez, la vente ne comptera qu'une fois.");
    }
    if (reponse.ok) return reponse;
    const erreur = (await reponse.json().catch(() => ({}))).detail?.error;
    if (erreur?.code === "INVALID_DEVICE_ID" && essai === 0) { retenir({ appareil: undefined }); await numeroter(); continue; }
    if (reponse.status === 429) {
      const secondes = Number(reponse.headers.get("Retry-After")) || 60;
      const attente = secondes < 90 ? `${secondes} secondes` : `${Math.ceil(secondes / 60)} minutes`;
      throw new Refus(429, { code: erreur?.code, message: `Trop de demandes d'un coup. Attendez ${attente}, puis réessayez` });
    }
    throw new Refus(reponse.status, erreur);
  }
}

const racine = () => `/cahiers/${encodeURIComponent(memoire.id)}`;
const enAttente = "actions";

/**
 * Change le cahier. La même action garde la même Idempotency-Key tant que l'API n'a pas répondu,
 * même si la page est rechargée ou le bouton touché plusieurs fois.
 * @param {string} methode
 * @param {string} suite - fin de l'adresse, comme "/pages"
 * @param {object|FormData} [corps]
 * @param {string} [repere] - ce qui distingue un fichier, car son contenu ne se compare pas
 */
export async function agir(methode, suite, corps, repere = JSON.stringify(corps) || "") {
  const action = `${memoire.id} ${methode} ${suite} ${repere}`;
  const cles = JSON.parse(sessionStorage.getItem(enAttente) || "{}");
  cles[action] ??= hasard();
  sessionStorage.setItem(enAttente, JSON.stringify(cles));
  const oublier = () => {
    const restantes = JSON.parse(sessionStorage.getItem(enAttente) || "{}");
    delete restantes[action];
    sessionStorage.setItem(enAttente, JSON.stringify(restantes));
  };
  try {
    const reponse = await demander(methode, racine() + suite, { corps, entetes: { "Idempotency-Key": cles[action] } });
    oublier();
    return reponse.status === 204 ? null : reponse.json();
  } catch (erreur) {
    // Panne ou attente demandée : l'action a pu être faite. Un refus clair, lui, n'a rien laissé
    if (erreur instanceof Refus && erreur.statut < 500 && erreur.statut !== 429) oublier();
    throw erreur;
  }
}

/** Lit le cahier. */
export const lire = async suite => (await demander("GET", racine() + suite)).json();
/** Lit un fichier du cahier. */
export const telecharger = async suite => (await demander("GET", racine() + suite)).blob();

/** Crée un cahier. @returns {Promise<string>} le code de secours */
export async function creer() {
  const cahier = await (await demander("POST", "/cahiers", { cle: false })).json();
  retenir({ id: cahier.id, cle: cahier.cle });
  return cahier.code_secours;
}

/** Retrouve un cahier avec le code noté sur papier. L'ancienne clé ne marche plus. */
export async function recuperer(code) {
  const { id, cle } = await (await demander("POST", "/cahiers/recuperation", { corps: { code_secours: code }, cle: false })).json();
  retenir({ id, cle });
}

/** Demande un nouveau code de secours. */
export const nouveauSecours = async () => (await (await demander("POST", `${racine()}/secours`)).json()).code_secours;
/** Efface le cahier sur le serveur, puis dans le téléphone. */
export async function supprimer() { await demander("DELETE", racine()); fermer(); }
/** Oublie la clé dans ce téléphone. */
export function fermer() { retenir({ id: undefined, cle: undefined }); }

/** Signale un écran ouvert, seulement avec l'accord. N'attend rien et n'échoue jamais. */
export function voir(ecran) {
  if (memoire.suivi) demander("POST", "/parcours", { corps: { ecrans: [{ ecran }] } }).catch(() => {});
}
/** Donne ou retire l'accord. Le retirer efface ce qui a été gardé. */
export async function accorderSuivi(oui) {
  if (!oui) await demander("DELETE", "/parcours");
  retenir({ suivi: oui });
}
