# Installera SafetyVision på en Windows-dator

Gäller en dator hos kunden som ska köra systemet hela tiden (gärna med NVIDIA-grafikkort).

## Det här behövs först
- Python 3.10 eller nyare (python.org)
- Node.js (nodejs.org): behövs bara vid installationen
- Den här mappen (hela projektet) på datorn

## 1. Installera (en gång)
Öppna PowerShell i projektmappen och kör:

```powershell
powershell -ExecutionPolicy Bypass -File deployment\windows\install.ps1
```

Skriptet gör fem saker:
1. Skapar en egen Python-miljö (`backend\.venv`) med alla paket. Om datorn har ett NVIDIA-kort installeras GPU-versionen.
2. Skapar `backend\.env` med en ny hemlig nyckel för inloggningen. En befintlig fil skrivs aldrig över.
3. Bygger webbappen (`frontend\dist`).
4. Skapar ett HTTPS-certifikat för datorn (`backend\certs`).
5. Frågar efter den första administratören, om det inte redan finns någon.

## 2. Starta
```powershell
powershell -ExecutionPolicy Bypass -File deployment\windows\start.ps1
```
Öppna sedan `https://<datorns-namn>:8443` i webbläsaren, från samma dator eller från en annan dator i nätverket.

- Om programmet kraschar startar det om av sig självt efter 5 sekunder.
- Loggar hamnar i `backend\logs\`. Loggar äldre än 30 dagar tas bort.

## 3. Starta automatiskt med datorn
Kör PowerShell **som administratör**:
```powershell
powershell -ExecutionPolicy Bypass -File deployment\windows\autostart.ps1
```
Då startar systemet när datorn startar, även om ingen loggar in. Brandväggen öppnas för port 8443 i det lokala nätverket. Ta bort autostarten med `autostart.ps1 -Remove`.

## Varning om certifikatet i webbläsaren
Certifikatet är gjort av datorn själv, inte av ett känt företag. Första gången visar webbläsaren därför "Anslutningen är inte privat". Trafiken är ändå krypterad.
- Snabbt: klicka "Avancerat" och sedan "Fortsätt".
- Snyggt: kundens IT-avdelning installerar `backend\certs\cert.pem` som betrott certifikat, eller byter ut `cert.pem` och `key.pem` mot företagets eget certifikat.

## Säkerhetskopior
- En kopia av databasen görs automatiskt varje dag till `backend\backups\`. De 14 senaste sparas.
- En admin ser kopiorna i appen (Live View, panelen "Säkerhetskopior") och kan göra en kopia direkt med knappen.
- Återställa en kopia: stoppa SafetyVision, ersätt `backend\app.db` med kopian och starta igen.
- Ändra mapp eller antal i `backend\.env`: `BACKUP_DIR=` och `BACKUP_KEEP=`.
- Tips: låt mappen ligga på en annan disk eller en nätverksdisk, så att kopiorna finns kvar om datorn går sönder.

## Val
- `install.ps1 -Python C:\sökväg\python.exe`: använd en befintlig Python-miljö.
- `install.ps1 -NoHttps`: kör på vanlig http.
- `start.ps1 -Port 9000`: en annan port. Ange samma port till `autostart.ps1`.
