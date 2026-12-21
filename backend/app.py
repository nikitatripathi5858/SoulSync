import hashlib, json, os, secrets, smtplib, re
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlencode
from flask import Flask, request, jsonify, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from functools import wraps
from .store import Store, GuestStore
from .companion import now, respond, analyze_text, smooth

BASE=Path(__file__).resolve().parent
DIST=BASE.parent/"frontend"/"dist"
load_dotenv(BASE/".env")
MOODS={"great":5,"good":4,"okay":3,"low":2,"rough":1}
HABITS=["Rest","Movement","Mindfulness","Connection","Hydration"]
def boolean(value): return str(value).lower() in ("1","true","yes")
def create_app(config=None):
    config=config or {}
    app=Flask(__name__,static_folder=None)
    data=Path(config.get("DATA_DIR",BASE/"data"))
    data.mkdir(parents=True,exist_ok=True)
    demo=boolean(config.get("DEMO_MODE",os.getenv("DEMO_MODE","true")))
    secret=config.get("SECRET_KEY") or os.getenv("SECRET_KEY")
    if not secret:
        if not demo: raise RuntimeError("Set SECRET_KEY for production.")
        keyfile=data/"session.key"
        if not keyfile.exists(): keyfile.write_text(secrets.token_hex(32))
        secret=keyfile.read_text().strip()
    app.config.update(SECRET_KEY=secret,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE="Lax",SESSION_COOKIE_SECURE=not demo,MAX_CONTENT_LENGTH=120_000,DEMO_MODE=demo)
    app.config.update(config)
    showcase=config.get("SHOWCASE", False)
    store=GuestStore() if showcase else Store(config.get("MONGO_URI",os.getenv("MONGO_URI","")),data/"companion.sqlite3",os.getenv("MONGO_DB","companion"))
    app.extensions["store"]=store
    def err(message,status=400): return jsonify(error=message),status
    def body():
        value=request.get_json(silent=True)
        return value if isinstance(value,dict) else {}
    def user():
        uid=session.get("uid")
        u=store.get(uid) if uid else None
        if u and session.get("auth_version",0)!=u.get("auth_version",0): return None
        return u
    def auth(fn):
        @wraps(fn)
        def wrapper(*args,**kwargs):
            with store.lock:
                u=user()
                if not u: return err("Please sign in to continue.",401)
                return fn(u,*args,**kwargs)
        return wrapper
    def public(u):
        return {k:u.get(k) for k in ("_id","name","email","profile","onboarded","demo","alerts","score")}
    def login_user(u):
        session.clear(); session["uid"]=u["_id"]; session["auth_version"]=u.get("auth_version",0)
    def fresh(name,email,password,demo_user=False):
        return {"_id":secrets.token_hex(16),"name":name,"email":email,"password":None if showcase else generate_password_hash(password),"profile":{"hobbies":"","food":"","songs":""},"onboarded":False,"demo":demo_user,"alerts":False,"score":12,"history":[],"checkins":{},"events":[],"social":[],"auth_version":0,"reset":None,"created":now()}
    def event(u,source,emotion,score):
        u["events"]=(u["events"]+[{"date":now(),"source":source,"emotion":emotion,"score":score}])[-400:]
    def send_mail(to,subject,content):
        host=os.getenv("SMTP_HOST","")
        if not host:
            if not demo: return False
            # Private filesystem outbox for local single-user testing.
            with (data/"outbox.txt").open("a",encoding="utf-8") as f: f.write(f"\n--- {now()} ---\nTo: {to}\nSubject: {subject}\n\n{content}\n")
            return True
        msg=EmailMessage(); msg["Subject"]=subject; msg["From"]=os.getenv("SMTP_FROM") or os.getenv("SMTP_USER") or "companion@localhost"; msg["To"]=to; msg.set_content(content)
        try:
            ssl=boolean(os.getenv("SMTP_SSL","false")); port=int(os.getenv("SMTP_PORT","465" if ssl else "587"))
            with (smtplib.SMTP_SSL if ssl else smtplib.SMTP)(host,port,timeout=12) as smtp:
                if not ssl: smtp.starttls()
                if os.getenv("SMTP_USER"): smtp.login(os.getenv("SMTP_USER"),os.getenv("SMTP_PASSWORD",""))
                smtp.send_message(msg)
            return True
        except (smtplib.SMTPException,OSError,ValueError):
            app.logger.warning("SMTP delivery failed.")
            return False
    def maybe_alert(u,score,urgent=False):
        if not u.get("alerts") or u.get("demo") or score<85: return
        last=u.get("last_alert","")
        if last and (datetime.now(timezone.utc)-datetime.fromisoformat(last)).total_seconds()<24*3600:return
        if send_mail(u["email"],"A wellbeing check-in from SoulSync","This is your opt-in reminder to check in with yourself and reach out to someone you trust or a qualified professional if you need support. SoulSync is not an emergency service."):
            u["last_alert"]=now()
    @app.before_request
    def origin_check():
        if showcase and request.endpoint in {"signup","login","forgot","reset_password"}:
            return err("Account features are disabled in the temporary demo.",403)
        if not demo and request.endpoint in {"forgot","reset_password"} and not os.getenv("SMTP_HOST"):
            return err("Email reset is unavailable on this host.",503)
        if request.method in ("POST","PUT","PATCH","DELETE"):
            origin=request.headers.get("Origin")
            allowed={request.host_url.rstrip("/"),os.getenv("APP_URL","http://localhost:5000").rstrip("/")}
            if demo: allowed|={"http://localhost:5173","http://127.0.0.1:5173","http://127.0.0.1:5000"}
            if not demo: allowed={os.environ.get("APP_URL","").rstrip("/")}
            if origin and origin.rstrip("/") not in allowed: return err("Request origin not allowed.",403)
    @app.after_request
    def response_headers(response):
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Referrer-Policy']='no-referrer'
        response.headers['X-Frame-Options']='DENY'
        response.headers['X-Robots-Tag']='noindex, nofollow'
        if request.endpoint != "assets":
            response.headers['Cache-Control']='no-store'
        return response
    @app.errorhandler(413)
    def size_error(e): return err("This request is too large.",413)
    @app.get("/api")
    @app.get("/api/health")
    def health(): return jsonify(status="API running",storage=store.mode,demo=demo,showcase=showcase,mail="Off" if showcase else "SMTP" if os.getenv("SMTP_HOST") else ("Local demo outbox" if demo else "Not configured"))
    @app.post("/api/signup")
    def signup():
        b=body(); name=str(b.get("name","")).strip()[:60]; email=str(b.get("email","")).lower().strip(); p=b.get("password","")
        if not name or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email) or len(email)>254:return err("Enter your name and a valid email address.")
        if not isinstance(p,str) or not 8<=len(p)<=128:return err("Use a password of 8–128 characters.")
        if email.endswith("@demo.invalid"):return err("Please use a real email domain.")
        u=fresh(name,email,p)
        if not store.add(u):return err("This email is already registered.",409)
        login_user(u);return jsonify(user=public(u)),201
    @app.post("/api/login")
    def login():
        b=body(); email=str(b.get("email","")).lower().strip();p=b.get("password","")
        u=store.email(email)
        if not u or not isinstance(p,str) or len(p)>128 or not check_password_hash(u["password"],p):return err("Email or password is incorrect.",401)
        login_user(u);return jsonify(user=public(u))
    @app.post("/api/demo")
    def demo_login():
        if not demo and not showcase:return err("Demo mode is disabled.",403)
        if showcase and session.get("uid"):store.delete(session["uid"])
        u=fresh("Alex","demo-"+secrets.token_hex(5)+"@demo.invalid",secrets.token_urlsafe(24),True)
        u["onboarded"]=True;u["profile"]={"hobbies":"walking, reading","food":"pasta","songs":"acoustic music"}
        today=datetime.now(timezone.utc).date()
        for i,m in [(4,"low"),(3,"okay"),(2,"good"),(1,"okay")]:
            d=(today-timedelta(days=i)).isoformat()
            u["checkins"][d]={"date":d,"mood":m,"sleep":7,"notes":"","habits":["Hydration","Rest"] if i%2 else ["Movement"],"created":now()}
            u["events"].append({"date":d+"T12:00:00+00:00","source":"sample","emotion":"stressed" if i==4 else "normal","score":{4:49,3:38,2:24,1:32}[i]})
        u["score"]=32
        if not store.add(u):return err("The demo is busy. Please try again later.",503)
        login_user(u);return jsonify(user=public(u))
    @app.get("/api/me")
    @auth
    def me(u):return jsonify(user=public(u))
    @app.post("/api/logout")
    def logout():
        if showcase:store.delete(session.get("uid"))
        session.clear()
        return jsonify(ok=True)
    @app.post("/api/forgot-password")
    def forgot():
        email=str(body().get("email","")).lower().strip()
        generic={"message":"If an account exists, a password reset link has been created. Check your inbox (or the local demo outbox)."}
        if not demo: generic["message"]="If an account exists, check your inbox for the reset link."
        if not email or len(email)>254:return jsonify(generic)
        with store.lock:
            u=store.email(email)
            if u:
                reset=u.get("reset") or {}
                if reset.get("created") and (datetime.now(timezone.utc)-datetime.fromisoformat(reset["created"])).total_seconds()<30:return jsonify(generic)
                token=secrets.token_urlsafe(32); expires=datetime.now(timezone.utc)+timedelta(minutes=30)
                u["reset"]={"hash":hashlib.sha256(token.encode()).hexdigest(),"expires":expires.isoformat(),"created":now()}
                store.save(u)
                link=os.getenv("APP_URL","http://localhost:5000").rstrip("/")+"/?"+urlencode({"reset":token,"email":email})
                delivered=send_mail(email,"Reset your SoulSync password","Open this link to choose a new password. It expires in 30 minutes and can be used once.\n\n"+link+"\n\nIf you didn't request this, ignore this message.")
                if not delivered:
                    u["reset"]=None;store.save(u)
                    return err("Password reset email is temporarily unavailable. Please try again later.",503)
                # Only disposable demo identities can expose a reset URL in the browser.
                if demo and u.get("demo") and not os.getenv("SMTP_HOST"):generic["demo_reset_url"]=link
        return jsonify(generic)
    @app.post("/api/reset-password")
    def reset_password():
        b=body();p=b.get("password",""); token=b.get("token","");email=str(b.get("email","")).lower().strip()
        if not isinstance(p,str) or not 8<=len(p)<=128:return err("Use a password of 8–128 characters.")
        if not isinstance(token,str) or len(token)>200:return err("Invalid or expired reset link.")
        with store.lock:
            u=store.email(email);r=u.get("reset") if u else None
            if not r or datetime.fromisoformat(r["expires"])<datetime.now(timezone.utc) or not secrets.compare_digest(r["hash"],hashlib.sha256(token.encode()).hexdigest()):return err("Invalid or expired reset link.")
            u["password"]=generate_password_hash(p);u["reset"]=None;u["auth_version"]=u.get("auth_version",0)+1
            store.save(u);session.clear()
        return jsonify(message="Password changed. Sign in with your new password.")
    @app.put("/api/profile")
    @auth
    def profile(u):
        b=body();p=u["profile"]
        for k in ("hobbies","food","songs"):
            if k in b:p[k]=str(b[k]).strip()[:160]
        if "name" in b and str(b["name"]).strip():u["name"]=str(b["name"]).strip()[:60]
        u["onboarded"]=True
        if not showcase and "alerts" in b:u["alerts"]=b["alerts"] is True
        store.save(u);return jsonify(user=public(u))
    @app.get("/api/chat")
    @auth
    def chat(u):return jsonify(messages=u["history"],score=u["score"])
    @app.post("/analyze")
    @app.post("/api/analyze")
    @auth
    def analyze(u):
        m=body().get("message","")
        if not isinstance(m,str) or not m.strip() or len(m)>5000:return err("Enter a message of 1–5000 characters.")
        m=m.strip()
        reply,emotion,score,urgent=respond(m,u["history"],{**u["profile"],"name":u["name"]},u["score"])
        if not urgent and re.search(r"\b(?:text insights|recent text analysis|recent patterns)\b",m.lower()):
            recent=next((s for s in reversed(u["social"]) if not s.get("simulated")),None)
            if recent:
                reply=f"Your recent text analysis had a {recent['dominant']} signal. That’s only a pattern in the text, not a conclusion about you. Does it match how you’ve actually been feeling, or was the text about something else?"
            else:
                reply="You haven’t analyzed any personal text yet. We can still talk here — how have the last few days been for you?"
            emotion="normal";score=u["score"]
        a={"id":secrets.token_hex(8),"role":"user","text":m,"emotion":emotion,"urgent":urgent,"date":now()}
        b={"id":secrets.token_hex(8),"role":"assistant","text":reply,"date":now(),"urgent":urgent}
        u["history"]=(u["history"]+[a,b])[-300:]
        u["score"]=score;event(u,"chat",emotion,score);maybe_alert(u,score,urgent);store.save(u)
        return jsonify(message=b,emotion=emotion,score=score,urgent=urgent,user_message=a)
    @app.delete("/api/chat")
    @auth
    def clear_chat(u):
        u["history"]=[];store.save(u);return jsonify(ok=True)
    @app.get("/api/dashboard")
    @auth
    def dashboard(u):return jsonify(checkins=list(u["checkins"].values()),events=u["events"],score=u["score"],social=u["social"][-20:],habits=HABITS)
    @app.put("/api/checkin")
    @auth
    def checkin(u):
        b=body();m=b.get("mood");d=str(b.get("date",""))
        try: day=datetime.strptime(d,"%Y-%m-%d").date()
        except ValueError:return err("Enter a valid date.")
        if day>datetime.now(timezone.utc).date()+timedelta(days=1):return err("Future check-ins are not supported.")
        if not isinstance(m,str) or m not in MOODS:return err("Select a mood.")
        sleep=b.get("sleep")
        if sleep is not None and (not isinstance(sleep,(int,float)) or isinstance(sleep,bool) or not 0<=sleep<=24):return err("Enter sleep between 0 and 24 hours.")
        habits=b.get("habits",[])
        if not isinstance(habits,list):return err("Invalid habits.")
        note=str(b.get("notes",""))[:2500]
        old=u["checkins"].get(d)
        entry={"date":d,"mood":m,"sleep":sleep,"notes":note,"habits":[h for h in HABITS if h in habits],"created":now()}
        u["checkins"][d]=entry
        if not old or old["mood"]!=m:
            u["score"]=smooth(u["score"],{"great":8,"good":18,"okay":30,"low":48,"rough":62}[m])
            event(u,"check-in",{"great":"happy","good":"happy","okay":"normal","low":"sad","rough":"stressed"}[m],u["score"])
        store.save(u);return jsonify(entry=entry,score=u["score"])
    @app.post("/api/social")
    @auth
    def social(u):
        b=body();t=b.get("text","");sim=b.get("simulated") is True
        if b.get("consent") is not True:return err("Consent is required before analyzing text.")
        if not isinstance(t,str) or not 1<=len(t.strip())<=20000:return err("Paste or upload 1–20,000 characters.")
        result=analyze_text(t)
        # Simulated feed is explicitly separate and never changes an account's real wellbeing score.
        if not sim:
            u["score"]=smooth(u["score"],result["target"],result["urgent"])
            event(u,"text analysis",result["dominant"],u["score"]);maybe_alert(u,u["score"],result["urgent"])
        result["score"]=result["target"] if sim else u["score"]
        result["date"]=now();result["simulated"]=sim
        u["social"]=(u["social"]+[result])[-50:];store.save(u);return jsonify(result=result)
    @app.delete("/api/data")
    @auth
    def clear_data(u):
        u["history"]=[];u["checkins"]={};u["events"]=[];u["social"]=[];u["score"]=12;store.save(u);return jsonify(ok=True)
    @app.get("/")
    def index():
        if (DIST/"index.html").exists():return send_from_directory(DIST,"index.html")
        return "API running"
    @app.get("/assets/<path:path>")
    def assets(path):return send_from_directory(DIST/"assets",path)
    return app

if __name__=="__main__":
    create_app().run(host="127.0.0.1",port=int(os.getenv("PORT","5000")),debug=False)
