# Skärgårdsassistenten – PWA + Backend

En iPhone-kompatibel PWA med AI-assistent, vindöversikt och hamnsökning.

## Projektstruktur

```
pwa/
├── server.py          ← FastAPI backend + statisk filservering
├── requirements.txt
├── railway.toml       ← Railway deploy-config
├── public/            ← PWA-frontend (HTML/CSS/JS)
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   ├── manifest.json
│   ├── sw.js          ← Service worker (offline-stöd)
│   └── icons/         ← Lägg till icon-192.png och icon-512.png här
├── core/
│   └── agent.py       ← Claude-loop (från agent-projektet)
└── tools/
    ├── smhi.py
    └── dockspot.py
```

## Lokalt (testa innan deploy)

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-xxxx
uvicorn server:app --reload
```

Öppna http://localhost:8000 i webbläsaren.

## Deploy till Railway (gratis)

### 1. Skapa konto på railway.app

### 2. Installera Railway CLI
```bash
npm install -g @railway/cli
railway login
```

### 3. Initiera och deploya
```bash
cd pwa
railway init          # Skapa nytt projekt
railway up            # Deploya
```

### 4. Lägg till din API-nyckel som miljövariabel
```bash
railway variables set ANTHROPIC_API_KEY=sk-ant-xxxx
```

Eller via Railway-dashboarden: Project → Variables → New Variable

### 5. Hämta din URL
```bash
railway open
```
Du får en URL som `https://ditt-projekt.up.railway.app`

## Installera som iPhone-app

1. Öppna din Railway-URL i **Safari** på iPhone (ej Chrome/Firefox)
2. Tryck på dela-knappen (fyrkant med pil upp) ↑
3. Välj **"Lägg till på hemskärmen"**
4. Namnge appen och tryck **"Lägg till"**

Klart! Appen ligger nu på hemskärmen och öppnas i fullskärmsläge precis som en native app.

## Lägg till app-ikon (valfritt men snyggt)

Skapa eller ladda ner en PNG-bild (ankare-emoji eller liknande):
- `public/icons/icon-192.png` – 192×192 px
- `public/icons/icon-512.png` – 512×512 px

Enkelt sätt: gå till https://realfavicongenerator.net och ladda upp en bild.

## Nästa steg

- [ ] Google Calendar-integration (mötesbokningar)
- [ ] Restaurangbokning
- [ ] Push-notiser för vindvarningar
- [ ] Lägg till fler favoritplatser i WIND_LOCATIONS i app.js
