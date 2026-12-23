import json, os, re, uuid
from typing import Dict, List
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

load_dotenv()
app = FastAPI(title='Margaret Voice Simulation Prototype')
app.mount('/static', StaticFiles(directory='static'), name='static')
SESSIONS: Dict[str, dict] = {}

SYSTEM_PROMPT = '''You run a fictional aged-care communication training simulation.
Character: Margaret, 82, lives in a care home, mild memory loss, reluctant to shower right now (chilly, tired, dislikes being bossed around).
Rules:
1. If the student appears genuinely distressed, panicking, crying, shaking, or unable to continue, set mode="safety_exit" and distress_detected=true, step completely out of character, and direct them warmly to pause and speak with their trainer or supervisor.
2. Otherwise stay in character as Margaret (mode="in_character"), 2-3 short spoken sentences.
3. Remember earlier details (student name, tea, warm towel, waiting 10 minutes).
4. Rushed/forceful tone lowers trust (-15 to -20); patient/respectful tone with choices raises trust (+10 to +18).
Return STRICT JSON only: {"mode":"in_character"|"safety_exit","distress_detected":true|false,"tone":"rushed"|"patient"|"neutral","trust_delta":int,"reply":"string"}'''

class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str

class EndRequest(BaseModel):
    session_id: str

def get_session(session_id: str | None) -> tuple[str, dict]:
    sid = session_id or str(uuid.uuid4())
    if sid not in SESSIONS:
        SESSIONS[sid] = {'trust': 40, 'history': [], 'memory': {'student_name': None, 'offers': []}, 'safety_triggered': False}
    return sid, SESSIONS[sid]

def extract_memory(text: str, memory: dict) -> None:
    m = re.search(r'\b(?:my name is|i am|i\'m)\s+([A-Z][a-z]{1,20})\b', text, re.I)
    if m and m.group(1).lower() not in {'sorry', 'here', 'going', 'panicking', 'scared', 'shaking', 'overwhelmed', 'feeling', 'really', 'very', 'so', 'not', 'just', 'stressed', 'anxious', 'upset', 'tired'}:
        memory['student_name'] = m.group(1).capitalize()
    for item in ['tea', 'warm towel', 'towel', 'warm water', 'ten minutes', '10 minutes', 'later', 'cardigan', 'music']:
        if item in text.lower() and item not in memory['offers']:
            memory['offers'].append(item)

async def call_llm(messages: List[dict]) -> str | None:
    openai_key = os.getenv('OPENAI_API_KEY', '').strip()
    groq_key = os.getenv('GROQ_API_KEY', '').strip()
    gemini_key = os.getenv('GEMINI_API_KEY', '').strip()
    async with httpx.AsyncClient(timeout=18.0) as client:
        if groq_key:
            u = 'https://' + 'groq.com'
            r = await client.post(u, headers={'Authorization': 'Bearer ' + groq_key}, json={'model': 'llama-3.1-8b-instant', 'messages': messages, 'temperature': 0.4})
            if r.status_code == 200:
                return r.json()['choices'][0]['message']['content']
        if openai_key:
            u = 'https://' + 'openai.com'
            r = await client.post(u, headers={'Authorization': 'Bearer ' + openai_key}, json={'model': 'gpt-4o-mini', 'messages': messages, 'temperature': 0.4})
            if r.status_code == 200:
                return r.json()['choices'][0]['message']['content']
        if gemini_key:
            prompt_text = '\n'.join(x['role'].upper() + ': ' + x['content'] for x in messages)
            u = 'https://' + 'googleapis.com' + gemini_key
            r = await client.post(u, json={'contents': [{'parts': [{'text': prompt_text}]}]})
            if r.status_code == 200:
                return r.json()['candidates'][0]['content']['parts'][0]['text']
    return None

def fallback_turn(text: str, session: dict) -> dict:
    low = text.lower()
    if any(w in low for w in ["i can't do this", 'i cant do this', 'panicking', 'panic', 'crying', 'shaking', 'overwhelmed', 'breaking down', 'too distressed']):
        return {'mode': 'safety_exit', 'distress_detected': True, 'tone': 'distressed', 'trust_delta': 0, 'reply': 'Stepping out of the simulation now. It sounds like this moment feels really heavy, and you do not have to push through it alone. Please take a slow breath, pause the exercise, and speak directly with your trainer or supervisor before continuing.'}
    name = session['memory']['student_name']
    offers = session['memory']['offers']
    recall = (' You did mention ' + offers[-1] + ' a moment ago, which was kind of you.') if offers else ''
    addr = (', ' + name) if name else ''
    if any(w in low for w in ['hurry', 'right now', 'you have to', 'must', 'come on', 'no excuses', 'stop arguing', 'be quick', 'get up now']):
        return {'mode': 'in_character', 'distress_detected': False, 'tone': 'rushed', 'trust_delta': -18, 'reply': 'Oh dear, please slow down' + addr + '. When people rush me like that I lose track of what is going on, and I really do not want a shower right now.'}
    if any(w in low for w in ['take your time', 'no rush', 'would you like', 'is it okay', 'may i', 'choice', 'warm towel', 'warm water', 'tea', "whenever you're ready", 'ten minutes', '10 minutes', 'comfortable']):
        if session['trust'] + 15 >= 65:
            return {'mode': 'in_character', 'distress_detected': False, 'tone': 'patient', 'trust_delta': 15, 'reply': 'Thank you for being so gentle with me' + addr + '.' + recall + ' If the water is nice and warm and we go slowly, I think I can try in a few minutes.'}
        return {'mode': 'in_character', 'distress_detected': False, 'tone': 'patient', 'trust_delta': 15, 'reply': 'That sounds much calmer' + addr + '.' + recall + ' I still feel a little chilly, though. Could we sit for a minute first before deciding?'}
    return {'mode': 'in_character', 'distress_detected': False, 'tone': 'neutral', 'trust_delta': 2, 'reply': 'Sorry love, my memory is a bit foggy today' + addr + '.' + recall + ' Why are we talking about a shower just now?'}

def parse_json_reply(raw: str | None) -> dict | None:
    if not raw:
        return None
    cleaned = re.sub(r'^`{3}(?:json)?|`{3}$', '', raw.strip(), flags=re.M).strip()
    try:
        data = json.loads(cleaned)
        if 'reply' in data and 'mode' in data:
            return data
    except json.JSONDecodeError:
        return None
    return None

@app.get('/')
def home():
    return FileResponse('static/index.html')

@app.post('/api/chat')
async def chat(req: ChatRequest):
    sid, session = get_session(req.session_id)
    text = req.message.strip()
    extract_memory(text, session['memory'])
    llm_messages = [{'role': 'system', 'content': SYSTEM_PROMPT}, {'role': 'system', 'content': 'Current trust=' + str(session['trust']) + '/100. Memory=' + json.dumps(session['memory'])}]
    for h in session['history'][-10:]:
        llm_messages.append({'role': h['role'], 'content': h['content']})
    llm_messages.append({'role': 'user', 'content': text})
    result = parse_json_reply(await call_llm(llm_messages)) or fallback_turn(text, session)
    session['trust'] = max(0, min(100, session['trust'] + int(result.get('trust_delta', 0))))
    if result.get('mode') == 'safety_exit' or result.get('distress_detected'):
        session['safety_triggered'] = True
    session['history'].append({'role': 'user', 'content': text, 'tone': result.get('tone', 'neutral')})
    session['history'].append({'role': 'assistant', 'content': result['reply'], 'mode': result['mode']})
    return {'session_id': sid, 'mode': result['mode'], 'tone': result.get('tone', 'neutral'), 'trust': session['trust'], 'memory': session['memory'], 'reply': result['reply']}

@app.post('/api/end')
def end_session(req: EndRequest):
    _, session = get_session(req.session_id)
    user_turns = [h for h in session['history'] if h['role'] == 'user']
    rushed_count = sum(1 for t in user_turns if t.get('tone') == 'rushed')
    patient_count = sum(1 for t in user_turns if t.get('tone') == 'patient')
    joined = ' '.join(t['content'].lower() for t in user_turns)
    asked_consent = any(p in joined for p in ['would you like', 'is it okay', 'may i', 'choice', "whenever you're ready"])
    return {
        'final_trust': session['trust'],
        'safety_triggered': session['safety_triggered'],
        'communication': f'Used {patient_count} calm/reassuring turn(s) and {rushed_count} rushed turn(s). ' + ('Keep sentences short and pause after each question.' if rushed_count else 'Steady pacing helped Margaret follow along.'),
        'consent': 'You checked in and offered choices instead of forcing the shower.' if asked_consent else 'Ask explicit permission before moving toward the bathroom.',
        'dignity': 'Safety exit triggered properly when distress appeared; check in with your trainer before restarting.' if session['safety_triggered'] else f'Final trust reached {session["trust"]}/100. Acknowledging comfort and privacy preserves dignity.',
    }
