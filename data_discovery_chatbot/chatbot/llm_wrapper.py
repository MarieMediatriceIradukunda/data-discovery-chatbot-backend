# import subprocess
# import json
# from typing import Optional
# from ..config import OLLAMA_MODEL
# import textwrap

# try:
#     import ollama

#     HAVE_OLLAMA_CLIENT = True
# except Exception:
#     HAVE_OLLAMA_CLIENT = False


# def call_llm(
#     prompt: str,
#     max_tokens: int = 512,
#     temperature: float = 0.0,
#     top_k: int = 1,
#     top_p: float = 0.4,
#     system_prompt: Optional[str] = None,
# ) -> str:
#     """
#     Generate a response from local Ollama LLM.

#     Parameters
#     ----------
#     prompt : str
#         The user question or message.
#     max_tokens : int, optional
#         Maximum tokens to generate.
#     temperature : float, optional
#         Sampling temperature.
#     top_k : int, optional
#         Top-K sampling (default 1 for deterministic).
#     top_p : float, optional
#         Nucleus sampling (default 0.4 for focused output).
#     system_prompt : str, optional
#         System prompt to instruct the model (e.g., "Answer only using provided context...").

#     Returns
#     -------
#     str
#         The generated response.
#     """
#     messages = []
#     if system_prompt:
#         messages.append({"role": "system", "content": system_prompt})
#     messages.append({"role": "user", "content": prompt})

#     if HAVE_OLLAMA_CLIENT:
#         try:
#             resp = ollama.chat(
#                 model=OLLAMA_MODEL,
#                 messages=messages,
#                 options={
#                     "temperature": temperature,
#                     "top_k": top_k,
#                     "top_p": top_p,
#                     "num_predict": max_tokens,
#                 },
#             )
#             if isinstance(resp, dict) and "choices" in resp:
#                 try:
#                     return resp["choices"][0]["message"]["content"]
#                 except Exception:
#                     return str(resp)
#             return str(resp)
#         except Exception as e:
#             print("ollama python client failed:", e)

#     # fallback to CLI: advanced params may not be supported
#     try:
#         cmd = ["ollama", "run", OLLAMA_MODEL, prompt]
#         completed = subprocess.run(cmd, capture_output=True, text=True, check=True)
#         return completed.stdout.strip()
#     except Exception as e:
#         raise RuntimeError(
#             "Failed to call local LLM via ollama (client and CLI both failed). Error: "
#             + str(e)
#         )


# def generate_chat_title_ollama(question: str) -> str:
#     """
#     Generate a concise and meaningful chat title (max ~8 words)
#     summarizing the user's question using an Ollama local model.
#     """
#     prompt = f"""
#     Generate a short and clear title (no more than 8 words)
#     that summarizes this question:

#     "{question}"

#     Rules:
#     - The title must sound natural and human-written.
#     - Do not include quotes, punctuation, or parentheses.
#     - Avoid generic phrases like 'user question', 'about', or 'note'.
#     - Capitalize major words (Title Case).
#     - Output only the title — nothing else.
#     """

#     try:
#         response = ollama.chat(
#             model=OLLAMA_MODEL,
#             messages=[
#                 {
#                     "role": "system",
#                     "content": "You are a concise assistant that summarizes questions into short, professional titles.",
#                 },
#                 {"role": "user", "content": prompt},
#             ],
#         )

#         # Clean up response
#         title = response.get("message", {}).get("content", "").strip()
#         title = title.replace('"', "").replace("'", "")
#         title = title.split("\n")[0]  # take only first line
#         title = title.strip()

#         # Enforce length and safety
#         max_chars = 60
#         if len(title) > max_chars:
#             title = textwrap.shorten(title, width=max_chars, placeholder="")

#         # Fallback: use first few words of the question
#         if not title:
#             title = " ".join(question.split()[:6]).capitalize()

#         return title

#     except Exception as e:
#         print(f"[ERROR] Failed to generate title: {e}")
#         return " ".join(question.split()[:6]).capitalize()
import subprocess
import textwrap
from typing import Optional
from ..config import OLLAMA_MODEL

try:
    import ollama

    HAVE_OLLAMA_CLIENT = True
except ImportError:
    HAVE_OLLAMA_CLIENT = False


def call_llm(
    prompt: str,
    max_tokens: int = 512,
    temperature: float = 0.0,
    top_k: int = 1,
    top_p: float = 0.4,
    system_prompt: Optional[str] = None,
) -> str:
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

            # Extract only the text content
            if hasattr(resp, "message") and hasattr(resp.message, "content"):
                return resp.message.content.strip()
            elif isinstance(resp, dict) and "choices" in resp and resp["choices"]:
                return resp["choices"][0]["message"]["content"].strip()
            else:
                return str(resp)

        except Exception as e:
            print(f"[ERROR] Ollama client failed: {e}")

    # Fallback to CLI
    try:
        cmd = ["ollama", "run", OLLAMA_MODEL, prompt]
        completed = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return completed.stdout.strip()
    except Exception as e:
        raise RuntimeError(
            f"Failed to call local LLM via Ollama (client and CLI both failed). Error: {e}"
        )


# def generate_chat_title_ollama(question: str) -> str:
#     """
#     Generate a concise and meaningful chat title (max ~8 words)
#     summarizing the user's question using an Ollama local model.
#     """
#     prompt = f"""
#     Generate a short and clear title (no more than 8 words)
#     that summarizes this question:

#     "{question}"

#     Rules:
#     - The title must sound natural and human-written.
#     - Do not include quotes, punctuation, or parentheses.
#     - Avoid generic phrases like 'user question', 'about', or 'note'.
#     - Capitalize major words (Title Case).
#     - Output only the title — nothing else.
#     """

#     try:
#         if not HAVE_OLLAMA_CLIENT:
#             # Fallback: simple title from first words
#             return " ".join(question.split()[:6]).capitalize()

#         response = ollama.chat(
#             model=OLLAMA_MODEL,
#             messages=[
#                 {
#                     "role": "system",
#                     "content": "You are a concise assistant that summarizes questions into short, professional titles.",
#                 },
#                 {"role": "user", "content": prompt},
#             ],
#         )

#         # Ollama client may return 'message' or 'choices'
#         if isinstance(response, dict):
#             content = response.get("message", {}).get("content", "")
#             if not content and "choices" in response and response["choices"]:
#                 content = response["choices"][0].get("message", {}).get("content", "")
#         else:
#             content = str(response)

#         title = content.strip().replace('"', "").replace("'", "")
#         title = title.split("\n")[0]  # take only first line

#         # Enforce length
#         max_chars = 60
#         if len(title) > max_chars:
#             title = textwrap.shorten(title, width=max_chars, placeholder="")

#         # Fallback if title is empty
#         if not title:
#             title = " ".join(question.split()[:6]).capitalize()

#         return title


#     except Exception as e:
#         print(f"[ERROR] Failed to generate title: {e}")
#         return " ".join(question.split()[:6]).capitalize()
def generate_chat_title_ollama(question: str) -> str:
    """
    Generate a concise and meaningful chat title (max ~8 words)
    summarizing the user's question using an Ollama local model.
    """
    prompt = f"""
    Generate a short and clear title (no more than 8 words)
    that summarizes this question:

    "{question}"

    Rules:
    - The title must sound natural and human-written.
    - Do not include quotes, punctuation, or parentheses.
    - Avoid generic phrases like 'user question', 'about', or 'note'.
    - Capitalize major words (Title Case).
    - Output only the title — nothing else.
    """

    try:
        if not HAVE_OLLAMA_CLIENT:
            return " ".join(question.split()[:6]).capitalize()

        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are a concise assistant that summarizes questions into short, professional titles.",
                },
                {"role": "user", "content": prompt},
            ],
        )

        # --- FIXED PARSING LOGIC ---
        if isinstance(response, dict):
            content = response.get("message", {}).get("content", "")
            if not content and "choices" in response and response["choices"]:
                content = response["choices"][0].get("message", {}).get("content", "")
        elif hasattr(response, "message") and hasattr(response.message, "content"):
            content = response.message.content
        else:
            content = ""

        title = content.strip().replace('"', "").replace("'", "")
        title = title.split("\n")[0]

        if not title:
            title = " ".join(question.split()[:6]).capitalize()

        max_chars = 60
        if len(title) > max_chars:
            title = textwrap.shorten(title, width=max_chars, placeholder="")

        return title

    except Exception as e:
        print(f"[ERROR] Failed to generate title: {e}")
        return " ".join(question.split()[:6]).capitalize()
