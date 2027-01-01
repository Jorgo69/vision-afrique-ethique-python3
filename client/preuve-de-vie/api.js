/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Vendredi 01 Janvier 2027 18:22
 * @ Description: Appels à l'API et à l'outil d'essai, erreurs en mots simples
 *
 * @ Modified by: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Modified time: Vendredi 01 Janvier 2027 21:34
 */
let appareil = null;

/** Ce que la personne peut faire, pour chaque refus de l'API. Le reste garde le message reçu. */
export const QUOI_FAIRE = {
  DIFFERENT_PEOPLE: "Les photos ne semblent pas montrer la même personne. Restez seul devant la caméra.",
  CHALLENGE_EXPIRED: "L'essai a duré trop longtemps. Recommencez, sans vous presser.",
  TOO_MANY_REQUESTS: "Trop d'essais à la suite. Attendez une minute.",
  SERVER_BUSY: "Le service est occupé. Réessayez dans un instant.",
  IMAGE_TOO_LARGE: "Les fichiers sont trop lourds. Prenez plutôt la carte en photo.",
};

/** Appelle l'API avec le numéro de cet appareil. Une réponse d'erreur devient une exception lisible. */
export async function appeler(route, corps) {
  appareil ??= (await (await fetch("api/appareils", { method: "POST" })).json()).device_id;
  const reponse = await fetch("api" + route, { method: "POST", body: corps, headers: { "X-Device-ID": appareil } });
  const json = await reponse.json().catch(() => ({}));
  if (reponse.ok) return json;
  const e = json.detail?.error;
  const texte = QUOI_FAIRE[e?.code] ?? (e ? `${e.message}. ${e.details ?? ""}` : "Le service ne répond pas comme prévu.");
  throw new Error(texte);
}

/** Demande si une image peut servir de photo. Renvoie null si l'API ne répond pas ou demande d'attendre. */
export async function conseiller(image) {
  const corps = new FormData();
  corps.append("photo", image, "image.jpg");
  const reponse = await fetch("api/face/guide", { method: "POST", body: corps, headers: { "X-Device-ID": appareil } }).catch(() => null);
  return reponse?.ok ? reponse.json() : null;
}

/** Garde les photos sur le PC, pour mesurer les erreurs. Renvoie les nouveaux totaux. */
export async function garder(personne, type, ordres, photos) {
  const corps = new FormData();
  corps.append("accord", "true"); corps.append("personne", personne); corps.append("type_essai", type);
  ordres.forEach(o => corps.append("ordres", o));
  photos.forEach((p, i) => corps.append("photos", p, `${i + 1}.jpg`));
  const reponse = await fetch("essais", { method: "POST", body: corps });
  if (!reponse.ok) throw new Error("Photos non gardées : vérifiez le code de la personne, par exemple p01.");
  return reponse.json();
}
export const compter = () => fetch("essais").then(r => r.json());

/** Réduit une photo lourde de téléphone : l'API refuse plus de 10 Mo en tout. PDF et HEIC partent tels quels. */
export async function alleger(fichier) {
  if (fichier.size < 2e6 || !fichier.type.startsWith("image/")) return fichier;
  const photo = await createImageBitmap(fichier).catch(() => null);
  if (!photo) return fichier;
  const f = Math.min(1, 3000 / Math.max(photo.width, photo.height));
  const toile = Object.assign(document.createElement("canvas"), { width: Math.round(photo.width * f), height: Math.round(photo.height * f) });
  toile.getContext("2d").drawImage(photo, 0, 0, toile.width, toile.height);
  return new Promise(suite => toile.toBlob(b => suite(b ?? fichier), "image/jpeg", 0.92));
}
