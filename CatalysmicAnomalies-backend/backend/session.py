from google import genai
import redis, json, uuid
from datetime import datetime

# Initialize Gemini client
client = genai.Client(api_key="AIzaSyDBL0PhE_Buuv72ui2h3my0fbHVCbjP6cE")

# Redis connect
r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

def create_session():
    sid = str(uuid.uuid4())
    session = {"session_id": sid, "meta": {"created_at": datetime.utcnow().isoformat(), "last_active": datetime.utcnow().isoformat()}, "messages": []}
    r.set(sid, json.dumps(session))
    return sid

def load_session(sid):
    data = r.get(sid)
    return json.loads(data) if data else None

def save_session(session):
    session["meta"]["last_active"] = datetime.utcnow().isoformat()
    r.set(session["session_id"], json.dumps(session))

def add_message(sid, role, content):
    sess = load_session(sid)
    if not sess:
        sid = create_session()
        sess = load_session(sid)
    sess["messages"].append({"role": role, "content": content, "timestamp": datetime.utcnow().isoformat()})
    save_session(sess)
    return sess

def query_llm(messages):
    prompt = "\n".join([f"{m['role'].capitalize()}: {m['content']}" for m in messages])
    resp = client.models.generate_content(model="gemini-2.0-flash", contents=prompt)
    return resp.text

if __name__ == "__main__":
    sid = create_session()
    print("Session:", sid)
    while True:
        u = input("You: ")
        if u.lower() in ("exit","quit"):
            break
        s = add_message(sid, "user", u)
        reply = query_llm(s["messages"])
        s = add_message(sid, "assistant", reply)
        print("Assistant:", reply)
