/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 11:03
 * @ Description: Construction des écrans, sommes et messages
 */
/** Trouve un élément par son identifiant. */
export const $ = id => document.getElementById(id);

/**
 * Crée un élément. Les textes sont ajoutés comme du texte : un nom contenant du HTML reste un nom.
 * @param {string} balise
 * @param {object} proprietes - `class`, `onclick`, `checked`…
 * @param {...(Node|string|null|false)} enfants
 */
export function h(balise, proprietes = {}, ...enfants) {
  const element = document.createElement(balise);
  for (const [nom, valeur] of Object.entries(proprietes)) {
    if (valeur === undefined || valeur === null) continue;
    if (nom === "class") element.className = valeur;
    else if (nom.startsWith("aria-")) element.setAttribute(nom, valeur);
    else element[nom] = valeur;
  }
  element.append(...enfants.flat().filter(enfant => enfant !== null && enfant !== false && enfant !== undefined));
  return element;
}

/** Affiche un écran. */
export function afficher(...contenu) { $("ecran").replaceChildren(...contenu.flat().filter(Boolean)); }

/** Dit ce qui vient de se passer : "oui", "non", ou neutre. */
export function dire(texte = "", etat = "") {
  $("message").textContent = texte;
  $("message").className = etat;
  if (texte) $("message").scrollIntoView({ block: "nearest" });
}

/** Écrit une somme : 45000 devient « 45 000 F ». */
export const francs = somme => `${somme.toLocaleString("fr-FR")} F`;

/** Écrit une date : 2026-12-27 devient 27/12/2026. */
export const jour = date => date ? date.slice(0, 10).split("-").reverse().join("/") : "sans date";

/** Bouton qui ne part pas deux fois, et qui affiche l'erreur s'il y en a une. */
export function bouton(texte, action, classe = "") {
  const element = h("button", { type: "button", class: classe }, texte);
  element.onclick = async () => {
    element.disabled = true;
    try { await action(); } catch (erreur) { dire(erreur.message, "non"); } finally { element.disabled = false; }
  };
  return element;
}

/** Case à cocher avec son texte. */
export function caseACocher(texte, coche, change) {
  return h("label", { class: "case" }, h("input", { type: "checkbox", checked: coche, onchange: e => change(e.target.checked) }), h("span", {}, texte));
}
