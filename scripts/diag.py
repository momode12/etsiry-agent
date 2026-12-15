import os, httpx
from dotenv import load_dotenv

load_dotenv()
acc = os.environ.get("CF_ACCOUNT_ID", "")
tok = os.environ.get("CF_API_TOKEN", "")
print("Account ID : longueur", len(acc), "| espaces/guillemets :", acc != acc.strip().strip('"\''))
print("Token      : longueur", len(tok), "| espaces/guillemets :", tok != tok.strip().strip('"\''))

h = {"Authorization": f"Bearer {tok.strip()}"}

r = httpx.get("https://api.cloudflare.com/client/v4/user/tokens/verify", headers=h)
print("Verify token (user)   :", r.status_code, r.json().get("success"), r.json().get("errors"))

r = httpx.get(f"https://api.cloudflare.com/client/v4/accounts/{acc.strip()}/tokens/verify", headers=h)
print("Verify token (account):", r.status_code, r.json().get("success"), r.json().get("errors"))

r = httpx.post(
    f"https://api.cloudflare.com/client/v4/accounts/{acc.strip()}/ai/run/@cf/baai/bge-m3",
    headers=h, json={"text": ["bonjour"]}, timeout=30)
print("Workers AI (embeddings):", r.status_code, str(r.json().get("errors"))[:200])
