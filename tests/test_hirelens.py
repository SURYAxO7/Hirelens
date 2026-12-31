import io,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import fitz
from docx import Document
from backend import main
from backend.analysis import analyze,detect,requirement_map
class TestHireLens(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.mock=patch.object(main,"DB",Path(self.directory.name)/"history.sqlite3");self.mock.start()
        self.client=TestClient(main.app)
    def tearDown(self):
        self.client.close();self.mock.stop();self.directory.cleanup()
    def test_sample_and_matching(self):
        s=self.client.get("/api/sample").json()
        response=self.client.post("/api/analyze",json=s)
        self.assertEqual(response.status_code,200);r=response.json()
        self.assertGreaterEqual(r["score"],0);self.assertLessEqual(r["score"],100)
        self.assertIn("Python",[x["skill"] for x in r["matched"]])
        self.assertIn("Power BI",[x["skill"] for x in r["missing"]])
        self.assertTrue(all(x["evidence"] for x in r["matched"]))
        self.assertTrue(r["suggestions"]);self.assertTrue(r["questions"])
        self.assertEqual(self.client.get("/api/history").json(),[])
    def test_aliases_and_priorities(self):
        self.assertIn("JavaScript",detect("JavaScript"));self.assertNotIn("Java",detect("JavaScript"))
        priorities=requirement_map("Required skills:\nPython, SQL\nPreferred skills:\nTableau, Git")
        self.assertEqual(priorities["Tableau"],"preferred");self.assertEqual(priorities["SQL"],"required")
    def test_parse_text_pdf_docx(self):
        text="Python and SQL experience; analyzed customer datasets and validated results."
        for extension,raw in [("txt",text.encode())]:
            r=self.client.post("/api/parse",files={"file":("resume."+extension,raw)});self.assertEqual(r.status_code,200);self.assertIn("Python",r.json()["text"])
        pdf=fitz.open();page=pdf.new_page();page.insert_text((72,72),text);raw=pdf.tobytes();pdf.close()
        r=self.client.post("/api/parse",files={"file":("resume.pdf",raw)});self.assertEqual(r.status_code,200);self.assertIn("Python",r.json()["text"])
        doc=Document();doc.add_paragraph(text);buf=io.BytesIO();doc.save(buf)
        r=self.client.post("/api/parse",files={"file":("resume.docx",buf.getvalue())});self.assertEqual(r.status_code,200);self.assertIn("Python",r.json()["text"])
    def test_reject_bad_input(self):
        self.assertEqual(self.client.post("/api/parse",files={"file":("resume.exe",b"data")}).status_code,400)
        self.assertEqual(self.client.post("/api/analyze",json={"resume":"short","job_description":"short"}).status_code,422)
    def test_no_catalog_requirements(self):
        r=analyze("Designed pottery vessels and operated ceramic kilns for a studio.", "Create clay sculpture using ceramic kilns and porcelain materials.")
        self.assertIsNone(r["coverage"]);self.assertEqual(r["score"],r["similarity"])
    def test_history_privacy(self):
        saved=self.client.post("/api/history",json={"score":65,"coverage":70,"matched":7,"missing":3}).json()
        self.assertTrue(saved["saved"]);rows=self.client.get("/api/history").json();self.assertEqual(len(rows),1)
        self.assertNotIn("resume",rows[0]);self.assertEqual(rows[0]["score"],65)
        self.assertTrue(self.client.delete("/api/history").json()["cleared"]);self.assertEqual(self.client.get("/api/history").json(),[])
    def test_assets_and_local_ai_validation(self):
        self.assertEqual(self.client.get("/").status_code,200);self.assertEqual(self.client.get("/app.js").status_code,200);self.assertEqual(self.client.get("/styles.css").status_code,200)
        self.assertEqual(self.client.post("/api/ai/draft",json={"bullet":"This is a very long bullet.","model":"https://example.com"}).status_code,422)
    def test_ai_response_guard(self):
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self):return b'{"response":"Built 50 pipelines."}'
        class Opener:
            def open(self,*args,**kwargs):return Response()
        with patch.object(main.urllib.request,"build_opener",return_value=Opener()):
            r=self.client.post("/api/ai/draft",json={"bullet":"Built 2 pipelines to validate records."})
            self.assertEqual(r.status_code,422)
if __name__=="__main__":unittest.main()
