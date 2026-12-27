/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 11:04
 * @ Description: Choix de l'écran selon l'adresse, et écrans d'ouverture du cahier
 */
import { accorderSuivi, creer, fermer, memoire, nouveauSecours, recuperer, supprimer, voir } from "./api.js";
import { ecranDettes, ecranJournal } from "./comptes.js";
import { $, afficher, bouton, caseACocher, dire, h } from "./outils.js";
import { ecranPages } from "./pages.js";

const ECRANS = { "#pages": ecranPages, "#dettes": ecranDettes, "#journal": ecranJournal, "#reglages": ecranReglages };

/** Ouvre l'écran demandé par l'adresse. */
async function ouvrir() {
  dire();
  $("menu").hidden = !memoire.cle;
  if (!memoire.cle) return ecranOuverture();
  const adresse = ECRANS[location.hash] ? location.hash : "#pages";
  for (const lien of $("menu").children) {
    if (lien.hash === adresse) lien.setAttribute("aria-current", "page"); else lien.removeAttribute("aria-current");
  }
  try { await ECRANS[adresse](); } catch (erreur) {
    // Clé remplacée depuis un autre téléphone, ou cahier supprimé
    dire(erreur.code === "NOTEBOOK_NOT_FOUND" ? "Ce téléphone n'ouvre plus ce cahier. Retrouvez-le avec votre code de secours, dans Réglages." : erreur.message, "non");
  }
}

/** Change d'écran, même si l'adresse est déjà la bonne. */
function aller(adresse) { if (location.hash === adresse) return ouvrir(); location.hash = adresse; }

/** Premier écran : créer, ou retrouver avec le code. */
function ecranOuverture() {
  voir("ecran_accueil");
  const code = h("input", { type: "text", autocomplete: "off", autocapitalize: "characters", spellcheck: false, placeholder: "7K2QF-9MWXA-04TBN-HD6PR" });
  afficher(
    h("p", {}, "Notez vos ventes et vos dettes, ou photographiez votre cahier. Rien n'est compté sans votre accord."),
    h("div", { class: "carte" }, h("h2", {}, "Nouveau cahier"),
      h("div", { class: "actions" }, bouton("Créer mon cahier", async () => { const secours = await creer(); $("menu").hidden = true; ecranSecours(secours); }))),
    h("div", { class: "carte" }, h("h2", {}, "J'ai déjà un cahier"),
      h("label", {}, "Code de secours noté sur papier", code),
      h("div", { class: "actions" }, bouton("Retrouver mon cahier", async () => { await recuperer(code.value); aller("#pages"); }, "second"))),
  );
}

/** Montre le code de secours, une seule fois. */
function ecranSecours(code) {
  voir("ecran_code_secours");
  const suite = bouton("Ouvrir mon cahier", () => aller("#pages"));
  suite.disabled = true;
  afficher(
    h("h2", {}, "Notez ce code sur un papier"),
    h("p", { class: "code" }, code),
    h("p", {}, "Il rouvre votre cahier si ce téléphone est perdu, volé ou cassé. Personne ne pourra vous le redonner, et il ne sera plus affiché."),
    h("p", {}, "Ne le montrez à personne : il donne accès à toutes vos ventes."),
    caseACocher("Je l'ai noté et rangé", false, oui => { suite.disabled = !oui; }),
    h("div", { class: "actions" }, suite),
  );
}

/** Demande de confirmer une action grave en touchant un deuxième bouton. */
function confirmer(texte, explication, action) {
  const zone = h("div", { class: "actions" });
  const debut = bouton(texte, () => zone.replaceChildren(h("p", {}, explication), bouton(`Oui, ${texte.toLowerCase()}`, action, "danger"), bouton("Non", () => zone.replaceChildren(debut), "second")), "danger");
  zone.append(debut);
  return zone;
}

/** Code de secours, accord pour le suivi, fermeture et suppression. */
function ecranReglages() {
  afficher(
    h("div", { class: "carte" }, h("h2", {}, "Code de secours"),
      h("p", {}, "Papier perdu, ou vu par quelqu'un ? Le nouveau code remplace l'ancien."),
      confirmer("Changer mon code", "L'ancien code ne marchera plus.", async () => ecranSecours(await nouveauSecours()))),
    h("div", { class: "carte" }, h("h2", {}, "Aider à améliorer la page"),
      caseACocher("J'accepte que les écrans que j'ouvre soient comptés. Jamais mes ventes, mes clients ni mes sommes. Effacé après 90 jours, ou dès que je décoche.", Boolean(memoire.suivi),
        oui => accorderSuivi(oui).then(() => dire(oui ? "Merci." : "Ce qui était gardé est effacé.", "oui"), erreur => { dire(erreur.message, "non"); ecranReglages(); }))),
    h("div", { class: "carte" }, h("h2", {}, "Ce téléphone"),
      h("p", {}, "Fermer le cahier ici ne supprime rien. Il faudra le code de secours pour le rouvrir."),
      confirmer("Fermer sur ce téléphone", "Avez-vous bien votre code de secours ?", () => { fermer(); aller("#ouverture"); })),
    h("div", { class: "carte" }, h("h2", {}, "Tout effacer"),
      h("p", {}, "Le cahier, les ventes et les dettes seront effacés pour toujours. Téléchargez d'abord vos ventes dans Journal."),
      confirmer("Supprimer mon cahier", "Impossible de revenir en arrière.", async () => { await supprimer(); aller("#ouverture"); })),
  );
}

addEventListener("hashchange", ouvrir);
ouvrir();
