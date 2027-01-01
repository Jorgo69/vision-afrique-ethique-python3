/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 11:04
 * @ Description: Photographier ou écrire une page, la corriger, la valider
 */
import { agir, lire, voir } from "./api.js";
import { carteLigne } from "./lignes.js";
import { afficher, bouton, caseACocher, dire, francs, h, jour } from "./outils.js";

const RAISONS_PAGE = {
  total_faux: "la somme des ventes ne donne pas le total écrit",
  total_illisible: "le total de la page est illisible",
  somme_impossible: "une vente n'a pas de total, la page ne peut pas être vérifiée",
  deja_saisie: "cette page ressemble à des ventes déjà enregistrées",
};
const vide = date => ({ type: "vente", date, client: null, article: null, quantite: null, prix: null, total: null, paye: null, reste: null });
/** Jour du téléphone, seulement pour remplir la case. L'API garde le sien. */
const aujourdhui = () => new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);

/** Écran principal : ajouter une page, et pages en attente. */
export async function ecranPages() {
  voir("ecran_saisie");
  const { pages } = await lire("/pages");
  const fichier = h("input", { type: "file", accept: "image/jpeg,image/png,image/webp", capture: "environment", class: "bouton", hidden: true });
  fichier.onchange = () => { if (fichier.files[0]) envoyerPhoto(fichier.files[0]).catch(erreur => dire(erreur.message, "non")); };
  afficher(
    h("div", { class: "actions" }, bouton("Photographier une page", () => fichier.click()), fichier,
      bouton("Écrire à la main", () => ecranPage({ lignes: [{ ligne: vide(aujourdhui()) }], raisons_page: [], lu: [], total: null }), "second")),
    h("h2", {}, pages.length ? "À vérifier" : "Aucune page en attente"),
    h("p", { class: "doux" }, pages.length ? "Ces pages ne comptent pas encore." : "Photographiez une page, bien à plat et sans flou, ou écrivez vos ventes."),
    h("ul", { class: "liste" }, pages.map(page => h("li", {},
      h("span", {}, `Page du ${jour(page.date_envoi)}, ${page.lignes.length} ${page.lignes.length > 1 ? "lignes" : "ligne"}`),
      bouton("Ouvrir", () => { dire(); ecranPage(page); }, "second petit")))),
  );
}

/** Modèle précis : attend la fin de la lecture, puis ouvre sa page. */
async function attendreLecture(id) {
  dire("Lecture précise en cours : 2 à 3 minutes. Vous pouvez revenir plus tard, la page sera dans « À vérifier ».");
  for (;;) {
    const { etat, page, conseils, erreur } = await lire(`/lectures/${id}`);
    if (etat === "terminee") return { ...await lire(`/pages/${page}`), conseils };
    if (etat === "echouee") throw new Error(`${erreur.message}. ${erreur.details}`);
    await new Promise(suite => setTimeout(suite, 5000));
  }
}

/** Envoie une photo. Une photo déjà envoyée ouvre la page qu'elle avait créée. */
async function envoyerPhoto(fichier) {
  voir("ecran_photo");
  dire("Lecture de la page… Cela prend quelques secondes.");
  const formulaire = new FormData();
  formulaire.append("image", fichier);
  const photo = URL.createObjectURL(fichier);
  try {
    let page = await agir("POST", "/photos", formulaire, `${fichier.name} ${fichier.size} ${fichier.lastModified}`);
    if (page.lecture) page = await attendreLecture(page.lecture);
    dire(page.conseils.includes("photo_floue") ? "La photo est floue : vérifiez bien, ou reprenez-la." : "Page lue. Comparez avec la photo : une ligne peut manquer.");
    ecranPage(page, photo);
  } catch (erreur) {
    if (erreur.code !== "PHOTO_ALREADY_SENT") throw erreur;
    const connue = await lire(`/pages/${erreur.erreur.page}`).catch(() => null);
    if (!connue) throw new Error("Cette photo a déjà été envoyée, et sa page est déjà dans vos comptes.");
    dire("Cette photo a déjà été envoyée. Voici sa page.");
    ecranPage(connue, photo);
  }
}

/**
 * Page à corriger puis valider.
 * @param {object} page - donnée par l'API, ou sans `id` pour une nouvelle saisie
 * @param {string} [photo] - adresse de la photo dans le téléphone, le temps de cet écran
 */
export function ecranPage(page, photo) {
  voir("ecran_controle");
  const raisons = new Set();
  let modifiee = !page.id;
  let cartes = [];
  const liste = h("div");
  const total = h("input", { type: "text", inputMode: "numeric", name: "total-page", value: page.total === null ? "" : page.total.toLocaleString("fr-FR"), oninput: () => { page.total_illisible = false; signaler(true); } });

  /** Met à jour les boutons selon ce qui reste à faire. */
  function signaler(change) {
    modifiee ||= change;
    verifier.hidden = !modifiee;
    valider.hidden = modifiee;
    valider.disabled = modifiee || !cartes.every(c => c.pret()) || raisons.size !== page.raisons_page.length;
    aide.textContent = modifiee ? "Touchez « Vérifier » quand vous avez fini d'écrire." : valider.disabled ? "Corrigez ce qui est en rouge, puis cochez chaque ligne « J'accepte »." : "Tout est vérifié.";
  }

  /** Redessine les lignes. */
  function dessiner(donnees) {
    cartes = donnees.map((d, i) => carteLigne(d, `Ligne ${i + 1}`, signaler, donnees.length > 1 ? () => { const reste = lignesActuelles(); reste.splice(i, 1); dessiner(reste); signaler(true); } : null));
    liste.replaceChildren(...cartes.map(c => c.element));
  }
  const lignesActuelles = () => cartes.map(c => ({ ligne: c.lire() }));

  /** Enregistre la page, et affiche ce que l'API en dit. */
  async function enregistrer() {
    const chiffres = total.value.replace(/[\s.]/g, "");
    if (chiffres && !/^\d{1,12}$/.test(chiffres)) throw new Error("Le total de la page n'est pas une somme en francs.");
    const corps = { lignes: cartes.map(c => c.lire()), total: chiffres ? Number(chiffres) : null, total_illisible: !chiffres && Boolean(page.total_illisible) };
    const nouvelle = page.id ? await agir("PUT", `/pages/${page.id}`, { ...corps, version: page.version }) : await agir("POST", "/pages", corps);
    dire();
    ecranPage(nouvelle, photo);
  }

  const verifier = bouton("Vérifier", enregistrer);
  const valider = bouton("Valider la page", async () => {
    voir("ecran_validation");
    const accord = { version: page.version, acceptes: cartes.map(c => c.acceptes()), raisons_page: [...raisons] };
    const { ecritures } = await agir("POST", `/pages/${page.id}/validation`, accord);
    await ecranPages();
    dire(`${ecritures.length} ${ecritures.length > 1 ? "lignes ajoutées" : "ligne ajoutée"} à vos comptes.`, "oui");
  });
  const aide = h("p", { class: "doux" });

  dessiner(page.lignes);
  afficher(
    h("div", { class: "actions" }, bouton("Retour", ecranPages, "second petit")),
    photo ? h("details", { open: true }, h("summary", {}, "Photo"), h("img", { class: "photo", src: photo, alt: "Votre photo de la page" })) : "",
    page.lu.length ? h("details", {}, h("summary", {}, "Texte lu"), h("pre", {}, page.lu.join("\n"))) : "",
    liste,
    h("div", { class: "actions" }, bouton("Ajouter une ligne", () => { const lignes = lignesActuelles(); dessiner([...lignes, { ligne: vide(lignes.at(-1)?.ligne.date ?? null) }]); signaler(true); }, "second")),
    h("div", { class: "carte" }, h("label", {}, "Total écrit en bas de page, s'il y en a un", total),
      page.somme !== undefined && page.somme !== null ? h("p", {}, "Somme des ventes : ", h("span", { class: "somme" }, francs(page.somme))) : ""),
    page.raisons_page.map(raison => h("div", { class: "carte fausse" }, caseACocher(`J'accepte quand même : ${RAISONS_PAGE[raison] || raison}`, false, oui => { if (oui) raisons.add(raison); else raisons.delete(raison); signaler(false); }))),
    aide,
    h("div", { class: "actions" }, verifier, valider,
      page.id ? bouton("Jeter cette page", async () => { await agir("DELETE", `/pages/${page.id}`); await ecranPages(); dire("Page jetée. Vos comptes n'ont pas changé.", "oui"); }, "danger") : ""),
  );
  signaler(false);
}
