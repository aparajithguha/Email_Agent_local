from services.ollama_service import llm

def summarize_email(state):

    email_text = state["email"]

    prompt = f"""
    Summarize the email.

    Return:

    Summary:
    Action Required:
    Priority:

    Email:

    {email_text}
    """

    print("[DEBUG] Summarizer: Invoking LLM...")
    response = llm.invoke(prompt)
    print("[DEBUG] Summarizer: LLM response received!")

    return {
        "summary": response.content
    }