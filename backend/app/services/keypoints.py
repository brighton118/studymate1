from app.services.ai_actions import generate_note_output
from app.services.prompts import build_key_points_prompt


async def extract_key_points(note: dict) -> tuple[str, str]:
    return await generate_note_output(note, build_key_points_prompt, temperature=0.2, max_output_tokens=900)
