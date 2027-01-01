/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Vendredi 01 Janvier 2027 18:22
 * @ Description: Parcours de la preuve de vie avec une fausse caméra qui montre une tête qui tourne (T-22)
 *
 * @ Modified by: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Modified time: Vendredi 01 Janvier 2027 19:58
 */
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const { chromium } = createRequire(import.meta.url)("playwright-core");
const { BASE_URL = "http://localhost:8020", CHROMIUM, CAMERA, VUES } = process.env;
const navigateur = await chromium.launch({
  executablePath: CHROMIUM,
  args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-video-capture=${CAMERA}`],
});
const contexte = await navigateur.newContext({ viewport: { width: 360, height: 700 }, permissions: ["camera"], ignoreHTTPSErrors: true });
const page = await contexte.newPage();
const pannes = [];
page.on("pageerror", e => pannes.push(e.message));

/** Garde une image de l'écran si on l'a demandé, et vérifie que rien ne dépasse. */
async function vue(nom) {
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${nom} dépasse`);
  if (VUES) await page.screenshot({ path: `${VUES}/${nom}.png`, fullPage: nom !== "camera" });
}

/** Lance la prise de photos et attend l'écran de résultat. */
async function photographier() {
  await page.click("#pret");
  await page.waitForSelector("#resultat:not([hidden]):not(.attente)", { timeout: 80_000 });
  return page.textContent("#verdict");
}

// Un fichier perdu en route : la page le dit, au lieu de boutons qui ne répondent pas
await page.route("**/son.js", demande => demande.abort());
await page.goto(BASE_URL);
await page.waitForSelector("#panne:not([hidden])");
await vue("panne");
await page.unroute("**/son.js");
await page.click("#panne button");
await page.waitForSelector("#panne", { state: "hidden" });
await vue("accueil");

// Visage seulement : enregistrer, puis être reconnu
await page.click("#sans-carte");
await vue("avant");
page.waitForSelector("#fleche.gauche, #fleche.droite").then(() => vue("camera")).catch(() => {});
assert.equal(await photographier(), "Votre visage est retenu");
await vue("retenu");
await page.click("#action");

// Caméra arrière : pas de miroir, flèche du bon côté, phrases pour quelqu'un qui ne voit pas l'écran
await page.locator("[value=arriere] + span").click();
assert.ok(await page.isVisible("#aide-arriere"));
await vue("arriere");
const phrases = page.evaluate(() => new Promise(suite => {
  const vues = [];
  new MutationObserver(() => {
    const texte = document.querySelector("#consigne").textContent, fleche = document.querySelector("#fleche").className;
    if (vues.at(-1)?.[0] !== texte) vues.push([texte, fleche, getComputedStyle(document.querySelector("#video")).transform]);
    else vues.at(-1)[1] ||= fleche;
    if (!document.querySelector("#resultat").hidden) suite(vues);
  }).observe(document.body, { subtree: true, childList: true, attributes: true });
}));
assert.equal(await photographier(), "C'est bien vous");
for (const [texte, fleche, transform] of await phrases) {
  assert.ok(!texte.includes("écran"), texte);
  if (/gauche|droite/.test(texte)) assert.equal(fleche, texte.includes("gauche") ? "droite" : "gauche", texte);
  if (/Tournez|Regardez|Revenez/.test(texte)) assert.equal(transform, "none");
}
await page.click("#resultat [data-vers=accueil]");
await page.click("#sans-carte");
await page.locator("[value=avant] + span").click();
assert.ok(await page.isHidden("#aide-arriere"));
await page.click("#avant-retour");

// Carte fictive, sans portrait : la page dit quoi changer, et n'affiche rien de la carte
await page.click("#avec-carte");
assert.ok(await page.isDisabled("#carte-suite"));
await page.setInputFiles("#piece", "tests/fixtures/piece_carte.jpg");
await vue("carte");
await page.click("#carte-suite");
assert.equal(await photographier(), "On ne peut pas être sûr");
assert.match(await page.textContent("#raisons"), /photo de la carte/);
assert.ok(!/ERIKSSON|D23145890/.test(await page.content()));
await vue("resultat");
await page.click("#action");
assert.ok(await page.isVisible("#carte"));
await page.click("#carte-suite");

// Arrêter éteint la caméra
await page.click("#pret");
await page.waitForFunction(() => document.querySelector("#video").srcObject);
await page.click("#arreter");
assert.equal(await page.evaluate(() => document.querySelector("#video").srcObject), null);
assert.ok(await page.isVisible("#avant"));

assert.deepEqual(pannes, []);
await navigateur.close();
console.log("Parcours réussi");
