import asyncio

import app.services.explanations as explanations
import app.services.keypoints as keypoints
import app.services.quiz as quiz
import app.services.summary as summary

NOTE = {
    "title": "Gradient Descent",
    "course": "AI Engineering",
    "topic": "Optimization",
    "content": "Gradient descent minimizes a loss function by following the negative gradient.",
}


def _patch_generate_content(monkeypatch, module, text: str) -> dict:
    calls: dict = {}

    async def fake_generate_content(prompt, *, temperature, max_output_tokens):
        calls["prompt"] = prompt
        calls["temperature"] = temperature
        calls["max_output_tokens"] = max_output_tokens
        return {"text": text}

    monkeypatch.setattr(module, "generate_content", fake_generate_content)
    return calls


def test_summarize_note_uses_summary_prompt_and_settings(monkeypatch) -> None:
    calls = _patch_generate_content(monkeypatch, summary, "A summary.")
    prompt, output = asyncio.run(summary.summarize_note(NOTE))
    assert output == "A summary."
    assert prompt == calls["prompt"]
    assert "Summarize these study notes" in prompt
    assert "Gradient Descent" in prompt
    assert calls["temperature"] == 0.25
    assert calls["max_output_tokens"] == 900


def test_generate_quiz_uses_quiz_prompt_and_settings(monkeypatch) -> None:
    calls = _patch_generate_content(monkeypatch, quiz, "A quiz.")
    prompt, output = asyncio.run(quiz.generate_quiz(NOTE))
    assert output == "A quiz."
    assert "practice quiz" in prompt
    assert calls["temperature"] == 0.45
    assert calls["max_output_tokens"] == 1200


def test_explain_note_uses_explanation_prompt_and_settings(monkeypatch) -> None:
    calls = _patch_generate_content(monkeypatch, explanations, "An explanation.")
    prompt, output = asyncio.run(explanations.explain_note(NOTE))
    assert output == "An explanation."
    assert "Explain these notes simply" in prompt
    assert calls["temperature"] == 0.35
    assert calls["max_output_tokens"] == 1000


def test_extract_key_points_uses_key_points_prompt_and_settings(monkeypatch) -> None:
    calls = _patch_generate_content(monkeypatch, keypoints, "Key points.")
    prompt, output = asyncio.run(keypoints.extract_key_points(NOTE))
    assert output == "Key points."
    assert "key points" in prompt
    assert calls["temperature"] == 0.2
    assert calls["max_output_tokens"] == 900
