import streamlit as st
import requests
import re
import os
from html import escape
from datetime import datetime

# App-Einstellungen
st.set_page_config(
    page_title="LingoLab - Englischlern-App",
    page_icon="📚",
    layout="centered"
)

# ──────────────────────────────────────────────────────────────────────
# Responsive CSS für Tablet / Mobile (inject einmal ganz oben)
# ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* === Basis: flüssige Container, keine festen Breiten === */
.main .block-container {
    max-width: 100% !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
    padding-top: 1rem !important;
}

/* === Tablet (≥ 768px) === */
@media (min-width: 768px) {
    .main .block-container {
        max-width: 720px !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
    }
}

/* === Desktop (≥ 1024px) === */
@media (min-width: 1024px) {
    .main .block-container {
        max-width: 960px !important;
        padding-left: 3rem !important;
        padding-right: 3rem !important;
    }
}

/* === Touch-freundliche Buttons (min 44×44 px nach WCAG) === */
.stButton > button,
.stDownloadButton > button {
    min-height: 44px !important;
    font-size: 1rem !important;
    padding: 0.6rem 1.25rem !important;
    width: auto !important;            /* Breite richtet sich nach dem Inhalt */
}
@media (max-width: 767px) {
    .stButton > button,
    .stDownloadButton > button {
        width: 100% !important;        /* Full-Width auf Mobile (Touch) */
        margin-bottom: 0.5rem !important;
    }
}

/* === Input-Felder größer für Touch === */
.stTextInput > div > div > input,
.stTextArea > div > textarea,
.stNumberInput > div > div > input,
.stSelectbox > div > div > div {
    min-height: 44px !important;
    font-size: 1rem !important;        /* Verhindert iOS Zoom beim Fokus */
}

/* === Spalten-Stack auf Mobile === */
@media (max-width: 767px) {
    /* Streamlit columns werden zu Block-Elementen */
    .stHorizontalBlock {
        flex-direction: column !important;
        gap: 0.75rem !important;
    }
    .stHorizontalBlock > div {
        width: 100% !important;
        min-width: 0 !important;
    }
}

/* === Wort-Kacheln im "Fehler finden" (JS-Klick ohne Rerun) === */
.hunt-grid-js {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(80px, 1fr));
    gap: 0.4rem;
}
@media (max-width: 599px) {
    .hunt-grid-js {
        grid-template-columns: repeat(auto-fill, minmax(70px, 1fr));
        gap: 0.3rem;
    }
}
.hunt-tile {
    position: relative;
    min-height: 48px;
    padding: 0.5rem 0.6rem 0.5rem 1.9rem;
    font-size: 0.95rem;
    font-weight: 600;
    text-align: center;
    border-radius: 10px;
    background: var(--card, #fff);
    color: var(--foreground, #333);
    border: 2px solid var(--border, #ddd);
    box-sizing: border-box;
    display: flex;
    align-items: center;
    justify-content: center;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    cursor: pointer;
    user-select: none;
    -webkit-tap-highlight-color: transparent;
    transition: transform 0.08s, background 0.12s, border-color 0.12s;
}
.hunt-tile:active { transform: scale(0.96); }
.hunt-tile.selected {
    background: #dbeafe;
    border-color: #2563eb;
    color: #1e3a8a;
}
.hunt-tile .tile-num,
.hunt-tile-disabled .tile-num {
    position: absolute;
    top: 2px;
    left: 4px;
    font-size: 0.6rem;
    font-weight: 700;
    color: #888;
    background: rgba(128,128,128,0.12);
    border-radius: 4px;
    padding: 0 3px;
    min-width: 14px;
    text-align: center;
    line-height: 1.3;
}
.hunt-tile-disabled {
    position: relative;
    min-height: 48px;
    padding: 0.5rem 0.6rem 0.5rem 1.9rem;
    font-size: 0.95rem;
    font-weight: 600;
    text-align: center;
    border-radius: 10px;
    background: var(--card, #fff);
    color: var(--foreground, #333);
    opacity: 0.55;
    border: 1px solid var(--border, #ddd);
    box-sizing: border-box;
    display: flex;
    align-items: center;
    justify-content: center;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

/* === Scorecard-Metriken: auf Mobile untereinander === */
@media (max-width: 767px) {
    .stMetric {
        width: 100% !important;
        margin-bottom: 0.75rem !important;
    }
    [data-testid="metric-container"] {
        padding: 1rem !important;
    }
}

/* === Fortschrittsbalken (Scorecards 7-Tage) === */
@media (max-width: 767px) {
    .stProgress > div > div {
        height: 1.2rem !important;   /* dickerer Balken für Touch */
    }
}

/* === Tab-Labels: kürzer auf kleinen Bildschirmen === */
@media (max-width: 599px) {
    [data-baseweb="tab-list"] {
        gap: 0.2rem !important;
    }
    [data-baseweb="tab"] {
        padding: 0.5rem 0.6rem !important;
        font-size: 0.85rem !important;
    }
}

/* === Weniger Whitespace in Containern === */
@media (max-width: 767px) {
    .element-container { margin-bottom: 0.6rem !important; }
    hr { margin: 1rem 0 !important; }
}

/* === File Uploader: kompakter auf Mobile === */
@media (max-width: 767px) {
    [data-testid="stFileUploader"] { padding: 0.5rem !important; }
    [data-testid="stFileUploader"] > div { gap: 0.5rem !important; }
    [data-testid="stFileUploaderDropzone"] { min-height: 80px !important; padding: 1rem !important; }
    [data-testid="stFileUploaderFile"] { font-size: 0.9rem !important; }
}

/* === Quiz-Antwort Input: vollbreit auf Mobile === */
@media (max-width: 767px) {
    .stTextInput > div > div > input {
        width: 100% !important;
    }
}

/* === Selectbox: besser touchbar === */
@media (max-width: 767px) {
    .stSelectbox > div > div > div { min-height: 48px !important; }
}



/* === Verhindere horizontales Scrollen === */
html, body, .stApp { overflow-x: hidden !important; }
</style>
""", unsafe_allow_html=True)

# Backend-URL (wird später angepasst)
# In Docker Umgebung verwenden wir den Service-Namen, sonst localhost.
# Wichtig: 127.0.0.1 statt localhost — auf Windows löst "localhost" gern erst
# über IPv6 (::1) auf; lauscht der Server nur auf IPv4, verpufft jeder
# Verbindungsversuch ~2 Sekunden im DNS-/Dual-Stack-Handshake und alle
# Backend-Aufrufe werden unnötig langsam.
if os.getenv("DOCKER_ENV", "false") == "true":
    BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")
else:
    BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

# URL, die der Browser direkt erreichen kann (für JS-fetch in der Fehlerjagd).
# Im Docker-Container ist "localhost" falsch — der Browser liegt außerhalb.
# Lösung: Backend-URL dynamisch aus dem aktuellen Window-Host ableiten.
if os.getenv("DOCKER_ENV", "false") == "true":
    # Fallback für Python-Code (nicht im Browser); JS leitet es zur Laufzeit ab
    HUNT_BACKEND_URL = os.getenv("HUNT_BACKEND_URL", "")  # leer = dynamisch aus JS
else:
    HUNT_BACKEND_URL = os.getenv("HUNT_BACKEND_URL", "http://127.0.0.1:8000")

# ----------------------------------------------------------------------
# Login-System: Benutzer auswählen oder erstellen
# ----------------------------------------------------------------------

def load_users():
    """Lädt alle Benutzer aus dem Backend."""
    try:
        response = requests.get(f"{BACKEND_URL}/users", timeout=10)
        if response.status_code == 200:
            return response.json().get("users", [])
    except requests.exceptions.RequestException:
        pass
    return []


def login_screen():
    """Rendernt den Login-Screen. Gibt (user_id, user_name) zurück oder None."""
    st.title("📚 LingoLab - Englischlern-App für Schüler der 6. Klasse")
    st.markdown("Willkommen! Bitte wähle deinen Namen oder erstelle ein neues Profil.")
    
    users = load_users()
    
    col1, col2 = st.columns([1.2, 1])
    
    with col1:
        if users:
            names = [u["name"] for u in users]
            selected = st.selectbox(
                "Dein Name",
                names + ["🆕 Neuer Benutzer..."],
                key="login_select"
            )
        else:
            st.write("Noch keine Benutzer vorhanden.")
            selected = "🆕 Neuer Benutzer..."
        
        if st.button("➡️ Anmelden", key="login_btn", type="primary"):
            if selected == "🆕 Neuer Benutzer...":
                new_name = st.session_state.get("login_new_name", "").strip()
                if new_name:
                    try:
                        resp = requests.post(
                            f"{BACKEND_URL}/create-user",
                            json={"name": new_name},
                            timeout=10
                        )
                        if resp.status_code == 200:
                            new_id = resp.json()["user_id"]
                            st.session_state["user_id"] = new_id
                            st.session_state["user_name"] = new_name
                            st.rerun()
                        else:
                            st.error(resp.json().get("detail", "Name existiert bereits."))
                    except requests.exceptions.RequestException as e:
                        st.error(f"Fehler: {str(e)}")
                else:
                    st.warning("Bitte einen Namen eingeben (im rechten Feld).")
            else:
                for u in users:
                    if u["name"] == selected:
                        st.session_state["user_id"] = u["id"]
                        st.session_state["user_name"] = u["name"]
                        st.rerun()
    
    with col2:
        new_name = st.text_input(
            "Neuer Name (für neues Profil):",
            key="login_new_name",
            placeholder="z. B. Anna"
        )

    # "Neuer Name" auf gleiche Höhe wie "Dein Name": beider Labels oben
    # bündig (Abstand = Labelhöhe + Feldhöhe der Selectbox).
    st.components.v1.html(
        """<script>
        (function() {
            function align() {
                try {
                    var d = window.parent.document;
                    // Spalten gestapelt (schmales Fenster)? -> kein Eingriff noetig.
                    var cols = d.querySelectorAll('[data-testid="column"]');
                    if (cols.length === 2 &&
                        Math.abs(cols[0].getBoundingClientRect().top -
                                 cols[1].getBoundingClientRect().top) > 4) {
                        return true;
                    }
                    var sel = d.querySelector('[data-testid="stSelectbox"]');
                    var inp = d.querySelector('input[aria-label^="Neuer Name"]');
                    if (!sel || !inp) return false;
                    var block = inp.closest('[data-testid="element-container"]') ||
                                inp.closest('.stTextInput');
                    if (!block) return false;
                    // Rerender: Restabstand aus breitem Layout zuerst zuruecksetzen.
                    block.style.removeProperty('margin-top');
                    // Beide Labels auf gleicher Hohe: Differenz der Block-Positionen.
                    var selBlock = sel.closest('[data-testid="element-container"]') || sel;
                    var diff = Math.round(selBlock.getBoundingClientRect().top -
                                          block.getBoundingClientRect().top);
                    if (diff !== 0) {
                        block.style.setProperty('margin-top', diff + 'px', 'important');
                    }
                    return true;
                } catch (e) { return false; }
            }
            // Streamlit rendert nach dem Iframe-Start weiter -> mehrfach versuchen.
            if (!align()) {
                var tries = 0;
                var t = setInterval(function() {
                    if (align() || ++tries > 20) clearInterval(t);
                }, 250);
            }
            // Fensterbreite kann sich aendern (Tablet drehen) -> dauerhaft
            // nachjustieren; Streamlit tauscht das DOM bei jedem Rerender.
            var t2 = setInterval(function() { try { align(); } catch (e) {} }, 700);
        })();
        </script>""",
        height=0,
    )

    st.markdown("---")
    st.caption("💡 Jeder Benutzer hat sein eigenes Vokabel- und Punktesystem.")


# Login-Screen anzeigen, falls nicht eingeloggt
if "user_id" not in st.session_state:
    login_screen()
    st.stop()

USER_ID = st.session_state["user_id"]
USER_NAME = st.session_state["user_name"]

# Header mit Login-Info + Logout
col_hdr, col_logout = st.columns([3, 1])
with col_hdr:
    st.markdown(f"### 👋 Hallo, {USER_NAME}!")
    st.caption("📚 LingoLab - Englischlern-App für Schüler der 6. Klasse")
with col_logout:
    st.write("")
    if st.button("🚪 Abmelden", key="logout_btn"):
        del st.session_state["user_id"]
        del st.session_state["user_name"]
        st.rerun()

# Gemeinsame Auswahl der Vokabel-Bereiche (Quiz + Fehler finden)
SCOPE_LABELS = {
    "Diese Woche (letzte 7 Tage)": "week",
    "Letzte 2 Wochen": "two_weeks",
    "Noch nicht abgefragt": "new",
    "Falsche Vokabeln": "wrong",
    "Alle Vokabeln": "all"
}


# ----------------------------------------------------------------------
# Backend-Hilfsfunktionen
# ----------------------------------------------------------------------

# Eine wiederverwendete Session: hält die Backend-Verbindung offen
# (Keep-Alive), statt für jeden Aufruf neu zu verbinden.
_http = requests.Session()


def api_post(path, payload, timeout=45):
    """POST-Aufruf ans Backend. Gibt (status, json_dict) zurück."""
    response = _http.post(f"{BACKEND_URL}{path}", json=payload, timeout=timeout)
    try:
        data = response.json()
    except ValueError:
        data = {"detail": response.text}
    return response.status_code, data


def api_get(path, timeout=10):
    """GET-Aufruf ans Backend. Gibt (status, json_dict) zurück."""
    response = _http.get(f"{BACKEND_URL}{path}", timeout=timeout)
    try:
        data = response.json()
    except ValueError:
        data = {"detail": response.text}
    return response.status_code, data


def normalize_answer(text):
    """
    Vereinheitlicht eine Antwort zum Vergleichen:
    klein, ohne Satzzeichen, ohne Artikel am Anfang.
    """
    text = text.strip().lower()
    text = re.sub(r"[.,!?;:'\"()\-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    for article in ("der", "die", "das", "ein", "eine", "einem", "einer", "einen", "eines"):
        if text.startswith(article + " "):
            text = text[len(article) + 1:].strip()
    return text


def is_correct_answer(answer, question):
    """Vergleicht die eingegebene Antwort mit der richtigen (freundlich: Artikel ok)."""
    a = normalize_answer(answer)
    b = normalize_answer(question.get("answer", ""))
    if not a or not b:
        return False
    return a == b


# ----------------------------------------------------------------------
# Tabs: Satzprüfung | Vokabeltrainer
# ----------------------------------------------------------------------

tab_sentence, tab_vocab, tab_my_vocab, tab_hunt, tab_score = st.tabs(
    ["📝 Satz prüfen", "🔤 Vokabeltrainer", "📋 Meine Vokabeln", "🕵️ Fehler finden", "🏆 Scorecard"]
)

# ======================================================================
# TAB 1: Satz prüfen
# ======================================================================

with tab_sentence:
    # Eingabefeld für den Satz
    sentence = st.text_area("Gib deinen englischen Satz ein:", height=100)

    if st.button("Satz prüfen"):
        if sentence.strip():
            with st.spinner("Satz wird überprüft..."):
                try:
                    status, result = api_post(
                        "/check-sentence",
                        {"sentence": sentence, "user_id": USER_ID}
                    )

                    if status == 200:
                        st.success("Satz erfolgreich überprüft!")

                        st.subheader("Originaler Satz")
                        st.write(result["original_sentence"])

                        st.subheader("Korrektur")
                        st.write(result["correction"])

                        st.subheader("Erklärung")
                        st.markdown(result["explanation"])

                        st.subheader("Übung")
                        st.markdown(result["exercise"])

                        st.info("Satz wurde in der Datenbank gespeichert.")
                    else:
                        st.error(
                            f"Fehler bei der Überprüfung: {status} - {result.get('detail', result)}"
                        )

                except requests.exceptions.RequestException as e:
                    st.error(f"Fehler beim Verbinden mit dem Backend: {str(e)}")
        else:
            st.warning("Bitte gib einen Satz ein.")

    # Fortschrittsanzeige
    st.markdown("---")
    st.subheader("Dein Fortschritt")

    try:
        status, progress_data = api_get(f"/user-progress/{USER_ID}")

        if status == 200:
            if progress_data["stats"]:
                st.write("Tägliche Statistiken:")
                for stat in progress_data["stats"]:
                    date_str = datetime.strptime(stat["date"], "%Y-%m-%d").strftime("%d.%m.%Y")
                    st.write(
                        f"**{date_str}:** {stat['correct_sentences']} korrekt, "
                        f"{stat['incorrect_sentences']} falsch"
                    )
            else:
                st.write("Noch keine Daten vorhanden.")
        else:
            st.warning("Fehler beim Abrufen der Fortschrittsdaten.")

    except requests.exceptions.RequestException as e:
        st.warning(f"Fehler beim Abrufen des Fortschritts: {str(e)}")


# ======================================================================
# TAB 2: Vokabeltrainer
# ======================================================================

with tab_vocab:
    st.subheader("🔤 Vokabeltrainer")

    # ------------------------------------------------------------------
    # 1. Vokabeln eintragen
    # ------------------------------------------------------------------
    st.markdown("**Neue Vokabel eintragen:**")
    col1, col2, col3 = st.columns([1, 1, 0.4])
    with col1:
        vocab_english = st.text_input("Englisches Wort", placeholder="z. B. apple", key="vocab_eng")
    with col2:
        vocab_german = st.text_input("Deutsche Übersetzung", placeholder="z. B. Apfel", key="vocab_ger")
    with col3:
        st.write("")  # Abstand zum Button
        add_clicked = st.button("➕ Speichern", key="vocab_add")

    if add_clicked:
        if vocab_english.strip() and vocab_german.strip():
            try:
                status, result = api_post(
                    "/vocabulary",
                    {
                        "user_id": USER_ID,
                        "english_word": vocab_english.strip(),
                        "german_translation": vocab_german.strip()
                    }
                )
                if status == 200:
                    st.success(f'✅ "{result["english_word"]}" wurde gespeichert!')
                else:
                    st.warning(result.get("detail", "Speichern nicht möglich."))
            except requests.exceptions.RequestException as e:
                st.error(f"Fehler beim Speichern: {str(e)}")
        else:
            st.warning("Bitte trage sowohl ein englisches Wort als auch eine deutsche Übersetzung ein.")

    # ------------------------------------------------------------------
    # CSV-Import
    # ------------------------------------------------------------------
    st.markdown("---")
    st.subheader("📥 CSV-Import")
    st.caption("Datei mit Spalten: `english_word,german_translation` (Header optional)")
    up = st.file_uploader("CSV-Datei auswählen", type=["csv"], key="vocab_csv")
    c_imp1, c_imp2 = st.columns([1, 1])
    with c_imp1:
        clear_first = st.checkbox("Vorher alle Vokabeln dieses Bereichs löschen", key="vocab_clear")
    with c_imp2:
        if st.button("Import starten", disabled=up is None, key="vocab_import"):
            if up is not None:
                try:
                    import csv, io
                    content = up.getvalue().decode("utf-8-sig")
                    reader = csv.reader(io.StringIO(content))
                    header = next(reader, None)
                    if header and header[0].lower() in ("english", "english_word", "wort", "en"):
                        pass
                    else:
                        reader = csv.reader(io.StringIO(content))

                    # Vorher löschen, falls gewünscht
                    if clear_first:
                        try:
                            requests.delete(f"{BACKEND_URL}/vocabulary/user/{USER_ID}", timeout=10)
                        except Exception:
                            pass

                    added = 0
                    skipped = 0
                    for row in reader:
                        if len(row) < 2:
                            continue
                        en = row[0].strip()
                        de = row[1].strip()
                        if not en or not de:
                            continue
                        status, res = api_post("/vocabulary", {"user_id": USER_ID, "english_word": en, "german_translation": de})
                        if status == 200:
                            added += 1
                        elif status == 409:
                            skipped += 1
                    st.success(f"Fertig: {added} hinzugefügt, {skipped} übersprungen (Duplikate).")
                    st.rerun()
                except Exception as e:
                    st.error(f"Import-Fehler: {e}")

    # ------------------------------------------------------------------
    # 3. Quiz
    # ------------------------------------------------------------------
    st.markdown("---")
    st.subheader("🎯 Quiz")

    mode_labels = {
        "Gemischt (beides)": "mixed",
        "Englisch → Deutsch": "en_de",
        "Deutsch → Englisch": "de_en",
        "Lücken im Satz (Beispielsatz)": "sentence"
    }
    quiz_scope_labels = SCOPE_LABELS

    qc1, qc2, qc3 = st.columns([1.4, 1.4, 0.8])
    with qc1:
        quiz_mode_label = st.selectbox("Quiz-Modus", list(mode_labels.keys()), key="quiz_mode")
    with qc2:
        quiz_scope_label = st.selectbox("Vokabel-Bereich", list(quiz_scope_labels.keys()), key="quiz_scope")
    with qc3:
        quiz_count = st.number_input("Anzahl Fragen", min_value=1, max_value=20, value=5, key="quiz_count")

    if st.button("🚀 Quiz starten", key="quiz_start"):
        with st.spinner("Quiz wird vorbereitet... (Beispielsätze werden ggf. per KI erstellt)"):
            try:
                status, quiz_data = api_post(
                    "/vocabulary/quiz",
                    {
                        "user_id": USER_ID,
                        "scope": quiz_scope_labels[quiz_scope_label],
                        "mode": mode_labels[quiz_mode_label],
                        "count": int(quiz_count)
                    },
                    timeout=60
                )
                if status == 200:
                    st.session_state["quiz"] = {
                        "questions": quiz_data["questions"],
                        "index": 0,
                        "score": 0,
                        "answered": False,
                        "last_correct": None
                    }
                    st.rerun()
                else:
                    st.warning(quiz_data.get("detail", "Quiz konnte nicht gestartet werden."))
            except requests.exceptions.RequestException as e:
                st.error(f"Fehler beim Starten des Quiz: {str(e)}")

    # ------------------------------------------------------------------
    # Quiz-Verlauf
    # ------------------------------------------------------------------
    quiz = st.session_state.get("quiz")
    if quiz:
        questions = quiz["questions"]
        n = len(questions)

        if quiz["index"] < n and not quiz["answered"]:
            q = questions[quiz["index"]]
            st.markdown("---")
            st.write(f"**Frage {quiz['index'] + 1} von {n}**")
            st.markdown(f"### {q['prompt']}")
            st.caption(q.get("hint", ""))

            answer = st.text_input("Deine Antwort:", key=f"quiz_ans_{quiz['index']}_{q['vocab_id']}")
            if st.button("✅ Prüfen", key="quiz_check", disabled=not answer.strip()):
                correct = is_correct_answer(answer, q)
                try:
                    api_post(
                        "/vocabulary/quiz/answer",
                        {
                            "user_id": USER_ID,
                            "vocab_id": q["vocab_id"],
                            "correct": correct
                        }
                    )
                except requests.exceptions.RequestException:
                    st.caption("(Ergebnis konnte nicht gespeichert werden – deine Antwort zählt trotzdem!)")
                quiz["score"] += 1 if correct else 0
                quiz["answered"] = True
                quiz["last_correct"] = correct
                st.session_state["quiz"] = quiz

        if quiz.get("answered") and quiz["index"] < n:
            q = questions[quiz["index"]]
            if quiz["last_correct"]:
                st.success("🎉 Richtig! Super gemacht!")
            else:
                correct_answer = q.get("answer", "")
                st.error(f"Fast! Die richtige Antwort war: **{correct_answer}**")

            if quiz["index"] + 1 < n:
                if st.button("Weiter ➡️", key="quiz_next"):
                    quiz["index"] += 1
                    quiz["answered"] = False
                    quiz["last_correct"] = None
                    st.session_state["quiz"] = quiz
                    st.rerun()
            else:
                st.markdown("---")
                st.subheader(f"🏁 Quiz fertig! Dein Ergebnis: {quiz['score']} / {n}")
                if quiz["score"] == n:
                    st.success("Perfekt! Du hast alles richtig gemacht! 🌟")
                elif quiz["score"] >= n / 2:
                    st.success("Gut gemacht! Ein bisschen mehr Üben und du schaffst es perfekt!")
                else:
                    st.info("Kein Problem – übe die Vokabeln noch ein paar Mal. Das nächste Quiz wird besser!")
                if st.button("🔄 Neues Quiz starten", key="quiz_again"):
                    del st.session_state["quiz"]
                    st.rerun()


# ======================================================================
# TAB: Meine Vokabeln
# ======================================================================

with tab_my_vocab:
    st.subheader("📋 Meine Vokabeln")

    # Filter-Zeile: Bereich und Suche
    f1, f2 = st.columns([1, 1])
    with f1:
        scope_labels = SCOPE_LABELS
        list_scope_label = st.selectbox("Bereich", list(scope_labels.keys()), key="list_scope_my")
        list_scope = scope_labels[list_scope_label]
    with f2:
        search_query = st.text_input("Suche (Englisch/Deutsch)", key="vocab_search_my", placeholder="Wort suchen...").strip().lower()

    try:
        status, vocab_data = api_get(f"/vocabulary?user_id={USER_ID}&scope={list_scope}")
        words = vocab_data.get("words", [])
    except requests.exceptions.RequestException as e:
        st.warning(f"Vokabeln konnten nicht geladen werden: {str(e)}")
        words = []

    # Suche anwenden
    if search_query:
        words = [w for w in words if search_query in w["english_word"].lower() or search_query in w["german_translation"].lower()]

    if words:
        st.write(f"{len(words)} Vokabeln gefunden:")
        
        # Scrollbarer Bereich: wir nutzen einen Anchor + JavaScript, der den Container
        # direkt nach dem Anchor findet und scrollbar macht (funktioniert auf allen Streamlit-Versionen)
        st.markdown("""
        <div id="vocab-scroll-anchor-my"></div>
        <script>
        // Wir warten kurz, bis Streamlit die Elemente gerendert hat
        setTimeout(function() {
            const anchor = window.parent.document.getElementById('vocab-scroll-anchor-my');
            if (!anchor) return;
            // Der nächste Sibling des Parents ist der eigentliche Content-Container
            let container = anchor.parentElement.nextElementSibling;
            if (container) {
                container.style.maxHeight = '400px';
                container.style.overflowY = 'auto';
                container.style.border = '1px solid var(--border)';
                container.style.borderRadius = '8px';
                container.style.padding = '15px';
                container.style.background = 'var(--card)';
                container.style.marginBottom = '20px';
            }
        }, 0);
        </script>
        """, unsafe_allow_html=True)
        
        with st.container():
            for w in words:
                created = ""
                try:
                    created = datetime.strptime(w["created_at"][:10], "%Y-%m-%d").strftime("%d.%m.")
                except (ValueError, KeyError):
                    pass
                c1, c2, c3 = st.columns([2.2, 2.6, 1.0])
                with c1:
                    st.write(f"**{w['english_word']}**")
                with c2:
                    st.write(f"{w['german_translation']} ({created})")
                    st.caption(f"✅ {w['correct_count']} · ❌ {w['incorrect_count']}")
                with c3:
                    if st.button("🗑️", key=f"del_my_{w['id']}", help=f'"{w["english_word"]}" löschen'):
                        try:
                            del_response = requests.delete(
                                f"{BACKEND_URL}/vocabulary/{w['id']}", timeout=10
                            )
                            if del_response.status_code == 200:
                                st.success(f'"{w["english_word"]}" gelöscht.')
                                st.rerun()
                            else:
                                st.warning("Löschen nicht möglich.")
                        except requests.exceptions.RequestException as e:
                            st.error(f"Fehler beim Löschen: {str(e)}")
    else:
        st.info("In diesem Bereich sind noch keine Vokabeln gespeichert.")


# ======================================================================
# TAB 3: Fehler finden (Mistake Hunt) — Anzeigehilfen (müssen vorher!)
# ======================================================================

def hunt_interactive(hunt, user_id):
    """
    Rendert die gesamte Fehlerjagd als HTML+JS-Widget.
    Alle Interaktionen (Wortklick, Prüfen, Ergebnis, Navigation) laufen im
    Browser — kein Streamlit-Rerun pro Klick. Der Server wird nur bei
    'Prüfen' per fetch angesprochen (direkter API-Call).
    """
    import json

    # Streamlit-Theme (Light/Dark) auslesen und an das iframe weitergeben:
    # ein srcdoc-iframe erbt keine CSS-Variablen des Parent-Dokuments.
    try:
        from streamlit import config as _stcfg
        _theme = {
            "bg": _stcfg.get_option("theme.backgroundColor") or "#ffffff",
            "card": _stcfg.get_option("theme.secondaryBackgroundColor") or "#f0f2f6",
            "text": _stcfg.get_option("theme.textColor") or "#31333F",
        }
    except Exception:
        _theme = {"bg": "#ffffff", "card": "#f0f2f6", "text": "#31333F"}

    sentences = [
        {
            "vocab_id": s["vocab_id"],
            "broken": s["broken"],
            "correct": s["correct"],
            "errors": s["errors"],
            "word": s["word"],
            "translation": s["translation"],
        }
        for s in hunt["sentences"]
    ]

    config = {
        "user_id": user_id,
        "backend": HUNT_BACKEND_URL,  # leer in Docker → JS leitet es dynamisch ab
        "sentences": sentences,
        "start_index": hunt["index"],
        "start_score": hunt.get("total_score", 0),
    }
    config_json = json.dumps(config, ensure_ascii=False)

    # WICHTIG: st.markdown() entfernt <script>-Tags (DOMPurify-Sanitizing).
    # Deshalb wird das Widget über st.components.v1.html() in ein iframe
    # gerendert, wo JavaScript tatsächlich ausgeführt wird.
    # Das iframe hat ein eigenes Dokument → das benötigte CSS muss hier
    # eingebettet werden (Klassen aus app.py greifen dort nicht).
    widget_css = """
    <style>
    :root { color-scheme: light dark; }
    body { margin: 0; font-family: "Source Sans Pro", sans-serif; background: transparent; }
    /* Streamlit-Theme-Variablen erben (iframe-Dokument bekommt sie vom Parent) */
    #hunt-app {
        --bg: var(--card, #ffffff);
        --text: var(--text-color, var(--foreground, #1f2937));
        --muted: var(--secondary-color, #6b7280);
        --border: var(--border-color, #e0e0e0);
    }
    @media (prefers-color-scheme: dark) {
        /* Fallback, falls Streamlit-Variablen fehlen */
        #hunt-app:not(.st-themed) {
            --bg: #262c3a; --text: #e6e6e6; --muted: #9ba3b4; --border: #3d4554;
        }
    }
    /* Streamlit-Darkmode (Klasse .dark am Root, vom Parent erkannt) */
    html.dark {
        --background-color: #0e1117;
        --card: #262c3a;
        --text-color: #e6e6e6;
        --secondary-color: #9ba3b4;
        --border-color: #3d4554;
    }
    /* Streamlit-Theme-Variablen werden NICHT ins iframe durchgereicht —
       der Parent liest sie aus und setzt sie als Inline-Variablen am Root. */
    .hunt-grid-js { display: grid; grid-template-columns: repeat(auto-fill, minmax(80px, 1fr)); gap: 0.4rem; }
    @media (max-width: 599px) {
        .hunt-grid-js { grid-template-columns: repeat(auto-fill, minmax(70px, 1fr)); gap: 0.3rem; }
    }
    .hunt-tile {
        min-height: 48px; padding: 0.5rem 0.75rem;
        font-size: 0.95rem; font-weight: 600; text-align: center; border-radius: 10px;
        background: var(--bg); color: var(--text); border: 2px solid var(--border); box-sizing: border-box;
        display: flex; align-items: center; justify-content: center; white-space: nowrap;
        overflow: hidden; text-overflow: ellipsis; cursor: pointer; user-select: none;
        -webkit-tap-highlight-color: transparent;
        transition: transform 0.08s, background 0.12s, border-color 0.12s;
    }
    .hunt-tile:hover { border-color: #2563eb; }
    .hunt-tile:active { transform: scale(0.96); }
    .hunt-tile.selected { background: #dbeafe; border-color: #2563eb; color: #1e3a8a; }
    </style>
    """

    # Theme-Inline-Variablen direkt ins iframe-Dokument schreiben: das Script
    # im iframe übernimmt die tatsächlichen Parent-Farben (Light/Dark-Switch),
    # diese Werte dienen als Fallback.
    theme_vars = ("<style>:root{"
                  "--background-color:" + _theme["bg"] + ";"
                  "--card:" + _theme["card"] + ";"
                  "--text-color:" + _theme["text"] + ";"
                  "--secondary-color:rgba(128,128,128,0.6);"
                  "--border-color:rgba(128,128,128,0.35);}</style>")

    widget_html = (
        widget_css
        + """<div id="hunt-app" class="st-themed">
    <div id="hunt-progress" style="font-weight:600;margin-bottom:0.5rem;color:var(--text, #1f2937);"></div>
    <div id="hunt-hint" style="color:var(--muted, #6b7280);font-size:0.9rem;margin-bottom:1rem;"></div>
    <div id="hunt-grid-container"></div>
    <div id="hunt-sel-info" style="margin-top:0.5rem;color:var(--muted, #6b7280);font-size:0.9rem;"></div>
    <div id="hunt-actions" style="margin-top:1rem;display:flex;gap:0.5rem;flex-wrap:wrap;"></div>
    <div id="hunt-result" style="margin-top:1rem;"></div>
</div>
<script id="hunt-config" type="application/json">"""
        + config_json
        + """</script>
<script>
(function() {
    var script = document.getElementById('hunt-config');
    if (!script) return;
    var CFG = JSON.parse(script.textContent);
    var BACKEND = CFG.backend;
    if (!BACKEND) {
        try {
            var host = window.parent && window.parent.document && window.parent.document.location.hostname;
            if (!host || host === '') host = window.location.hostname;
            // Standardfall: Backend auf demselben Rechner, aber NICHT blind
            // denselben Port wie Streamlit übernehmen — dort käme sonst die
            // Streamlit-HTML-Seite statt JSON zurück.
            BACKEND = 'http://' + host + ':8000';
        } catch (e) {
            BACKEND = 'http://' + (window.location.hostname || 'localhost') + ':8000';
        }
    }
    var USER_ID = CFG.user_id;
    var SENTENCES = CFG.sentences;
    var n = SENTENCES.length;
    var idx = CFG.start_index;
    var selected = new Set();
    var totalScore = CFG.start_score;
    var checked = false;

    function esc(s) {
        var d = document.createElement('div');
        d.textContent = s;
        return d.innerHTML;
    }

    function render() {
        var s = SENTENCES[idx];
        document.getElementById('hunt-progress').textContent =
            'Satz ' + (idx + 1) + ' von ' + n + ' — finde die zwei Fehler!';
        document.getElementById('hunt-hint').textContent =
            'Das Wort ist "' + s.word + '" (Deutsch: ' + s.translation +
            ') · 📗 Grammatik = 3 Punkte · ✏️ Rechtschreibung = 1 Punkt';

        var tokens = s.broken.split(' ');
        var gridHtml = '<div class="hunt-grid-js">';
        for (var i = 0; i < tokens.length; i++) {
            gridHtml += '<div class="hunt-tile" data-idx="' + i + '">' +
                esc(tokens[i]) + '</div>';
        }
        gridHtml += '</div>';
        document.getElementById('hunt-grid-container').innerHTML = gridHtml;
        document.getElementById('hunt-result').innerHTML = '';
        document.getElementById('hunt-actions').innerHTML =
            '<button id="hunt-check-btn" style="min-height:48px;padding:0.5rem 1.5rem;' +
            'font-size:1rem;font-weight:600;border-radius:10px;border:2px solid #2563eb;' +
            'background:#2563eb;color:white;cursor:pointer;">✅ Prüfen</button>';
        document.getElementById('hunt-check-btn').onclick = doCheck;

        checked = false;
        selected = new Set();
        updateSelInfo();

        var tiles = document.querySelectorAll('#hunt-grid-container .hunt-tile');
        for (var t = 0; t < tiles.length; t++) {
            tiles[t].onclick = (function(idx) {
                return function() {
                    if (selected.has(idx)) {
                        selected.delete(idx);
                        this.classList.remove('selected');
                    } else {
                        selected.add(idx);
                        this.classList.add('selected');
                    }
                    updateSelInfo();
                };
            })(t);
        }
    }

    function updateSelInfo() {
        var info = document.getElementById('hunt-sel-info');
        var nums = Array.from(selected).sort(function(a, b) { return a - b; });
        if (nums.length > 0) {
            info.textContent = 'Markiert: ' + nums.map(function(x) { return x + 1; }).join(', ');
            info.style.color = '#2563eb';
        } else {
            info.textContent = 'Tippe auf Wörter, die du für falsch hältst';
            info.style.color = '#888';
        }
    }

    function doCheck() {
        if (checked) return;
        if (selected.size === 0) {
            document.getElementById('hunt-sel-info').textContent = '⚠️ Bitte zuerst Wörter markieren!';
            document.getElementById('hunt-sel-info').style.color = '#dc2626';
            return;
        }
        checked = true;
        var btn = document.getElementById('hunt-check-btn');
        btn.disabled = true;
        btn.style.opacity = '0.6';
        btn.textContent = 'Wird geprüft...';

        var s = SENTENCES[idx];
        fetch(BACKEND + '/mistake-hunt/check', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                user_id: USER_ID,
                vocab_id: s.vocab_id,
                broken: s.broken,
                correct: s.correct,
                errors: s.errors,
                clicked: Array.from(selected).sort(function(a, b) { return a - b; })
            })
        }).then(function(r) {
            var ct = (r.headers.get('content-type') || '').toLowerCase();
            if (!r.ok || ct.indexOf('json') === -1) {
                throw new Error('Backend antwortet nicht (HTTP ' + r.status +
                    ' unter ' + BACKEND + '/mistake-hunt/check). Laeuft der Backend-Container auf Port 8000?');
            }
            return r.json();
          })
          .then(function(result) {
              totalScore += (result.score || 0);
              renderResult(result);
              var actions = document.getElementById('hunt-actions');
              if (idx < n - 1) {
                  actions.innerHTML =
                      '<button id="hunt-next-btn" style="min-height:48px;padding:0.5rem 1.5rem;' +
                      'font-size:1rem;font-weight:600;border-radius:10px;border:2px solid #16a34a;' +
                      'background:#16a34a;color:white;cursor:pointer;">➡️ Nächster Satz</button>';
                  document.getElementById('hunt-next-btn').onclick = function() {
                      idx++; render();
                  };
              } else {
                  showFinal();
              }
          })
          .catch(function(e) {
              checked = false;
              btn.disabled = false;
              btn.style.opacity = '1';
              btn.textContent = '✅ Prüfen';
              document.getElementById('hunt-sel-info').textContent = 'Fehler: ' + e.message;
              document.getElementById('hunt-sel-info').style.color = '#dc2626';
          });
    }

    function renderResult(result) {
        var s = SENTENCES[idx];
        var tokens = s.broken.split(' ');
        var perIndex = result.per_index || {};
        var html = '<div class="hunt-grid-js" style="gap:0.3rem;">';
        for (var i = 0; i < tokens.length; i++) {
            var info = perIndex[String(i)];
            var t = esc(tokens[i]);
            if (!info) {
                html += '<div style="background:var(--bg, #ffffff);border:1px solid var(--border, #dddddd);' +
                    'color:var(--text, #333);border-radius:8px;padding:3px 8px;text-align:center;">' + t + '</div>';
            } else if (info.status === 'found') {
                var emoji = info.type === 'grammar' ? '📗' : '✏️';
                html += '<div style="background:#d1fae5;color:#065f46;border:1px solid #065f46;' +
                    'border-radius:8px;padding:3px 8px;font-weight:600;text-align:center;">' +
                    t + ' ' + emoji + ' → ' + esc(info.correct || '') + '</div>';
            } else if (info.status === 'missed') {
                html += '<div style="background:#fee2e2;color:#991b1b;border:1px solid #991b1b;' +
                    'border-radius:8px;padding:3px 8px;font-weight:600;text-align:center;">' +
                    t + ' ❌ → ' + esc(info.correct || '') + '</div>';
            } else {
                html += '<div style="background:#fef9c3;color:#854d0e;border:1px solid #854d0e;' +
                    'border-radius:8px;padding:3px 8px;text-align:center;">' + t + ' 😅</div>';
            }
        }
        html += '</div>';

        var found = result.found || 0;
        var sc = result.score || 0;
        if (found === 2) {
            html += '<div style="color:#065f46;font-weight:600;margin-top:0.5rem;">' +
                '🎉 Du hast beide Fehler gefunden! +' + sc + ' Punkte</div>';
        } else if (found === 1) {
            html += '<div style="color:#854d0e;font-weight:600;margin-top:0.5rem;">' +
                'Fast! 1 von 2 Fehlern gefunden. +' + sc + ' Punkte</div>';
        } else {
            html += '<div style="color:#991b1b;font-weight:600;margin-top:0.5rem;">' +
                '😅 Keine Fehler gefunden. +0 Punkte</div>';
        }
        document.getElementById('hunt-result').innerHTML = html;
    }

    function showFinal() {
        document.getElementById('hunt-actions').innerHTML = '';
        var finalDiv = document.createElement('div');
        finalDiv.style.cssText = 'text-align:center;padding:1rem;background:var(--bg, #ffffff);' +
            'color:var(--text, #333);border-radius:12px;margin-top:0.5rem;';
        finalDiv.innerHTML =
            '<div style="font-size:1.5rem;font-weight:700;margin-bottom:0.5rem;">🏆 Fehlerjagd beendet!</div>' +
            '<div style="font-size:1.2rem;">Gesamt: ' + totalScore + ' Punkte</div>' +
            '<div style="margin-top:0.5rem;color:var(--muted, #888);">' +
            'Drücke unten "Neue Fehlerjagd starten" für eine neue Runde.</div>';
        document.getElementById('hunt-result').appendChild(finalDiv);
    }

    render();
})();
</script>"""
    )

    # Theme-Durchreichung: Streamlit-Theme-Variablen als Inline-Stil auf das
    # iframe-Dokument setzen (srcdoc-iframes erben keine Parent-Variablen).
    theme_inject = """
<script>
(function() {
    // Streamlit (1.29) setzt Light/Dark nicht als CSS-Variablen, sondern direkt
    // als computed backgroundColor/Farbe auf .stApp bzw. den Textcontainern.
    // Diese Werte lesen wir aus dem Parent und setzen sie im iframe als
    // CSS-Variablen (--card, --text-color), die das Widget-CSS verwendet.
    function lum(c) {
        var m = c.match(/\\d+/g);
        if (!m || m.length < 3) return null;
        return 0.299*m[0] + 0.587*m[1] + 0.114*m[2];
    }
    function apply() {
        try {
            var pd = window.parent.document;
            // Hintergrund: hellster Container von .stApp (Streamlit legt die
            // Theme-Farbe je nach Version auf body, .stApp oder Content-Boxen)
            var stApp = pd.querySelector('.stApp') || pd.body;
            var cands = [pd.body, stApp];
            cands.push.apply(cands, stApp.querySelectorAll('[data-testid="stMain"], section.main, .main, [data-testid="stVerticalBlock"]'));
            var best = null, bestLum = -1, bgm = null;
            for (var i = 0; i < cands.length; i++) {
                var cs = getComputedStyle(cands[i]).backgroundColor;
                var L = lum(cs);
                if (L === null) continue;
                // transparentes rgb(0,0,0,0) überspringen
                var mm = cs.match(/\\d+/g);
                if (!mm || mm.length >= 4 && mm[3] === '0') continue;
                if (L > bestLum) { bestLum = L; best = cs; bgm = mm; }
            }
            if (!best) return;
            // Textfarbe: ein sichtbarer Textcontainer im Parent
            var fg = "";
            var tel = pd.querySelectorAll('[data-testid="stMarkdownContainer"] p, .stMarkdown p, [data-testid="stCaptionContainer"], label');
            for (var j = 0; j < tel.length; j++) {
                var c = getComputedStyle(tel[j]).color;
                if (lum(c) !== null) { fg = c; break; }
            }
            var root = document.documentElement.style;
            if (bestLum < 128) {
                // dunkles Theme: Kacheln etwas heller als der Hintergrund
                root.setProperty('--card', 'rgb(' + Math.min(255, +bgm[0]+20) + ',' + Math.min(255, +bgm[1]+23) + ',' + Math.min(255, +bgm[2]+33) + ')');
                root.setProperty('--text-color', fg || '#e6e6e6');
                root.setProperty('--secondary-color', 'rgba(160,170,190,0.85)');
                root.setProperty('--border-color', 'rgba(120,130,150,0.45)');
            } else {
                root.setProperty('--card', best);
                root.setProperty('--text-color', fg || '#31333F');
                root.setProperty('--secondary-color', 'rgba(128,128,128,0.6)');
                root.setProperty('--border-color', 'rgba(128,128,128,0.35)');
            }
        } catch (e) {}
    }
    apply();
    setTimeout(apply, 300);
    try {
        new MutationObserver(apply).observe(window.parent.document.body,
            {attributes: true, attributeFilter: ['class', 'style']});
    } catch (e) {}
})();
</script>
"""

    # Höhe des iframes grob abschätzen (Satz-Kacheln + Buttons + Ergebnis)
    st.components.v1.html(theme_vars + theme_inject + widget_html, height=520, scrolling=True)


# ======================================================================
# TAB 3: Fehler finden (Mistake Hunt)
# ======================================================================

with tab_hunt:
    st.subheader("🕵️ Fehler finden")
    st.markdown(
        """
Jeder Satz enthält **genau zwei Fehler**:
- 📗 Einen **Grammatikfehler** → **3 Punkte**
- ✏️ Einen **Rechtschreibfehler** → **1 Punkt**

Tippe auf die Wörter, die du für falsch hältst, und drücke dann auf **Prüfen**!
"""
    )

    hc1, hc2, hc3, hc4 = st.columns([1.4, 1.2, 0.8, 1.6])
    with hc1:
        hunt_scope_label = st.selectbox(
            "Vokabel-Bereich", list(SCOPE_LABELS.keys()), key="hunt_scope"
        )
    with hc2:
        hunt_count = st.number_input(
            "Anzahl Sätze", min_value=1, max_value=5, value=3, key="hunt_count"
        )
    with hc3:
        st.write("")
        hunt_start_clicked = st.button(
            "🔍 Fehlerjagd starten", key="hunt_start"
        )
    with hc4:
        # Zeigt, wie viele Woerter der gewaehlte Bereich ueberhaupt liefert —
        # damit klar ist, woraus die Saetze gebaut werden.
        try:
            _st, _res = api_get(
                f"/vocabulary?user_id={st.session_state['user']['id']}"
                f"&scope={SCOPE_LABELS[hunt_scope_label]}"
            )
            if _st == 200:
                st.caption(
                    f"📚 Bereich {hunt_scope_label}: {_res.get('count', 0)} Vokabeln"
                    " — die Sätze nutzen genau diese Wörter."
                )
        except Exception:
            pass

    if hunt_start_clicked:
        with st.spinner("Fehlerjagd wird vorbereitet... (Sätze werden ggf. per KI erstellt)"):
            try:
                status, data = api_post(
                    "/mistake-hunt",
                    {
                        "user_id": USER_ID,
                        "scope": SCOPE_LABELS[hunt_scope_label],
                        "count": int(hunt_count)
                    },
                    timeout=60
                )
                if status == 200:
                    st.session_state["hunt"] = {
                        "sentences": data["sentences"],
                        "index": 0,
                        "selected": [],  # List für Streamlit-Kompatibilität; wird im JS als Set verwendet
                        "checked": False,
                        "feedback": None,
                        "total_score": 0,
                        "total_possible": 0
                    }
                    st.rerun()
                else:
                    st.warning(data.get("detail", "Fehlerjagd konnte nicht gestartet werden."))
            except requests.exceptions.RequestException as e:
                st.error(f"Fehler beim Starten der Fehlerjagd: {str(e)}")

    hunt = st.session_state.get("hunt")
    if hunt:
        st.markdown("---")
        hunt_interactive(hunt, USER_ID)

        if st.button("🔄 Neue Fehlerjagd starten", key="hunt_again"):
            del st.session_state["hunt"]
            st.rerun()


# ======================================================================
# TAB 4: Scorecard
# ======================================================================

with tab_score:
    st.subheader("🏆 Scorecard")
    st.caption(
        "Punkte aus dem Spiel „Fehler finden“: 📗 Grammatik = 3 Punkte · ✏️ Rechtschreibung = 1 Punkt"
    )

    try:
        status, data = api_get(f"/scorecard/{USER_ID}")
    except requests.exceptions.RequestException as e:
        st.warning(f"Scorecard konnte nicht geladen werden: {str(e)}")
        status = None

    if status == 200:
        sc = data["scorecard"]

        if sc["all_time"]["sessions"] == 0:
            st.info("Noch keine Punkte gesammelt — starte eine Fehlerjagd! 🕵️")
        else:
            c1, c2, c3 = st.columns(3)
            with c1:
                st.metric(
                    "⭐ Heute",
                    f"{sc['today']['total']} Punkte",
                    delta=f"Bestleistung: {sc['today']['best']}",
                    delta_color="off"
                )
            with c2:
                st.metric(
                    "📅 Letzte 7 Tage",
                    f"{sc['week']['total']} Punkte",
                    delta=f"Bestleistung: {sc['week']['best']}",
                    delta_color="off"
                )
            with c3:
                st.metric(
                    "🏆 Alle Zeiten",
                    f"{sc['all_time']['total']} Punkte",
                    delta=f"Bestleistung: {sc['all_time']['best']}",
                    delta_color="off"
                )

            d1, d2 = st.columns(2)
            with d1:
                if sc["all_time"]["accuracy"] is not None:
                    st.write(
                        f"🎯 Trefferquote: **{sc['all_time']['accuracy']} %** "
                        f"({sc['all_time']['found']} gefunden · "
                        f"{sc['all_time']['missed']} übersehen)"
                    )
            with d2:
                if sc.get("best_day"):
                    bd = datetime.strptime(sc["best_day"]["date"], "%Y-%m-%d").strftime("%d.%m.%Y")
                    st.write(
                        f"👑 Top-Tag der Woche: **{bd}** mit "
                        f"**{sc['best_day']['total']} Punkten**"
                    )

            st.markdown("---")
            st.subheader("Deine letzten 7 Tage")
            max_day = max((d["total"] for d in sc["recent_days"]), default=0)
            for day in sc["recent_days"]:
                date_str = datetime.strptime(day["date"], "%Y-%m-%d").strftime("%d.%m.%Y")
                if day["total"] > 0:
                    bar = day["total"] / max_day if max_day else 0
                    st.progress(
                        min(1.0, bar),
                        text=(
                            f"{date_str}: **{day['total']} Punkte** "
                            f"(best {day['best']} · {day['sessions']} Jagd"
                            + ("en" if day["sessions"] != 1 else "") + ")"
                        )
                    )
                else:
                    st.write(f"{date_str}: noch keine Fehlerjagd")
    elif status is not None:
        st.warning("Fehler beim Abrufen der Scorecard.")
    
    # ------------------------------------------------------------------
    # Meine Daten löschen
    # ------------------------------------------------------------------
    st.markdown("---")
    st.subheader("🗑️ Meine Daten")
    st.caption("Zeigt, wie viele Daten du hast, und ermöglicht es, alle deine Daten zu löschen.")
    
    try:
        status_data, data_overview = api_get(f"/user-data/{USER_ID}")
        if status_data == 200:
            d1, d2, d3 = st.columns(3)
            with d1:
                st.metric("🔤 Vokabeln", f"{data_overview['vocabulary']}")
            with d2:
                st.metric("📝 Geprüfte Sätze", f"{data_overview['sentences']}")
            with d3:
                st.metric("🕵️ Fehlerjagden", f"{data_overview['mistake_hunts']}")
            
            st.markdown("---")
            if st.button(
                "⚠️ Alle meine Daten löschen",
                key="delete_all_data",
                type="secondary"
            ):
                # Bestätigung
                st.error("Sind wir sicher? ALL deine Daten (Vokabeln, Sätze, Punkte) werden gelöscht!")
                c1, c2 = st.columns([1, 1])
                with c1:
                    if st.button("✅ Ja, wirklich löschen", key="confirm_delete"):
                        try:
                            resp = requests.delete(f"{BACKEND_URL}/users/{USER_ID}", timeout=10)
                            if resp.status_code == 200:
                                st.success("Alle deine Daten wurden gelöscht. Du kannst dich jetzt neu anmelden.")
                                del st.session_state["user_id"]
                                del st.session_state["user_name"]
                                st.rerun()
                            else:
                                st.error(resp.json().get("detail", "Löschen nicht möglich."))
                        except requests.exceptions.RequestException as e:
                            st.error(f"Fehler: {str(e)}")
                with c2:
                    if st.button("❌ Abbrechen", key="cancel_delete"):
                        st.rerun()
        else:
            st.warning("Daten-Übersicht konnte nicht geladen werden.")
    except requests.exceptions.RequestException as e:
        st.warning(f"Fehler: {str(e)}")


# ----------------------------------------------------------------------
# Fußzeile
# ----------------------------------------------------------------------
st.markdown("---")
st.markdown("### Über diese App")
st.markdown("""
Diese WebApp hilft dir beim Englischlernen durch:
- Grammatikprüfung deiner Sätze
- Erklärung von Fehlerquellen
- Automatische Übungen zur Verbesserung
- Vokabeltrainer mit Quiz und Satzbau-Übungen
- **Vokabel-Verwaltung** (Liste, Suche, Import, Löschen)
- „Fehler finden"-Spiel (Grammatik + Rechtschreibung)
- Scorecard mit Tagesbestleistung und Rekord
- **Eigene Datenschutzerklärung** — du kannst deine Daten jederzeit löschen
""")
