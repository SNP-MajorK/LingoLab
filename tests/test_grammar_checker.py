"""
Testdatei für die GrammarChecker-Klasse
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/..")

from ai.grammar_checker import grammar_checker

def test_basic_functionality():
    """Testet die grundlegende Funktionalität"""
    print("Testing basic functionality...")
    
    # Teste einen korrekten Satz
    result = grammar_checker.check_sentence("I go to school")
    print(f"Korrekter Satz: {result}")
    
    # Teste einen falschen Satz
    result = grammar_checker.check_sentence("I watched a movie")
    print(f"Falscher Satz: {result}")
    
    # Teste einen anderen falschen Satz
    result = grammar_checker.check_sentence("He goes to school")
    print(f"Zweiter falscher Satz: {result}")

def test_edge_cases():
    """Testet Randfälle"""
    print("\nTesting edge cases...")
    
    # Leerer Satz
    result = grammar_checker.check_sentence("")
    print(f"Leerer Satz: {result}")
    
    # None-Wert
    result = grammar_checker.check_sentence(None)
    print(f"None-Wert: {result}")

if __name__ == "__main__":
    test_basic_functionality()
    test_edge_cases()
    print("\nAlle Tests abgeschlossen!")