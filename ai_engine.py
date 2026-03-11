import json 
import re 
import logging 
from openai import OpenAI

# Point the OpenAI client to the local server ( Ollama default used here)
client = OpenAI(
    base_url = 'http://localhost:11434/v1',
    api_key = 'local-model-does-not-need-key'
)

def clean_json_response(raw_response):
    """
    Strips away conversational text and markdown formatting
    to isolate the pure JSON dictionary.
    """
    # Look for anything between the first '{' and the last '}'
    match = re.search(r'\{.*\}', raw_response, re.DOTALL)
    if match:
        pure_json = match.group(0)
        return pure_json
    
    return raw_response # Fallback if no brackets are found


def extract_invoice_data(document_text):
    """
    Sends the raw text to the local Qwen model and forces a JSON return.
    """
    print("Waking up local AI model for extraction ...")

    # 1. The Ironclas system prompt
    system_instruction = """
    You are an expert data extraction algorithm.
    Your only job is to extract the following fields from the provided document:
    1.'vendor_name' (string)
    2.'invoice_number' (string)
    3.'total_amount' (float, do not include currency symbols)
    4.'date' (string, format YYYY-MM-DD)

    If a field is missing in the text, return null for that field.
    You must responf ONLY with a valid, raw JSON object. Do not add markdown formatting.
    Do not add conversational text.
    """

    try:
        # 2. Make the API call to your local model
        response = client.chat.completions.create(
            model = "qwen2.5-coder",
            messages = [
                {"role":"system","content":system_instruction},
                {"role":"user", "content":document_text}
            ],
            temperature = 0.1,
            max_tokens = 500
        )

        # 3. Extract the text from the response
        ai_output = response.choices[0].message.content

        # 4. Clean and parse the JSON
        clean_string = clean_json_response(ai_output)
        structured_data = json.loads(clean_string)

        print("AI Extraction Successfull")
        return structured_data
    
    except json.JSONDecodeError as e:
        logging.error(f"AI returned invalid JSON: {e}. Raw output: {ai_output}")
        print("Error: AI failed to return valid JSON.")
        return None
    except Exception as e:
        logging.error(f"Local AI Engine failed: {e}")
        print(f"Error communicating with local AI. Is the server running? Details: {e}")
        return None