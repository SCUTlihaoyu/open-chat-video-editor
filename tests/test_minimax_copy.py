import json
import os
import unittest
from unittest.mock import Mock, patch

import openai
from requests import Response

from configs.config import get_cfg_defaults
from generator.text.build import build_text_generator


class MiniMaxCopyTests(unittest.TestCase):
    def exercise(self, generator_type, source, host, expected):
        cfg = get_cfg_defaults()
        cfg.video_editor.text_gen.type = generator_type
        sent = []

        def send(session, request, **kwargs):
            self.assertEqual(request.url, "https://" + host + "/v1/chat/completions")
            self.assertEqual(request.headers["Authorization"], "Bearer fixture")
            body = json.loads(request.body)
            sent.append(body)
            self.assertEqual(body["model"], "MiniMax-M4")
            self.assertEqual(body["messages"][0]["role"], "user")
            prompt = body["messages"][0]["content"]
            answer = "Translated" if "翻译" in prompt else expected
            response = Response()
            response.status_code = 200
            response._content = json.dumps({
                "choices": [{"message": {"content": answer, "reasoning_content": "private"}}]
            }).encode()
            return response

        env = {"MINIMAX_API_KEY": "fixture"}
        if host != "api.minimax.io":
            env["MINIMAX_BASE_URL"] = "https://" + host + "/v1/"
        with patch.dict(os.environ, env, clear=True), patch("requests.Session.send", new=send):
            result = build_text_generator(cfg).run(source)
        return result, sent

    def test_text_input(self):
        result, sent = self.exercise("MiniMaxTextModel", "clouds", "api.minimax.io", "Clouds.")
        self.assertEqual(result, {"lang": "en", "out_text": [{"en": "Clouds"}]})
        self.assertEqual(len(sent), 1)

    def test_chinese_input_uses_same_provider_for_translation(self):
        result, sent = self.exercise("MiniMaxTextModel", "云", "api.minimaxi.com", "白云。")
        self.assertEqual(result, {"lang": "zh", "out_text": [{"zh": "白云", "en": "Translated"}]})
        self.assertEqual(len(sent), 2)

    def test_url_input(self):
        with patch("generator.text.models.chatgpt.get_paragraph_texts", return_value=["云" * 120]):
            result, sent = self.exercise("URL2TextMiniMaxModel", "https://example.org", "api.minimax.io", "白云。")
        self.assertEqual(result["out_text"], [{"zh": "白云", "en": "Translated"}])
        self.assertEqual(len(sent), 3)

    def test_missing_minimax_key(self):
        cfg = get_cfg_defaults()
        cfg.video_editor.text_gen.type = "MiniMaxTextModel"
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(ValueError, "MINIMAX_API_KEY"):
            build_text_generator(cfg)

    def test_existing_openai_backend(self):
        cfg = get_cfg_defaults()
        cfg.video_editor.text_gen.type = "ChatGPTModel"
        with patch.object(openai.Completion, "create", return_value=Mock(choices=[Mock(text="Clouds.")])) as create:
            self.assertEqual(build_text_generator(cfg).run("clouds")["out_text"], [{"en": "Clouds"}])
        self.assertEqual(create.call_args.kwargs["model"], "text-davinci-003")
