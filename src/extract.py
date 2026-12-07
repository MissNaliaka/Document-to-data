import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import errors
from pydantic import ValidationError

from src.pdf_reader import format_for_llm, read_pages
from src.schemas import MonetaryPolicyStatement

load_dotenv()  # must run before reading the key
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

MODEL = "gemini-3.6-flash"
MAX_RETRIES = 2  # retries when the answer fails validation
PAGES_TO_READ = set(range(1, 16))  # PDF pages 1-15
USAGE: list[dict] = []  # for logging usage stats

SYSTEM = """You extract structured data from Central Bank of Kenya Monetary Policy Statements.
Use only what the text states. If a value is not stated, use null where the schema allows it. Never guess.
Each page starts with a marker like [PDF PAGE 6]. For page fields, use that number,
not any printed page number in a footer."""


def call_model(contents: str) -> str:
    for attempt in range(6):
        try:
            started = time.perf_counter()
            response = client.models.generate_content(
                model=MODEL,
                contents=contents,
                config={
                    "system_instruction": SYSTEM,
                    "response_mime_type": "application/json",
                    "response_json_schema": MonetaryPolicyStatement.model_json_schema(),
                    "max_output_tokens": 4096,
                },
            )
            usage = response.usage_metadata
            USAGE.append({
                "seconds": round(time.perf_counter() - started, 2),
                "prompt_tokens": getattr(usage, "prompt_token_count", None),
                "output_tokens": getattr(usage, "candidates_token_count", None),
                "thought_tokens": getattr(usage, "thoughts_token_count", None),
            })
            return response.text
        except errors.ServerError:
            if attempt == 5:
                raise
            wait = 5 * 2**attempt  # 5, 10, 20, 40, 80 seconds
            print(f"Gemini server error, waiting {wait}s before retrying...")
            time.sleep(wait)


def describe_errors(err: ValidationError) -> str:
    lines = []
    for e in err.errors():
        where = ".".join(str(part) for part in e["loc"]) or "whole record"
        lines.append(f"- {where}: {e['msg']}")
    return "\n".join(lines)


def extract(pdf_path: str | Path) -> MonetaryPolicyStatement:
    pages = read_pages(pdf_path)
    document_text = format_for_llm(pages, wanted=PAGES_TO_READ)
    prompt = document_text

    for attempt in range(MAX_RETRIES + 1):
        raw = call_model(prompt)
        try:
            return MonetaryPolicyStatement.model_validate_json(raw)
        except ValidationError as err:
            if attempt == MAX_RETRIES:
                raise
            problems = describe_errors(err)
            print(f"Attempt {attempt + 1} failed validation:\n{problems}\nRetrying...")
            prompt = (
                f"{document_text}\n\n---\n"
                f"Your previous answer was:\n{raw[:3000]}\n\n"
                f"It failed validation with these errors:\n{problems}\n\n"
                "Return corrected JSON. Change only what the errors require."
            )


if __name__ == "__main__":
    pdf = next(Path("data/raw").glob("*58th*.pdf"))
    result = extract(pdf)
    print(result.model_dump_json(indent=2))