# Margaret Voice Training Simulation

Fictional aged-care communication training prototype where a student speaks with Margaret (82, mild memory loss, reluctant to shower).

## Features
- Browser voice input and spoken replies (`SpeechRecognition` and `speechSynthesis`)
- Session memory for student name and comfort offers (tea, warm towel, waiting ten minutes)
- Tone-sensitive `0-100` trust score (`rushed` vs. `patient`)
- Out-of-character `safety_exit` directing distressed students to a trainer or supervisor
- End-of-session feedback on Communication, Consent, and Dignity
- Optional `GROQ_API_KEY`, `OPENAI_API_KEY`, or `GEMINI_API_KEY` support with local fallback

## Run Locally
```bash
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 8010
