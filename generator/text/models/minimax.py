import os

import requests


def minimax_completion(configured_key):
    api_key = os.environ.get("MINIMAX_API_KEY") or configured_key
    if not api_key:
        raise ValueError("Set MINIMAX_API_KEY or video_editor.text_gen.api_key")
    base_url = os.environ.get("MINIMAX_BASE_URL") or "https://api.minimax.io/v1"

    def complete(prompt):
        response = requests.post(
            base_url.rstrip("/") + "/chat/completions",
            headers={"Authorization": "Bearer " + api_key},
            json={
                "model": "MiniMax-M4",
                "messages": [{"role": "user", "content": prompt}],
                "reasoning_effort": "low",
                "max_completion_tokens": 4096,
            },
            timeout=120,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

    return complete
