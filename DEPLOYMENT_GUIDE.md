# LingoLab - Deployment-Anleitung für HomeLab

## Voraussetzungen

1. **Docker** und **Docker Compose** installiert
2. **Linux/Windows/macOS** System mit mindestens 2GB RAM
3. **Portfreigabe**: Ports 8000 (Backend) und 8501 (Frontend) sollten frei sein

## Spezielle Hinweise für Raspberry Pi

Die Anwendung ist kompatibel mit ARM-basierten Systemen wie dem Raspberry Pi. Für Raspberry Pi-Betrieb:

- Verwende `docker-compose -f docker/docker-compose.arm.yml up --build`
- Die Images werden automatisch für ARM64 (ARMv8) optimiert
- Speichere die Anwendung auf einem SD-Karten mit ausreichend Speicher

## Installation

### 1. Projekt herunterladen

```bash
# Clone das Repository
git clone <repository-url>
cd LingoLab

# Oder falls du das Projekt bereits hast:
cd LingoLab
```

### 2. Docker-Compose verwenden

#### Entwicklungsumgebung starten:
```bash
docker-compose -f docker/docker-compose.yml up --build
```

#### Produktionsumgebung starten:
```bash
docker-compose -f docker/docker-compose.prod.yml up --build
```

#### Für Raspberry Pi spezifisch:
```bash
docker-compose -f docker/docker-compose.arm.yml up --build
```

### 3. Anwendung erreichen

Nach dem Start ist die Anwendung verfügbar unter:

- **Backend**: http://localhost:8000
- **Frontend**: http://localhost:8501

## Docker-Konfiguration

Die Anwendung besteht aus zwei Containern:

1. **Backend-Container** (FastAPI):
   - Port: 8000
   - Speichert Daten in `/app/database` im Container
   - Verwendet Python 3.11

2. **Frontend-Container** (Streamlit):
   - Port: 8501
   - Zeigt die Benutzeroberfläche an
   - Verbindet sich mit dem Backend über localhost:8000

## Datenpersistenz

Die Datenbank wird im Container gespeichert. Für dauerhafte Persistenz:

### Option 1: Volume-Mount (empfohlen)
```yaml
volumes:
  - ./database:/app/database
```

### Option 2: Datenbank-Backup
```bash
# Erstelle ein Backup der Datenbank
docker exec <backend-container-id> cp /app/database/lingolab.db /backup/lingolab_$(date +%Y%m%d_%H%M%S).db
```

## Konfiguration

### KI-Integration (Google Gemini API)

Die Grammatikprüfung nutzt die Google Gemini API (kostenloses Free Tier,
reicht problemlos für eine Schulklasse):

1. API-Key erstellen: [https://aistudio.google.com/apikey](https://aistudio.google.com/apikey)
2. Im Projekt-Root eine `.env`-Datei anlegen (Vorlage: `.env.example`):
   ```
   GEMINI_API_KEY=***
   ```
3. Neu starten: `docker compose -f docker/docker-compose.arm.yml up -d`

Ohne API-Key wechselt die App automatisch in einen regelbasierten
Fallback-Modus (weniger zuverlässig). Optional kann das Modell über
`GEMINI_MODEL` in der `.env` geändert werden (Standard: `gemini-3.5-flash-lite`,
Free Tier: ~15 requests/min, ~500 requests/Tag – reicht für eine Klasse).
Hinweis: `gemini-2.5-flash` wurde von Google eingestellt und funktioniert
mit neuen API-Keys nicht mehr.

### Backend-Einstellungen
Die Backend-Konfiguration kann über Umgebungsvariablen gesteuert werden:

```yaml
environment:
  - PYTHONPATH=/app
  - DEBUG=false
```

### Frontend-Einstellungen
Das Frontend ist für lokale Entwicklung konfiguriert. Für Produktivbetrieb:

1. Ändere die BACKEND_URL in `frontend/app.py` auf die externe Adresse
2. Verwende HTTPS statt HTTP (für produktive Umgebungen)

## Wartung

### Anwendung aktualisieren:
```bash
git pull origin main
docker-compose -f docker/docker-compose.arm.yml up --build
```

### Logs anzeigen:
```bash
# Backend-Logs
docker logs <backend-container-id>

# Frontend-Logs  
docker logs <frontend-container-id>
```

### Container stoppen:
```bash
docker-compose -f docker/docker-compose.arm.yml down
```

## Sicherheitshinweise

1. **Nur interne Netzwerke**: Die Anwendung ist für interne Nutzung konzipiert
2. **Firewall**: Stelle sicher, dass die Ports nur von deinem Netzwerk erreichbar sind
3. **Updates**: Aktualisiere regelmäßig Docker und die Abhängigkeiten

## Fehlerbehebung

### Häufige Probleme:

1. **Port bereits in Verwendung**:
   ```bash
   # Überprüfe verwendete Ports
   netstat -ano | findstr :8000
   
   # Beende Prozess, der den Port verwendet
   taskkill /PID <process-id> /F
   ```

2. **Berechtigungsfehler**:
   ```bash
   sudo chmod 755 -R database/
   ```

3. **Docker-Startfehler**:
   ```bash
   # Prüfe Docker-Status
   systemctl status docker
   
   # Neustart des Docker-Daemons
   sudo systemctl restart docker
   ```

## Systemanforderungen

- **CPU**: Mindestens 1 Kern (2+ Kern empfohlen)
- **RAM**: Mindestens 2GB (4GB+ empfohlen)
- **Speicher**: Mindestens 500MB freier Speicher
- **Betriebssystem**: Linux, Windows 10/11 oder macOS

## Unterstützung

Für weitere Informationen siehe:
- [LingoLab Projektseite](https://github.com/your-repo/lingolab)
- [Docker Dokumentation](https://docs.docker.com/)
- [FastAPI Dokumentation](https://fastapi.tiangolo.com/)
- [Streamlit Dokumentation](https://docs.streamlit.io/)