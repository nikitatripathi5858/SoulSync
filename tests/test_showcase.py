from backend.app import create_app

def test_showcase(tmp_path,monkeypatch):
    origin="https://sample.onrender.com"
    monkeypatch.setenv("APP_URL",origin)
    app=create_app(dict(SECRET_KEY="test-secret",SHOWCASE=True,DEMO_MODE=False,TESTING=True,DATA_DIR=tmp_path))
    c=app.test_client()
    d=app.test_client()
    opt=dict(base_url=origin,headers={"Origin":origin})
    assert c.get('/api/health',**opt).json['showcase']
    for url in ('signup','login','forgot-password','reset-password'):
        assert c.post('/api/'+url,json={},**opt).status_code==403
    assert c.post('/api/demo',base_url=origin,headers={"Origin":"https://other.invalid"}).status_code==403
    s=c.post("/api/demo",**opt)
    assert s.status_code==200
    assert 'Secure' in s.headers['Set-Cookie'] and 'HttpOnly' in s.headers['Set-Cookie']
    assert c.post("/api/analyze",json={"message":"I'm stressed about exams"},**opt).status_code==200
    assert d.post("/api/demo",**opt).status_code==200
    assert d.get("/api/chat",**opt).json["messages"]==[]
    assert len(c.get("/api/chat",**opt).json["messages"])==2
    assert c.post('/api/logout',**opt).status_code==200
    assert c.get('/api/me',**opt).status_code==401
    store=app.extensions['store']
    assert len(store.rows)==1
    tm=store.clock()
    store.clock=lambda:tm+3660
    assert d.get('/api/me',**opt).status_code==401
    assert not store.rows
    assert not list(tmp_path.iterdir())
