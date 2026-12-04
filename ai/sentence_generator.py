"""
Generiert einfache Beispielsätze für Vokabeln über die Google Gemini API.

Wird im Vokabeltrainer-Modus "Satzbau" verwendet: Der Satz wird mit einer
Lücke angezeigt und der Schüler füllt die Vokabel ein.

Um die Free-Tier-Quota zu schonen, werden die Sätze für alle Wörter eines
Quiz in EINEM einzigen API-Aufruf generiert und in der Datenbank gecacht.

Ohne API-Key oder bei einem Fehler gibt die Funktion None zurück — der
Satzbau-Modus läuft dann ohne Beispielsatz weiter (einfache Lücke + Tipp).
"""

import json
import os
import re
from typing import Dict, List, Optional

try:
    import requests
except ImportError:  # requests ist im Backend-Image installiert
    requests = None

# Gleiche Modell-Konfiguration wie die Grammatikprüfung
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = (
    # Flash-Lite: im Free Tier ca. 15 RPM / 500 RPD -> reicht für eine Schulklasse
    os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    or "gemini-3.5-flash-lite"
)
GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)
GEMINI_TIMEOUT = 30  # Sekunden

PROMPT_TEMPLATE = """Du bist ein geduldiger und freundlicher Englischlehrer für die 6. Klasse (Schüler ca. 11-12 Jahre alt).

Erstelle zu JEDEM der folgenden englischen Wörter genau EINEN einfachen Alltags-Satz
(Niveau A2, maximal 8 Wörter), der das Wort enthält. Verwende das Wort möglichst in
seinem Grundzustand (base form) und nutze einfache Alltags-Vokabeln.

Gib NUR ein JSON-Objekt zurück, das jedes Wort als Schlüssel auf seinen Satz als Wert
abbildet. Beispiel:
{"apple": "I eat an apple for breakfast."}

Wörter:
{word_list}"""


def generate_example_sentences(words: List[Dict]) -> Optional[Dict[int, str]]:
    """
    Generiert Beispielsätze für eine Liste von Vokabeln (ein API-Aufruf für alle).

    Args:
        words: Liste von Dicts mit den Schlüsseln "id" und "english_word"

    Returns:
        Dict {vocab_id: Satz_mit_Luecke} — das Wort ist im Satz durch "____"
        ersetzt. None, wenn keine Sätze generiert werden konnten
        (kein API-Key, API-Fehler oder leeres Ergebnis).
    """
    if not words:
        return None
    if not GEMINI_API_KEY or requests is None:
        return None

    word_list = ", ".join(f'"{w["english_word"]}"' for w in words)
    payload = {
        "contents": [
            {
                "parts": [{"text": PROMPT_TEMPLATE.format(word_list=word_list)}]
            }
        ],
        "generationConfig": {
            "temperature": 0.4,
            "response_mime_type": "application/json",
        }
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
    sentences = json.loads(text)

    if not isinstance(sentences, dict) or not sentences:
        return None

    result: Dict[int, str] = {}
    for w in words:
        word = str(w["english_word"]).strip()
        sentence = str(sentences.get(word, "")).strip()
        if not sentence:
            continue
        result[w["id"]] = _blank_out_word(sentence, word)

    return result or None


def _blank_out_word(sentence: str, word: str) -> str:
    """
    Ersetzt das Wort im Satz durch eine Lücke ("____").
    Probiert zuerst die Grundform, dann typische Verbbildungen
    (-s, -es, -ed, -ing), damit der Quiz-Satz trotzdem funktioniert.
    """
    base = r"\b" + re.escape(word) + r"(?:s|es|ed|ing|en)?"
    blanked = re.sub(base + r"\b", "____", sentence, count=1, flags=re.IGNORECASE)
    if "____" in blanked:
        return blanked

    # Wort kam im Satz nicht vor (z. B. unregelmäßige Form) -> Lücke voranstellen
    return "____ " + sentence
