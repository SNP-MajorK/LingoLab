# Anleitung zur Ausführung auf dem Raspberry Pi

Da du auf Windows arbeitest und Docker auf einem Raspberry Pi läuft, führe folgende Schritte auf dem Raspberry Pi durch:

## Voraussetzungen:
- Docker muss auf dem Raspberry Pi installiert sein
- Du musst per SSH auf den Raspberry Pi zugreifen können

## Schritte:

1. **Verbinde dich mit deinem Raspberry Pi über SSH**
```bash
ssh pi@deine-raspberry-pi-ip
```

2. **Navigiere zum Projektverzeichnis**
```bash
cd /opt/LingoLab
```

3. **Baue die Container**
```bash
docker compose -f ./docker/docker-compose.arm.yml build
```

4. **Starte die Anwendung**
```bash
docker compose -f ./docker/docker-compose.arm.yml up
```

## Wichtige Informationen:
- Die Anwendung wird dann unter `http://deine-raspberry-pi-ip:8501` erreichbar sein
- Backend läuft auf Port 8000
- Frontend läuft auf Port 8501

## Fehlerbehebung:
Falls du Probleme mit dem Build hast, überprüfe folgende Punkte:

1. **Stelle sicher, dass Docker läuft**
```bash
sudo systemctl status docker
```

2. **Prüfe die Dateirechte**
```bash
ls -la
```

3. **Falls du Probleme mit den Modulen hast, versuche:**
```bash
docker compose -f ./docker/docker-compose.arm.yml down
docker compose -f ./docker/docker-compose.arm.yml build --no-cache
docker compose -f ./docker/docker-compose.arm.yml up
```

## Alternative lokale Installation:
Wenn Docker weiterhin Probleme bereitet, kannst du auch die Anwendung lokal auf dem Raspberry Pi installieren:

```bash
# Installiere Python 3.11 und pip
sudo apt update
sudo apt install python3.11 python3.11-venv python3.11-dev

# Erstelle virtuelles Environment
python3.11 -m venv venv
source venv/bin/activate

# Installiere Abhängigkeiten
pip install --upgrade pip setuptools wheel
pip install numpy==1.26.4 pyarrow==13.0.0
pip install -r backend/requirements.txt
pip install -r frontend/requirements.txt

# Starte Backend
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000

# In einem neuen Terminal
cd frontend
streamlit run app.py
```

Die Anwendung sollte dann unter `http://deine-raspberry-pi-ip:8501` erreichbar sein.