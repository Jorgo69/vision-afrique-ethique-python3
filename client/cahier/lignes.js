/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 11:04
 * @ Description: Carte d'une ligne : champs, défauts, propositions, et ce que le commerçant accepte
 */
import { bouton, caseACocher, francs, h } from "./outils.js";

const CHAMPS = {
  vente: { date: "Date", client: "Client", article: "Article", quantite: "Quantité", prix: "Prix d'un seul", total: "Total", paye: "Payé", reste: "Reste à payer" },
  remboursement: { date: "Date", client: "Client", montant: "Somme rendue" },
};
const SOMMES = new Set(["prix", "total", "paye", "reste", "montant"]);

/** Dit un défaut avec des mots simples. */
function phrase({ raison, champ }, ligne) {
  const nom = (CHAMPS[ligne.type][champ] || champ).toLowerCase();
  // Une case illisible n'a pas de valeur
  const lu = ligne[champ] ?? "rien";
  return {
    champ_illisible: `${nom}, illisible, à écrire`,
    champ_absent: `${nom}, rien n'est écrit`,
    calcul_faux: "quantité × prix ne donne pas ce total (rabais ?)",
    produit_non_entier: "quantité × prix ne tombe pas juste en francs",
    produit_hors_plafond: "quantité × prix est beaucoup trop grand",
    paiement_faux: "payé + reste ne donne pas le total",
    paiement_non_precise: "payé, ou à crédit ? Rien n'est écrit",
    date_future: "la date est dans le futur",
    date_trop_ancienne: "la date a plus d'un an",
    lecture_a_confirmer: `${nom} lu sur la photo : ${typeof lu === "number" ? francs(lu) : lu}. C'est juste`,
  }[raison] || raison;
}

/** Lit une case : somme entière, quantité avec un point, texte, ou rien. */
function valeur(champ, texte) {
  const propre = texte.trim();
  if (!propre) return null;
  if (SOMMES.has(champ)) {
    const chiffres = propre.replace(/[\s.]/g, "");
    if (!/^\d{1,12}$/.test(chiffres)) throw new Error(`« ${propre} » n'est pas une somme en francs. Écrivez seulement des chiffres.`);
    return Number(chiffres);
  }
  return champ === "quantite" ? propre.replace(",", ".") : propre;
}

/**
 * Carte modifiable d'une ligne.
 * @param {object} donnees - ligne, constats et suggestions donnés par l'API
 * @param {string} titre
 * @param {Function} change - appelée à chaque modification, avec true si une valeur a changé
 * @param {Function} [retirer]
 * @returns {{element: Element, lire: Function, acceptes: Function, pret: Function}}
 */
export function carteLigne({ ligne: recue, constats = [], suggestions = [] }, titre, change, retirer) {
  const ligne = structuredClone(recue);
  ligne.illisibles ??= [];
  ligne.a_confirmer ??= [];
  const coches = new Set();
  const erreurs = new Map();
  let modifiee = false;
  const carte = h("section", { class: "carte", "aria-label": titre });

  /** Note une valeur tapée : elle n'est plus ni illisible, ni à confirmer. */
  function ecrire(champ, texte) {
    try { ligne[champ] = valeur(champ, texte); erreurs.delete(champ); } catch (erreur) { erreurs.set(champ, erreur.message); }
    ligne.illisibles = ligne.illisibles.filter(nom => nom !== champ);
    ligne.a_confirmer = ligne.a_confirmer.filter(nom => nom !== champ);
    modifiee = true;
    change(true);
  }

  /** Dessine un champ. */
  function champ(nom, texte) {
    const defaut = constats.find(c => c.champ === nom && (c.a_corriger || c.raison === "champ_illisible"));
    const classe = defaut ? "a-corriger" : ligne.a_confirmer.includes(nom) ? "a-confirmer" : "";
    const contenu = ligne[nom] === null || ligne[nom] === undefined ? "" : SOMMES.has(nom) ? ligne[nom].toLocaleString("fr-FR") : String(ligne[nom]).replace(".", nom === "quantite" ? "," : ".");
    return h("label", { class: nom === "client" || nom === "article" ? "large" : "" }, texte,
      h("input", { type: nom === "date" ? "date" : "text", inputMode: SOMMES.has(nom) ? "numeric" : nom === "quantite" ? "decimal" : undefined,
        name: nom, value: contenu, maxLength: nom === "date" ? undefined : 200, class: classe, autocomplete: "off", oninput: e => ecrire(nom, e.target.value) }));
  }

  /** Redessine toute la carte. */
  function dessiner() {
    const bloquants = modifiee ? [] : constats.filter(c => c.a_corriger);
    const aAccepter = modifiee ? [] : constats.filter(c => !c.a_corriger);
    carte.classList.toggle("fausse", bloquants.length > 0);
    carte.replaceChildren(
      h("h3", {}, titre),
      h("label", {}, "C'est", h("select", { name: "type", onchange: e => { ligne.type = e.target.value; adapter(); modifiee = true; change(true); dessiner(); } },
        h("option", { value: "vente", selected: ligne.type === "vente" }, "une vente"),
        h("option", { value: "remboursement", selected: ligne.type === "remboursement" }, "une dette rendue"))),
      h("div", { class: "champs" }, Object.entries(CHAMPS[ligne.type]).map(([nom, texte]) => champ(nom, texte))),
      ...bloquants.map(c => h("p", { class: "rouge" }, `À corriger : ${phrase(c, ligne)}`)),
      h("div", { class: "actions" }, (modifiee ? [] : suggestions).map(s => {
        const texte = SOMMES.has(s.champ) ? francs(s.valeur) : s.valeur;
        return bouton(`${CHAMPS[ligne.type][s.champ]} : mettre ${texte}`, () => { ecrire(s.champ, String(s.valeur)); suggestions = suggestions.filter(x => x !== s); modifiee = false; dessiner(); modifiee = true; }, "second petit");
      })),
      ...aAccepter.map((c, i) => caseACocher(`J'accepte : ${phrase(c, ligne)}`, coches.has(i), oui => { if (oui) coches.add(i); else coches.delete(i); change(false); })),
      retirer ? h("div", { class: "actions" }, bouton("Retirer cette ligne", retirer, "danger petit")) : "",
    );
  }

  /** Enlève les champs qui n'existent pas dans ce type de ligne. */
  function adapter() {
    const permis = new Set(Object.keys(CHAMPS[ligne.type]));
    for (const nom of new Set([...Object.keys(CHAMPS.vente), "montant"])) if (!permis.has(nom)) delete ligne[nom];
    ligne.illisibles = ligne.illisibles.filter(nom => permis.has(nom));
    ligne.a_confirmer = ligne.a_confirmer.filter(nom => permis.has(nom));
  }

  dessiner();
  return {
    element: carte,
    /** @returns la ligne à envoyer @throws Error si une somme n'en est pas une */
    lire() { for (const message of erreurs.values()) throw new Error(`${titre}. ${message}`); return ligne; },
    /** @returns les constats acceptés */
    acceptes: () => constats.filter(c => !c.a_corriger).filter((_, i) => coches.has(i)).map(({ raison, champ: nom }) => ({ raison, champ: nom })),
    /** @returns true si tout est juste ou accepté */
    pret: () => !modifiee && constats.every(c => !c.a_corriger) && coches.size === constats.length,
  };
}
