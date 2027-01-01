/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Vendredi 01 Janvier 2027 18:22
 * @ Description: Enchaîne les écrans : choix, carte, explication, caméra, résultat
 *
 * @ Modified by: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Modified time: Vendredi 01 Janvier 2027 21:34
 */
import { alleger, appeler, compter, garder } from "./api.js";
import { Arret, arreter, suivre } from "./camera.js";
import { activerVoix, dire, preparer, voixPossible } from "./son.js";

const $ = id => document.getElementById(id);
const ECRANS = ["accueil", "carte", "avant", "camera", "resultat"];
// Réponses du contrôle d'identité, sans rien de ce qui est écrit sur la carte
const VERDICTS = {
  correspond: ["oui", "C'est bien votre carte", "Votre visage correspond à la photo de la carte."],
  ne_correspond_pas: ["non", "Ce n'est pas la même personne", "Votre visage ne correspond pas à la photo de la carte."],
  a_verifier: ["doute", "On ne peut pas être sûr", "Une personne devrait regarder la carte."],
};
const RAISONS = {
  visage_incertain: "Le visage ressemble au portrait, mais pas sur toutes les photos.",
  portrait_illisible: "La photo de la carte n'est pas assez nette, ou n'a pas été trouvée.",
  lignes_codees_illisibles: "Les lignes de <<< n'ont pas été lues. Ajoutez l'autre côté, ou une image plus nette.",
  piece_expiree: "La carte n'est plus valable.",
};
// route : ce que fera la prochaine prise de photos. token : visage enregistré, jusqu'à la fermeture de la page
// carteSurPC : la carte a été donnée au lancement de l'outil, ce téléphone n'a pas à la fournir
let route = "", token = null, apres = null, carteSurPC = false;

/** Dit si la personne a choisi la caméra arrière. */
const parArriere = () => document.querySelector("[name=camera]:checked").value === "arriere";

/** Montre un seul écran, en haut. */
function montrer(nom) {
  for (const e of ECRANS) $(e).hidden = e !== nom;
  scrollTo(0, 0);
}

/** Affiche l'écran de résultat. */
function conclure(etat, titre, texte, bouton, action, raisons = []) {
  $("resultat").className = `ecran ${etat}`;
  $("verdict").textContent = titre; $("explication").textContent = texte;
  $("raisons").replaceChildren(...raisons.map(r => Object.assign(document.createElement("li"), { textContent: r })));
  $("action").textContent = bouton; apres = action;
  montrer("resultat"); $("verdict").focus();
}

/** Explique ce qui va se passer, avant d'ouvrir la caméra. */
function expliquer(prochaine) {
  route = prochaine;
  $("avant-etape").textContent = { "/identite/verifier": "Étape 2 sur 2", "/essai/carte": "La carte est déjà sur le PC", "/face/enregistrer": "Première fois : on retient votre visage", "/face/verifier": "Deuxième fois : on vérifie que c'est vous" }[route];
  montrer("avant");
}

/** Écrit combien d'essais sont gardés. */
function afficherCompte(c) {
  $("compte").textContent = `Essais gardés : ${c.vraie} vraies personnes, ${c.papier} photos imprimées, ${c.ecran} photos sur écran, ${c.video} vidéos.`;
}

/** Prépare l'envoi : défi, photos, et ce que la route demande en plus. */
async function composer(defi, photos) {
  const corps = new FormData();
  corps.append("challenge", defi.challenge);
  photos.forEach((p, i) => corps.append("photos", p, `${i + 1}.jpg`));
  if (route === "/face/verifier") corps.append("token_reference", token);
  if (route === "/identite/verifier") for (const nom of ["piece", "verso"]) if ($(nom).files[0]) corps.append(nom, await alleger($(nom).files[0]), nom);
  return corps;
}

/** Traduit la réponse de l'API en un écran. */
function lire(reponse) {
  if (reponse.token) {
    token = reponse.token;
    conclure("oui", "Votre visage est retenu", "Jusqu'à la fermeture de cette page. Vérifions maintenant qu'on vous reconnaît.", "Vérifier que c'est moi", () => expliquer("/face/verifier"));
  } else if (reponse.verdict) {
    const [etat, titre, texte] = VERDICTS[reponse.verdict];
    const illisible = route === "/identite/verifier" && reponse.raisons.some(r => r.endsWith("illisible") || r.endsWith("illisibles"));
    conclure(etat, titre, texte, illisible ? "Changer la photo de la carte" : "Recommencer", () => illisible ? montrer("carte") : expliquer(route), reponse.raisons.map(r => RAISONS[r]).filter(Boolean));
  } else if (reponse.match_found) conclure("oui", "C'est bien vous", "On vous a reconnu.", "Vérifier encore", () => expliquer(route));
  else conclure("non", "On ne vous reconnaît pas", "Ce visage n'est pas celui retenu la première fois.", "Recommencer", () => expliquer(route));
}

/** Prend les photos, les envoie, puis montre le résultat. */
async function jouer() {
  preparer(); montrer("camera");
  try {
    const { defi, photos } = await suivre(() => appeler("/face/defis"), parArriere());
    conclure("attente", "Vérification", "Quelques secondes.", "", null);
    const corps = await composer(defi, photos);
    // Garder avant de lire la réponse : un refus doit compter dans la mesure
    const [reponse, compte] = await Promise.all([appeler(route, corps).catch(e => e), $("accord").checked ? garder($("personne").value, $("type").value, defi.moves, photos) : null]);
    if (compte) afficherCompte(compte);
    if (reponse instanceof Error) throw reponse;
    lire(reponse);
  } catch (e) {
    if (e instanceof Arret) return;
    arreter();
    conclure("doute", "Ça n'a pas marché", e.message, "Recommencer", () => expliquer(route));
    // Avec la caméra arrière, la personne ne voit pas que l'essai est arrêté
    dire(e.message);
  }
}

$("avec-carte").onclick = () => carteSurPC ? expliquer("/essai/carte") : montrer("carte");
$("sans-carte").onclick = () => expliquer("/face/enregistrer");
$("carte-suite").onclick = () => expliquer("/identite/verifier");
$("avant-retour").onclick = () => montrer(route === "/identite/verifier" ? "carte" : "accueil");
$("pret").onclick = jouer;
for (const choix of document.querySelectorAll("[name=camera]")) choix.onchange = () => {
  $("aide-arriere").hidden = !parArriere();
  // Sans voix, la personne ne saurait pas quand tourner
  $("aide-arriere").textContent = voixPossible()
    ? "Tournez le dos du téléphone vers vous, à bout de bras. Vous ne verrez pas l'écran : écoutez la voix."
    : "La voix n'est pas disponible sur ce téléphone. Demandez à quelqu'un de le tenir et de vous lire l'écran.";
  $("aide-arriere").scrollIntoView({ block: "center" });
};
// Les téléphones chargent leurs voix après la page : les demander tôt
globalThis.speechSynthesis?.getVoices();
$("arreter").onclick = () => { arreter(); expliquer(route); };
$("action").onclick = () => apres?.();
for (const b of document.querySelectorAll("[data-vers]")) b.onclick = () => montrer(b.dataset.vers);
for (const nom of ["piece", "verso"]) $(nom).onchange = () => {
  $(`depot-${nom}`).classList.toggle("ajoute", !!$(nom).files[0]);
  $(`depot-${nom}`).querySelector("i").textContent = $(nom).files[0] ? "Ajouté. Touchez pour changer." : "Photographier ou choisir un fichier";
  $("carte-suite").disabled = !$("piece").files[0];
};
$("voix").onclick = () => {
  const oui = $("voix").ariaPressed !== "true";
  $("voix").ariaPressed = oui; $("voix").textContent = oui ? "Voix activée" : "Voix coupée"; activerVoix(oui);
};
compter().then(afficherCompte).catch(() => {});
fetch("carte").then(r => r.json()).then(c => {
  carteSurPC = c.prete;
  if (carteSurPC) $("avec-carte").querySelector("i").textContent = "La carte est déjà sur le PC, pas sur ce téléphone.";
}).catch(() => {});
