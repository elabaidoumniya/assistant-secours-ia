import os
import httpx
from app.prompts.nlu_classifier import NLU_SYSTEM_PROMPT
from app.schemas.nlu import ClassificationResult

DEFAULT_OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
DEFAULT_NLU_MODEL = os.getenv("OLLAMA_NLU_MODEL", "qwen2.5:7b")
DEFAULT_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "bge-m3")


class OllamaNLUClient:
    def __init__(
        self,
        base_url: str = DEFAULT_OLLAMA_URL,
        nlu_model: str = DEFAULT_NLU_MODEL,
        embed_model: str = DEFAULT_EMBED_MODEL,
        timeout_seconds: float = 60.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.nlu_model = nlu_model
        self.embed_model = embed_model
        self.timeout_seconds = timeout_seconds

    def classify(self, text: str) -> ClassificationResult:
        cleaned = text.strip()
        payload = {
            "model": self.nlu_model,
            "stream": False,
            "messages": [
                {"role": "system", "content": NLU_SYSTEM_PROMPT},
                {"role": "user", "content": cleaned},
            ],
            "format": ClassificationResult.model_json_schema(),
            "options": {
                "temperature": 0.0,
                "num_predict": 150,
            },
        }
        with httpx.Client(timeout=self.timeout_seconds) as client:
            resp = client.post(f"{self.base_url}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()

        content = data["message"]["content"]
        return ClassificationResult.model_validate_json(content)

    def embed(self, text: str) -> list[float]:
        payload = {
            "model": self.embed_model,
            "input": text.strip(),
        }
        with httpx.Client(timeout=self.timeout_seconds) as client:
            resp = client.post(f"{self.base_url}/api/embed", json=payload)
            resp.raise_for_status()
            data = resp.json()

        embeddings = data.get("embeddings") or []
        if not embeddings:
            raise ValueError("Aucun vecteur retourné par Ollama (/api/embed).")
        return embeddings[0]