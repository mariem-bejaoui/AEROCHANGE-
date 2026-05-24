from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mimetypes
mimetypes.add_type('image/jpeg', '.JPG')
mimetypes.add_type('image/jpeg', '.jpg')
import json
import os
import time
from functools import wraps

app = Flask(__name__)
app.secret_key = 'votre_clé_secrète_très_longue_et_complexe_ici'
app.config['TEMPLATES_AUTO_RELOAD'] = True

DB = "changements.txt"

# ================= HELPER : lecture sécurisée =================
def lire_changements():
    if not os.path.exists(DB):
        return []
    try:
        with open(DB, "r", encoding="utf-8") as f:
            contenu = f.read().strip()
        if not contenu:
            return []
        data = json.loads(contenu)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, ValueError):
        return []

def sauvegarder_changements(changements):
    with open(DB, "w", encoding="utf-8") as f:
        json.dump(changements, f, ensure_ascii=False, indent=2)

# ================= DECORATEUR LOGIN REQUIRED =================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            flash('Veuillez vous connecter pour accéder à cette page', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ================= SPLASH =================
@app.route("/")
def index():
    return render_template("splash.html")

# ================= LOGIN =================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form["username"].strip()
        p = request.form["password"].strip()
        with open("users.txt", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split("|")
                if len(parts) == 3:
                    user, pwd, role = parts
                    if u == user and p == pwd:
                        session['user'] = u
                        session['role'] = role
                        return redirect(url_for("dashboard"))
        flash("Utilisateur ou mot de passe incorrect", "error")
        return render_template("login.html")
    return render_template("login.html")

# ================= DASHBOARD =================
@app.route("/dashboard")
@login_required
def dashboard():
    changements = lire_changements()
    risques = sum(1 for c in changements if c.get("niveau_risque") == "INTOLÉRABLE")
    return render_template("dashboard.html", changements=changements, risques=risques)

# ================= NOUVEAU =================
@app.route("/nouveau", methods=["GET", "POST"])
@login_required
def nouveau():
    if request.method == "POST":
        try:
            titre               = request.form.get("titre", "").strip()
            description         = request.form.get("description", "").strip()
            type_change         = request.form.get("type", "").strip()
            unite               = request.form.get("unite", "").strip()
            base                = request.form.get("base", "").strip()
            responsable         = request.form.get("responsable", "").strip()
            justification       = request.form.get("justification", "").strip()
            date_implementation = request.form.get("date_implementation", "").strip()
            equipe              = request.form.get("equipe", "").strip()

            manquants = []
            if not titre:       manquants.append("Titre")
            if not description: manquants.append("Description")
            if not type_change: manquants.append("Type")
            if not unite:       manquants.append("Unité")
            if not base:        manquants.append("Base")
            if not responsable: manquants.append("Responsable")

            if manquants:
                flash(f"Champs obligatoires manquants : {', '.join(manquants)}", "error")
                return redirect(url_for("nouveau"))

            new_id = str(int(time.time()))
            data = {
                "id":                   new_id,
                "titre":                titre,
                "description":          description,
                "type":                 type_change,
                "unite":                unite,
                "base":                 base,
                "responsable":          responsable,
                "date_creation":        time.strftime("%Y-%m-%d"),
                "date_modification":    time.strftime("%Y-%m-%d"),
                "justification":        justification,
                "date_implementation":  date_implementation,
                "equipe":               equipe,
                "statut":               "En attente"
            }

            all_data = lire_changements()
            all_data.append(data)
            sauvegarder_changements(all_data)

            flash("Changement ajouté avec succès !", "success")
            return redirect(url_for('registre'))

        except Exception as e:
            flash(f"Erreur inattendue : {str(e)}", "error")
            return redirect(url_for("nouveau"))

    return render_template("nouveau.html")

# ================= REGISTRE =================
@app.route("/registre")
@login_required
def registre():
    changements = lire_changements()
    return render_template("registre.html", changements=changements)

# ================= FICHE =================
@app.route("/fiche/<id>")
@login_required
def fiche(id):
    changements = lire_changements()
    for c in changements:
        if c["id"] == id:
            defaults_pdca = {
                "plan_statut": "En attente", "do_statut": "En attente",
                "check_statut": "En attente", "act_statut": "En attente",
                "plan_texte": "", "plan_recherche": "",
                "do_texte": "", "do_recherche": "",
                "check_texte": "", "act_texte": "",
                "cloture": False
            }
            if "pdca" not in c:
                c["pdca"] = defaults_pdca.copy()
            else:
                for k, v in defaults_pdca.items():
                    if k not in c["pdca"]:
                        c["pdca"][k] = v
            return render_template("fiche.html", data=c)
    flash("Fiche introuvable", "error")
    return redirect(url_for("registre"))

# ================= PDCA =================
@app.route("/pdca", methods=["GET", "POST"])
@login_required
def pdca():
    if request.method == "POST":
        action = request.form.get("action")
        cloture = (action == "close") or (request.form.get("cloture") == "1")

        statuts = {
            "plan":  request.form.get("statut_plan"),
            "do":    request.form.get("statut_do"),
            "check": request.form.get("statut_check"),
            "act":   request.form.get("statut_act"),
        }
        textes = {
            "plan":  request.form.get("plan_texte",  ""),
            "do":    request.form.get("do_texte",    ""),
            "check": request.form.get("check_texte", ""),
            "act":   request.form.get("act_texte",   ""),
        }

        changement_associe = request.form.get("changement", "").strip()
        date_debut         = request.form.get("date", "")

        if not changement_associe:
            flash("Veuillez spécifier un ID de changement", "error")
            return redirect(url_for("pdca"))

        if cloture:
            statuts_values = [statuts["plan"], statuts["do"], statuts["check"], statuts["act"]]
            if not all(s == "Approuvé" for s in statuts_values if s):
                flash("Impossible de clôturer : toutes les phases doivent être approuvées", "error")
                return redirect(url_for("pdca"))

        changements = lire_changements()
        trouve = False

        for c in changements:
            if c["id"] == changement_associe:
                if c.get("pdca", {}).get("cloture") == True:
                    flash("Ce cycle est déjà clôturé. Impossible de le modifier.", "error")
                    return redirect(url_for("pdca"))

                if "pdca" not in c:
                    c["pdca"] = {}

                if statuts["plan"]:  c["pdca"]["plan_statut"]  = statuts["plan"]
                if statuts["do"]:    c["pdca"]["do_statut"]    = statuts["do"]
                if statuts["check"]: c["pdca"]["check_statut"] = statuts["check"]
                if statuts["act"]:   c["pdca"]["act_statut"]   = statuts["act"]

                c["pdca"]["plan_texte"]  = textes["plan"]
                c["pdca"]["do_texte"]    = textes["do"]
                c["pdca"]["check_texte"] = textes["check"]
                c["pdca"]["act_texte"]   = textes["act"]

                if date_debut:
                    c["pdca"]["date_debut"] = date_debut

                if cloture:
                    c["pdca"]["cloture"] = True
                    c["statut"] = "Clôturé"
                    flash("Cycle PDCA clôturé avec succès !", "success")
                else:
                    flash("Progression PDCA enregistrée avec succès", "success")

                c["date_modification"] = time.strftime("%Y-%m-%d")
                trouve = True
                break

        if not trouve:
            flash(f"Aucune fiche trouvée avec l'ID '{changement_associe}'.", "error")
            return redirect(url_for("pdca"))

        sauvegarder_changements(changements)
        return redirect(url_for("registre"))

    return render_template("pdca.html")

# ================= CLOTURE API =================
@app.route("/cloturer_pdca/<id>", methods=["POST"])
@login_required
def cloturer_pdca(id):
    changements = lire_changements()
    for c in changements:
        if c["id"] == id:
            pd = c.get("pdca", {})
            if (pd.get("plan_statut") == "Approuvé" and
                pd.get("do_statut") == "Approuvé" and
                pd.get("check_statut") == "Approuvé" and
                pd.get("act_statut") == "Approuvé"):
                pd["cloture"] = True
                c["statut"] = "Clôturé"
                c["date_modification"] = time.strftime("%Y-%m-%d")
                flash("Cycle PDCA clôturé avec succès !", "success")
            else:
                flash("Toutes les phases doivent être 'Approuvé' pour clôturer.", "error")
            break
    sauvegarder_changements(changements)
    return redirect(url_for("fiche", id=id))

# ================= GET ALL CHANGES (API) =================
@app.route("/get_all_changes")
@login_required
def get_all_changes():
    changements = lire_changements()
    return json.dumps(changements, ensure_ascii=False)

# ================= MATRICE =================
@app.route("/matrice")
@login_required
def matrice():
    return render_template("matrice.html")

# ================= RISQUE SGS — CORRIGÉ =================
@app.route("/risque", methods=["GET", "POST"])
@login_required
def risque():
    changements = lire_changements()
    result = None

    if request.method == "POST":
        g         = request.form.get("gravite", "").strip()
        p         = request.form.get("probabilite", "").strip()
        change_id = request.form.get("change_id", "").strip()

        gravite_map = {
            "Catastrophique": "A", "Dangereux": "B", "Majeur": "C",
            "Mineur": "D", "Négligeable": "E"
        }
        proba_map = {
            "Fréquente": "5", "Occasionnel": "4", "Éloigné": "3",
            "Improbable": "2", "Extrémement Improbable": "1"
        }

        # Validation
        if not g or not p:
            flash("Veuillez sélectionner la gravité et la probabilité.", "error")
            return render_template("risque.html", changements=changements, result=None)

        grav_code = gravite_map.get(g, "E")
        prob_code = proba_map.get(p, "1")
        code      = prob_code + grav_code

        # Matrice complète MIL-STD-882
        MATRIX = {
            '5A': 'INTOLÉRABLE', '5B': 'INTOLÉRABLE', '5C': 'INTOLÉRABLE',
            '5D': 'TOLÉRABLE',   '5E': 'TOLÉRABLE',
            '4A': 'INTOLÉRABLE', '4B': 'INTOLÉRABLE', '4C': 'TOLÉRABLE',
            '4D': 'TOLÉRABLE',   '4E': 'TOLÉRABLE',
            '3A': 'INTOLÉRABLE', '3B': 'TOLÉRABLE',   '3C': 'TOLÉRABLE',
            '3D': 'TOLÉRABLE',   '3E': 'ACCEPTABLE',
            '2A': 'TOLÉRABLE',   '2B': 'TOLÉRABLE',   '2C': 'TOLÉRABLE',
            '2D': 'ACCEPTABLE',  '2E': 'ACCEPTABLE',
            '1A': 'TOLÉRABLE',   '1B': 'ACCEPTABLE',  '1C': 'ACCEPTABLE',
            '1D': 'ACCEPTABLE',  '1E': 'ACCEPTABLE',
        }
        niveau = MATRIX.get(code, 'INCONNU')

        # Récupérer le titre du changement sélectionné
        changement_titre = ''
        if change_id:
            for c in changements:
                if str(c['id']) == str(change_id):
                    changement_titre = c.get('titre') or c.get('description') or f"#{change_id}"
                    break

        # ── Enregistrement dans la base ──
        if change_id:
            for c in changements:
                if str(c['id']) == str(change_id):
                    c['niveau_risque']    = niveau
                    c['gravite']          = g
                    c['probabilite']      = p
                    c['code_risque']      = code
                    c['date_modification'] = time.strftime("%Y-%m-%d")
                    break
            sauvegarder_changements(changements)
            flash(f"Niveau de risque '{niveau}' ({code}) enregistré pour #{change_id}.", "success")
        else:
            flash("Aucun changement sélectionné — résultat calculé mais non enregistré.", "info")

        # ── Construire l'objet result pour le template ──
        result = {
            'change_id':        change_id,
            'gravite':          g,
            'probabilite':      p,
            'code':             code,
            'niveau':           niveau,
            'changement_titre': changement_titre,
        }

        # Recharger la liste (données mises à jour)
        changements = lire_changements()

    return render_template("risque.html", changements=changements, result=result)

# ================= LOGOUT =================
@app.route("/logout")
def logout():
    session.clear()
    flash("Déconnecté avec succès", "info")
    return redirect(url_for("index"))

# ================= MIGRATIONS =================
def migrer_vers_statuts():
    changements = lire_changements()
    if not changements:
        return
    modified = False
    for c in changements:
        if "pdca" in c:
            if "plan_valide" in c["pdca"]:
                c["pdca"]["plan_statut"]  = "Approuvé" if c["pdca"]["plan_valide"]  else "En attente"
                c["pdca"]["do_statut"]    = "Approuvé" if c["pdca"]["do_valide"]    else "En attente"
                c["pdca"]["check_statut"] = "Approuvé" if c["pdca"]["check_valide"] else "En attente"
                c["pdca"]["act_statut"]   = "Approuvé" if c["pdca"]["act_valide"]   else "En attente"
                for old in ["plan_valide", "do_valide", "check_valide", "act_valide"]:
                    c["pdca"].pop(old, None)
                modified = True
            for field in ["plan_recherche", "do_recherche"]:
                if field not in c["pdca"]:
                    c["pdca"][field] = ""
                    modified = True
            if "cloture" not in c["pdca"]:
                c["pdca"]["cloture"] = False
                modified = True
        else:
            c["pdca"] = {
                "plan_statut": "En attente", "do_statut": "En attente",
                "check_statut": "En attente", "act_statut": "En attente",
                "plan_texte": "", "plan_recherche": "",
                "do_texte": "", "do_recherche": "",
                "check_texte": "", "act_texte": "",
                "cloture": False
            }
            modified = True
    if modified:
        sauvegarder_changements(changements)
        print("Migration vers statuts PDCA effectuée")

def migrer_donnees():
    changements = lire_changements()
    if not changements:
        return
    modified = False
    for item in changements:
        if "description" not in item:
            item["description"]       = f"Changement {item.get('type', 'inconnu')}"
            modified = True
        if "date_creation" not in item:
            item["date_creation"]     = "2023-01-01"
            modified = True
        if "date_modification" not in item:
            item["date_modification"] = "2023-01-01"
            modified = True
        if "statut" not in item:
            item["statut"]            = "En attente"
            modified = True
    if modified:
        sauvegarder_changements(changements)
        print("Migration des données effectuée")

# ================= RUN =================
if __name__ == "__main__":
    migrer_donnees()
    migrer_vers_statuts()
    app.run(debug=True)



