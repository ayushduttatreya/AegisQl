"""
OpenRouter Client implementation.
"""

from openai import OpenAI, APIError

from backend.llm.base import BaseLLMClient, LLMError

class OpenRouterClient(BaseLLMClient):
    """LLM Client for the OpenRouter API."""

    def __init__(self, api_key: str, model: str = "openrouter/auto"):
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key
        )
        self.model = model

    def clean_output(self, text: str) -> str:
        """Removes markdown formatting and common wrappers from the generated SQL."""
        return text.replace("```sql", "").replace("```", "").strip()

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate response via OpenRouter with 1 retry."""
        attempt = 0
        while attempt < 2:
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0
                )
                
                content = response.choices[0].message.content
                if not content:
                    raise LLMError("OpenRouter returned an empty response.")
                
                return self.clean_output(content)
            except APIError as e:
                attempt += 1
                if attempt >= 2:
                    raise LLMError(f"OpenRouter API error after retry: {e}")
            except Exception as e:
                raise LLMError(f"Unexpected OpenRouter error: {e}")
