import os,tempfile,unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        os.environ["RAG_DB"]=str(Path(self.temp.name)/"test.db")
        os.environ["AI_PROVIDER"]="demo"
        self.client=TestClient(app)
        self.a=self.register("alice")
        self.b=self.register("bob")
    def tearDown(self): self.temp.cleanup()
    def register(self,user):
        r=self.client.post("/api/register",json={"username":user,"password":"StrongPass123"})
        self.assertEqual(r.status_code,201)
        return {"Authorization":"Bearer "+r.json()["token"]}
    def test_login_and_logout(self):
        r=self.client.post("/api/login",json={"username":"alice","password":"StrongPass123"})
        self.assertEqual(r.status_code,200)
        self.assertEqual(self.client.post("/api/logout",headers=self.a).status_code,200)
        self.assertEqual(self.client.get("/api/documents",headers=self.a).status_code,401)
    def test_private_document_and_history(self):
        self.client.post("/api/demo",headers=self.a)
        r=self.client.post("/api/ask",headers=self.a,json={"question":"How many vacation days?"})
        self.assertIn("15 paid vacation days",r.json()["answer"])
        self.assertEqual(len(r.json()["citations"]),1)
        self.assertEqual(self.client.get("/api/documents",headers=self.b).json(),[])
        self.assertFalse(self.client.post("/api/ask",headers=self.b,json={"question":"Vacation policy?"}).json()["grounded"])
        self.assertEqual(len(self.client.get("/api/history",headers=self.a).json()),1)
        self.assertEqual(self.client.get("/api/history",headers=self.b).json()[0]["citations"],[])
    def test_shared_and_delete_acl(self):
        r=self.client.post("/api/documents",headers=self.a,files={"file":("policy.txt",b"Office parking requires permit.")},data={"visibility":"shared"})
        self.assertEqual(r.status_code,201)
        id=r.json()["id"]
        self.assertEqual(len(self.client.get("/api/documents",headers=self.b).json()),1)
        self.assertTrue(self.client.post("/api/ask",headers=self.b,json={"question":"Office parking permit?"}).json()["grounded"])
        self.assertEqual(self.client.delete(f"/api/documents/{id}",headers=self.b).status_code,404)
        self.assertEqual(self.client.delete(f"/api/documents/{id}",headers=self.a).status_code,200)
        self.assertEqual(self.client.get("/api/history",headers=self.b).json(),[])
    def test_refusal_and_invalid_file(self):
        self.client.post("/api/demo",headers=self.a)
        r=self.client.post("/api/ask",headers=self.a,json={"question":"Recipe for chocolate cake?"})
        self.assertFalse(r.json()["grounded"])
        self.assertEqual(self.client.post("/api/documents",headers=self.a,files={"file":("bad.exe",b"bad")}).status_code,422)
