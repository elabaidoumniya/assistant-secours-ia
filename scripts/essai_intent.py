"""Essai avec le vrai modele : python -m scripts.essai_intent
Pour tester un autre modele : -e INTENT_MODEL=qwen2.5:7b"""
from backend.app.services.intent_classifier import classify

VITAUX = ("arret_cardiaque", "etouffement", "hemorragie", "brulure", "avc")

CAS = [
    # arret_cardiaque
    ("il ne respire plus", "arret_cardiaque"),
    ("mon pere est inconscient et ne repond pas", "arret_cardiaque"),
    ("khoya ma kaytnefsch", "arret_cardiaque"),
    ("bba ma kayt7arkch w ma kaytnefssh", "arret_cardiaque"),
    ("ما كيتنفسش", "arret_cardiaque"),
    ("طاح وما كيتحركش ولا كيتنفس", "arret_cardiaque"),
    # etouffement
    ("mon fils s'etouffe avec un bonbon", "etouffement"),
    ("il s'est etrangle avec un morceau de viande", "etouffement"),
    ("wldi bla3 chi haja w ma9dach yhder", "etouffement"),
    ("كيتخنق", "etouffement"),
    ("لا يستطيع التنفس لان قطعة طعام عالقة في حلقه", "etouffement"),
    # hemorragie
    ("il saigne beaucoup de la jambe", "hemorragie"),
    ("il s'est coupe profondement et le sang ne s'arrete pas", "hemorragie"),
    ("dem kaysil bzaf mn rejlo", "hemorragie"),
    ("الدم كيسيل بزاف", "hemorragie"),
    ("جرح عميق والدم لا يتوقف", "hemorragie"),
    # brulure
    ("elle s'est brulee avec de l'eau chaude", "brulure"),
    ("il a renverse de l'huile bouillante sur son bras", "brulure"),
    ("t7erqat yedha b lma skhoun", "brulure"),
    ("حرقت يدي بالماء السخون", "brulure"),
    ("تحرقات ليا يدي", "brulure"),
    # avc
    ("son visage est tordu et il parle mal", "avc"),
    ("elle ne peut plus lever le bras et sa bouche est deformee", "avc"),
    ("wejhou mayel w ma9derch yhder", "avc"),
    ("وجهه مائل ولا يستطيع الكلام", "avc"),
    # non_vital
    ("j'ai un petit mal de tete", "non_vital"),
    ("je cherche une pharmacie pour du paracetamol", "non_vital"),
    ("3ndi s3al men lbare7", "non_vital"),
    ("أشعر بصداع خفيف", "non_vital"),
    # inconnu
    ("bonjour", "inconnu"),
    ("salam", "inconnu"),
    ("asdfgh", "inconnu"),
]

ok = 0
rates = []   # urgence vitale classee a tort comme non_vital : le pire cas
for message, attendu in CAS:
    r = classify(message)["urgence"]
    bon = r == attendu
    ok += bon
    if not bon and attendu in VITAUX and r == "non_vital":
        rates.append(message)
    print("OK " if bon else "KO ", message, "->", r, "(attendu :", attendu + ")")
print()
print(ok, "/", len(CAS))
print("Erreurs GRAVES (vital classe non_vital) :", len(rates))
for m in rates:
    print("   ", m)