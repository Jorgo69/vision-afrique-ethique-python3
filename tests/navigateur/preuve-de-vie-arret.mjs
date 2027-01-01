/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Vendredi 01 Janvier 2027 21:32
 * @ Description: La preuve de vie s'arrête toute seule quand les mouvements ne viennent pas (T-28)
 */
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const { chromium } = createRequire(import.meta.url)("playwright-core");
const { BASE_URL = "http://localhost:8020", CHROMIUM } = process.env;
const navigateur = await chromium.launch({ executablePath: CHROMIUM, args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] });
const contexte = await navigateur.newContext({ viewport: { width: 360, height: 700 }, permissions: ["camera"], ignoreHTTPSErrors: true });
const page = await contexte.newPage();
const pannes = [];
page.on("pageerror", e => pannes.push(e.message));

/** Lance la prise de photos et attend l'écran de résultat. */
async function photographier() {
  await page.click("#pret");
  await page.waitForSelector("#resultat:not([hidden]):not(.attente)", { timeout: 45_000 });
  return page.textContent("#verdict");
}

/** Remplace l'avis de l'API : de face tout de suite, puis ce que rend `tourne` pour le numéro de l'image. */
async function simuler(duree, tourne) {
  let image = 0;
  await page.route("**/face/defis", async demande => {
    const reponse = await demande.fetch();
    await demande.fulfill({ response: reponse, json: { ...await reponse.json(), expires_in: duree } });
  });
  await page.route("**/face/guide", async demande => {
    const texte = await page.textContent("#consigne");
    const cote = /gauche/.test(texte) ? "gauche" : /droite/.test(texte) ? "droite" : null;
    const fait = !cote || tourne(++image);
    await demande.fulfill({ json: { problem: null, direction: fait ? cote ?? "face" : "face", turn: fait && cote ? (cote === "gauche" ? 1.2 : -1.2) : 0, sharpness: 2 } });
  });
}

// Le défi se termine : la page s'arrête, éteint la caméra et propose de recommencer, au lieu de tourner sans fin
await page.goto(BASE_URL);
await page.click("#sans-carte");
await simuler(15, () => false);
let debut = Date.now();
assert.equal(await photographier(), "Ça n'a pas marché");
assert.ok(Date.now() - debut < 15_000, "arrêt après la fin du défi");
assert.match(await page.textContent("#explication"), /trop longtemps/);
assert.equal(await page.evaluate(() => document.querySelector("#video").srcObject), null);
assert.equal(await page.textContent("#action"), "Recommencer");
await page.click("#action");
await page.unrouteAll();

// Une image plate qu'on incline paraît parfois tournée, le temps d'une image : cela ne suffit pas, et le temps est compté
await simuler(90, i => i % 4 === 1);
debut = Date.now();
assert.equal(await photographier(), "Ça n'a pas marché");
assert.ok(Date.now() - debut < 40_000, "un mouvement ne se cherche pas pendant tout le défi");
assert.match(await page.textContent("#explication"), /mouvement/);
assert.equal(await page.locator("#points .fait").count(), 1);

assert.deepEqual(pannes, []);
await navigateur.close();
console.log("Arrêts réussis");
