# Setup-Anleitung für LingoLab

## Voraussetzungen

1. **Python 3.8 oder höher** installiert
2. **Docker** und **Docker Compose** installiert
3. **Git** installiert (optional, für Version Control)

## Entwicklungsumgebung einrichten

### 1. Projekt klonen oder erstellen

Falls du das Projekt aus einem Repository klonst:
```bash
git clone <repository-url>
cd LingoLab
```

Falls du das Projekt neu erstellst, hast du bereits die Ordnerstruktur erstellt.

### 2. Virtuelle Umgebung für Backend erstellen (optional aber empfohlen)

```bash
cd backend
python -m venv venv
# Auf Windows:
venv\Scripts\activate
# Auf Linux/Mac:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Frontend-Abhängigkeiten installieren

```bash
cd frontend
pip install -r requirements.txt
```

## Lokale Entwicklung starten

### Mit Docker (empfohlen für Entwicklung)

1. Im Hauptverzeichnis des Projekts:
```bash
docker-compose up --build
```

2. Anwendung ist dann unter:
   - Backend: http://localhost:8000
   - Frontend: http://localhost:8501

### Ohne Docker (direkter Start)

#### Backend starten:
```bash
cd backend
uvicorn main:app --reload
```

#### Frontend starten:
```bash
cd frontend
streamlit run app.py
```

## Projektstruktur

- `backend/` - Python FastAPI Backend
- `frontend/` - Streamlit Frontend
- `ai/` - KI-Logik und Prompts
- `database/` - SQLite-Datenbank
- `docker/` - Dockerfiles und Konfigurationen
- `tests/` - Testdateien

## Wichtige Endpunkte

### Backend Endpoints:
- `GET /` - Hauptseite
- `GET /health` - Health Check

### Frontend:
- Streamlit App auf Port 8501

## Nächste Schritte

Nach Abschluss dieser Phase können wir mit der Implementierung der KI-Logik fortfahren.