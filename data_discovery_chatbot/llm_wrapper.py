import subprocess
import json
from typing import Optional
from config import OLLAMA_MODEL

try:
    import ollama

    HAVE_OLLAMA_CLIENT = True
except Exception:
    HAVE_OLLAMA_CLIENT = False


def call_llm(
    prompt: str,
    max_tokens: int = 512,
    temperature: float = 0.0,
    top_k: int = 1,
    top_p: float = 0.4,
    system_prompt: Optional[str] = None,
) -> str:
    """
    Generate a response from local Ollama LLM.

    Parameters
    ----------
    prompt : str
        The user question or message.
    max_tokens : int, optional
        Maximum tokens to generate.
    temperature : float, optional
        Sampling temperature.
    top_k : int, optional
        Top-K sampling (default 1 for deterministic).
    top_p : float, optional
        Nucleus sampling (default 0.4 for focused output).
    system_prompt : str, optional
        System prompt to instruct the model (e.g., "Answer only using provided context...").

    Returns
    -------
    str
        The generated response.
    """
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    if HAVE_OLLAMA_CLIENT:
        try:
            resp = ollama.chat(
                model=OLLAMA_MODEL,
                messages=messages,
                options={
                    "temperature": temperature,
                    "top_k": top_k,
                    "top_p": top_p,
                    "num_predict": max_tokens,
                },
            )
            if isinstance(resp, dict) and "choices" in resp:
                try:
                    return resp["choices"][0]["message"]["content"]
                except Exception:
                    return str(resp)
            return str(resp)
        except Exception as e:
            print("ollama python client failed:", e)

    # fallback to CLI: advanced params may not be supported
    try:
        cmd = ["ollama", "run", OLLAMA_MODEL, prompt]
        completed = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return completed.stdout.strip()
    except Exception as e:
        raise RuntimeError(
            "Failed to call local LLM via ollama (client and CLI both failed). Error: "
            + str(e)
        )
