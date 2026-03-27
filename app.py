# app.py
import os
from flask import Flask, render_template, request, redirect, session, url_for
from blackjack_logic import (
    initialiser_joueurs, initialiser_banque, calcul_score,
    action_joueur, resoudre_partie, carte_vers_image,
    peut_split, nouvelle_carte
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "blackjacksecret_dev")
app.config['SESSION_PERMANENT'] = False

@app.context_processor
def utility_processor():
    return dict(carte_vers_image=carte_vers_image, calcul_score=calcul_score)

@app.template_filter('calc_score')
def jinja_calc_score(main):
    return calcul_score(main)

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        pseudos = [request.form.get(f"joueur{i}") for i in range(1, 5) if request.form.get(f"joueur{i}")]
        if not pseudos:
            return render_template("index.html", erreur="Veuillez entrer au moins un nom de joueur.")
        session["joueurs"] = initialiser_joueurs(pseudos)
        session["ordre"] = pseudos
        session["banque"] = initialiser_banque()
        session["tour"] = 0
        return redirect(url_for("mise"))
    return render_template("index.html")


@app.route("/continuer", methods=["GET", "POST"])
def continuer():
    joueurs = session.get("joueurs", {})
    if request.method == "POST":
        nouveaux_joueurs = {}
        for nom, infos in joueurs.items():
            decision = request.form.get(f"decision_{nom}")
            if decision == "continuer" and infos["solde"] > 0:
                infos.update({
                    "main": [nouvelle_carte(), nouvelle_carte()],
                    "main_split": [],
                    "mise": 0,
                    "mise_split": 0,
                    "actif": True,
                    "actif_split": False,
                    "split": False
                })
                nouveaux_joueurs[nom] = infos

        if not nouveaux_joueurs:
            return redirect(url_for("index"))

        session["joueurs"] = nouveaux_joueurs
        session["ordre"] = list(nouveaux_joueurs.keys())
        session["banque"] = initialiser_banque()
        session["tour"] = 0
        session["infos_continuer"] = {
            "continuer": list(nouveaux_joueurs.keys()),
            "arretent": [nom for nom in joueurs if nom not in nouveaux_joueurs]
        }
        return redirect(url_for("mise"))
    return render_template("continuer.html", joueurs=joueurs)


@app.route("/mise", methods=["GET", "POST"])
def mise():
    joueurs = session.get("joueurs", {})
    ordre = session.get("ordre", [])
    if not joueurs or not ordre:
        return redirect(url_for("index"))

    for nom in ordre:
        if joueurs[nom]["solde"] > 0:
            joueurs[nom].update({
                "main": [nouvelle_carte(), nouvelle_carte()],
                "main_split": [],
                "mise": 0,
                "mise_split": 0,
                "split": False,
                "actif": True,
                "actif_split": False
            })
    session["banque"] = initialiser_banque()

    if request.method == "POST":
        for joueur in ordre:
            mise_val = int(request.form.get(f"mise_{joueur}", 0))
            if 0 < mise_val <= joueurs[joueur]["solde"]:
                joueurs[joueur]["mise"] = mise_val
                joueurs[joueur]["solde"] -= mise_val
                joueurs[joueur]["actif"] = True
        session["joueurs"] = joueurs
        session["tour"] = 0
        session["main_actuelle"] = "main"
        return redirect(url_for("jeu"))

    meta_infos = session.pop("infos_continuer", {})
    return render_template("mise.html", joueurs=joueurs, ordre=ordre, infos=meta_infos)


@app.route("/jeu", methods=["GET", "POST"])
def jeu():
    if "joueurs" not in session or "ordre" not in session or "tour" not in session:
        return redirect(url_for("index"))

    joueurs = session["joueurs"]
    ordre = session["ordre"]
    tour = session["tour"]
    main_actuelle = session.get("main_actuelle", "main")

    if tour >= len(ordre):
        return redirect(url_for("result"))

    joueur_actuel = ordre[tour]
    infos = joueurs[joueur_actuel]
    main = infos[main_actuelle]
    score = calcul_score(main)
    split_possible = peut_split(infos)

    if request.method == "POST":
        action = request.form["action"]
        action_joueur(infos, action, main_actuelle)
        joueurs[joueur_actuel] = infos
        session["joueurs"] = joueurs

        if infos["split"] and main_actuelle == "main" and not infos["actif"]:
            session["main_actuelle"] = "main_split"
        elif not infos["actif"] and not infos.get("actif_split", False):
            session["tour"] = tour + 1
            session["main_actuelle"] = "main"

        return redirect(url_for("jeu"))

    meta_infos = session.pop("infos_continuer", {})
    return render_template("jeu.html", joueur=joueur_actuel, infos=infos, score=score,
                           main_name=main_actuelle, split_possible=split_possible,
                           meta_infos=meta_infos)


@app.route("/result")
def result():
    joueurs = session.get("joueurs", {})
    banque = session.get("banque", [])
    resultats, banque_finale = resoudre_partie(joueurs, banque)
    session["joueurs"] = joueurs
    session["peut_continuer"] = any(j["solde"] > 0 for j in joueurs.values())
    return render_template("result.html", joueurs=joueurs, banque=banque_finale, resultats=resultats)


if __name__ == "__main__":
    app.run(debug=False)
