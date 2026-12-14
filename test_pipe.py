import unittest
from unittest.mock import MagicMock, patch

import sinogate_pipe


class TestSinoGatePipe(unittest.TestCase):
    def test_base_url_selection(self):
        p = sinogate_pipe.Pipe()
        self.assertEqual(p._base_url(), sinogate_pipe.OVERSEAS_BASE_URL)
        p.valves.SITE = "domestic"
        self.assertEqual(p._base_url(), sinogate_pipe.DOMESTIC_BASE_URL)

    @patch("sinogate_pipe.requests.get")
    def test_pipes_filters_video_and_keeps_chat_and_image(self, mock_get):
        resp = MagicMock()
        resp.json.return_value = {
            "data": [
                {"id": "deepseek-v4-1-flash-261017"},
                {"id": "dola-seedream-5-5-261028"},
                {"id": "dreamina-seedance-2-0-fast-260128"},
            ]
        }
        mock_get.return_value = resp
        p = sinogate_pipe.Pipe()
        ids = [m["id"] for m in p.pipes()]
        self.assertIn("deepseek-v4-1-flash-261017", ids)
        self.assertIn("dola-seedream-5-5-261028", ids)
        self.assertNotIn("dreamina-seedance-2-0-fast-260128", ids)

    @patch("sinogate_pipe.requests.post")
    def test_non_streaming_chat_with_reasoning(self, mock_post):
        resp = MagicMock(ok=True, status_code=200)
        resp.json.return_value = {
            "choices": [
                {"message": {"reasoning_content": "Step 1", "content": "Final answer"}}
            ]
        }
        mock_post.return_value = resp
        p = sinogate_pipe.Pipe()
        p.valves.API_KEY = "sk-sg-test"
        out = p.pipe({"model": "sinogate.deepseek-v4-1-flash-261017", "stream": False, "messages": [{"role": "user", "content": "hi"}]})
        self.assertIn("<think>\nStep 1\n</think>", out)
        self.assertIn("Final answer", out)

    @patch("sinogate_pipe.requests.post")
    def test_image_model_returns_markdown(self, mock_post):
        resp = MagicMock(ok=True, status_code=200)
        resp.json.return_value = {"data": [{"url": "https://cdn.example.com/1.png"}]}
        mock_post.return_value = resp
        p = sinogate_pipe.Pipe()
        p.valves.API_KEY = "sk-sg-test"
        out = p.pipe({"model": "sinogate.dola-seedream-5-5-261028", "messages": [{"role": "user", "content": "jade gate"}]})
        self.assertEqual(out, "![Generated Image 1](https://cdn.example.com/1.png)")


if __name__ == "__main__":
    unittest.main()
