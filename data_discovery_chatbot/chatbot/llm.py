from langchain_community.chat_models import ChatOllama
from langchain_core.prompts import ChatPromptTemplate

from ..config import OLLAMA_MODEL
from .logger import setup_logger
from .vector_store import query_similar

logger = setup_logger("LLM")


def get_llm() -> ChatOllama:
    logger.info("Initializing Ollama LLM")
    return ChatOllama(
        model=OLLAMA_MODEL,
        temperature=0.2,
    )


def _rag_prompt(context: str, question: str) -> list:
    template = """
You are a professional Data Discovery Assistant for Rwanda Revenue Authority (RRA).

Use ONLY the context below to answer the question.
If the answer is NOT in the context, reply exactly:
"I do not have information about this question."

Rules:
- 3–5 sentences
- Max 100 words
- Formal and professional
- Do not assume or invent information
- No greetings

---
Context:
{context}

Question:
{question}

Answer:
"""
    prompt = ChatPromptTemplate.from_template(template)
    return prompt.format_prompt(
        context=context,
        question=question,
    ).to_messages()


def _is_greeting(question: str, llm: ChatOllama) -> str | None:
    prompt = ChatPromptTemplate.from_template(
        """
You are an assistant.
If the input is a greeting, reply politely.
If it is NOT a greeting, reply ONLY with: NOT_GREETING

Input:
{question}
"""
    ).format_prompt(question=question)

    response = llm.generate([prompt.to_messages()])
    text = response.generations[0][0].text.strip()

    if text.upper().startswith("NOT_GREETING"):
        return None

    return text


def _generate_title(question: str, llm: ChatOllama) -> str:
    """
    Generate a short title strictly based on the question (max 6 words).
    No extra text or explanation allowed.
    """
    prompt = ChatPromptTemplate.from_template(
        """
Generate a concise, meaningful title strictly based on the question.
- Maximum 6 words
- No explanation or extra text
- Professional, descriptive

Question:
{question}

Title:
"""
    ).format_prompt(question=question)

    response = llm.generate([prompt.to_messages()])
    # fallback in case the LLM misbehaves
    title = response.generations[0][0].text.strip()
    if len(title.split()) > 6 or not title:
        return "RRA Assistant Response"
    return title


def ask_question_with_context(question, llm, top_k=3, context_override=None):

    greeting = _is_greeting(question, llm)
    if greeting:
        return {"answer": greeting, "title": "Greeting"}

    chunks = query_similar(question, k=top_k)

    # Prepend conversation history if any
    if context_override:
        chunks.insert(0, context_override)

    if not chunks:
        answer = "I do not have information about this question."
    else:
        context = "\n\n".join(chunks)
        messages = _rag_prompt(context, question)
        response = llm.generate([messages])
        answer = response.generations[0][0].text.strip()

    title = _generate_title(question, llm)

    return {"answer": answer, "title": title}
