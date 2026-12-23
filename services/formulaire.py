"""Génération du formulaire HTML de choix de spécialité et du message d'information."""
import json
import os

import config

MODELE = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Choix de spécialité</title>
<style>
:root{--fond:#f4f6f9;--carte:#fff;--texte:#1b2430;--bord:#c9d3df;--accent:#1f4e78;--ok:#1d7a46;--err:#b3261e}
@media (prefers-color-scheme: dark){:root{--fond:#12171d;--carte:#1c242d;--texte:#e8edf3;--bord:#3a4756;--accent:#6aa9e0;--ok:#5cc58a;--err:#ff8a80}}
body{margin:0;background:var(--fond);color:var(--texte);font-family:"Segoe UI",Arial,sans-serif}
main{max-width:560px;margin:24px auto;padding:0 16px}
.carte{background:var(--carte);border:1px solid var(--bord);border-radius:10px;padding:20px}
h1{font-size:1.3rem;margin:0 0 6px;color:var(--accent)}
label{display:block;margin:14px 0 4px;font-weight:600}
input,select{width:100%;box-sizing:border-box;padding:10px;border:1px solid var(--bord);border-radius:6px;background:var(--carte);color:var(--texte);font-size:1rem}
button{margin-top:18px;padding:11px 18px;border:0;border-radius:6px;background:var(--accent);color:#fff;font-size:1rem;cursor:pointer}
.info{font-size:.9rem;opacity:.85}.msg{margin-top:14px;font-weight:600}.ok{color:var(--ok)}.err{color:var(--err)}
</style></head><body><main><div class="carte">
<h1>Choix de spécialité (S5 - S6)</h1>
<p class="info">__INTRO__</p>
<form id="f" novalidate>
<label for="cne">Code CNE</label><input id="cne" autocomplete="off" placeholder="ex. M123456789">
<label for="nom">Nom et prénom</label><input id="nom" autocomplete="name">
<label for="tronc">Tronc commun suivi</label>
<select id="tronc"><option value="">Choisir…</option></select>
<label for="parcours">Parcours souhaité</label>
<select id="parcours"><option value="">Choisir d'abord le tronc commun</option></select>
<button type="submit">Envoyer mon choix</button>
<div id="msg" class="msg" role="status"></div>
</form></div></main>
<script>
const CONFIG = __CONFIG__;
const tr = document.getElementById("tronc"), pa = document.getElementById("parcours"),
      msg = document.getElementById("msg");
for (const t of Object.keys(CONFIG.parcours)) tr.add(new Option(t, t));
tr.addEventListener("change", () => {
  pa.length = 0; pa.add(new Option("Choisir…", ""));
  for (const p of (CONFIG.parcours[tr.value] || [])) pa.add(new Option(p, p));
});
function erreur(t){ msg.className = "msg err"; msg.textContent = t; }
document.getElementById("f").addEventListener("submit", async (e) => {
  e.preventDefault();
  const cne = document.getElementById("cne").value.trim().toUpperCase(),
        nom = document.getElementById("nom").value.trim();
  if (!/^[A-Z]\\d{9}$/.test(cne)) return erreur("CNE invalide (une lettre suivie de 9 chiffres).");
  if (!nom) return erreur("Indiquez votre nom et prénom.");
  if (!tr.value || !pa.value) return erreur("Choisissez votre tronc commun et votre parcours.");
  const donnees = {CNE: cne, Nom: nom, "Tronc commun": tr.value, Parcours: pa.value};
  if (CONFIG.endpoint) {
    try {
      const r = await fetch(CONFIG.endpoint, {method: "POST", headers: {"Content-Type": "text/plain"},
                                              body: JSON.stringify(donnees)});
      if (!r.ok && r.type !== "opaque") throw new Error();
      msg.className = "msg ok"; msg.textContent = "Votre choix a bien été envoyé. Merci.";
    } catch (x) { erreur("Envoi impossible. Réessayez plus tard ou contactez l'administration."); }
  } else if (CONFIG.email) {
    const corps = Object.entries(donnees).map(([k, v]) => k + " : " + v).join("\\n");
    location.href = "mailto:" + CONFIG.email + "?subject=" + encodeURIComponent("Choix de spécialité " + cne)
                    + "&body=" + encodeURIComponent(corps);
    msg.className = "msg ok"; msg.textContent = "Votre messagerie s'ouvre : envoyez le message pour valider votre choix.";
  } else {
    erreur("Formulaire non configuré (ni adresse e-mail, ni adresse de collecte).");
  }
});
</script></body></html>
"""


def generer_formulaire(path: str, email: str = "", endpoint: str = "", date_limite: str = "") -> str:
    intro = "Indiquez le parcours de spécialisation que vous souhaitez suivre à partir de S5."
    if date_limite:
        intro += f" Date limite de réponse : {date_limite}."
    cfg = {"parcours": {config.TRONCS[t]: [n for _, n in lst] for t, lst in config.PARCOURS.items()},
           "email": email.strip(), "endpoint": endpoint.strip()}
    html = MODELE.replace("__INTRO__", intro).replace("__CONFIG__", json.dumps(cfg, ensure_ascii=False))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path


def message_information(lien: str = "", date_limite: str = "") -> str:
    lien = lien.strip() or "[LIEN DU FORMULAIRE]"
    limite = f" avant le {date_limite}" if date_limite.strip() else ""
    return ("Objet : Choix de votre spécialité (semestres S5 et S6)\n\n"
            "Bonjour,\n\n"
            "Vous êtes concerné(e) par les modules de spécialité des semestres S5/S6. Merci d'indiquer "
            f"le parcours que vous souhaitez suivre{limite} en utilisant le lien suivant :\n{lien}\n\n"
            "Vous aurez besoin de votre code CNE. Sans réponse de votre part, votre parcours ne pourra "
            "pas être pris en compte.\n\nCordialement,\nL'administration")
