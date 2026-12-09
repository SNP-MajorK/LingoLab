"""
Erzeugt "Fehler im Satz finden"-Aufgaben für Vokabeln.

Zu jeder Vokabel wird ein simpler Alltagssatz gebaut, der das Wort enthält
und genau ZWEI Fehler enthält:
- genau EINEN Grammatikfehler   (3 Punkte)
- genau EINEN Rechtschreibfehler (1 Punkt)

Die Aufgabe wird bevorzugt per Google Gemini API generiert (alle Wörter in
einem einzigen Aufruf, Free-Tier-freundlich). Ohne API-Key, bei API-Fehlern
oder bei ungültigen Ergebnissen greift pro Wort automatisch ein lokaler
Deterministen-Fallback mit festen Sätzen, damit das Spiel immer funktioniert.

Eine gültige Aufgabe (dict):
{
    "correct": "I go to school and eat the apple at breakfast.",
    "broken":  "I goes to school and eat the apple at brekfast.",
    "errors": [
        {"word": "goes", "correct": "go", "type": "grammar", "index": 1, "points": 3},
        {"word": "brekfast", "correct": "breakfast", "type": "spelling", "index": 8, "points": 1}
    ],
    "possible_points": 4
}
"""

import json
import os
import random
import re
from datetime import datetime
from typing import Dict, List, Optional

try:
    import requests
except ImportError:  # requests ist im Backend-Image installiert
    requests = None

# Gleiche Modell-Konfiguration wie die anderen KI-Module
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = (
    os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    or "gemini-3.5-flash-lite"
)
GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)
GEMINI_TIMEOUT = 30  # Sekunden

GRAMMAR_POINTS = 3
SPELLING_POINTS = 1

PROMPT_TEMPLATE = """Du bist ein geduldiger und freundlicher Englischlehrer für die 6. Klasse (Schüler ca. 11-12 Jahre alt).

Für JEDES der folgenden englischen Wörter erstellst du genau EINE "Fehler finden"-Aufgabe:

1. "correct": Ein einfacher, korrekter Alltags-Satz (Niveau A2, maximal 9 Wörter), der das Wort enthält.
2. "broken": DERSSELBE Satz mit genau ZWEI eingebauten Fehlern:
   - genau EINE falsche Wortform aus GRAMMATIK (z. B. "eats" statt "eat", "have" statt "has", "go" statt "went")
   - genau EIN fehlerhaft geschriebenes Wort aus RECHTSCHEIBUNG in einem ANDEREN einfachen Wort (z. B. "brekfast" statt "breakfast", "scool" statt "school")
   - Das Zielwort selbst bleibt IMMER korrekt.
   - Beide Fehlerwörter kommen je genau EINMAL im Satz vor.
3. "errors": Liste mit genau den beiden Fehlern, je ein Objekt:
   - "word": das FALSCH geschriebene Wort, exakt so wie es im "broken"-Satz steht
   - "correct": die richtige Form
   - "type": "grammar" oder "spelling"

Wichtige Regeln:
- Jedes Fehlerwort aus "errors" muss exakt in der Schreibweise in "broken" vorkommen.
- Kein zusätzlicher Fehler, keine Umlaute, keine Komplikationen — Niveau A2.
- Schreibe KEINE Klammern, Sternchen oder Markierungen um Fehlerwörter. Alle Wörter stehen normal im Text; die Kennzeichnung der Fehler erfolgt ausschließlich über das "errors"-Feld.

Gib NUR ein JSON-Objekt zurück, Schlüssel = das englische Wort. Beispiel:
{{"apple": {{"correct": "I eat an apple for breakfast.", "broken": "I eats an apple for brekfast.", "errors": [{{"word": "eats", "correct": "eat", "type": "grammar"}}, {{"word": "brekfast", "correct": "breakfast", "type": "spelling"}}]}}}}

Wörter:
{word_list}"""


# ----------------------------------------------------------------------
# Lokaler Fallback (ohne API-Key / bei fehlerhaften KI-Antworten)
# Fest definierte Sätze mit je genau einem Grammatik- und einem
# Rechtschreibfehler. "{w}" wird durch das Vokabelwort ersetzt.
# ----------------------------------------------------------------------

_LOCAL_TEMPLATES = [
    {
        "broken": "I {goes} to school and eat the {w} at {brekfast}.",
        "correct": "I go to school and eat the {w} at breakfast.",
        "errors": [
            {"word": "goes", "correct": "go", "type": "grammar"},
            {"word": "brekfast", "correct": "breakfast", "type": "spelling"},
        ],
    },
    {
        "broken": "She {have} a {w} in her {backpak}.",
        "correct": "She has a {w} in her backpack.",
        "errors": [
            {"word": "have", "correct": "has", "type": "grammar"},
            {"word": "backpak", "correct": "backpack", "type": "spelling"},
        ],
    },
    {
        "broken": "My {broder} play with the {w} in the {gardin}.",
        "correct": "My brother plays with the {w} in the garden.",
        "errors": [
            {"word": "broder", "correct": "brother", "type": "spelling"},
            {"word": "play", "correct": "plays", "type": "grammar"},
        ],
    },
    {
        "broken": "We {go} to the {w} store {yesterdai}.",
        "correct": "We went to the {w} store yesterday.",
        "errors": [
            {"word": "go", "correct": "went", "type": "grammar"},
            {"word": "yesterdai", "correct": "yesterday", "type": "spelling"},
        ],
    },
    {
        "broken": "The {w} {are} under the {desck} at school.",
        "correct": "The {w} is under the desk at school.",
        "errors": [
            {"word": "are", "correct": "is", "type": "grammar"},
            {"word": "desck", "correct": "desk", "type": "spelling"},
        ],
    },
]


def _norm_token(token: str) -> str:
    """Entfernt Satzzeichen und Markierungen am Wort für den Abgleich."""
    token = re.sub(r"[\*\{\}\[\]\(\)_`~]", "", token)  # KI-Markierungen entfernen
    return re.sub(r"^[^A-Za-z']+|[^A-Za-z']+$", "", token).lower()


def _strip_markdown(text: str) -> str:
    """Entfernt Markdown-/KI-Markierungen aus einem Satz."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)  # **fett**
    text = re.sub(r"\*(.+?)\*", r"\1", text)      # *kursiv*
    text = re.sub(r"__(.+?)__", r"\1", text)      # __fett__
    text = re.sub(r"_(.+?)_", r"\1", text)        # _kursiv_
    text = re.sub(r"~~(.+?)~~", r"\1", text)      # ~~durchgestrichen~~
    text = re.sub(r"`(.+?)`", r"\1", text)        # `code`
    return text.strip()


def build_exercise(broken: str, errors: List[Dict]) -> Optional[Dict]:
    """
    Validiert einen kaputten Satz + Fehlerliste und berechnet daraus
    Token-Indizes und Punktwerte.

    Anforderungen (damit das Spiel zuverlässig funktioniert):
    - genau zwei Fehler, einer "grammar" und einer "spelling"
    - jedes Fehlerwort kommt exakt EINMAL im Satz vor (Index eindeutig)
    - keine doppelten Fehlerwörter

    Returns None, wenn etwas nicht stimmt (-> Fallback wird genutzt).
    """
    if not broken or not isinstance(errors, list) or len(errors) != 2:
        return None

    # KI-Antworten können Markdown-Markierungen enthalten — entfernen
    broken = _strip_markdown(broken)

    tokens = broken.split()
    norm_tokens = [_norm_token(t) for t in tokens]

    out_errors = []
    seen_words = set()
    for err in errors:
        if not isinstance(err, dict):
            return None
        word = str(err.get("word", "")).strip()
        correct = str(err.get("correct", "")).strip()
        etype = str(err.get("type", "")).strip().lower()
        if etype not in ("grammar", "spelling") or not word or not correct:
            return None
        if word.lower() in seen_words:
            return None
        seen_words.add(word.lower())
        matches = [i for i, nt in enumerate(norm_tokens) if nt == _norm_token(word)]
        if len(matches) != 1:
            return None
        out_errors.append({
            "word": word,
            "correct": correct,
            "type": etype,
            "index": matches[0],
            "points": GRAMMAR_POINTS if etype == "grammar" else SPELLING_POINTS,
        })

    if {e["type"] for e in out_errors} != {"grammar", "spelling"}:
        return None

    return {
        "broken": broken,
        "errors": sorted(out_errors, key=lambda e: e["index"]),
        "possible_points": sum(e["points"] for e in out_errors),
    }


def _local_exercise(word: str) -> Optional[Dict]:
    """Erzeugt eine Aufgabe aus den lokalen Vorlagen (Zufallsvorlage, Retry bei Kollision)."""
    templates = list(_LOCAL_TEMPLATES)
    random.shuffle(templates)
    for tpl in templates:
        broken = tpl["broken"].replace("{w}", word)
        correct = tpl["correct"].replace("{w}", word)
        exercise = build_exercise(broken, [dict(e) for e in tpl["errors"]])
        if exercise:
            exercise["correct"] = correct
            return exercise
    return None


def generate_mistake_sentences(words: List[Dict]) -> Dict[int, Dict]:
    """
    Erzeugt "Fehler finden"-Aufgaben für eine Liste von Vokabeln.

    Args:
        words: Liste von Dicts mit den Schlüsseln "id" und "english_word"

    Returns:
        Dict {vocab_id: Aufgabe} — siehe Modul-Docstring. Für Wörter, die
        per API nicht (gültig) erzeugt werden konnten, wird automatisch der
        lokale Fallback verwendet.
    """
    if not words:
        return {}

    result: Dict[int, Dict] = {}

    # 1. Versuche: alles in EINEM Gemini-Aufruf (schont das Free-Tier-Quota)
    if GEMINI_API_KEY and requests is not None:
        try:
            result.update(_generate_via_gemini(words))
        except Exception as e:
            print(f"Warnung: Fehler-Aufgaben konnten nicht per KI erzeugt werden: {e}")

    # 2. Fehlende (oder ungültige) Aufgaben per lokalem Fallback auffüllen
    for w in words:
        if w["id"] not in result:
            exercise = _local_exercise(str(w["english_word"]).strip())
            if exercise:
                result[w["id"]] = exercise

    return result


def _generate_via_gemini(words: List[Dict]) -> Dict[int, Dict]:
    """Einziger API-Aufruf für alle Wörter; ungültige Einträge werden verworfen."""
    word_list = ", ".join(f'"{w["english_word"]}"' for w in words)
    payload = {
        "contents": [
            {"parts": [{"text": PROMPT_TEMPLATE.format(word_list=word_list)}]}
        ],
        "generationConfig": {
            "temperature": 0.4,
            "response_mime_type": "application/json",
        },
    }

    response = requests.post(
        GEMINI_API_URL,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_API_KEY
        },
        json=payload,
        timeout=GEMINI_TIMEOUT
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Gemini API Fehler {response.status_code}: {response.text[:200]}"
        )

    data = response.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    # Tolerant: mancher Modelle wickeln JSON in Code-Blöcke ein
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    raw = json.loads(text)

    if not isinstance(raw, dict):
        return {}

    result: Dict[int, Dict] = {}
    for w in words:
        entry = raw.get(str(w["english_word"]).strip())
        if not isinstance(entry, dict):
            continue
        broken = str(entry.get("broken", "")).strip()
        correct = str(entry.get("correct", "")).strip()
        exercise = build_exercise(broken, entry.get("errors"))
        if exercise and correct:
            exercise["correct"] = correct
            result[w["id"]] = exercise

    return result
