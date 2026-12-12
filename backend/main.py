import sys
import os

# Füge das Projektverzeichnis zum Python-Pfad hinzu
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# ai/ und database/ liegen im Projekt-Root (eine Ebene über backend/)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import json
from ai.grammar_checker import grammar_checker
from ai.sentence_generator import generate_example_sentences
from ai.mistake_sentences import build_exercise, generate_mistake_sentences
from database.schema import (
    add_user, add_sentence, update_user_progress, get_daily_stats,
    add_vocabulary, get_vocabulary, delete_vocabulary,
    set_vocabulary_sentence, record_quiz_result,
    record_mistake_hunt, get_scorecard, delete_all_vocabulary,
    get_all_users, delete_user
)
import random

app = FastAPI(title="LingoLab - Englischlern-App", version="0.1.0")

# CORS-Middleware hinzufügen
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In Produktivumgebung spezifische Origins angeben
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SentenceCheckRequest(BaseModel):
    sentence: str
    user_id: Optional[int] = None

class SentenceCheckResponse(BaseModel):
    original_sentence: str
    correction: str
    explanation: str
    exercise: str

class UserCreateRequest(BaseModel):
    name: str

class UserCreateResponse(BaseModel):
    user_id: int
    name: str

class ProgressResponse(BaseModel):
    date: str
    correct_sentences: int
    incorrect_sentences: int
    total_sentences: int

class VocabularyCreateRequest(BaseModel):
    user_id: int
    english_word: str
    german_translation: str

class QuizRequest(BaseModel):
    user_id: int
    scope: str = "week"    # all | week | two_weeks | new | wrong
    mode: str = "mixed"    # en_de | de_en | mixed | sentence
    count: int = 5

class QuizAnswerRequest(BaseModel):
    user_id: int
    vocab_id: int
    correct: bool

class MistakeHuntRequest(BaseModel):
    user_id: int
    scope: str = "week"    # all | week | two_weeks | new | wrong
    count: int = 3         # Anzahl Sätze (1-5)

class MistakeHuntCheckRequest(BaseModel):
    user_id: int
    vocab_id: int
    broken: str            # der angezeigte (falsche) Satz
    correct: str           # der korrekte Satz (nur zur Anzeige)
    errors: list           # Fehlerliste wie von /mistake-hunt zurückgegeben
    clicked: list = []     # Token-Indizes, die das Kind angeklickt hat

VALID_SCOPES = ("all", "week", "two_weeks", "new", "wrong")
VALID_MODES = ("en_de", "de_en", "mixed", "sentence")

@app.get("/")
async def root():
    return {"message": "Willkommen bei LingoLab - Englischlern-App für Schüler der 6. Klasse"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/create-user", response_model=UserCreateResponse)
async def create_user(request: UserCreateRequest):
    """
    Erstellt einen neuen Benutzer (Schüler)
    """
    try:
        user_id = add_user(request.name)
        return UserCreateResponse(user_id=user_id, name=request.name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Erstellen des Benutzers: {str(e)}")

@app.post("/check-sentence", response_model=SentenceCheckResponse)
async def check_sentence(request: SentenceCheckRequest):
    """
    Prüft einen englischen Satz auf Grammatikfehler
    """
    try:
        # Verwende die KI-Logik zur Überprüfung
        result = grammar_checker.check_sentence(request.sentence)

        # Fortschritt in der Datenbank speichern (wenn user_id angegeben ist)
        if request.user_id is not None:
            try:
                is_correct = 1 if result.get("is_correct", False) else 0
                add_sentence(
                    request.user_id,
                    result["original_sentence"],
                    result["correction"],
                    result["explanation"],
                    result["exercise"],
                    is_correct
                )
                update_user_progress(
                    request.user_id,
                    correct_sentences=is_correct,
                    incorrect_sentences=1 - is_correct
                )
            except Exception as db_error:
                # Datenbankfehler dürfen die API-Antwort nicht blockieren
                print(f"Warnung: Fortschritt konnte nicht gespeichert werden: {db_error}")

        return SentenceCheckResponse(
            original_sentence=result["original_sentence"],
            correction=result["correction"],
            explanation=result["explanation"],
            exercise=result["exercise"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler bei der Satzprüfung: {str(e)}")

@app.get("/user-progress/{user_id}")
async def get_user_progress(user_id: int):
    """
    Ruft den Fortschritt eines Benutzers ab
    """
    try:
        # Für das MVP erstellen wir einen Testbenutzer
        stats = get_daily_stats(user_id)
        return {"user_id": user_id, "stats": stats}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Abrufen des Fortschritts: {str(e)}")

# ----------------------------------------------------------------------
# Vokabeltrainer
# ----------------------------------------------------------------------

@app.post("/vocabulary")
async def create_vocabulary(request: VocabularyCreateRequest):
    """
    Fügt eine neue Vokabel hinzu (Englisch + deutsche Übersetzung)
    """
    word = request.english_word.strip()
    translation = request.german_translation.strip()

    if not word or not translation:
        raise HTTPException(
            status_code=400,
            detail="Bitte gib sowohl ein englisches Wort als auch eine deutsche Übersetzung ein."
        )

    try:
        # Duplikat-Prüfung (unabhängig von Groß-/Kleinschreibung)
        existing = get_vocabulary(request.user_id, scope="all")
        if any(v["english_word"].lower() == word.lower() for v in existing):
            raise HTTPException(
                status_code=409,
                detail=f'Die Vokabel "{word}" ist schon gespeichert. Du kannst sie unten ansehen oder löschen.'
            )

        vocab_id = add_vocabulary(request.user_id, word, translation)
        return {
            "status": "created",
            "vocab_id": vocab_id,
            "english_word": word,
            "german_translation": translation
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Speichern der Vokabel: {str(e)}")

@app.get("/vocabulary")
async def list_vocabulary(user_id: int, scope: str = "week"):
    """
    Listet die Vokabeln eines Benutzers (neueste zuerst).
    scope: all | week (letzte 7 Tage) | two_weeks | new (nie abgefragt) | wrong
    """
    if scope not in VALID_SCOPES:
        scope = "all"
    try:
        words = get_vocabulary(user_id, scope=scope)
        return {"user_id": user_id, "scope": scope, "count": len(words), "words": words}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Abrufen der Vokabeln: {str(e)}")

@app.delete("/vocabulary/{vocab_id}")
async def remove_vocabulary(vocab_id: int):
    """Löscht eine Vokabel"""
    try:
        if not delete_vocabulary(vocab_id):
            raise HTTPException(status_code=404, detail="Vokabel nicht gefunden.")
        return {"status": "deleted", "vocab_id": vocab_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Löschen der Vokabel: {str(e)}")

@app.delete("/vocabulary/user/{user_id}")
async def remove_all_vocabulary(user_id: int):
    """Löscht ALLE Vokabeln eines Benutzers (für CSV-Reimport)"""
    try:
        deleted = delete_all_vocabulary(user_id)
        return {"status": "deleted", "count": deleted}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Löschen aller Vokabeln: {str(e)}")

@app.post("/vocabulary/quiz")
async def start_quiz(request: QuizRequest):
    """
    Erzeugt einen Quiz mit zufälligen Vokabeln aus dem gewählten Bereich.

    Modi:
    - en_de:    englisches Wort -> deutsche Bedeutung eingeben
    - de_en:    deutsche Bedeutung -> englisches Wort eingeben
    - mixed:    beides gemischt
    - sentence: Beispielsatz mit Lücke, Vokabel wird eingetippt
                (Sätze werden per Gemini generiert und gecacht)
    """
    scope = request.scope if request.scope in VALID_SCOPES else "week"
    mode = request.mode if request.mode in VALID_MODES else "mixed"
    count = max(1, min(request.count, 20))

    try:
        words = get_vocabulary(request.user_id, scope=scope, limit=200)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Abrufen der Vokabeln: {str(e)}")

    if not words:
        raise HTTPException(
            status_code=404,
            detail="In diesem Bereich sind keine Vokabeln gespeichert. Trage zuerst Vokabeln ein oder wähle einen anderen Bereich."
        )

    count = min(count, len(words))
    selected = random.sample(words, count)
    questions = []

    if mode == "sentence":
        # 1. Beispielsätze aus dem Cache sammeln
        needed = [w for w in selected if not w.get("sentence")]

        # 2. Fehlende Sätze in EINEM Gemini-Aufruf generieren (spart Quota)
        if needed:
            generated = {}
            try:
                generated = generate_example_sentences(needed) or {}
            except Exception as e:
                print(f"Warnung: Beispielsätze konnten nicht generiert werden: {e}")
            for w in needed:
                sentence = generated.get(w["id"])
                if sentence:
                    w["sentence"] = sentence
                    set_vocabulary_sentence(w["id"], sentence)  # cachen für nächstes Mal

        for w in selected:
            sentence = w.get("sentence")
            if sentence:
                prompt = f'Fülle die Lücke: "{sentence}"'
            else:
                # KI nicht verfügbar -> einfache Lücke ohne Beispielsatz
                prompt = 'Fülle die Lücke: "____"'
            questions.append({
                "vocab_id": w["id"],
                "type": "sentence",
                "prompt": prompt,
                "hint": f"Deutsch: {w['german_translation']}",
                "answer": w["english_word"],
                "answer_language": "en",
                "has_example_sentence": bool(sentence)
            })
    else:
        for w in selected:
            qtype = random.choice(["en_de", "de_en"]) if mode == "mixed" else mode
            if qtype == "en_de":
                questions.append({
                    "vocab_id": w["id"],
                    "type": "en_de",
                    "prompt": f'Was bedeutet "{w["english_word"]}" auf Deutsch?',
                    "hint": f"Englisch: {w['english_word']}",
                    "answer": w["german_translation"],
                    "answer_language": "de"
                })
            else:
                questions.append({
                    "vocab_id": w["id"],
                    "type": "de_en",
                    "prompt": f'Wie heißt "{w["german_translation"]}" auf Englisch?',
                    "hint": f"Deutsch: {w['german_translation']}",
                    "answer": w["english_word"],
                    "answer_language": "en"
                })

    return {"questions": questions, "count": len(questions), "scope": scope, "mode": mode}

@app.post("/vocabulary/quiz/answer")
async def record_quiz_answer(request: QuizAnswerRequest):
    """
    Speichert das Quiz-Ergebnis einer Vokabel und zählt es
    in die tägliche Fortschritts-Statistik ein.
    """
    try:
        newly_learnt = record_quiz_result(request.vocab_id, request.correct)
        try:
            update_user_progress(
                request.user_id,
                correct_sentences=1 if request.correct else 0,
                incorrect_sentences=0 if request.correct else 1
            )
        except Exception as db_error:
            # Fortschrittsfehler dürfen die Antwort nicht blockieren
            print(f"Warnung: Quiz-Fortschritt konnte nicht gespeichert werden: {db_error}")
        return {
            "status": "recorded",
            "correct": request.correct,
            "newly_learnt": newly_learnt
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Speichern des Quiz-Ergebnisses: {str(e)}")


# ----------------------------------------------------------------------
# Fehler finden (Mistake Hunt) + Scorecard
# ----------------------------------------------------------------------

@app.post("/mistake-hunt")
async def start_mistake_hunt(request: MistakeHuntRequest):
    """
    Erzeugt einen "Fehler finden"-Lauf: einfache Sätze mit den Vokabeln des
    Benutzers, die genau zwei Fehler enthalten (1x Grammatik, 1x Rechtschreibung).

    Die Antworten (Fehlerliste) werden mitgeliefert, damit das Frontend die
    Wörter rendern kann — die Bewertung selbst passiert beim /check-Aufruf
    auf dem Server.
    """
    scope = request.scope if request.scope in VALID_SCOPES else "week"
    count = max(1, min(request.count, 5))

    try:
        words = get_vocabulary(request.user_id, scope=scope, limit=200)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Abrufen der Vokabeln: {str(e)}")

    if not words:
        raise HTTPException(
            status_code=404,
            detail="In diesem Bereich sind keine Vokabeln gespeichert. Trage zuerst Vokabeln ein oder wähle einen anderen Bereich."
        )

    count = min(count, len(words))
    # Gleichmäßig über den GEWÄHLTEN Bereich verteilen: sonst würden immer
    # nur die wenigen Wörter mit fester Satz-Vorlage gezogen und der Rest
    # des Bereichs nie angezeigt.
    from ai.mistake_sentences import _template_fits as _fits, _LOCAL_TEMPLATES

    def _has_template(word: str) -> bool:
        return any(_fits(t, word) for t in _LOCAL_TEMPLATES)

    preferred = [w for w in words if _has_template(w.get("english_word", ""))]
    rest = [w for w in words if not _has_template(w.get("english_word", ""))]
    # Auswahl gewichtet mischen (beide Gruppen intern zufällig), dann die
    # ersten count nehmen: der ganze Bereich kommt an, Vorlagen-Wörter nur
    # anteilig — sonst würde immer derselbe kleine Vorrat gezogen.
    random.shuffle(preferred)
    random.shuffle(rest)
    mixed = preferred + rest
    random.shuffle(mixed)
    selected = mixed[:count]

    try:
        exercises = generate_mistake_sentences(selected)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Erstellen der Aufgaben: {str(e)}")

    sentences = []
    for w in selected:
        ex = exercises.get(w["id"])
        if not ex:
            continue
        sentences.append({
            "vocab_id": w["id"],
            "word": w["english_word"],
            "translation": w["german_translation"],
            "broken": ex["broken"],
            "correct": ex["correct"],
            "errors": ex["errors"],
            "possible_points": ex["possible_points"]
        })

    if not sentences:
        raise HTTPException(
            status_code=500,
            detail="Für diese Vokabeln konnten keine Übungssätze erstellt werden."
        )

    return {
        "sentences": sentences,
        "count": len(sentences),
        "scope": scope,
        "scoring": {"grammar": 3, "spelling": 1}
    }

@app.post("/mistake-hunt/check")
async def check_mistake_hunt(request: MistakeHuntCheckRequest):
    """
    Wertet einen "Fehler finden"-Satz aus:
    - gefundener Grammatikfehler: +3 Punkte
    - gefundener Rechtschreibfehler: +1 Punkt
    - angeklicktes korrektes Wort: 0 Punkte
    - übersehener Fehler: 0 Punkte

    Der Lauf wird in der Scorecard gespeichert.
    """
    exercise = build_exercise(request.broken, request.errors)
    if exercise is None:
        raise HTTPException(
            status_code=400,
            detail="Die Aufgabe ist ungültig. Starte bitte einen neuen Lauf."
        )

    error_indices = {e["index"]: e for e in exercise["errors"]}
    clicked = set()
    for i in request.clicked:
        try:
            clicked.add(int(i))
        except (TypeError, ValueError):
            continue

    found = [error_indices[i] for i in clicked if i in error_indices]
    missed = [e for i, e in error_indices.items() if i not in clicked]
    false_clicks = sorted(i for i in clicked if i not in error_indices)
    score = sum(e["points"] for e in found)

    try:
        record_mistake_hunt(
            request.user_id,
            score=score,
            possible_score=exercise["possible_points"],
            found=len(found),
            missed=len(missed),
            false_clicks=len(false_clicks)
        )
    except Exception as db_error:
        # Scorecard-Fehler dürfen die Auswertung nicht blockieren
        print(f"Warnung: Fehler-Lauf konnte nicht in der Scorecard gespeichert werden: {db_error}")

    per_index = {}
    for e in found:
        per_index[str(e["index"])] = {
            "status": "found", "word": e["word"], "correct": e["correct"],
            "type": e["type"], "points": e["points"]
        }
    for e in missed:
        per_index[str(e["index"])] = {
            "status": "missed", "word": e["word"], "correct": e["correct"],
            "type": e["type"], "points": 0
        }
    for i in false_clicks:
        per_index[str(i)] = {"status": "false"}

    return {
        "score": score,
        "possible_score": exercise["possible_points"],
        "found": len(found),
        "missed": len(missed),
        "false_clicks": len(false_clicks),
        "correct_sentence": (request.correct or "").strip(),
        "per_index": per_index
    }

@app.get("/scorecard/{user_id}")
async def scorecard(user_id: int):
    """
    Scorecard eines Benutzers: Tagesbestleistung, 7-Tage- und
    Gesamt-Statistik plus Tagesverlauf der letzten 7 Tage.
    """
    try:
        return {"user_id": user_id, "scorecard": get_scorecard(user_id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Abrufen der Scorecard: {str(e)}")


# ----------------------------------------------------------------------
# User-Verwaltung
# ----------------------------------------------------------------------

@app.get("/users")
async def list_users():
    """Listet alle Benutzer auf"""
    try:
        users = get_all_users()
        return {"users": users}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Abrufen der Benutzer: {str(e)}")


@app.delete("/users/{user_id}")
async def remove_user(user_id: int):
    """Löscht einen Benutzer und ALLE seine Daten (Vokabeln, Satzwertungen, Fortschritt, Scorecard)"""
    try:
        if not delete_user(user_id):
            raise HTTPException(status_code=404, detail="Benutzer nicht gefunden.")
        return {"status": "deleted", "user_id": user_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Löschen des Benutzers: {str(e)}")


@app.get("/user-data/{user_id}")
async def get_user_data_overview(user_id: int):
    """
    Daten-Übersicht eines Benutzers: Anzahl Vokabeln, Sätze, Scorecard-Läufe, Fortschritt.
    """
    try:
        import sqlite3
        from database.schema import get_db_connection, DB_FILE
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM vocabulary WHERE user_id = ?", (user_id,))
        vocab_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM sentences WHERE user_id = ?", (user_id,))
        sentence_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM mistake_hunts WHERE user_id = ?", (user_id,))
        hunt_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM progress WHERE user_id = ?", (user_id,))
        progress_count = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            "user_id": user_id,
            "vocabulary": vocab_count,
            "sentences": sentence_count,
            "mistake_hunts": hunt_count,
            "progress_entries": progress_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fehler beim Abrufen der Daten: {str(e)}")