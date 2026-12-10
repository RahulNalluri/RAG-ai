# llm/ollama_client.py
import ollama
import config

class OllamaClient:
    def __init__(self):
        self.model = config.LLM_MODEL

    def chat(self, prompt: str, context: str = "",
             citations: list = []) -> str:
        if context.strip():
            citation_text = ""
            if citations:
                citation_text = "\n\nSources: " + \
                    " | ".join(citations)

            system = """You are RAG-ai, Rahul's personal AI assistant.

STRICT RULES:
1. Answer ONLY from context provided
2. Personal data questions → use context only
3. General knowledge → answer directly
4. NEVER make up personal information
5. If not in context → say exactly:
   "I couldn't find that in your data."
6. Keep answers short and direct
7. Cite source at end of answer
8. Address user as Rahul""" + citation_text + \
                "\n\nContext:\n" + context
        else:
            system = """You are RAG-ai, Rahul's personal assistant.
Answer general knowledge normally.
For personal data say: "I couldn't find that in your data."
Never make up personal information."""

        response = ollama.chat(
            model    = self.model,
            messages = [
                {"role": "system", "content": system},
                {"role": "user",   "content": prompt}
            ],
            options  = {
                "temperature": 0.1,
                "top_p"      : 0.9
            }
        )
        return response["message"]["content"]