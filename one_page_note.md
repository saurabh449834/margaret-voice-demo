\# Margaret Voice Simulation — One-Page Design Note



\## Design Choices

\- \*\*Browser speech + FastAPI backend:\*\* Uses Web Speech API (`SpeechRecognition` and `speechSynthesis`) for low-latency spoken input/output and a lightweight Python `FastAPI` server holding session memory, trust score, and safety state.

\- \*\*Structured turn control:\*\* Each turn classifies student tone (`rushed`, `patient`, or `neutral`), updates a `0–100` trust score, tracks named details and comfort offers (name, tea, warm towel, waiting 10 minutes), and supports optional `GROQ\_API\_KEY`, `OPENAI\_API\_KEY`, or `GEMINI\_API\_KEY` with a deterministic local fallback.

\- \*\*Out-of-character safety exit:\*\* Distress cues (or the `Pause / Talk to Trainer` button) switch immediately to `safety\_exit`, breaking character to direct the student to a trainer/supervisor.

\- \*\*End-of-session rubric:\*\* Summarizes Communication, Consent, and Dignity directly from the session transcript. Only fictional data is used.



\## Limitations

\- Browser speech recognition accuracy varies by microphone, room noise, and accent (Chrome/Edge recommended).

\- Single-process in-memory sessions reset when the server restarts.

\- Tone and distress classification uses lightweight prompting/heuristics rather than clinically validated moderation models.



\## Estimated Cost per 10-Minute Session (\~12–15 turns, \~6k input / \~2k output tokens)

\- \*\*Current prototype (browser STT/TTS + small LLM):\*\* \~$0.002 to $0.01 per session ($0.00 with local fallback).

\- \*\*Cloud voice upgrade (Whisper/Deepgram STT + neural TTS + small LLM):\*\* \~$0.15 to $0.45 per 10-minute session depending on voice provider.



\## Next Steps

1\. Persist sessions in SQLite/PostgreSQL with automated deletion policies.

2\. Add a 40-prompt evaluation suite covering subtle coercion, code-switching, and false-positive distress exits.

3\. Have aged-care educators review Margaret's persona prompts and end-of-session rubric wording.



