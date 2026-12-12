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
- Der Satz muss ein SINNVOLLER englischer Alltagssatz sein, den ein Kind versteht.
  Das Vokabelwort muss grammatisch korrekt eingebaut sein (Artikel beachten:
  "a water" und "a hot" sind falsch; Unzählbares wie water/money/music und
  Adjektive wie hot/cold ohne "a" verwenden).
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
        # Nur Wörter (keine Zahl/kein Pronomen), damit "a" immer passt.
        "broken": "I {goes} to school and eat the {w} at {brekfast}.",
        "correct": "I go to school and eat the {w} at breakfast.",
        "errors": [
            {"word": "goes", "correct": "go", "type": "grammar"},
            {"word": "brekfast", "correct": "breakfast", "type": "spelling"},
        ],
    },
    {
        # Singular-Zählbares, das in einen Rucksack passt.
        "broken": "There {have} a {w} in her {backpak}.",
        "correct": "There is a {w} in her backpack.",
        "errors": [
            {"word": "have", "correct": "has", "type": "grammar"},
            {"word": "backpak", "correct": "backpack", "type": "spelling"},
        ],
    },
    {
        # Nur Wörter (keine Zahl/kein Pronomen), damit "a" immer passt.
        "broken": "My {broder} play with the {w} in the {gardin}.",
        "correct": "My brother plays with the {w} in the garden.",
        "errors": [
            {"word": "broder", "correct": "brother", "type": "spelling"},
            {"word": "play", "correct": "plays", "type": "grammar"},
        ],
    },
    {
        # Nur Tiere — Tierhandlung.
        "broken": "We {goes} to the pet store and buy a {w} {yesterdai}.",
        "correct": "We went to the pet store and bought a {w} yesterday.",
        "errors": [
            {"word": "goes", "correct": "went", "type": "grammar"},
            {"word": "buy", "correct": "bought", "type": "grammar"},
            {"word": "yesterdai", "correct": "yesterday", "type": "spelling"},
        ],
    },
    {
        # Nur Wörter (keine Zahl/kein Pronomen), damit "a" immer passt.
        "broken": "The {w} {are} under the {desck} at school.",
        "correct": "The {w} is under the desk at school.",
        "errors": [
            {"word": "are", "correct": "is", "type": "grammar"},
            {"word": "desck", "correct": "desk", "type": "spelling"},
        ],
    },
]

# Adjektive/Unzählbares, die nicht mit "a" stehen ("a water", "a hot") —
# und alles, was semantisch nicht zu "eat the ..." oder "play with the ..." passt.
_NONCOUNT_OR_ADJ = {
    "water", "milk", "juice", "tea", "coffee", "bread", "butter", "cheese",
    "rice", "meat", "fish", "money", "music", "homework", "housework",
    "weather", "hair", "makeup", "hot", "cold", "big", "small", "good",
    "bad", "new", "old", "happy", "sad", "fast", "slow", "easy",
    "difficult", "beautiful", "cool", "nice", "fun", "interesting",
    "boring", "great", "fine", "okay", "clean", "dirty", "long", "short",
    "young", "strong", "weak", "right", "wrong", "early", "late", "busy",
    "hungry", "thirsty", "tired", "ill", "sick", "sleepy", "angry", "afraid",
    "high", "low", "tall", "fat", "thin", "heavy", "light", "ugly", "pretty",
    "warm", "cool", "dry", "wet", "dark", "bright", "quiet", "loud", "sweet",
    "sour", "bitter", "favourite", "favorite",
}

# Unzählbares (Getränke/Essen) — passt in "There is some ...".
_UNCOUNTABLE = {"water", "milk", "juice", "tea", "coffee", "bread", "butter",
                "cheese", "rice", "meat", "fish", "money", "music",
                "homework", "housework", "weather", "hair", "makeup"}

# Farben: nie Subjekt ("the red is under the desk"), als Essen ok ("an orange")
_COLORS = {"red", "blue", "green", "yellow", "black", "white", "pink",
           "purple", "brown", "grey", "gray"}

# Verben (Grundform): in keinem Satzbaustein als Nomen sinnvoll ("eat the run").
_VERBS = {
    "run", "runs", "jump", "jumps", "swim", "swims", "play", "plays",
    "read", "reads", "write", "writes", "sing", "sings", "dance", "dances",
    "eat", "eats", "drink", "drinks", "sleep", "sleeps", "walk", "walks",
    "ride", "rides", "fly", "flies", "draw", "draws", "cook", "cooks",
    "clean", "cleans", "wash", "washes", "talk", "talks", "listen", "listens",
    "learn", "learns", "work", "works", "shop", "shops", "skate", "skates",
    "ski", "skis", "climb", "climbs", "kick", "kicks", "catch", "catches",
    "throw", "throws", "sleep in", "get up", "wake up", "brush", "brushes",
    "have", "has", "be", "am", "is", "are", "do", "does", "go", "goes",
    "come", "comes", "take", "takes", "give", "gives", "make", "makes",
    "say", "says", "tell", "tells", "ask", "asks", "answer", "answers",
    "help", "helps", "open", "opens", "close", "closes", "turn", "turns",
    "sit", "sits", "stand", "stands", "wait", "waits", "call", "calls",
    "count", "counts", "spell", "spells", "translate", "translates",
    # aus der 6.-Klasse-Liste als Verb gebraucht:
    "like", "likes", "love", "loves", "hate", "hates", "want", "wants",
    "drive", "drives", "stop", "stops", "look", "looks", "see", "sees",
    "hear", "hears", "speak", "speaks", "paint", "paints", "buy", "buys",
    "sell", "sells", "put", "puts", "get", "gets", "find", "finds",
    "lose", "loses", "keep", "keeps", "fix", "fixes", "start", "starts",
    "finish", "finishes", "begin", "begins", "end", "ends", "break", "breaks",
    "close", "closes", "open", "opens", "turn", "turns", "wear", "wears",
}

# Kommt in den Tier-/Rucksack-Vorlagen ("There is a study in her backpack")
# als Substantiv nicht vor — wie "study" falsch aussortiert werden.
_FAKE_NOUNS = {"study"}

# Verben, die sinnvoll ein Objekt wie "my homework" tragen.
_HOMEWORK_VERBS = {
    "do", "does", "make", "makes", "write", "writes", "read", "reads",
    "finish", "finishes", "begin", "begins", "start", "starts", "end",
    "ends", "check", "checks", "learn", "learns", "study", "studies",
}

# Verben, die ohne Objekt ("I sell in class") sinnlos wirken — sie bekommen
# ein konkretes Schulalltags-Objekt.
_SCHOOLOBJ_VERBS = {
    "sell", "sells", "buy", "buys", "take", "takes", "bring", "brings",
    "carry", "carries", "hold", "holds", "show", "shows", "hide", "hides",
    "pack", "packs", "find", "finds", "lose", "loses", "keep", "keeps",
    "break", "breaks", "catch", "catches", "throw", "throws", "kick",
    "kicks", "turn", "turns", "call", "calls", "count", "counts",
    "spell", "spells", "translate", "translates", "hear", "hears",
}

# Verben, die sinnvoll ein Zimmer/Haus als Objekt tragen.
_CHORE_VERBS = {
    "clean", "cleans", "tidy", "tidies", "wash", "washes", "open",
    "opens", "close", "closes", "fix", "fixes", "paint", "paints",
    "decorate", "decorates", "furnish", "furnishes",
}

# Verben, die sinnvoll "to school" verbinden ("I ride to school"). Alles
# andere in _VERBS (find, open, end, ...) würde dort Unsinn ergeben.
_MOTION_VERBS = {
    "go", "goes", "come", "comes", "walk", "walks", "run", "runs",
    "ride", "rides", "fly", "flies", "skate", "skates", "ski", "skis",
    "drive", "drives", "hurry", "hurries", "cycle", "cycles",
    "travel", "travels", "move", "moves",
}

# Zahlen/Orte/Kleidung/Uhrzeiten: in keinem der Satzbausteine sinnvoll.
_OBVIOUSLY_ODD = {
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "twenty",
    "thirty", "forty", "fifty", "hundred", "first", "second", "third",
    "home", "house", "school", "street", "road", "way", "garden", "park",
    "bedroom", "kitchen", "bathroom", "classroom", "library", "station",
    "shirt", "t-shirt", "tshirt", "trousers", "pants", "jeans", "shorts",
    "shoes", "shoe", "socks", "sock", "jacket", "coat", "dress", "skirt",
    "hat", "cap", "scarf", "gloves", "suit", "uniform", "pyjamas",
    "o'clock", "time", "morning", "noon", "afternoon", "evening", "night",
    "midnight", "today", "tomorrow", "yesterday", "week", "month", "year",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
    "sunday", "january", "february", "march", "april", "june", "july",
    "august", "september", "october", "november", "december",
    "spring", "summer", "autumn", "winter", "season",
    # Präpositionen, Konjunktionen und Abstraktes — kein zählbarer Gegenstand:
    "on", "in", "under", "over", "between", "next to", "behind", "near",
    "far", "at", "by", "with", "without", "for", "from", "to", "of", "and",
    "but", "or", "because", "so", "if", "then", "now", "here", "there",
    "left", "right", "straight", "may", "must", "can", "will", "shall",
    "hour", "minute", "number", "colour", "color", "way", "break", "end",
    "start", "finish", "begin", "time", "schwer",
    # Zahlen: kein Gegenstand für Rucksack/Schreibtisch.
    "one","two","three","four","five","six","seven","eight","nine","ten",
    "eleven","twelve","thirteen","fourteen","fifteen","sixteen","seventeen",
    "eighteen","nineteen","twenty","thirty","forty","fifty","hundred",
    # Wetterwörter und Zustände (sind teils auch Adjektive).
    "rainy","sunny","cloudy","windy","snowy","foggy","stormy","closed",
    "in front of", "opposite", "across from", "near to", "into", "onto",
    # Mahlzeiten: weder "a breakfast in her backpack" noch "eat the breakfast".
    "breakfast", "lunch", "dinner",
}

# Nur Essbares/Trinkbares passt in "eat the {w}".
_EATABLE = _NONCOUNT_OR_ADJ | {
    # Tiere, die Nutztiere sind und nicht als Streicheltier durchgehen:
    "cow", "sheep", "pig", "duck", "chicken",
    "apple", "apples", "banana", "bananas", "egg", "eggs", "cake", "cookie",
    "cookies", "sandwich", "sandwiches", "pizza", "pasta", "soup", "salad",
    "ice cream", "breakfast", "lunch", "dinner", "food", "fruit", "vegetable",
    "vegetables", "tomato", "potato", "carrot", "carrots", "chicken",
    "pancake", "pancakes", "waffle", "waffles", "cereal", "yogurt",
    "chocolate", "sweet", "sweets", "candy", "candies", "popcorn", "crisps",
    "chips", "nut", "nuts", "grapes", "pear", "pears", "peach", "peaches",
    "strawberry", "strawberries", "lemon", "lemons", "muffin", "muffins",
}

# "play with the ..." ist wörtlich gemeint: nur Spielzeug/Tiere.
_PLAYABLE = {
    "ball", "balls", "doll", "dolls", "toy", "toys", "game", "games",
    "bike", "bicycle", "car", "cars", "train", "trains", "plane", "planes",
    "robot", "robots", "puppet", "puppets", "bear", "teddy bear", "kitten",
    "cat", "cats", "dog", "dogs", "puppy", "puppies", "rabbit", "rabbits",
    "horse", "horses", "monkey", "monkeys", "elephant", "elephants",
    "watch", "clock", "skateboard", "kite", "kites", "balloon", "balloons",
    "puzzle", "puzzles", "card", "cards", "football", "basketball", "tennis",
    "computer", "tablet", "phone", "mobile phone", "drum", "guitar", "piano",
    "scooter", "marbles", "lego", "blocks", "crayon", "crayons", "bike helmet",
    # Uhr und Lampe sind in der Vokabelliste, aber kein Spielzeug:
}
_PLAYABLE.discard("clock")


# Verben mit unregelmäßiger 3. Person ("does"): greifen im Generik-Fallback.
_IRREGULAR_DOES = {"have", "has", "be", "am", "is", "are"}

# Tiere für die Tierhandlungs-Vorlage.
_ANIMALS = {"dog", "cat", "fish", "bird", "hamster", "rabbit", "mouse",
            "guinea pig", "turtle", "lizard", "snake", "parrot", "pony",
            "horse", "gecko", "hermit crab"}

# Dinge, die zu groß/zu fest sind für "a {w} in her backpack" oder
# "the {w} is under the desk" (Gebäude, Räume, Orte, Natur, Himmelskörper).
_BIG_THINGS = {
    "house", "home", "school", "classroom", "bedroom", "kitchen", "bathroom",
    "living room", "room", "garden", "park", "farm", "zoo", "street", "road",
    "library", "station", "shop", "village", "city", "town", "country",
    "table", "chair", "bed", "door", "window", "wall", "floor", "roof",
    "desk", "tree", "grass", "sun", "moon", "star", "sky", "cloud", "rain",
    "snow", "wind", "sea", "lake", "river", "mountain", "hill", "field",
    "car", "bus", "lorry", "truck", "bike", "bicycle", "motorbike", "plane",
    "ship", "boat", "train",
}

# Kategorien für den Generik-Fallback: Wortart → Satzmuster.
_ADJECTIVES = {"hot", "cold", "warm", "cool", "big", "small", "long", "short",
               "high", "low", "tall", "fat", "thin", "heavy", "light", "old",
               "young", "new", "good", "bad", "beautiful", "ugly", "clean",
               "dirty", "easy", "difficult", "schwer", "right", "wrong",
               "open", "closed", "hungry", "thirsty", "tired", "happy", "sad",
               "nice", "fun", "great", "fine", "okay", "interesting", "boring",
               "early", "late", "busy", "strong", "weak", "pretty", "sweet"}

# Unzählbares (Getränke, Lebensmittel): "some {w}", nie "a {w}".
_UNCOUNTABLE = {"bread", "cheese", "milk", "water", "juice", "tea", "coffee",
                "butter", "jam", "meat", "rice", "soup", "salad", "food",
                "sugar", "salt", "flour", "honey", "chocolate", "cereal"}
_DRINKS = {"milk", "water", "juice", "tea", "coffee", "lemonade", "soup"}

# Orte: "go to the {w}", nie als Gegenstand.
_PLACES = {"house", "home", "school", "classroom", "bedroom", "kitchen",
           "bathroom", "living room", "room", "garden", "park", "farm", "zoo",
           "street", "road", "library", "station", "shop", "village", "city",
           "town", "country"}

# Satzmuster für den Rest der Wortarten (Möbel, Wetter, Präpositionen, Zeit).
_WEATHER_ADJ = {"sunny", "rainy", "windy", "cloudy", "stormy", "foggy",
                "snowy"}

# Himmelskörper/Luft: eigene Sätze, kein "when it is {w}".
_SKY = {"sun", "moon", "star", "sky", "cloud"}

_WEATHER_NOUN = {"rain", "snow", "wind", "ice", "fog"}

_PREPS = {"on", "in", "under", "over", "between", "next to", "behind",
          "in front of", "near"}

_DIRECTION = {"far", "left", "right", "straight", "up", "down", "through",
              "across", "along"}

_TIMEWORDS = {"now", "hour", "minute", "second", "time", "noon", "midnight",
              "breakfast", "lunch", "dinner", "may", "number", "colour",
              "color", "way"}

_FURNITURE = {"door", "window", "wall", "floor", "roof", "bed", "chair",
              "table", "desk", "lamp", "sofa", "carpet", "curtain", "shelf",
              "picture", "mirror", "wardrobe", "cupboard"}

_NATURE = {"tree", "grass", "flower", "leaf", "leaves", "stone", "rock",
           "hill", "lake", "sea", "river", "beach", "forest", "wood"}

_DAYS = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
         "sunday"}

_TIMES_MONTHS = {"january", "february", "march", "april", "may", "june",
                 "july", "august", "september", "october", "november",
                 "december", "spring", "summer", "autumn", "winter"}

_NUMBERS = {"one", "two", "three", "four", "five", "six", "seven", "eight",
            "nine", "ten", "eleven", "twelve", "thirteen", "fourteen",
            "fifteen", "sixteen", "seventeen", "eighteen", "nineteen",
            "twenty", "thirty", "forty", "fifty", "hundred", "first", "third"}

_TIMES = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
          "sunday", "january", "february", "march", "april", "june", "july",
          "august", "september", "october", "november", "december",
          "morning", "afternoon", "evening", "night", "today", "tomorrow",
          "yesterday", "spring", "summer", "autumn", "winter"}

# Große/lebende Dinge, die aber noch unter einen Schreibtisch oder in einen
# Rucksack passen (Tiere) — für das Unter-dem-Schreibtisch-Template erlaubt.
_UNDER_DESK_OK = {"cat", "cats", "dog", "dogs", "mouse", "bird", "fish",
                  "rabbit", "hamster", "snake", "lizard", "turtle", "frog",
                  "horse", "cow", "sheep", "pig", "duck", "chicken", "hen",
                  "goat", "donkey", "pony"}

# Personen: in keinem Satzbaustein als "the/some {w}"-Objekt sinnvoll.
_PEOPLE = {"sister", "brother", "mother", "father", "mum", "mom", "dad",
           "parents", "teacher", "friend", "friends", "boy", "girl", "baby",
           "children", "people", "man", "woman", "family", "grandma",
           "grandpa", "aunt", "uncle", "cousin", "sisters", "brothers",
           "pupil", "pupils", "student", "students", "grandmother",
           "grandfather", "children", "kids", "neighbour", "neighbor"}


def _template_fits(tpl: Dict, word: str) -> bool:
    """Ein Template passt nur, wenn das Vokabelwort dort grammatisch UND
    inhaltlich sinnvoll steht (kein 'eat the water', kein 'play with the money')."""
    w = word.lower().strip()
    if "{w}" not in tpl["correct"]:
        return True
    if w in _OBVIOUSLY_ODD or w in _FAKE_NOUNS or w in _VERBS:
        return False
    correct = tpl["correct"]
    needs_a = " a {w}" in correct
    # Alles, was nicht physisch als kleiner Gegenstand taugt (Gebäude, Orte,
    # Möbel, Natur), passt weder in "a {w} in her backpack" noch in
    # "the {w} is under the desk".
    if w in _BIG_THINGS and w not in _UNDER_DESK_OK:
        return False
    if needs_a and (w in _NONCOUNT_OR_ADJ or w.endswith("ing")):
        return False
    # Plural-Wörter ("shoes") passen nicht in Singular-Artikel-Sätze.
    if needs_a and w.endswith("s") and not w.endswith(("ss", "us")):
        return False
    # Inhalts-Check: Essbares ins Ess-Template, Spielbares ins Spiel-Template.
    if "eat the {w}" in correct:
        return w in _EATABLE - _NONCOUNT_OR_ADJ
    if "plays with the {w}" in correct:
        return w in _PLAYABLE
    # Tierhandlung-Vorlage: nur Tiere (Singular, damit "a" passt)
    if "pet store" in correct:
        return w in _ANIMALS and not w.endswith("s")
    # "The {w} is/are under the desk": nur Dinge, die dort liegen können —
    # kein Essen, keine Personen, keine Orte, keine Adjektive.
    if "The {w} is under" in correct:
        # Singular-Zählbares, das unter einen Schreibtisch passt.
        return (w not in _EATABLE and w not in _NONCOUNT_OR_ADJ
                and w not in _COLORS and w not in _OBVIOUSLY_ODD
                and w not in _VERBS and w not in _PEOPLE
                and not w.endswith("ing")
                and w not in {"desk", "bike", "skateboard", "scooter"})
    # Plural-Wörter ("shoes") vertragen das Unter-dem-Schreibtisch-Template:
    # dort ist "The shoes are under the desk" sogar die korrekte Form.
    if w.endswith("s") and not w.endswith(("ss", "us")):
        return (w in _EATABLE or w in _PLAYABLE)
    # Das Unter-dem-Schreibtisch-Template beugt vor ("The cat are" -> "is"),
    # deshalb darf hier nur ein Singular-Wort stehen.
    if "{are}" in tpl["broken"]:
        return False
    # "There is some {w} in her backpack": nur kleine Dinge, die in einen
    # Rucksack passen (kein Gebäude, keine Orte, keine Verben).
    # "There is a {w} in her backpack": Singular-Zählbares, klein genug für
    # einen Rucksack (kein Gebäude/Ort/Möbel, keine Person, kein Verb).
    if "There is a {w}" in correct:
        return (w not in _NONCOUNT_OR_ADJ and w not in _COLORS
                and w not in _OBVIOUSLY_ODD and w not in _VERBS
                and w not in _PEOPLE and not w.endswith("ing")
                and w not in {"desk", "bike", "skateboard", "scooter"})
    return True


def _generic_exercise(word: str) -> Optional[Dict]:
    """Universell gültiger Satz für Wörter, in keine Vorlage sie passen."""
    w = word.lower().strip()
    # "does" vor "have"/"be" würde den Sinn zerstören -> "do" als Korrektur
    fix = "do" if w in _IRREGULAR_DOES else "does"

    variants = []
    if w in _VERBS:
        # Verben: als Tätigkeitswort einsetzen. Das "zur Schule"-Muster passt
        # nur zu Fortbewegungsverben — für alle anderen ("I find to school")
        # wäre der Satz Unsinn, die nutzen die Schulranzen-Muster unten.
        verb = word
        if verb.lower().endswith("y") and verb[-2:-1].lower() not in "aeiou":
            third = verb[:-1] + "ies"          # fly -> flies, study -> studies
        elif verb.endswith(("s", "o", "ch", "sh", "x")):
            third = verb + "es"                # go -> goes, wash -> washes
        else:
            third = verb + "s"
        if verb.lower() in {"like", "likes", "love", "loves", "hate",
                             "hates", "want", "wants"}:
            # Gefühls-/Wunschverben brauchen ein Objekt ("I like my class"),
            # "I like in class" oder "I like to school" ist kein Kindersatz.
            variants += [
                (f"I {verb} my class becuse the teacher is nice.",
                 f"I {verb} my class because the teacher is nice.",
                 [("becuse", "because", "spelling"), ("teacher", "teacher", "spelling")]),
                (f"She {third} recess and we play fotball then.",
                 f"She {third} recess and we play football then.",
                 [("recess", "recess", "spelling"), ("fotball", "football", "spelling")]),
            ]
        elif verb.lower() in _MOTION_VERBS:
            variants += [
                (f"I {verb} to school evry dai.",
                 f"I {verb} to school every day.",
                 [("evry", "every", "spelling"), ("dai", "day", "spelling")]),
                (f"She {third} to school evry dai and she is never late.",
                 f"She {third} to school every day and she is never late.",
                 [("evry", "every", "spelling"), ("dai", "day", "spelling")]),
            ]
        elif verb.lower() in _HOMEWORK_VERBS:
            variants += [
                (f"I {verb} my homework evry dai and then I go to scool.",
                 f"I {verb} my homework every day and then I go to school.",
                 [("evry", "every", "spelling"), ("scool", "school", "spelling")]),
            ]
        elif verb.lower() in _CHORE_VERBS:
            variants += [
                (f"I {verb} my room evry Saturday becuse it is dirty.",
                 f"I {verb} my room every Saturday because it is dirty.",
                 [("evry", "every", "spelling"), ("becuse", "because", "spelling")]),
            ]
        elif verb.lower() in _SCHOOLOBJ_VERBS:
            # diese Verben brauchen ein konkretes Objekt ("I sell my toys")
            variants += [
                (f"I {verb} my toys to my freind becuse I am nice.",
                 f"I {verb} my toys to my friend because I am nice.",
                 [("freind", "friend", "spelling"), ("becuse", "because", "spelling")]),
                (f"She {third} her bag evry morning befor the lesson.",
                 f"She {third} her bag every morning before the lesson.",
                 [("evry", "every", "spelling"), ("befor", "before", "spelling")]),
            ]
        else:
            # generisches Tätigkeitswort: "in der Stunde" + "mit dem Freund"
            # passt zu fast jedem Verb und ergibt Alltagssätze.
            variants += [
                (f"I {verb} in class evry dai and the lesson is fun.",
                 f"I {verb} in class every day and the lesson is fun.",
                 [("evry", "every", "spelling"), ("lesson", "lesson", "spelling")]),
                (f"I {verb} with my freind afther school and we laugh a lot.",
                 f"I {verb} with my friend after school and we laugh a lot.",
                 [("freind", "friend", "spelling"), ("afther", "after", "spelling")]),
            ]
    elif w in _PEOPLE:
        him = "her" if w in {"mother", "mum", "mom", "grandmother", "aunt",
                             "sister", "girl", "woman", "teacheress"} else "him"
        variants += [
            (f"My {word} are very nice and I like {him} to.",
             f"My {word} is very nice and I like {him} too.",
             [("are", "is", "grammar"), ("to", "too", "spelling")]),
        ]
    elif w in _COLORS:
        variants += [
            (f"I like the {word} bag because it is realy nice.",
             f"I like the {word} bag because it is really nice.",
             [("realy", "really", "spelling"), ("nice", "nice", "spelling")]),
        ]
    elif w in _ADJECTIVES:
        variants += [
            (f"The boy is realy {word} and he plays evry day.",
             f"The boy is really {word} and he plays every day.",
             [("realy", "really", "spelling"), ("evry", "every", "spelling")]),
        ]
    elif w in _NUMBERS:
        variants += [
            (f"There are {word} book on the desck in my room.",
             f"There are {word} books on the desk in my room.",
             [("desck", "desk", "spelling"), ("book", "books", "grammar")]),
        ]
    elif w in _TIMES:
        if w in _TIMES_MONTHS or w in _DAYS:
            prep = "in" if w in _TIMES_MONTHS else "on"
            variants += [
                (f"I get up early {prep} {word} and I go to school afther breakfast.",
                 f"I get up early {prep} {word} and I go to school after breakfast.",
                 [("afther", "after", "spelling"), ("early", "early", "spelling")]),
            ]
        elif w == "morning":
            variants += [
                (f"I eat breakfast in the morning befor I go to scool.",
                 f"I eat breakfast in the morning before I go to school.",
                 [("befor", "before", "spelling"), ("scool", "school", "spelling")]),
            ]
        elif w == "night":
            variants += [
                (f"I read a book at night and then I go to beed.",
                 f"I read a book at night and then I go to bed.",
                 [("then", "then", "spelling"), ("beed", "bed", "spelling")]),
            ]
        else:  # today / tomorrow / yesterday
            if w == "yesterday":
                variants += [
                    (f"Yesterday I played fotball in the park with my freind.",
                     f"Yesterday I played football in the park with my friend.",
                     [("fotball", "football", "spelling"),
                      ("freind", "friend", "spelling")]),
                ]
            else:
                variants += [
                    (f"{word.capitalize()} I play fotball in the park with my freind.",
                     f"{word.capitalize()} I play football in the park with my friend.",
                     [("fotball", "football", "spelling"),
                      ("freind", "friend", "spelling")]),
                ]
    elif w in _WEATHER_ADJ:
        variants += [
            (f"I like to play outsid when it is {word} and the sun shines.",
             f"I like to play outside when it is {word} and the sun shines.",
             [("outsid", "outside", "spelling"), ("shines", "shines", "spelling")]),
        ]
    elif w in _SKY:
        variants += [
            (f"I look at the {word} in the sky and I think it is realy beutifull.",
             f"I look at the {word} in the sky and I think it is really beautiful.",
             [("realy", "really", "spelling"),
              ("beutifull", "beautiful", "spelling")]),
        ]
    elif w in _WEATHER_NOUN:
        variants += [
            (f"I do not like the {word} becuse I must stay insid.",
             f"I do not like the {word} because I must stay inside.",
             [("becuse", "because", "spelling"), ("insid", "inside", "spelling")]),
        ]
    elif w in _PREPS:
        variants += [
            (f"The cat sit {word} the table in my room evry dai.",
             f"The cat sits {word} the table in my room every day.",
             [("sit", "sits", "grammar"), ("dai", "day", "spelling")]),
        ]
    elif w in _DIRECTION:
        if w == "far":
            variants += [
                (f"The park is not far from my hous and I go there evry dai.",
                 f"The park is not far from my house and I go there every day.",
                 [("hous", "house", "spelling"), ("dai", "day", "spelling")]),
            ]
        elif w == "left":
            variants += [
                (f"Turn left at the corner and then walk strait to the scool.",
                 f"Turn left at the corner and then walk straight to the school.",
                 [("strait", "straight", "spelling"), ("scool", "school", "spelling")]),
            ]
        else:  # right / straight / up / down ...
            variants += [
                (f"Go {word} and then turn left, the scool is not far away.",
                 f"Go {word} and then turn left, the school is not far away.",
                 [("then", "then", "spelling"), ("scool", "school", "spelling")]),
            ]
    elif w in _TIMEWORDS:
        if w in {"breakfast", "lunch", "dinner"}:
            variants += [
                (f"I eat {word} at seven oclok and then I go to scool.",
                 f"I eat {word} at seven o'clock and then I go to school.",
                 [("oclok", "o'clock", "spelling"), ("scool", "school", "spelling")]),
            ]
        elif w in {"hour", "minute"}:
            variants += [
                (f"The lesson lasts one {word} and I listen very good.",
                 f"The lesson lasts one {word} and I listen very well.",
                 [("lasts", "lasts", "spelling"), ("good", "well", "grammar")]),
            ]
        elif w == "midnight":
            variants += [
                (f"At midnight I am alredee asleep in my beed.",
                 f"At midnight I am already asleep in my bed.",
                 [("alredee", "already", "spelling"), ("beed", "bed", "spelling")]),
            ]
        elif w == "noon":
            variants += [
                (f"At noon we eat lunch in the canteen and the food is tastey.",
                 f"At noon we eat lunch in the canteen and the food is tasty.",
                 [("canteen", "canteen", "spelling"), ("tastey", "tasty", "spelling")]),
            ]
        else:
            variants += [
                (f"I do my homwork evry dai at the same time.",
                 f"I do my homework every day at the same time.",
                 [("homwork", "homework", "spelling"), ("evry", "every", "spelling")]),
            ]
    elif w in _FURNITURE:
        variants += [
            (f"There is a {word} in my bedroom and it is realy nice.",
             f"There is a {word} in my bedroom and it is really nice.",
             [("realy", "really", "spelling"), ("bedroom", "bedroom", "spelling")]),
        ]
    elif w in _NATURE:
        variants += [
            (f"I see the {word} from my windo and I like it verry much.",
             f"I see the {word} from my window and I like it very much.",
             [("windo", "window", "spelling"), ("verry", "very", "spelling")]),
        ]
    elif w in _UNCOUNTABLE:
        verb = "drink" if w in _DRINKS else "eat"
        variants += [
            (f"I {verb} some {word} evry morning because it is tastey.",
             f"I {verb} some {word} every morning because it is tasty.",
             [("evry", "every", "spelling"), ("tastey", "tasty", "spelling")]),
        ]
    elif w in _PLACES:
        variants += [
            (f"I go to the {word} with my freind on Sunday and we have fun there.",
             f"I go to the {word} with my friend on Sunday and we have fun there.",
             [("freind", "friend", "spelling"), ("there", "there", "spelling")]),
        ]
    else:
        variants += [
            (f"I like the {word} but my freind do not like it.",
             f"I like the {word} but my friend {fix} not like it.",
             [("freind", "friend", "spelling"), ("do", fix, "grammar")]),
            (f"My freind likes the {word} and I like it too.",
             f"My friend likes the {word} and I like it too.",
             [("freind", "friend", "spelling"), ("likes", "like", "grammar")]),
            (f"Look at the {word}! It is realy beautifull.",
             f"Look at the {word}! It is really beautiful.",
             [("realy", "really", "spelling"),
              ("beautifull", "beautiful", "spelling")]),
            (f"Do you like the {word}? I not liked it yesterdai.",
             f"Do you like the {word}? I did not like it yesterday.",
             [("yesterdai", "yesterday", "spelling"),
              ("not", "did not", "grammar")]),
        ]
    broken, correct, err_defs = random.choice(variants)
    errors = [{"word": w, "correct": c, "type": t} for w, c, t in err_defs]
    exercise = build_exercise(broken, errors)
    if exercise:
        exercise["correct"] = correct
    return exercise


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
    if not broken or not isinstance(errors, list) or not 2 <= len(errors) <= 3:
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
        # Beide Rechtschreibfehler sind erlaubt, wenn der Satz sonst keinen
        # Grammatikfehler enthält (z. B. "realy" + "beautifull").
        if len(out_errors) != 2 or all(e["type"] != "spelling" for e in out_errors):
            return None

    return {
        "broken": broken,
        "errors": sorted(out_errors, key=lambda e: e["index"]),
        "possible_points": sum(e["points"] for e in out_errors),
    }


def _local_exercise(word: str) -> Optional[Dict]:
    """Erzeugt eine Aufgabe aus den lokalen Vorlagen (nur passende, Zufallsauswahl)."""
    templates = [t for t in _LOCAL_TEMPLATES if _template_fits(t, word)]
    # "eat the breakfast/lunch/dinner" ist Tautologie — Mahlzeiten nur in den
    # Rucksack/Schreibtisch-Vorlagen.
    if word.lower().strip() in {"breakfast", "lunch", "dinner", "food"}:
        templates = [t for t in templates if "eat the {w}" not in t["correct"]]
    random.shuffle(templates)
    # "a" vor Vokal zu "an" ("There is a apple" -> "There is an apple")
    for tpl in templates:
        broken = tpl["broken"].replace("{w}", word)
        correct = tpl["correct"].replace("{w}", word)
        broken = re.sub(r"\ba (?=[aeiouAEIOU])", "an ", broken)
        correct = re.sub(r"\ba (?=[aeiouAEIOU])", "an ", correct)
        # Fehler-Markierungen {wort} der Vorlage entfernen — sonst sind die
        # Fehler für die Schüler in den Klammern sichtbar. build_exercise /
        # _norm_token entfernen die Klammern ohnehin beim Abgleich.
        broken = re.sub(r"\{(\w+)\}", r"\1", broken)
        exercise = build_exercise(broken, [dict(e) for e in tpl["errors"]])
        if exercise:
            exercise["correct"] = correct
            return exercise
    # Wort passt in keine Vorlage (z. B. Adjektiv/Unzählbares) → neutraler Satz
    return _generic_exercise(word)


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
