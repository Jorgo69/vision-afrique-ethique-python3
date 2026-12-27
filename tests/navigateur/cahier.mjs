/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 11:06
 * @ Description: Parcours complet de la page du cahier dans Chromium, comme sur un téléphone
 */
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createRequire } from "node:module";

// Lancé avec NODE_PATH et CHROMIUM : le projet lui-même n'installe rien avec npm
const { chromium } = createRequire(import.meta.url)("playwright-core");
const ADRESSE = process.env.BASE_URL || "http://localhost:8010";
const VUES = process.env.VUES;
const PIEGE = "<img src=x onerror=\"document.title='piege'\">";

const navigateur = await chromium.launch({ executablePath: process.env.CHROMIUM });
const page = await navigateur.newPage({ viewport: { width: 360, height: 740 }, acceptDownloads: true });
page.setDefaultTimeout(15000);
const erreurs = [];
page.on("pageerror", erreur => erreurs.push(erreur.message));
page.on("console", m => { if (m.type() === "error" && !/Failed to load resource/.test(m.text())) erreurs.push(m.text()); });

/** Touche un bouton par son texte. */
const toucher = texte => page.getByRole("button", { name: texte, exact: true }).click();
/** Attend un message. */
const message = texte => page.locator("#message", { hasText: texte }).waitFor();
/** Remplit des cases de la première ligne. */
const remplir = async cases => { for (const [nom, valeur] of Object.entries(cases)) await page.locator(`input[name=${nom}]`).first().fill(valeur); };
/** Photographie l'écran si on le demande, en clair et en sombre, et vérifie qu'il tient en largeur. */
async function vue(nom) {
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${nom} déborde de l'écran`);
  if (!VUES) return;
  for (const theme of ["light", "dark"]) { await page.emulateMedia({ colorScheme: theme }); await page.screenshot({ path: `${VUES}/${nom}-${theme}.png`, fullPage: true }); }
}
/** Nombre de lignes du journal. */
async function journal() { await page.click("a[href='#journal']"); await page.getByRole("button", { name: "Télécharger pour Excel" }).waitFor(); return page.locator(".liste li").count(); }
const etape = texte => console.log(`ok  ${texte}`);

try {
  await page.goto(`${ADRESSE}/application/`);
  await vue("1-ouverture");
  await toucher("Créer mon cahier");
  const suite = page.getByRole("button", { name: "Ouvrir mon cahier" });
  await suite.waitFor();
  assert.ok(await suite.isDisabled(), "le code doit être noté avant de continuer");
  const code = await page.locator(".code").textContent();
  await vue("2-code");
  await page.getByLabel("Je l'ai noté et rangé").check();
  await suite.click();
  etape("création, code de secours noté");

  // La réponse de la validation se perd : la page recommence seule, puis on touche encore le bouton : la vente ne compte qu'une fois
  await toucher("Écrire à la main");
  await remplir({ client: PIEGE, article: "Riz", quantite: "2,5", prix: "1 000", total: "2 500", paye: "500", reste: "2 000" });
  await toucher("Vérifier");
  await toucher("Valider la page");
  await message("1 ligne ajoutée");
  let perdues = 0;
  await page.route("**/validation", async route => { await route.fetch(); perdues++; if (perdues <= 3) await route.abort(); else await route.continue(); });
  await toucher("Écrire à la main");
  await remplir({ client: "Awa", article: "Huile", quantite: "3", prix: "500", total: "2000", paye: "2000", reste: "0" });
  await toucher("Vérifier");
  await page.locator(".carte.fausse, .case").first().waitFor();
  await vue("3-a-corriger");
  assert.ok(await page.getByRole("button", { name: "Valider la page" }).isDisabled(), "un calcul faux doit bloquer");
  await remplir({ total: "1500", paye: "1500" });
  await toucher("Vérifier");
  await toucher("Valider la page");
  await message("Pas de réseau");
  await toucher("Valider la page");
  await message("1 ligne ajoutée");
  await page.unroute("**/validation");
  assert.equal(perdues, 4, "trois essais seuls, puis un à la main");
  assert.equal(await journal(), 2, "la vente coupée ne doit compter qu'une fois");
  etape("saisie, calcul faux bloqué, coupure sans doublon");

  await page.locator(".liste", { hasText: PIEGE }).waitFor();
  assert.equal(await page.locator("#ecran img").count(), 0);
  assert.equal(await page.title(), "Mon cahier");
  await page.click("a[href='#dettes']");
  await page.getByText("On vous doit 2 000 F").waitFor();
  await vue("4-dettes");
  etape("un nom contenant du HTML reste du texte, dette juste");

  // Correction, puis annulation : l'ancienne écriture reste visible
  await journal();
  await page.getByRole("button", { name: "Changer" }).first().click();
  await toucher("Corriger");
  await message("Écrivez pourquoi");
  await page.getByLabel("Pourquoi ce changement ?").fill("oubli");
  await remplir({ quantite: "4", total: "2 000", paye: "2 000" });
  await toucher("Corriger");
  await message("Écriture corrigée");
  await page.getByRole("button", { name: "Changer" }).first().click();
  await page.getByLabel("Pourquoi ce changement ?").fill("vente rendue");
  await toucher("Annuler cette écriture");
  await message("Écriture annulée");
  assert.equal(await page.locator(".annulee").count(), 2);
  await vue("5-journal");
  const attente = page.waitForEvent("download");
  await toucher("Télécharger pour Excel");
  const fichier = await readFile(await (await attente).path(), "utf8");
  assert.ok(fichier.includes("Riz") && !fichier.includes("Huile"), "une vente annulée ne sort pas dans le fichier");
  etape("correction, annulation, téléchargement");

  // Photo : lue, montrée, à confirmer. La même photo ne crée pas une deuxième page
  if (process.env.PHOTO) {
    await page.click("a[href='#pages']");
    await page.locator("input[type=file]").setInputFiles(process.env.PHOTO);
    await page.locator("img.photo, #message.non").first().waitFor({ timeout: 40000 });
    assert.equal(await page.locator("#message.non").count(), 0, "la photo doit être lue");
    assert.ok(await page.locator("section.carte").count() > 1);
    await vue("6-photo");
    await toucher("Retour");
    await page.locator("input[type=file]").setInputFiles(process.env.PHOTO);
    await message("déjà été envoyée");
    await toucher("Jeter cette page");
    await message("Page jetée");
    etape("photo lue, photo répétée reconnue, page jetée");
  }

  // Téléphone perdu : le papier suffit. Puis suppression
  await page.click("a[href='#reglages']");
  await vue("7-reglages");
  await page.getByLabel(/J'accepte que les écrans/).check();
  await message("Merci");
  await page.getByLabel(/J'accepte que les écrans/).uncheck();
  await message("effacé");
  await toucher("Fermer sur ce téléphone");
  await toucher("Oui, fermer sur ce téléphone");
  await page.getByLabel(/Code de secours noté/).fill("FAUX");
  await toucher("Retrouver mon cahier");
  await page.locator("#message.non").waitFor();
  await page.getByLabel(/Code de secours noté/).fill(code.toLowerCase());
  await toucher("Retrouver mon cahier");
  await page.locator("a[href='#journal']").waitFor();
  assert.ok(await journal() >= 4);
  await page.click("a[href='#reglages']");
  await toucher("Supprimer mon cahier");
  await toucher("Oui, supprimer mon cahier");
  await toucher("Créer mon cahier");
  await page.locator(".code").waitFor();
  etape("fermeture, code de secours, suppression");
  assert.deepEqual(erreurs, [], "erreurs dans le navigateur");
} catch (erreur) {
  if (VUES) await page.screenshot({ path: `${VUES}/echec.png`, fullPage: true });
  console.error(`ECHEC ${erreur.message}\nmessage affiché : ${await page.locator("#message").textContent()}\n`, erreurs);
  process.exitCode = 1;
} finally { await navigateur.close(); }
