# LingoLab - Deployment-Anleitung für Raspberry Pi

## Wichtige Hinweise für Raspberry Pi-Betrieb

Da du auf einem Raspberry Pi arbeitest, gibt es einige spezifische Considerations:

### Problem mit der aktuellen Konfiguration:
Es gibt ein Problem mit den Abhängigkeiten bei der Installation von NumPy und PyArrow. Die Fehlermeldung zeigt an, dass `pyarrow` eine neuere NumPy-Version (2.0+) benötigt, aber in deinem System ist nur NumPy 1.26.4 installiert.

### Lösungsvorschläge:

1. **Verwende die Standard-Docker-Installation mit Docker Desktop**
   - Stelle sicher, dass Docker Desktop auf deinem Raspberry Pi läuft
   - Führe folgenden Befehl aus:
   ```bash
   docker compose -f ./docker/docker-compose.arm.yml build
   ```

2. **Alternativ: Manuelle Installation der Abhängigkeiten**
   Wenn du Probleme mit Docker hast, kannst du die Anwendung auch direkt auf dem Raspberry Pi installieren:
   
   ```bash
   # Installiere die benötigten Pakete
   pip install numpy==1.26.4 pyarrow==13.0.0
   
   # Dann starte die Anwendung
   cd backend
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

## Vorgehensweise für Raspberry Pi:

1. **Stelle sicher, dass Docker installiert ist**
2. **Navigiere in das LingoLab-Verzeichnis**
3. **Führe den Build-Befehl aus:**
   ```bash
   docker compose -f ./docker/docker-compose.arm.yml build
   ```
4. **Starte die Container:**
   ```bash
   docker compose -f ./docker/docker-compose.arm.yml up
   ```

## Fehlerbehebung:

Wenn du weiterhin Probleme mit den Abhängigkeiten hast, versuche folgende Lösung:

1. Öffne das Dockerfile und füge am Anfang folgende Zeile hinzu:
   ```
   RUN pip install --upgrade pip setuptools wheel
   ```

2. Versuche dann erneut den Build-Vorgang.

## Alternative: Lokale Installation

Wenn Docker nicht funktioniert, kannst du auch die Anwendung lokal installieren:

1. Installiere Python 3.11 auf deinem Raspberry Pi
2. Erstelle ein virtuelles Environment:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```
   
3. Installiere die Abhängigkeiten:
   ```bash
   pip install -r backend/requirements.txt
   pip install numpy==1.26.4 pyarrow==13.0.0
   ```

4. Starte das Backend:
   ```bash
   cd backend
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

5. Im Frontend-Verzeichnis:
   ```bash
   streamlit run app.py
   ```