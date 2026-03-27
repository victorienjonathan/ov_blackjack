# blackjack_logic.py - version multijoueur avec split + PNG visuels
import random

cartes_valeurs = ['As', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'Valet', 'Dame', 'Roi']
cartes_couleurs = ['♥', '♣', '♦', '♠']  # Coeur, Trèfle, Carreau, Pique


def nouvelle_carte():
    couleur = random.choice(cartes_couleurs)
    valeur = random.choice(cartes_valeurs)
    return (valeur, couleur)


def calcul_score(main):
    score = 0
    nb_as = 0
    for valeur, _ in main:
        if valeur == 'As':
            score += 11
            nb_as += 1
        elif valeur in ['Valet', 'Dame', 'Roi']:
            score += 10
        else:
            score += int(valeur)

    while score > 21 and nb_as > 0:
        score -= 10
        nb_as -= 1

    return score


def initialiser_joueurs(noms):
    joueurs = {}
    for nom in noms:
        main_init = [nouvelle_carte(), nouvelle_carte()]
        joueurs[nom] = {
            "main": main_init,
            "solde": 500,
            "mise": 0,
            "actif": True,
            "split": False,
            "main_split": [],
            "actif_split": False,
            "mise_split": 0
        }
    return joueurs


def initialiser_banque():
    return [nouvelle_carte()]


def tirer_carte(main):
    main.append(nouvelle_carte())


def peut_split(joueur):
    main = joueur["main"]
    return len(main) == 2 and main[0][0] == main[1][0] and joueur["solde"] >= joueur["mise"]


def executer_split(joueur):
    carte_1, carte_2 = joueur["main"]
    joueur["main"] = [carte_1, nouvelle_carte()]
    joueur["main_split"] = [carte_2, nouvelle_carte()]
    joueur["solde"] -= joueur["mise"]
    joueur["mise_split"] = joueur["mise"]
    joueur["split"] = True
    joueur["actif"] = True
    joueur["actif_split"] = True


def doubler(joueur, main_name="main"):
    mise = joueur["mise"] if main_name == "main" else joueur["mise_split"]
    if joueur["solde"] >= mise:
        joueur["solde"] -= mise
        if main_name == "main":
            joueur["mise"] *= 2
            tirer_carte(joueur["main"])
            joueur["actif"] = False
        else:
            joueur["mise_split"] *= 2
            tirer_carte(joueur["main_split"])
            joueur["actif_split"] = False


def action_joueur(joueur, action, main_name="main"):
    main = joueur[main_name]
    actif_key = "actif" if main_name == "main" else "actif_split"

    if action == "Tirer":
        tirer_carte(main)
        if calcul_score(main) > 21:
            joueur[actif_key] = False
    elif action == "Rester":
        joueur[actif_key] = False
    elif action == "Doubler":
        doubler(joueur, main_name)
    elif action == "Split" and peut_split(joueur):
        executer_split(joueur)


def resoudre_partie(joueurs, banque_main):
    score_banque = calcul_score(banque_main)
    while score_banque < 17:
        tirer_carte(banque_main)
        score_banque = calcul_score(banque_main)

    resultats = {}
    for nom, infos in joueurs.items():
        total_gain = 0
        res_joueur = []

        for main_name in ["main", "main_split"] if infos["split"] else ["main"]:
            main = infos[main_name]
            mise = infos["mise"] if main_name == "main" else infos["mise_split"]
            score = calcul_score(main)

            if score > 21:
                res = "Perdu"
            elif score_banque > 21 or score > score_banque:
                infos["solde"] += mise * 2
                res = "Gagné"
                total_gain += mise
            elif score == score_banque:
                infos["solde"] += mise
                res = "Egalité"
            else:
                res = "Perdu"

            res_joueur.append((main_name, score, res))

        resultats[nom] = {
            "resultats": res_joueur,
            "solde": infos["solde"]
        }

    return resultats, banque_main


def carte_vers_image(carte):
    valeur, couleur = carte
    couleur_map = {'♥': 'coeur', '♣': 'trefle', '♦': 'carreau', '♠': 'pique'}
    valeur_map = {'As': 'as', 'Valet': 'valet', 'Dame': 'dame', 'Roi': 'roi'}
    valeur = valeur_map.get(valeur, valeur.lower())
    couleur = couleur_map.get(couleur, couleur)
    return f"{valeur}_{couleur}.png"