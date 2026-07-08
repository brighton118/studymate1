from app.services.ai_actions import generate_note_output
from app.services.prompts import build_quiz_prompt


async def generate_quiz(note: dict) -> tuple[str, str]:
    return await generate_note_output(note, build_quiz_prompt, temperature=0.45, max_output_tokens=1200)
