"""J3 - Classifieur d'intention : lit un message court et renvoie un TYPE d'urgence.
Le LLM ne donne jamais de conseil : il choisit seulement une etiquette."""
import json
import os
import sys
import urllib.request

URGENCES = ("arret_cardiaque", "etouffement", "hemorragie", "brulure", "avc", "non_vital", "inconnu")
LANGUES = ("fr", "ar", "darija")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
MODEL = os.getenv("INTENT_MODEL", "qwen2.5:3b")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "20"))

SCHEMA = {
    "type": "object",
    "properties": {
        "urgence": {"type": "string", "enum": list(URGENCES)},
        "langue": {"type": "string", "enum": list(LANGUES)},
    },
    "required": ["urgence", "langue"],
}

PROMPT = """Tu es un classifieur. Tu lis un message d'un temoin et tu choisis UNE etiquette.
Tu ne donnes JAMAIS de conseil. Tu reponds uniquement en JSON.

urgence :
- arret_cardiaque : ne respire pas, inconscient, ne reagit pas, malaise grave
- etouffement : quelque chose bloque la gorge, s'etouffe, ne peut plus parler ou respirer
- hemorragie : sang qui coule beaucoup, du sang qui ne s'arrete pas, plaie profonde ou saignement grave
- brulure : feu, eau chaude, huile, produit chimique sur la peau
- avc : visage qui tombe, bras faible, difficulte a parler
- non_vital : petit probleme (rhume, petite coupure, maux de tete, medicament)
- inconnu : message incomprehensible ou sans lien avec la sante

Une petite coupure qui saigne peu reste non_vital. Les mots beaucoup, abondant,
continu, profond ou « ne s'arrete pas » pour le sang indiquent hemorragie.
Pour l'etouffement, un aliment ou un objet bloque la gorge ou empeche de respirer.

langue : fr (francais), ar (arabe standard), darija (arabe marocain, en lettres arabes ou latines)

Ecriture latine de la darija : 3 = ع, 7 = ح, 9 = ق, 5 ou kh = خ, 2 = ء.

Exemples :
"mon mari ne bouge plus et ne respire pas" -> arret_cardiaque, fr
"ma fille avale de travers, elle devient bleue" -> etouffement, fr
"du sang coule de sa main, ca ne s'arrete pas" -> hemorragie, fr
"le the bouillant est tombe sur ses jambes" -> brulure, fr
"sa bouche penche d'un cote et elle bafouille" -> avc, fr
"j'ai un rhume depuis deux jours" -> non_vital, fr
"merci" -> inconnu, fr
"أبي فاقد الوعي ولا يتنفس" -> arret_cardiaque, ar
"طفلي يختنق بقطعة طعام" -> etouffement, ar
"ماماه طاحت وما كتجاوبش" -> arret_cardiaque, darija
"الدم ما بغاش يوقف" -> hemorragie, darija
"baba tghma 3lih w ma kayjawebch" -> arret_cardiaque, darija
"bnti kat5naq b chi 7lwa" -> etouffement, darija
"dem ma bgha ywe9ef mn jerha" -> hemorragie, darija
"7re9t rjli b zit skhoun" -> brulure, darija
"lfm dyalou 3waj w ma kayhdrch mzyan" -> avc, darija
"rassi kaydrni chwiya" -> non_vital, darija
"choukran" -> inconnu, darija
"""


def _heuristique_urgence(message):
    """Protection locale pour les signes vitaux difficiles a rater."""
    texte = " ".join(message.lower().strip().split())

    arret_cardiaque = (
        "ne respire plus", "ne respire pas", "inconscient", "ne reagit pas",
        "ma kaytnefsch", "ma kaytnefssh", "ma kayt7arkch",
        "لا يتنفس", "لا تتنفس", "فاقد الوعي", "طاح وما كيتحركش",
    )
    if any(p in texte for p in arret_cardiaque):
        return "arret_cardiaque"

    etouffement = (
        "etouff", "etrangle", "bloque la gorge", "etouffee", "etouffee",
        "etouffe", "s'étouffe", "s'etouffe",
        "kat5naq", "katkhnaq", "khetnaq", "kithnaq", "kayy5n9",
        "bla3 chi haja", "ma9dach yhder", "ma kaydrich yhder",
        "يختنق", "اختناق", "عالق في الحلق", "لا يستطيع التنفس",
    )
    if any(p in texte for p in etouffement):
        return "etouffement"

    hemorragie = (
        "saigne beaucoup", "sang coule", "sang qui coule",
        "sang ne s'arrete", "sang ne s'arrête",
        "hemorragie", "hémorragie", "plaie profonde",
        "dem kaysil", "dem kaytsel", "dem ma bgha ywe9ef",
        "damm kaysil", "dm kaysil", "sang tqil",
        "الدم", "نزيف", "دم كثير", "جرح عميق", "الدم لا يتوقف",
    )
    if any(p in texte for p in hemorragie):
        return "hemorragie"

    brulure = (
        "brulure", "brulee", "brulé", "brûle", "eau bouillante",
        "huile bouillante", "t7erqat", "تحرق", "حرقت",
    )
    if any(p in texte for p in brulure):
        return "brulure"

    avc = (
        "visage deforme", "visage déformé", "visage penche",
        "bouche tordue", "bras faible", "parle mal", "ne peut plus parler",
        "mayel", "ma kayhdrch", "وجهه مائل", "لا يستطيع الكلام",
    )
    if any(p in texte for p in avc):
        return "avc"

    return None


def _appeler_ollama(message):
    corps = {
        "model": MODEL,
        "stream": False,
        "keep_alive": "1h",
        "format": SCHEMA,
        "options": {"temperature": 0},
        "messages": [
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": message},
        ],
    }
    req = urllib.request.Request(
        OLLAMA_URL + "/api/chat",
        data=json.dumps(corps).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=OLLAMA_TIMEOUT) as rep:
        return json.loads(rep.read())["message"]["content"]


def classify(message):
    """Renvoie {"urgence": ..., "langue": ...}. En cas de doute ou d'erreur : "inconnu"."""
    defaut = {"urgence": "inconnu", "langue": "fr"}
    if not message or not message.strip():
        return defaut
    message = message.strip()
    urgence_locale = _heuristique_urgence(message)
    try:
        data = json.loads(_appeler_ollama(message))
        urgence, langue = data["urgence"], data["langue"]
    except Exception as e:
        print("classify erreur :", repr(e), file=sys.stderr)
        if urgence_locale:
            return {"urgence": urgence_locale, "langue": defaut["langue"]}
        return defaut
    if urgence_locale:
        urgence = urgence_locale
    if urgence not in URGENCES or langue not in LANGUES:
        return defaut
    return {"urgence": urgence, "langue": langue}