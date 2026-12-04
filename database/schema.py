"""
Datenbank-Schema für LingoLab
"""

import sqlite3
import os
from datetime import datetime, timedelta

# Datenbank-Datei (im Ordner neben dieser Datei -> persistiert über den Docker-Volumen-Mount)
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lingolab.db")

def init_database():
    """Initialisiert die Datenbank und erstellt die Tabellen"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Tabelle für Benutzer (Schüler)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Tabelle für Sätze
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sentences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            original_sentence TEXT NOT NULL,
            correction TEXT,
            explanation TEXT,
            exercise TEXT,
            is_correct BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Tabelle für Fortschritte
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            date DATE NOT NULL,
            correct_sentences INTEGER DEFAULT 0,
            incorrect_sentences INTEGER DEFAULT 0,
            total_sentences INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Tabelle für Vokabeln
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vocabulary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            english_word TEXT NOT NULL,
            german_translation TEXT NOT NULL,
            sentence TEXT,
            correct_count INTEGER DEFAULT 0,
            incorrect_count INTEGER DEFAULT 0,
            last_quizzed_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Tabelle für "Fehler finden"-Läufe (Basis der Scorecard)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS mistake_hunts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            date DATE NOT NULL,
            score INTEGER NOT NULL DEFAULT 0,
            possible_score INTEGER NOT NULL DEFAULT 0,
            found INTEGER NOT NULL DEFAULT 0,
            missed INTEGER NOT NULL DEFAULT 0,
            false_clicks INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    conn.commit()
    conn.close()

def get_db_connection():
    """Erstellt eine neue Datenbankverbindung"""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # Um auf Spalten per Name zuzugreifen
    return conn

def add_user(name):
    """Fügt einen neuen Benutzer (Schüler) hinzu"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("INSERT INTO users (name) VALUES (?)", (name,))
    user_id = cursor.lastrowid
    
    conn.commit()
    conn.close()
    
    return user_id

def add_sentence(user_id, original_sentence, correction, explanation, exercise, is_correct):
    """Fügt einen neuen Satz zur Datenbank hinzu"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO sentences (user_id, original_sentence, correction, explanation, exercise, is_correct)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, original_sentence, correction, explanation, exercise, is_correct))
    
    sentence_id = cursor.lastrowid
    
    conn.commit()
    conn.close()
    
    return sentence_id

def get_user_progress(user_id, date=None):
    """Ruft den Fortschritt eines Benutzers ab"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if date is None:
        # Aktuellen Tag verwenden
        date = datetime.now().date()
    
    cursor.execute('''
        SELECT * FROM progress 
        WHERE user_id = ? AND date = ?
    ''', (user_id, date))
    
    progress = cursor.fetchone()
    
    conn.close()
    
    return progress

def update_user_progress(user_id, correct_sentences=0, incorrect_sentences=0):
    """Aktualisiert den Fortschritt eines Benutzers"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    today = datetime.now().date()
    
    # Prüfen, ob ein Eintrag für heute existiert
    cursor.execute('''
        SELECT * FROM progress 
        WHERE user_id = ? AND date = ?
    ''', (user_id, today))
    
    existing_progress = cursor.fetchone()
    
    if existing_progress:
        # Fortschritt aktualisieren
        total_sentences = existing_progress['total_sentences'] + correct_sentences + incorrect_sentences
        correct_count = existing_progress['correct_sentences'] + correct_sentences
        incorrect_count = existing_progress['incorrect_sentences'] + incorrect_sentences
        
        cursor.execute('''
            UPDATE progress 
            SET correct_sentences = ?, incorrect_sentences = ?, total_sentences = ?
            WHERE user_id = ? AND date = ?
        ''', (correct_count, incorrect_count, total_sentences, user_id, today))
    else:
        # Neuen Eintrag erstellen
        total_sentences = correct_sentences + incorrect_sentences
        cursor.execute('''
            INSERT INTO progress (user_id, date, correct_sentences, incorrect_sentences, total_sentences)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, today, correct_sentences, incorrect_sentences, total_sentences))
    
    conn.commit()
    conn.close()

def get_daily_stats(user_id):
    """Ruft tägliche Statistiken für einen Benutzer ab"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Letzte 7 Tage
    cursor.execute('''
        SELECT date, correct_sentences, incorrect_sentences, total_sentences 
        FROM progress 
        WHERE user_id = ? 
        ORDER BY date DESC 
        LIMIT 7
    ''', (user_id,))
    
    stats = cursor.fetchall()
    conn.close()
    
    return [dict(stat) for stat in stats]

def add_vocabulary(user_id, english_word, german_translation):
    """Fügt eine neue Vokabel hinzu"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO vocabulary (user_id, english_word, german_translation)
        VALUES (?, ?, ?)
    ''', (user_id, english_word.strip(), german_translation.strip()))
    
    vocab_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return vocab_id

def get_vocabulary(user_id, scope="all", limit=200):
    """
    Ruft Vokabeln eines Benutzers ab (neueste zuerst).
    scope: "all" | "week" (letzte 7 Tage) | "two_weeks" (letzte 14 Tage)
           | "new" (noch nie abgefragt) | "wrong" (mindestens einmal falsch)
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT id, english_word, german_translation, sentence,
               correct_count, incorrect_count, last_quizzed_at, created_at
        FROM vocabulary WHERE user_id = ?
    """
    params = [user_id]
    
    if scope == "week":
        query += " AND created_at >= datetime('now', '-7 days')"
    elif scope == "two_weeks":
        query += " AND created_at >= datetime('now', '-14 days')"
    elif scope == "new":
        query += " AND last_quizzed_at IS NULL"
    elif scope == "wrong":
        query += " AND incorrect_count > correct_count"
    
    query += " ORDER BY created_at DESC, id DESC LIMIT ?"
    params.append(limit)
    
    cursor.execute(query, params)
    words = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return words

def delete_vocabulary(vocab_id):
    """Löscht eine Vokabel"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM vocabulary WHERE id = ?", (vocab_id,))
    deleted = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted > 0

def set_vocabulary_sentence(vocab_id, sentence):
    """Speichert einen generierten Beispielsatz (Cache für den Satzbau-Modus)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE vocabulary SET sentence = ? WHERE id = ?", (sentence, vocab_id))
    conn.commit()
    conn.close()

def record_quiz_result(vocab_id, correct):
    """
    Aktualisiert die Quiz-Statistik einer Vokabel.
    Gibt True zurück, wenn die Vokabel neu gelernt wurde
    (vorher noch nie abgefragt) — wird für die Fortschritts-Statistik genutzt.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT last_quizzed_at FROM vocabulary WHERE id = ?", (vocab_id,))
    row = cursor.fetchone()
    first_time = bool(row and row["last_quizzed_at"] is None)
    
    if correct:
        cursor.execute('''
            UPDATE vocabulary
            SET correct_count = correct_count + 1, last_quizzed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (vocab_id,))
    else:
        cursor.execute('''
            UPDATE vocabulary
            SET incorrect_count = incorrect_count + 1, last_quizzed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (vocab_id,))
    
    conn.commit()
    conn.close()
    
    return first_time

def record_mistake_hunt(user_id, score, possible_score, found, missed, false_clicks):
    """
    Speichert einen "Fehler finden"-Lauf für die Scorecard.
    Score und Fehlerstatistik werden pro Lauf (ein Satz) erfasst.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    today = datetime.now().date().isoformat()
    
    cursor.execute('''
        INSERT INTO mistake_hunts
            (user_id, date, score, possible_score, found, missed, false_clicks)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, today, score, possible_score, found, missed, false_clicks))
    
    conn.commit()
    conn.close()

def get_scorecard(user_id):
    """
    Scorecard eines Benutzers:
    - today:      Punkte/Bestleistung/Sitzungen von heute
    - week:       gleiche Kennzahlen für die letzten 7 Tage (inkl. heute)
    - all_time:   gesamt
    - recent_days: pro Tag der letzten 7 Tage (Tage ohne Lauf = 0)
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    today = datetime.now().date()
    week_start = today - timedelta(days=6)
    today_s = today.isoformat()
    week_start_s = week_start.isoformat()
    
    def _rows(where, params):
        cursor.execute(
            f"SELECT score, possible_score, found, missed, false_clicks "
            f"FROM mistake_hunts WHERE user_id = ? AND {where}",
            (user_id,) + params
        )
        return cursor.fetchall()
    
    def _aggregate(rows):
        total = sum(r["score"] for r in rows)
        best = max((r["score"] for r in rows), default=0)
        found = sum(r["found"] for r in rows)
        missed = sum(r["missed"] for r in rows)
        false_clicks = sum(r["false_clicks"] for r in rows)
        accuracy = round(100 * found / (found + missed)) if (found + missed) else None
        return {
            "total": total,
            "best": best,
            "sessions": len(rows),
            "found": found,
            "missed": missed,
            "false_clicks": false_clicks,
            "accuracy": accuracy
        }
    
    cursor.execute('''
        SELECT date, SUM(score) AS total, MAX(score) AS best, COUNT(*) AS sessions
        FROM mistake_hunts
        WHERE user_id = ? AND date >= ?
        GROUP BY date
    ''', (user_id, week_start_s))
    per_day = {row["date"]: dict(row) for row in cursor.fetchall()}
    
    today_rows = _rows("date = ?", (today_s,))
    week_rows = _rows("date >= ?", (week_start_s,))
    all_time_rows = _rows("1=1", ())
    
    conn.close()
    
    recent_days = []
    for i in range(7):
        d = week_start + timedelta(days=i)
        ds = d.isoformat()
        entry = per_day.get(ds, {"total": 0, "best": 0, "sessions": 0})
        recent_days.append({
            "date": ds,
            "total": entry["total"],
            "best": entry["best"],
            "sessions": entry["sessions"]
        })
    
    # Bester Tag der letzten 7 Tage (für die "Top-Tagesleistung"-Anzeige)
    best_day = max(recent_days, key=lambda d: d["total"])
    best_day = best_day if best_day["total"] > 0 else None
    
    return {
        "today": _aggregate(today_rows),
        "week": _aggregate(week_rows),
        "all_time": _aggregate(all_time_rows),
        "recent_days": recent_days,
        "best_day": best_day
    }

def delete_all_vocabulary(user_id):
    """Löscht alle Vokabeln eines Benutzers. Gibt Anzahl gelöschter Einträge zurück."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM vocabulary WHERE user_id = ?", (user_id,))
    deleted = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted

def get_all_users():
    """Gibt alle Benutzer zurück (id, name, created_at)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, created_at FROM users ORDER BY created_at DESC")
    users = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return users

def delete_user(user_id):
    """Löscht einen Benutzer und ALLE seine Daten (Vokabeln, Sätze, Fortschritt, Fehlerjagden)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    
    # Alle verknüpften Daten explizit löschen (Cascade ist im Schema nicht definiert)
    cursor.execute("DELETE FROM vocabulary WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM sentences WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM progress WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM mistake_hunts WHERE user_id = ?", (user_id,))
    
    # Benutzer selbst löschen
    cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
    deleted = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted > 0

# Initialisiere die Datenbank beim Import
init_database()