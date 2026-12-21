from unittest import TestCase
from unittest.mock import patch
from app import ai
from app.retrieval import answer

class ProviderTests(TestCase):
    def test_ollama_chat_embed_contract(self):
        with patch.dict("os.environ",{"AI_PROVIDER":"ollama"}),patch("app.ai._request") as request:
            request.return_value={"message":{"content":"ok"}}
            self.assertEqual(ai.chat("system","question"),"ok")
            self.assertTrue(request.call_args.args[0].endswith("/api/chat"))
            request.return_value={"embeddings":[[1.0,0.0]]}
            self.assertEqual(ai.embed(["document"]),[[1.0,0.0]])
            self.assertTrue(request.call_args.args[0].endswith("/api/embed"))
    def test_openai_chat_embed_contract(self):
        with patch.dict("os.environ",{"AI_PROVIDER":"openai","OPENAI_API_KEY":"test-only-key"}),patch("app.ai._request") as request:
            request.return_value={"choices":[{"message":{"content":"ok"}}]}
            self.assertEqual(ai.chat("system","question"),"ok")
            self.assertEqual(request.call_args.args[2]["Authorization"],"Bearer test-only-key")
            request.return_value={"data":[{"index":1,"embedding":[0,1]},{"index":0,"embedding":[1,0]}]}
            self.assertEqual(ai.embed(["one","two"]),[[1,0],[0,1]])
    def test_reject_invalid_citations(self):
        candidate={"id":1,"doc_id":1,"content":"Policy example","name":"policy.txt","location":"Section 1","score":.9}
        with patch.dict("os.environ",{"AI_PROVIDER":"ollama"}),patch("app.ai.json_chat",return_value={"answer":"invented","sources":[99]}):
            self.assertFalse(answer("policy",[candidate])["grounded"])
        with patch.dict("os.environ",{"AI_PROVIDER":"ollama"}),patch("app.ai.json_chat",return_value={"answer":"Policy example","sources":[1]}):
            self.assertTrue(answer("policy",[candidate])["grounded"])
