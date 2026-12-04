"""
Testdatei für die gesamte LingoLab-Anwendung
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/..")

from ai.grammar_checker import grammar_checker
from database.schema import init_database, add_user, add_sentence, get_daily_stats

def test_database():
    """Testet die Datenbankfunktionen"""
    print("Testing database functions...")
    
    # Initialisiere die Datenbank
    init_database()
    
    # Füge einen Benutzer hinzu
    user_id = add_user("Max Mustermann")
    print(f"Neuer Benutzer erstellt mit ID: {user_id}")
    
    # Teste Satzprüfung
    result = grammar_checker.check_sentence("I watched a movie")
    print(f"KI-Prüfung: {result}")
    
    # Speichere einen Satz
    sentence_id = add_sentence(
        user_id=user_id,
        original_sentence="I watched a movie",
        correction="I watch a movie",
        explanation="Im Present Simple wird das Verb nicht mit -ed verwendet.",
        exercise="Schreibe den folgenden Satz korrekt: Falsch: 'I watched a movie' Richtig: ____________________",
        is_correct=False
    )
    
    print(f"Satz gespeichert mit ID: {sentence_id}")
    
    # Hole Statistiken
    stats = get_daily_stats(user_id)
    print(f"Statistiken: {stats}")

def test_grammar_checker():
    """Testet die Grammatikprüfung"""
    print("\nTesting grammar checker...")
    
    # Teste verschiedene Sätze
    test_sentences = [
        "I go to school",
        "I watched a movie", 
        "He goes to school",
        "She went to school"
    ]
    
    for sentence in test_sentences:
        result = grammar_checker.check_sentence(sentence)
        print(f"Satz: {sentence}")
        print(f"Ergebnis: {result['explanation'][:100]}...")
        print()

if __name__ == "__main__":
    test_database()
    test_grammar_checker()
    print("\nAlle Tests abgeschlossen!")