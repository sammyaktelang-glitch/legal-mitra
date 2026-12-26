# Legal Mitra – Voice-First Multilingual Legal Aid Assistant

Built for **VIT Pune EDI Project 1 (Group 14)**: *Tool for legal assistance amongst those with literacy/technological gap*.

## Key Features
- **Language-First Onboarding & 12 Indian Languages**: Supports English, Hindi (हिन्दी), Marathi (मराठी), Tamil (தமிழ்), Telugu (తెలుగు), Bengali (বাংলা), Gujarati (ગુજરાતી), Kannada (ಕನ್ನಡ), Malayalam (മലയാളം), Punjabi (ਪੰਜਾਬੀ), Urdu (اردو), and Nepali (नेपाली).
- **Voice-First Interaction**: Large "Tap to Speak" microphone input via Web Speech API + "Read Aloud" audio output using browser speech synthesis with a Python `gTTS` MP3 fallback endpoint (`/api/tts`).
- **Hybrid Verified RAG**: Pure-Python BM25 + multilingual/transliteration keyword retrieval over verified Indian legal sources (NALSA, Legal Services Authorities Act 1987, Consumer Protection Act 2019, BNSS 2023 FIR/Zero FIR, RTI Act 2005, Code on Wages, Cyber Crime 1930). Optionally enhances simplification with Gemini API when `GEMINI_API_KEY` is set.
- **5 Core Accessibility Pillars**:
  1. **Ask Help**: Voice/text Q&A + quick-tap common legal question cards.
  2. **All Laws (A–Z)**: Alphabetical Citizen's Law Dictionary with instant search and A–Z letter filter.
  3. **Simple Words**: Legal jargon simplifier + plain-language legal glossary (`FIR`, `Zero FIR`, `Bail`, `Affidavit`, `Summons`, `Vakalatnama`, `Lok Adalat`, `RTI`).
  4. **Step Guides**: Step-by-step instructions & documents needed for Free Legal Aid, Police Complaint/FIR, Consumer Complaint, and RTI.
  5. **Legal Aid Directory**: Direct links and helplines for NALSA (`15100`), Tele-Law, Maharashtra SLSA / Pune DLSA, eCourts Services, UMANG, National Consumer Helpline (`1915`), Cyber Crime (`1930`), Women Helpline (`181`), and Emergency (`112`).

## Run Locally & Install on Mobile Phone (PWA)
```powershell
cd C:\Users\ACER\.gemini\antigravity\scratch\nyayasetu-legal-aid
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
- **On this computer**: Open `http://127.0.0.1:8000` in Chrome or Edge.
- **On your mobile phone (same Wi-Fi)**: Tap the **📱 Phone** button in the top bar to see your LAN URL (e.g. `http://192.168.x.x:8000`), open it on your phone, and tap **Add to Home Screen / Install app**. Once opened once, the app works **offline** on your phone using its cached Service Worker and verified legal dataset!

## Deploy Online 24/7 for Free (Render / Hugging Face / Railway)
1. Upload this folder (excluding `.venv/` and `bin/`, already listed in `.gitignore`) to a **GitHub** repository (either via GitHub Desktop, `gh`, or **Add file → Upload files** on github.com).
2. On **Render.com** → **New + → Blueprint** (uses `render.yaml`) or **Web Service**:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path**: `/api/health`
3. Alternatively, upload to **Hugging Face Spaces** (Docker SDK using `Dockerfile`) or **Railway** (uses `Procfile`).
4. Share the generated `https://...` link with friends, reviewers, and phones anywhere!

## Run Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
