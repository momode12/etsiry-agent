import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=os.environ["CF_API_TOKEN"],
    base_url=f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CF_ACCOUNT_ID']}/ai/v1",
)

print("--- Test embeddings ---")
emb = client.embeddings.create(model=os.environ["EMBED_MODEL"], input=["bonjour"])
print("OK, taille du vecteur :", len(emb.data[0].embedding))

print("--- Test tool calling ---")
resp = client.chat.completions.create(
    model=os.environ["LLM_MODEL"],
    messages=[{"role": "user", "content": "Combien font 1450 * 12 ?"}],
    tools=[{"type": "function", "function": {
        "name": "calculate",
        "description": "Calcule une expression mathématique",
        "parameters": {"type": "object",
                       "properties": {"expression": {"type": "string"}},
                       "required": ["expression"]}}}],
)
print(resp.choices[0].message.tool_calls)