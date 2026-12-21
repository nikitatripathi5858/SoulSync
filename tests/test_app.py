import re
from urllib.parse import urlsplit,parse_qs
import pytest
from backend.app import create_app
from backend.companion import detect,respond,smooth

@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING":True,"SECRET_KEY":"test-secret","DEMO_MODE":True,"DATA_DIR":tmp_path,"MONGO_URI":""})

@pytest.fixture
def client(app):
    return app.test_client()

def signup(c,email="person@example.com"):
    return c.post("/api/signup",json={"name":"Aman","email":email,"password":"Password123!"})

def test_auth_and_private_data(client):
    assert client.get("/api/me").status_code==401
    a=signup(client);assert a.status_code==201
    assert a.json["user"]["name"]=="Aman"
    assert "password" not in a.json["user"]
    assert signup(client).status_code==409
    assert client.post("/api/logout").status_code==200
    assert client.post("/api/login",json={"email":"person@example.com","password":"wrong"}).status_code==401
    assert client.post("/api/login",json={"email":"person@example.com","password":"Password123!"}).status_code==200
    assert client.put("/api/profile",json={"hobbies":"reading","food":"rice","songs":"jazz"}).json["user"]["onboarded"]
    assert client.get("/api/chat").json["messages"]==[]

def test_reset_token_single_use(client,tmp_path):
    signup(client,"person+demo@example.com")
    client.post("/api/logout")
    response=client.post("/api/forgot-password",json={"email":"person+demo@example.com"})
    assert response.status_code==200
    assert "demo_reset_url" not in response.json
    link=re.search(r"http[^\s]+",(tmp_path/"outbox.txt").read_text()).group(0)
    params=parse_qs(urlsplit(link).query)
    assert params["email"]==["person+demo@example.com"]
    payload={"email":params["email"][0],"token":params["reset"][0],"password":"ChangedPass123!"}
    assert client.post("/api/reset-password",json={**payload,"token":"invalid"}).status_code==400
    assert client.post("/api/reset-password",json=payload).status_code==200
    assert client.post("/api/reset-password",json=payload).status_code==400
    assert client.post("/api/login",json={"email":payload["email"],"password":"Password123!"}).status_code==401
    assert client.post("/api/login",json={"email":payload["email"],"password":payload["password"]}).status_code==200

def test_chat_variation_and_safety(client):
    client.post("/api/demo")
    first=client.post("/api/analyze",json={"message":"I am stressed"}).json
    second=client.post("/api/analyze",json={"message":"I have exams, what should I do?"}).json
    third=client.post("/api/analyze",json={"message":"I am stressed, help me"}).json
    assert first["emotion"]=="stressed"
    assert "25-minute" in second["message"]["text"]
    assert len({x["message"]["text"] for x in [first,second,third]})==3
    tired=client.post("/api/analyze",json={"message":"I am exhausted, what should I do?"}).json
    assert tired["emotion"]=="tired"
    assert any(w in tired["message"]["text"].lower() for w in ["sleep","rest","bedtime"])
    urgent=client.post("/api/analyze",json={"message":"I want to die"}).json
    assert urgent["urgent"] and urgent["score"]>=85 and "emergency" in urgent["message"]["text"]
    assert len(client.get("/api/chat").json["messages"])==10

@pytest.mark.parametrize("text,emotion",[("I feel lonely","lonely"),("I am anxious","anxious"),("I am angry","angry"),("I feel sad","sad"),("I'm exhausted","tired"),("I am confused","confused"),("I am happy","happy"),("I feel overwhelmed","stressed"),("I am not sad","normal")])
def test_emotions(text,emotion):
    assert detect(text)[0]==emotion

def test_checkin_persistence(client):
    signup(client)
    payload={"date":"2025-01-01","mood":"good","sleep":7,"notes":"I took a walk","habits":["Movement","Hydration"]}
    assert client.put("/api/checkin",json=payload).status_code==200
    assert client.put("/api/checkin",json={**payload,"mood":"great"}).status_code==200
    checkins=client.get("/api/dashboard").json["checkins"]
    assert len(checkins)==1 and checkins[0]["mood"]=="great"
    assert client.put("/api/checkin",json={**payload,"sleep":25}).status_code==400

def test_social_and_monitoring(client):
    signup(client)
    assert client.post("/api/social",json={"text":"I feel stressed"}).status_code==400
    r=client.post("/api/social",json={"text":"I am stressed. I feel anxious.","consent":True}).json["result"]
    assert r["segments"]==2 and r["counts"]=={"stressed":1,"anxious":1}
    score=client.get("/api/dashboard").json["score"]
    client.post("/api/social",json={"text":"I am exhausted","consent":True,"simulated":True})
    assert client.get("/api/dashboard").json["score"]==score
    r=client.post("/api/analyze",json={"message":"Can we discuss my recent text insights?"}).json
    assert "recent text analysis" in r["message"]["text"]
    assert client.delete("/api/data").status_code==200
    d=client.get("/api/dashboard").json
    assert d["events"]==[] and d["social"]==[] and d["checkins"]==[]

def test_user_isolation(app):
    c1=app.test_client();c2=app.test_client()
    signup(c1,"one@example.com");signup(c2,"two@example.com")
    c1.post("/api/analyze",json={"message":"I feel tired"})
    assert not c2.get("/api/chat").json["messages"]

def test_smoothing_and_listening():
    assert abs(smooth(10,70)-10)<=14
    assert smooth(10,95,True)>=85
    reply,*_=respond("I just want you to listen. I am stressed",[],{},12)
    assert any(x in reply.lower() for x in ("no advice","fix anything","solutions"))
