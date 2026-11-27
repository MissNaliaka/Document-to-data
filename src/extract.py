from pydantic import ValidationError
import time
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import errors
from src.pdf_reader import format_for_llm, read_pages
from src.schemas import MonetaryPolicyStatement

load_dotenv()  # must run before reading the key
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

MODEL = "gemini-3.6-flash"  # check Google's docs for the current Flash model name
MAX_RETRIES = 2
PAGES_TO_READ = set(range(1, 11))


SYSTEM = """You extract structured data from Central Bank of Kenya Monetary Policy Statements.
Use only what the text states. If a value is not stated, use null where the schema allows it. Never guess.
Each page starts with a marker like [PDF PAGE 6]. For page fields, use that number,
not any printed page number in a footer."""



def call_model(contents: str) -> str:
    for attempt in range(4):
        try:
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
            return response.text
        except errors.ServerError:
            if attempt == 3:
                raise
            wait = 5 * 2**attempt  # 5s, 10s, 20s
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
    pdf = Path("data/raw/58th Monetary Policy Statement, June 2026.pdf")
    result = extract(pdf)
    print(result.model_dump_json(indent=2))