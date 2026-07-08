from app.services.ai_actions import generate_note_output
from app.services.prompts import build_explanation_prompt


async def explain_note(note: dict) -> tuple[str, str]:
    return await generate_note_output(note, build_explanation_prompt, temperature=0.35, max_output_tokens=1000)
