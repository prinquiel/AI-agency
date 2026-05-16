import json
import os

import anthropic
from pydantic import BaseModel, ValidationError

from shared.extractor.prompt import build_extraction_prompt

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


class ExtractionError(Exception):
    """Raised when extraction fails after all retries are exhausted."""
    pass


def _strip_fences(text: str) -> str:
    """
    Remove markdown code fences if Claude accidentally added them.
    Handles ```json ... ``` and ``` ... ``` variants.
    """
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first line (```json or ```) and last line (```)
        lines = lines[1:] if lines[0].startswith("```") else lines
        lines = lines[:-1] if lines[-1].strip() == "```" else lines
        text = "\n".join(lines).strip()
    return text


def extract(
    raw_text: str,
    schema: type[BaseModel],
    max_retries: int = 3,
    verbose: bool = True,
) -> BaseModel:
    """
    Extract structured data from raw_text into the given Pydantic schema.

    Args:
        raw_text:    The unstructured input text to extract from.
        schema:      The Pydantic model class defining the output structure.
        max_retries: How many attempts before giving up.
        verbose:     Print attempt progress to stdout.

    Returns:
        A validated instance of the given schema.

    Raises:
        ExtractionError: If all retries are exhausted without a valid result.
    """
    last_error: str | None = None
    messages: list[dict] = []

    for attempt in range(1, max_retries + 1):
        if verbose:
            print(f"  Attempt {attempt}/{max_retries}...")

        # ── Build the message list ────────────────────────────────────────
        if attempt == 1:
            # First attempt: send the full extraction prompt
            messages = [
                {
                    "role": "user",
                    "content": build_extraction_prompt(raw_text, schema),
                }
            ]
        else:
            # Retry: append the error to the existing conversation
            # Claude can see its own bad output and fix it precisely
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"Your previous output failed with this error:\n\n"
                        f"{last_error}\n\n"
                        f"Return ONLY the corrected JSON object. "
                        f"No explanation, no markdown, no code fences."
                    ),
                }
            )

        # ── Call the API ──────────────────────────────────────────────────
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=messages,
        )

        raw_output = response.content[0].text.strip()

        if verbose:
            print(f"  Raw output preview: {raw_output[:80]}...")

        # Save assistant response for the next retry turn
        messages.append(
            {
                "role": "assistant",
                "content": raw_output,
            }
        )

        # ── Strip accidental markdown fences ─────────────────────────────
        cleaned = _strip_fences(raw_output)

        # ── Attempt JSON parse ────────────────────────────────────────────
        try:
            parsed_dict = json.loads(cleaned)
        except json.JSONDecodeError as e:
            last_error = (
                f"JSON parse error: {e}\n"
                f"Your raw output was:\n{raw_output}"
            )
            if verbose:
                print(f"  ✗ JSON parse failed: {e}")
            continue  # go to next attempt

        # ── Attempt Pydantic validation ───────────────────────────────────
        try:
            validated = schema.model_validate(parsed_dict)
            if verbose:
                print(f"  ✓ Extracted and validated on attempt {attempt}")
            return validated
        except ValidationError as e:
            last_error = (
                f"Schema validation error:\n{e}\n\n"
                f"The schema requires these fields:\n"
                f"{list(schema.model_fields.keys())}"
            )
            if verbose:
                print(f"  ✗ Validation failed: {e.error_count()} error(s)")
            continue  # go to next attempt

    # ── All retries exhausted ─────────────────────────────────────────────
    raise ExtractionError(
        f"Failed to extract valid {schema.__name__} "
        f"after {max_retries} attempts.\n"
        f"Last error:\n{last_error}"
    )