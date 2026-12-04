# LingoLab - Englischlern-App für Schüler der 6. Klasse

Dieses Projekt ist eine Webanwendung zur Unterstützung beim Englischlernen für Schüler der 6. Klasse. Die Anwendung prüft englische Sätze des Nutzers, erläutert Grammatikfehler und generiert automatisch Übungen.

## Projektstruktur

- `backend/` - Python FastAPI Backend
- `frontend/` - Streamlit Frontend
- `ai/` - KI-Logik und Prompts
- `database/` - SQLite-Datenbank
- `docker/` - Dockerfiles und Konfigurationen
- `tests/` - Testdateien

## Technologie-Stack

- Backend: Python mit FastAPI
- Frontend: Streamlit
- KI-Integration: OpenAI API (GPT-4o-mini) oder lokale Integration via Ollama (Llama 3)
- Deployment: Docker & Docker Compose

## Deployment

Die Anwendung kann problemlos in einem HomeLab ausgeführt werden. Für die Installation siehe [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md).

## Funktionen

1. **Grammatikprüfung** von englischen Sätzen
2. **Erklärung** von Fehlerquellen (fokus auf Zeitformen)
3. **Automatische Übungen** zur Verbesserung
4. **Fortschrittsverfolgung** der Schüler

## Entwicklung

### Setup
1. Projekt klonen oder erstellen
2. Docker installieren
3. `docker-compose up --build` ausführen

### Backend
- FastAPI mit Python 3.11
- API Endpoints für Satzprüfung und Fortschrittsdaten

### Frontend
- Streamlit für schnelle Prototyping
- Benutzerfreundliche Oberfläche

## Docker-Konfiguration

Die Anwendung verwendet zwei Container:
- Backend (FastAPI) auf Port 8000
- Frontend (Streamlit) auf Port 8501

Daten werden in einer SQLite-Datenbank im `database/` Verzeichnis gespeichert.

## Lizenz

Dieses Projekt ist noch nicht lizenziert.