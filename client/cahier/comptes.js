/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 11:04
 * @ Description: Dettes, journal, corrections et téléchargement
 */
import { agir, lire, telecharger, voir } from "./api.js";
import { carteLigne } from "./lignes.js";
import { afficher, bouton, dire, francs, h, jour } from "./outils.js";

/** Ce que doit chaque client. */
export async function ecranDettes() {
  voir("ecran_dettes");
  const { dettes, total } = await lire("/dettes");
  afficher(
    h("h2", {}, dettes.length ? `On vous doit ${francs(total)}` : "Personne ne vous doit rien"),
    h("ul", { class: "liste" }, dettes.map(d => h("li", {},
      h("span", {}, d.client || "Sans nom"),
      h("span", { class: "somme" }, d.montant < 0 ? `avance de ${francs(-d.montant)}` : francs(d.montant))))),
  );
}

/** Lit tout le journal, morceau par morceau. */
async function toutLire() {
  const ecritures = [];
  for (let suivant = 0; suivant !== null;) {
    const morceau = await lire(`/ecritures?limite=500&apres=${suivant}`);
    ecritures.push(...morceau.ecritures);
    suivant = morceau.suivant;
  }
  return ecritures;
}

/** Décrit une ligne en une phrase. */
function resume(ligne) {
  if (ligne.type === "remboursement") return `${ligne.client || "Sans nom"} a rendu ${francs(ligne.montant)}`;
  const quoi = [ligne.quantite?.replace(".", ","), ligne.article].filter(Boolean).join(" ") || "Vente";
  return `${ligne.client ? `${ligne.client}, ` : ""}${quoi} : ${francs(ligne.total)}${ligne.reste ? `, reste ${francs(ligne.reste)}` : ""}`;
}

/** Toutes les écritures, la plus récente d'abord. Rien ne disparaît. */
export async function ecranJournal() {
  voir("ecran_journal");
  const ecritures = await toutLire();
  afficher(
    h("div", { class: "actions" }, bouton("Télécharger pour Excel", async () => {
      const adresse = URL.createObjectURL(await telecharger("/export.csv"));
      h("a", { href: adresse, download: "cahier.csv" }).click();
      setTimeout(() => URL.revokeObjectURL(adresse), 10000);
    }, "second")),
    h("h2", {}, ecritures.length ? "Tout ce qui est noté" : "Rien n'est encore noté"),
    h("ul", { class: "liste" }, ecritures.toReversed().map(e => e.type === "annulation"
      ? h("li", { class: "doux" }, h("span", {}, `N° ${e.numero}. Annule le n° ${e.cible} : ${e.motif}`))
      : h("li", {},
        h("span", { class: e.annulee_par ? "annulee" : "" }, `N° ${e.numero}, ${jour(e.ligne.date)}. ${resume(e.ligne)}`),
        e.annulee_par ? "" : bouton("Changer", () => { dire(); ecranEcriture(e); }, "second petit")))),
  );
}

/** Corrige ou annule une écriture. L'ancienne reste visible. */
function ecranEcriture(ecriture, constats = [], ligne = ecriture.ligne, raison = "") {
  const motif = h("input", { type: "text", maxLength: 500, value: raison, placeholder: "Exemple : erreur de somme" });
  /** @returns le motif @throws Error s'il manque */
  const pourquoi = () => { if (!motif.value.trim()) throw new Error("Écrivez pourquoi, pour vous en souvenir plus tard."); return motif.value.trim(); };
  // Une correction tapée à la main n'est plus une lecture de photo
  const carte = carteLigne({ ligne: { ...ligne, a_confirmer: [] }, constats }, `Écriture n° ${ecriture.numero}`, () => {});
  afficher(
    h("div", { class: "actions" }, bouton("Retour", ecranJournal, "second petit")),
    carte.element,
    h("label", {}, "Pourquoi ce changement ?", motif),
    h("div", { class: "actions" },
      bouton("Corriger", async () => {
        const nouvelle = carte.lire();
        try {
          await agir("POST", `/ecritures/${ecriture.numero}/correction`, { ligne: nouvelle, acceptes: carte.acceptes(), motif: pourquoi() });
        } catch (erreur) {
          if (erreur.code !== "VALIDATION_REFUSED") throw erreur;
          ecranEcriture(ecriture, erreur.erreur.constats, nouvelle, motif.value);
          throw new Error("Vérifiez ce qui est signalé, puis touchez encore « Corriger ».", { cause: erreur });
        }
        await ecranJournal();
        dire("Écriture corrigée. L'ancienne reste visible, barrée.", "oui");
      }),
      bouton("Annuler cette écriture", async () => {
        await agir("POST", `/ecritures/${ecriture.numero}/annulation`, { motif: pourquoi() });
        await ecranJournal();
        dire("Écriture annulée. Elle ne compte plus.", "oui");
      }, "danger")),
  );
}
