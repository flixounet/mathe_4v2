import random, time, io, csv
from fractions import Fraction
import numpy as np
import streamlit as st

# =============== Utils ===============

def fmt_frac(q: Fraction) -> str:
    if q.denominator == 1:
        return f"{q.numerator}"
    n, r = divmod(abs(q.numerator), q.denominator)
    sign = "-" if q.numerator < 0 else ""
    if n == 0:
        return f"{sign}{r}/{q.denominator}"
    if r == 0:
        return f"{sign}{n}"
    return f"{sign}{n} {r}/{q.denominator}"

def parse_fraction(s: str) -> Fraction | None:
    if s is None: return None
    s = s.strip()
    if not s: return None
    s = s.replace(",", ".")
    try:
        if " " in s and "/" in s:
            a, b = s.split(" ", 1)
            A = int(a)
            num, den = b.split("/", 1)
            r = Fraction(int(num), int(den))
            return Fraction(A, 1) + (r if A >= 0 else -r)
        if "/" in s:
            num, den = s.split("/", 1)
            return Fraction(int(num), int(den))
        if "." in s:
            return Fraction(str(float(s)))
        return Fraction(int(s), 1)
    except Exception:
        return None

def gcd(a, b): return int(np.gcd(a, b))
def lcm(a, b): return abs(a*b)//gcd(a, b)

def T(de, fr):  # simple i18n
    return de if st.session_state.get("LANG", "Deutsch") == "Deutsch" else fr

def latex_of(q: Fraction) -> str:
    # Compact LaTeX string for Fraction or integer/gemischte
    if q.denominator == 1:
        return f"{q.numerator}"
    return fr"\frac{{{q.numerator}}}{{{q.denominator}}}"

# =============== Page / Sidebar ===============
st.set_page_config(page_title="Rationale Zahlen – Trainer", page_icon="🧮")
if "LANG" not in st.session_state: st.session_state.LANG = "Deutsch"
st.session_state.LANG = st.sidebar.selectbox("Language / Sprache", ["Deutsch", "Français"], index=0)

st.title(T("Rationale Zahlen – Training", "Entraînement : nombres rationnels"))
st.caption(T(
    "8. Klasse / 4e – Brüche, Dezimalzahlen, Gleichungen, Distributivität, Textaufgaben, magisches Quadrat. Enthält Klausurmodus.",
    "Classe de 4e – fractions, décimaux, équations, distributivité, problèmes, carré magique. Inclut un mode examen."
))

# Score persistent
if "score" not in st.session_state:
    st.session_state.score = 0
    st.session_state.total = 0

# =============== Aufgaben-Generatoren ===============
# Jede Funktion liefert: dict(question:str/latex, checker(answer)->(bool,solution_str), display_hint:str)

def gen_conversion_frac_to_dec():
    den = random.choice([2,4,5,8,10,20,25,40,50,80,100,125])
    num = random.randint(-5*den, 5*den)
    q = Fraction(num, den)
    qtext = T("Schreibe als Dezimalzahl:", "Écrire en décimal :")
    def check(ans):
        try:
            val = float(ans.replace(",", ".")) if isinstance(ans,str) else float(ans)
        except Exception:
            return False, f"{float(q):g}"
        return Fraction(str(val)) == q, f"{float(q):g}"
    return {"topic":"Umwandeln F→D","prompt":qtext,"latex":latex_of(q),"checker":check,
            "hint":T("Tipp: Nenner nur 2/5er-Potenzen ⇒ endlich.","Astuce : dénominateur = 2/5 ⇒ décimale finie.")}

def gen_conversion_dec_to_frac():
    a = random.randint(-500,500); k = random.choice([1,10,100,1000])
    val = a/k
    qtext = T("Schreibe als gekürzten Bruch:", "Écrire en fraction réduite :")
    sol = Fraction(str(val))
    def check(ans):
        fr = parse_fraction(ans)
        return (fr == sol), fmt_frac(sol)
    return {"topic":"Umwandeln D→F","prompt":qtext,"latex":f"{val}","checker":check,
            "hint":T("Als Bruch mit 10/100/1000 im Nenner, dann kürzen.",
                     "Mettre au dénominateur 10/100/1000 puis réduire.")}

def gen_neighbor_integers():
    num = random.randint(-25,25) or 7
    den = random.randint(2,12)
    q = Fraction(num, den)
    qtext = T("Zwischen welchen ganzen Zahlen liegt", "Entre quels entiers se trouve")
    def check(ans):
        # expected like "a,b"
        try:
            lo, hi = [int(x.strip()) for x in ans.split(",")]
        except Exception:
            return False, T("Format a,b (z. B. 1,2)", "Format a,b (ex. 1,2)")
        real_lo = int(np.floor(q.numerator/q.denominator))
        real_hi = real_lo + 1
        ok = (lo==real_lo and hi==real_hi)
        return ok, f"{real_lo} < {fmt_frac(q)} < {real_hi}"
    return {"topic":"Nachbar-Ganzzahlen","prompt":qtext,"latex":latex_of(q),"checker":check,
            "hint":T("Gemischte Zahl/Dezimal schätzen.","Écrire en nombre mixte/décimal.")}

def gen_add_sub():
    a = Fraction(random.randint(-9,9), random.randint(2,12))
    b = Fraction(random.randint(-9,9), random.randint(2,12))
    op = random.choice(["+","-"])
    res = a + b if op=="+" else a - b
    def check(ans):
        fr = parse_fraction(ans)
        if fr is None: return False, fmt_frac(res)
        return fr == res, fmt_frac(res)
    return {"topic":"Add/Sub","prompt":T("Rechne:", "Calculer :"),
            "latex":f"{latex_of(a)} {op} {latex_of(b)}","checker":check,
            "hint":T("Auf kgV bringen, Zähler addieren, kürzen.","Mettre au même dénominateur, additionner, réduire.")}

def gen_compare():
    a = Fraction(random.randint(-12,12), random.randint(2,12))
    b = Fraction(random.randint(-12,12), random.randint(2,12))
    while a==b: b += Fraction(1, random.randint(2,12))
    def check(ans):
        s = ans.strip()
        right = "<" if a<b else ">"
        return s==right, right
    return {"topic":"Vergleich <,>","prompt":T("Setze < oder >", "Mettre < ou >"),
            "latex":f"{latex_of(a)} \; ? \; {latex_of(b)}","checker":check,
            "hint":T("Gleichnamig machen oder in Dezimal umrechnen.",
                     "Mettre au même dénominateur ou décimaliser.")}

def gen_reduce_or_expand():
    fr = Fraction(random.randint(2,40), random.randint(2,40))
    fr = Fraction(fr.numerator, fr.denominator)  # auto-reduce
    k = random.choice([2,3,4,5,6,8,10])
    mode = random.choice(["reduce","expand"])
    if mode=="expand":
        shown = Fraction(fr.numerator, fr.denominator//gcd(fr.denominator,k))  # ensure expand meaningful
        shown = Fraction(shown.numerator*k, shown.denominator*k)
        prompt = T("Kürze vollständig:", "Réduire entièrement :")
        sol = fr
    else:
        shown = fr
        prompt = T(f"Erweitere mit {k}:", f"Élargir par {k} :")
        sol = Fraction(fr.numerator*k, fr.denominator*k)
    def check(ans):
        q = parse_fraction(ans)
        return (q==sol), fmt_frac(sol)
    return {"topic":"Kürzen/Erweitern","prompt":prompt,"latex":latex_of(shown),
            "checker":check,"hint":T("Z/N durch gleiche Zahl teilen/multiplizieren.",
                                     "Diviser/multiplier num/den par la même valeur.")}

def gen_um_r_groesser_kleiner():
    base = Fraction(random.randint(-9,9), random.randint(2,12))
    r = Fraction(random.randint(1,9), random.randint(2,12))
    bigger = random.choice([True, False])
    target = base + r if bigger else base - r
    text = T(f"Welcher Bruch ist **um** {fmt_frac(r)} {'größer' if bigger else 'kleiner'} als",
             f"Quel nombre est **de** {fmt_frac(r)} {'plus grand' if bigger else 'plus petit'} que")
    def check(ans):
        q = parse_fraction(ans)
        return (q==target), fmt_frac(target)
    return {"topic":"um r ±","prompt":text,"latex":latex_of(base),
            "checker":check,"hint":T("Plus = addieren, kleiner = subtrahieren.",
                                     "Plus grand = additionner, plus petit = soustraire.")}

def gen_equation_x():
    kind = random.choice(["plus","minus","mal"])
    a = Fraction(random.randint(-9,9), random.randint(2,12))
    b = Fraction(random.randint(-9,9), random.randint(2,12))
    if kind=="plus":
        latex = fr"x + {latex_of(a)} = {latex_of(b)}"; sol = b - a
    elif kind=="minus":
        latex = fr"x - {latex_of(a)} = {latex_of(b)}"; sol = b + a
    else:
        a = Fraction(random.randint(1,9), random.randint(2,12))
        latex = fr"{latex_of(a)} \cdot x = {latex_of(b)}"; sol = b / a
    def check(ans):
        q = parse_fraction(ans)
        return (q==sol), fmt_frac(sol)
    return {"topic":"x-Gleichung","prompt":T("Löse nach x:", "Résoudre pour x :"),
            "latex":latex,"checker":check,
            "hint":T("x isolieren: +/− umkehren, · → ÷.","Isoler x : inverser les opérations.")}

def gen_rounding():
    # Restaurant-like
    price = 95; n = 6
    mode = random.choice(["cent","tenth"])
    val = price/n
    target = round(val, 2 if mode=="cent" else 1)
    prompt = T(f"Runde {price}:{n} auf {'Cent' if mode=='cent' else 'Zehntel'}:",
               f"Arrondir {price}:{n} au {'centime' if mode=='cent' else 'dixième'} :")
    def check(ans):
        try:
            v = float(ans.replace(",", "."))
        except Exception:
            return False, f"{target:.2f}" if mode=="cent" else f"{target:.1f}"
        ok = (abs(v-target) < 1e-9)
        return ok, (f"{target:.2f}" if mode=="cent" else f"{target:.1f}")
    return {"topic":"Runden","prompt":prompt,"latex":"","checker":check,
            "hint":T("3. Dezimalstelle entscheidet.","3e décimale décide.")}

def gen_distributivity_dev():
    k = random.randint(-7,7) or 3
    a = random.randint(-9,9); b = random.randint(-9,9)
    A,B = k*a, k*b
    latex = fr"{k}\,\left({a}x + {b}\right)"
    sol = f"{A}x + {B}"
    def check(ans):
        return (ans.replace(" ","")==sol.replace(" ","")), sol
    return {"topic":"Distributiv (entwickeln)","prompt":T("Entwickle (Ax+B):","Développer (Ax+B) :"),
            "latex":latex,"checker":check,
            "hint":T("k mit beiden Gliedern multiplizieren.","Multiplier k par les deux termes.")}

def gen_distributivity_fact():
    A = random.randint(-12,12) or 6
    B = random.randint(-12,12) or 9
    g = gcd(A,B)
    latex = fr"{A}x + {B}"
    sol = f"{g}({A//g}x + {B//g})"
    def check(ans):
        return (ans.replace(" ","")==sol.replace(" ","")), sol
    return {"topic":"Distributiv (faktorisieren)","prompt":T("Faktorisiere:","Factoriser :"),
            "latex":latex,"checker":check,
            "hint":T("Größten gemeinsamen Teiler ausklammern.","Sortir le PGCD.")}

def gen_reduce_like_terms():
    a2,b2 = random.randint(-5,5), random.randint(-5,5)
    a1,b1 = random.randint(-9,9), random.randint(-9,9)
    c = random.randint(-12,12)
    A2,A1,C = a2+b2, a1+b1, c
    latex = fr"{a2}x^2 + {a1}x + {c} + {b2}x^2 + {b1}x"
    sol = f"{A2}x^2 + {A1}x + {C}"
    def check(ans):
        return (ans.replace(" ","")==sol.replace(" ","")), sol
    return {"topic":"Terme zusammenfassen","prompt":T("Fasse zusammen:","Réduire :"),
            "latex":latex,"checker":check,
            "hint":T("Nur gleichartige Glieder addieren.","Additionner uniquement les termes semblables.")}

def gen_magic_square_1gap():
    # fixe Summe S, 3x3 Standard-Lochaufgabe
    S = Fraction(random.randint(6, 12), 1)
    a = S - 1
    b = Fraction(1, 2)
    c = S - a - b
    grid = [
        [a,b,c],
        [Fraction(0,1), S-c, S-a-(S-c)],
        [S-a-Fraction(0,1), S-b-(S-c), S-c-(S-a-(S-c))]
    ]
    # wähle ein Feld mit Lücke (1 gap)
    blanks = random.sample([(i,j) for i in range(3) for j in range(3)], 1)
    i,j = blanks[0]
    given = [[grid[r][k] if (r,k)!=(i,j) else None for k in range(3)] for r in range(3)]
    latex = " \\quad ".join([
        " | ".join([fmt_frac(given[r][k]) if given[r][k] is not None else "□" for k in range(3)])
        for r in range(3)
    ])
    prompt = T(f"Magisches Quadrat 3×3; Zielsumme S = {fmt_frac(S)}. Fülle □:",
               f"Carré magique 3×3 ; somme S = {fmt_frac(S)}. Compléter □ :")
    sol = grid[i][j]
    def check(ans):
        q = parse_fraction(ans)
        return (q==sol), fmt_frac(sol)
    return {"topic":"Magisches Quadrat","prompt":prompt,"latex":latex,"checker":check,
            "hint":T("Fehlender Wert = S − Summe der anderen zwei.","Valeur manquante = S − somme des deux autres.")}

# Pool aller Typen
POOL = [
    gen_conversion_frac_to_dec,
    gen_conversion_dec_to_frac,
    gen_neighbor_integers,
    gen_add_sub,
    gen_compare,
    gen_reduce_or_expand,
    gen_um_r_groesser_kleiner,
    gen_equation_x,
    gen_rounding,
    gen_distributivity_dev,
    gen_distributivity_fact,
    gen_reduce_like_terms,
    gen_magic_square_1gap,
]

# =============== Tabs ===============
tabs = st.tabs([
    T("Freies Üben", "Entraînement libre"),
    T("Gemischte Serie", "Série mixte"),
    T("Klausurmodus", "Mode examen"),
    T("Punkte", "Score"),
])

# ---------- 1) Freies Üben ----------
with tabs[0]:
    st.subheader(T("Einzelaufgabe auswählen", "Choisir un exercice"))
    choices = {T("Umwandeln F→D","Conversion F→D"):gen_conversion_frac_to_dec,
               T("Umwandeln D→F","Conversion D→F"):gen_conversion_dec_to_frac,
               T("Nachbar-Ganzzahlen","Entiers voisins"):gen_neighbor_integers,
               T("Add/Sub","Addition/Soustraction"):gen_add_sub,
               T("Vergleich <,>","Comparer <,>"):gen_compare,
               T("Kürzen/Erweitern","Réduire/Élargir"):gen_reduce_or_expand,
               T("„um r größer/kleiner“","« plus/moins de r »"):gen_um_r_groesser_kleiner,
               T("Gleichungen x","Équations x"):gen_equation_x,
               T("Runden","Arrondir"):gen_rounding,
               T("Distributivität: Entwickeln","Distributivité : développer"):gen_distributivity_dev,
               T("Distributivität: Faktorisieren","Distributivité : factoriser"):gen_distributivity_fact,
               T("Terme zusammenfassen","Réduire des expressions"):gen_reduce_like_terms,
               T("Magisches Quadrat (1 Lücke)","Carré magique (1 case)"):gen_magic_square_1gap}
    select = st.selectbox(T("Aufgabe", "Exercice"), list(choices.keys()))
    task = choices[select]()
    st.markdown(f"**{task['prompt']}**")
    if task["latex"]:
        st.latex(task["latex"])
    ans = st.text_input(T("Deine Antwort", "Ta réponse"))
    colA, colB = st.columns(2)
    if colA.button(T("Prüfen", "Vérifier"), key="freecheck"):
        ok, sol = task["checker"](ans)
        if ok:
            st.success(T("Richtig!", "Correct !")); st.session_state.score += 1
        else:
            st.error(T(f"Nein. Lösung: {sol}", f"Non. Solution : {sol}"))
            st.info(task["hint"])
        st.session_state.total += 1
    if colB.button(T("Neue Aufgabe", "Nouvel exercice"), key="freenew"):
        st.experimental_rerun()

# ---------- 2) Gemischte Serie ----------
with tabs[1]:
    st.subheader(T("Serientraining (10 zufällige Aufgaben)", "Série d’entraînement (10 exercices aléatoires)"))
    if "series" not in st.session_state:
        st.session_state.series = []
    if st.button(T("Neue Serie erstellen", "Créer une nouvelle série")):
        st.session_state.series = [random.choice(POOL)() for _ in range(10)]
    for i, t in enumerate(st.session_state.series):
        with st.expander(T(f"Aufgabe {i+1}", f"Exercice {i+1}"), expanded=True):
            st.markdown(f"**{t['topic']} – {t['prompt']}**")
            if t["latex"]: st.latex(t["latex"])
            key = f"ser_ans_{i}"
            ans = st.text_input(T("Antwort", "Réponse"), key=key)
            if st.button(T("Prüfen", "Vérifier"), key=f"ser_chk_{i}"):
                ok, sol = t["checker"](ans)
                if ok:
                    st.success(T("Richtig!", "Correct !")); st.session_state.score += 1
                else:
                    st.error(T(f"Nein. Lösung: {sol}", f"Non. Solution : {sol}"))
                    st.info(t["hint"])
                st.session_state.total += 1

# ---------- 3) Klausurmodus ----------
with tabs[2]:
    st.subheader(T("Klausurmodus", "Mode examen"))
    if "exam" not in st.session_state:
        st.session_state.exam = None

    if st.session_state.exam is None:
        n = st.number_input(T("Anzahl Aufgaben", "Nombre d’exercices"), 5, 40, 20, step=1)
        minutes = st.number_input(T("Zeitlimit (Minuten)", "Temps limite (minutes)"), 5, 90, 20, step=5)
        sel_topics = st.multiselect(
            T("Themen (leer = alle)", "Sujets (vide = tous)"),
            [f.__name__.replace("gen_","") for f in POOL]
        )
        if st.button(T("Klausur starten", "Démarrer l’examen")):
            # Build pool
            gens = POOL if not sel_topics else [g for g in POOL if g.__name__.replace("gen_","") in sel_topics]
            questions = [random.choice(gens)() for _ in range(int(n))]
            st.session_state.exam = {
                "start": time.time(),
                "limit": int(minutes)*60,
                "items": [{"task":q, "answer":"", "ok":None, "solution":None} for q in questions],
                "submitted": False
            }
            st.experimental_rerun()
    else:
        exam = st.session_state.exam
        elapsed = int(time.time() - exam["start"])
        left = max(0, exam["limit"] - elapsed)
        mm, ss = divmod(left, 60)
        st.info(T(f"Verbleibende Zeit: {mm:02d}:{ss:02d}", f"Temps restant : {mm:02d}:{ss:02d}"))
        if left==0 and not exam["submitted"]:
            st.warning(T("Zeit abgelaufen – automatische Abgabe.", "Temps écoulé – envoi automatique."))
            exam["submitted"] = True

        for i, item in enumerate(exam["items"]):
            t = item["task"]
            with st.expander(T(f"Aufgabe {i+1}", f"Exercice {i+1}"), expanded=True):
                st.markdown(f"**{t['topic']} – {t['prompt']}**")
                if t["latex"]: st.latex(t["latex"])
                key = f"exam_ans_{i}"
                item["answer"] = st.text_input(T("Antwort", "Réponse"), key=key, value=item["answer"], disabled=exam["submitted"])

        col1, col2, col3 = st.columns(3)
        if col1.button(T("Abgeben", "Valider"), disabled=exam["submitted"]):
            exam["submitted"] = True
        if col2.button(T("Abbrechen", "Annuler")):
            st.session_state.exam = None; st.experimental_rerun()
        if col3.button(T("Neustarten", "Redémarrer")):
            st.session_state.exam = None; st.experimental_rerun()

        if exam["submitted"]:
            correct = 0
            rows = []
            for i, item in enumerate(exam["items"]):
                ok, sol = item["task"]["checker"](item["answer"])
                item["ok"], item["solution"] = ok, sol
                if ok: correct += 1
                # Tabelle/CSV
                rows.append({
                    "Nr": i+1,
                    "Thema": item["task"]["topic"],
                    "Aufgabe": (item["task"]["prompt"] + (" | " + item["task"]["latex"] if item["task"]["latex"] else "")),
                    "Antwort": item["answer"],
                    "Richtig": "ja" if ok else "nein",
                    "Lösung": sol
                })

            st.success(T(f"Ergebnis: {correct} / {len(exam['items'])} richtig",
                         f"Résultat : {correct} / {len(exam['items'])} corrects"))
            st.progress(correct/len(exam["items"]))
            # Detailliertes Feedback
            for i, item in enumerate(exam["items"]):
                with st.expander(T(f"Lösung {i+1}", f"Correction {i+1}"), expanded=False):
                    if item["ok"]:
                        st.markdown(T("✅ **Richtig**", "✅ **Correct**"))
                    else:
                        st.markdown(T("❌ **Falsch**", "❌ **Faux**"))
                        st.write(T(f"Lösung: {item['solution']}", f"Solution : {item['solution']}"))
                        st.info(item["task"]["hint"])

            # Download als CSV
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
            writer.writeheader(); writer.writerows(rows)
            st.download_button(
                label=T("Ergebnis als CSV herunterladen", "Télécharger le résultat (CSV)"),
                data=output.getvalue().encode("utf-8"),
                file_name="klausur_ergebnis.csv",
                mime="text/csv"
            )

# ---------- 4) Score ----------
with tabs[3]:
    st.metric(T("Richtige Antworten (Übungsmodus)", "Réponses correctes (entraînement)"), st.session_state.score)
    st.metric(T("Gesamt (Übungsmodus)", "Total (entraînement)"), st.session_state.total)
    if st.button(T("Punktestand zurücksetzen", "Réinitialiser le score")):
        st.session_state.score = 0
        st.session_state.total = 0
        st.experimental_rerun()

st.sidebar.write("---")
st.sidebar.success(T(
    "Antwortformate: Brüche (`-1 3/4`, `7/4`), ganze Zahlen, Dezimalzahlen (`0,25`). "
    "Bei Nachbar-Ganzzahlen im Format `a,b` (z. B. `1,2`).",
    "Formats : fractions (`-1 3/4`, `7/4`), entiers, décimaux (`0,25`). "
    "Pour entiers voisins : format `a,b` (ex. `1,2`)."
))
