import os
from dotenv import dotenv_values, find_dotenv, load_dotenv

value = dotenv_values(find_dotenv()).get("GEMINI_API_KEY")
print("value in file:", None if value is None else f"{len(value)} characters")
print("load_dotenv found a file:", load_dotenv())
print("now in os.environ:", "GEMINI_API_KEY" in os.environ)