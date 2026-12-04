"""
KI-Logik für die Grammatikprüfung von englischen Sätzen.

Primär: Google Gemini API (kostenloses Free Tier).
Benötigt die Umgebungsvariable GEMINI_API_KEY (optional: GEMINI_MODEL).

Ohne API-Key oder bei einem API-Fehler wird auf einen einfachen
regelbasierten Fallback zurückgegriffen.
"""

import json
import os
import re
from typing import Dict, List

try:
    import requests
except ImportError:  # requests ist im Backend-Image installiert
    requests = None

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = (
    # Flash-Lite: im Free Tier ca. 15 RPM / 500 RPD -> reicht für eine Schulklasse
    # Alternative: gemini-3.8-flash (nur ~20 RPD im Free Tier)
    os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    or "gemini-3.5-flash-lite"
)
GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)
GEMINI_TIMEOUT = 30  # Sekunden

PROMPT_TEMPLATE = """Du bist ein geduldiger und freundlicher Englischlehrer für die 6. Klasse (Schüler ca. 11-12 Jahre alt).

Prüfe den folgenden englischen Satz. Achte vor allem auf:
- Zeitformen (Present Simple und Past Simple)
- einfache Grammatik- und Rechtschreibfehler

Regeln:
- Antworte IMMER auf Deutsch.
- Erkläre Fehler kurz, freundlich und einfach – passend für die 6. Klasse.
- Wenn der Satz korrekt ist, sei kurz und lobend.
- Die Übung soll sich auf den gefundene Fehler beziehen. Wenn der Satz korrekt ist, gib eine kleine passende Übung zum aktuellen Thema.

Gib ausschließlich JSON mit genau diesen Feldern zurück:
- "correction": der korrigierte englische Satz
- "is_correct": true, wenn der Satz korrekt ist, sonst false
- "explanation": Erklärung auf Deutsch
- "exercise": Übung auf Deutsch

Satz: {sentence}"""


class GrammarChecker:
    """Klasse zur Überprüfung von englischen Sätzen auf Grammatikfehler"""

    def __init__(self):
        # Grundlegende Grammatikregeln für die 6. Klasse (nur Fallback)
        self.tense_rules = {
            "present_simple": {
                "pattern": r"\b(I|You|We|They)\s+\w+ed\b",
                "explanation": "Im Present Simple (Präsens) wird das Verb in der Grundform verwendet, nicht mit -ed.",
                "example": "Falsch: I watched a movie. Richtig: I watch a movie."
            },
            "past_simple": {
                "pattern": r"\b(I|You|He|She|It)\s+\w+s\b",
                "explanation": "Im Past Simple (Präteritum) wird das Verb mit -ed oder als unregelmäßig verwendet.",
                "example": "Falsch: I go to school. Richtig: I went to school."
            }
        }

    # ------------------------------------------------------------------
    # Öffentliche Methode
    # ------------------------------------------------------------------
    def check_sentence(self, sentence: str) -> Dict:
        """
        Prüft einen Satz auf Grammatikfehler.

        Args:
            sentence (str): Der zu prüfende englische Satz

        Returns:
            Dict: original_sentence, correction, is_correct, explanation, exercise
        """
        # Eingabekontrolle
        if not sentence or not isinstance(sentence, str):
            return {
                "original_sentence": sentence,
                "correction": "",
                "is_correct": False,
                "explanation": "Bitte gib einen englischen Satz ein.",
                "exercise": "Keine Übung verfügbar."
            }

        sentence = sentence.strip()

        # Primär: KI (Gemini API)
        if GEMINI_API_KEY and requests is not None:
            try:
                return self._check_with_llm(sentence)
            except Exception as e:
                print(f"Warnung: Gemini API nicht erreichbar ({e}). "
                      f"Wechsle zu regelbasiertem Fallback.")

        # Fallback: regelbasierte Prüfung
        return self._check_with_rules(sentence)

    # ------------------------------------------------------------------
    # Gemini API
    # ------------------------------------------------------------------
    def _check_with_llm(self, sentence: str) -> Dict:
        """Prüft den Satz über die Google Gemini API."""
        payload = {
            "contents": [
                {
                    "parts": [{"text": PROMPT_TEMPLATE.format(sentence=sentence)}]
                }
            ],
            "generationConfig": {
                "temperature": 0.2,
                "response_mime_type": "application/json",
                "response_schema": {
                    "type": "object",
                    "properties": {
                        "correction": {"type": "string"},
                        "is_correct": {"type": "boolean"},
                        "explanation": {"type": "string"},
                        "exercise": {"type": "string"}
                    },
                    "required": ["correction", "is_correct", "explanation", "exercise"]
                }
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
        result = json.loads(text)

        return {
            "original_sentence": sentence,
            "correction": str(result["correction"]).strip(),
            "is_correct": bool(result["is_correct"]),
            "explanation": str(result["explanation"]).strip(),
            "exercise": str(result["exercise"]).strip()
        }

    # ------------------------------------------------------------------
    # Regelbasierter Fallback (ohne KI)
    # ------------------------------------------------------------------
    def _check_with_rules(self, sentence: str) -> Dict:
        """Einfache regelbasierte Prüfung (Fallback ohne API-Key)."""
        errors = self._find_errors(sentence)

        if not errors:
            return {
                "original_sentence": sentence,
                "correction": sentence,
                "is_correct": True,
                "explanation": "Dein Satz ist grammatisch korrekt! Gut gemacht! "
                               "(Hinweis: Für zuverlässige Korrekturen GEMINI_API_KEY konfigurieren.)",
                "exercise": "Herzlichen Glückwunsch! Du hast keine Fehler gefunden. "
                            "Versuche einen anderen Satz zu schreiben."
            }

        correction = self._generate_correction(sentence, errors)
        explanation = self._generate_explanation(errors)
        exercise = self._generate_exercise(errors)

        return {
            "original_sentence": sentence,
            "correction": correction,
            "is_correct": False,
            "explanation": explanation,
            "exercise": exercise
        }

    def _find_errors(self, sentence: str) -> List[Dict]:
        """Findet grammatische Fehler im Satz (sehr vereinfacht)."""
        errors = []

        # Prüfe auf Present Simple mit -ed
        if re.search(r"\b(I|You|We|They)\s+\w+ed\b", sentence):
            errors.append({
                "type": "present_simple_with_ed",
                "message": "Im Present Simple (Präsens) wird das Verb nicht mit -ed verwendet.",
                "rule": self.tense_rules["present_simple"]
            })

        # Prüfe auf Past Simple ohne -ed
        if re.search(r"\b(I|You|He|She|It)\s+\w+s\b", sentence):
            errors.append({
                "type": "past_simple_without_ed",
                "message": "Im Past Simple (Präteritum) wird das Verb mit -ed oder als unregelmäßig verwendet.",
                "rule": self.tense_rules["past_simple"]
            })

        return errors

    def _generate_correction(self, sentence: str, errors: List[Dict]) -> str:
        """Erstellt eine korrigierte Version des Satzes."""
        correction = sentence

        for error in errors:
            if error["type"] == "present_simple_with_ed":
                correction = re.sub(
                    r"\b(I|You|We|They)\s+(\w+)ed\b", r"\1 \2", correction)
            elif error["type"] == "past_simple_without_ed":
                correction = re.sub(
                    r"\b(I|You|He|She|It)\s+(\w+)\b", r"\1 \2ed", correction)

        return correction

    def _generate_explanation(self, errors: List[Dict]) -> str:
        """Erstellt eine Erklärung für die gefundenen Fehler."""
        explanation = "Ich habe folgende Fehler gefunden:\n\n"

        for i, error in enumerate(errors, 1):
            explanation += f"{i}. {error['message']}\n"
            explanation += f"   {error['rule']['explanation']}\n"
            explanation += f"   Beispiel: {error['rule']['example']}\n\n"

        explanation += "Erinnerung: Im Englischen gibt es verschiedene Zeitformen (Tenses). " \
                       "In der 6. Klasse lernen wir Present Simple und Past Simple."

        return explanation

    def _generate_exercise(self, errors: List[Dict]) -> str:
        """Erstellt eine Übung zur Korrektur."""
        exercise = "Übung: Schreibe den folgenden Satz korrekt:\n\n"
        exercise += "Falsch: \"I watched a movie\"\n"
        exercise += "Richtig: ____________________\n\n"
        exercise += "Erklärung: In der Present Simple wird das Verb nicht mit -ed verwendet."

        return exercise


# Globale Instanz für die KI-Logik
grammar_checker = GrammarChecker()
