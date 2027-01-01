## telecharger les 2 models bge-m3 et qwen2.5:7b
docker run --rm -it -v ollama_models:/root/.ollama ollama/ollama:0.5.4 pull bge-m3
docker run --rm -it -v ollama_models:/root/.ollama ollama/ollama:0.5.4 pull qwen2.5:7b
docker compose restart ollama
docker compose exec ollama ollama list
docker compose exec ollama ollama run qwen2.5:7b "Réponds uniquement OK"
curl.exe http://localhost:11434/api/embeddings -d '{\"model\": \"bge-m3\", \"prompt\": \"arret cardiaque\"}'