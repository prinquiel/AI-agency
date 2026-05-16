import json
from pydantic import BaseModel


def build_extraction_prompt(raw_text: str, schema: type[BaseModel]) -> str:
    schema_json = json.dumps(schema.model_json_schema(), indent=2)

    return f"""You are a data extraction engine. Your only job is to extract structured data from input text and return valid JSON.

RULES:
- Return ONLY a valid JSON object. No markdown, no code fences, no explanation, no preamble.
- Match the exact field names from the schema below.
- If a field is optional and the data is not present in the text, use null.
- For dates, always normalize to ISO 8601 format: YYYY-MM-DD or YYYY-MM-DDTHH:MM:SSZ.
- For monetary amounts, return numbers not strings. Write 49.99 not "$49.99".
- For enums, return only one of the allowed values listed in the schema.
- Do not invent data that is not present in the input text.
- Do not add fields that are not in the schema.

OUTPUT SCHEMA:
{schema_json}

INPUT TEXT:
{raw_text}

JSON OUTPUT:"""