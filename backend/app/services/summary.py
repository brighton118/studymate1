from app.services.ai_actions import generate_note_output
from app.services.prompts import build_summary_prompt


async def summarize_note(note: dict) -> tuple[str, str]:
    return await generate_note_output(note, build_summary_prompt, temperature=0.25, max_output_tokens=900)
