import os
import asyncio
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
load_dotenv()

google_api_key = os.getenv("GOOGLE_API_KEY")

llm_gemini = None
llm_gemini_pro = None
llm_gemini_flash = None
llm_gemini_3_pro_preview = None
if google_api_key:
    # Configure LLMs with retry settings for rate limiting
    llm_gemini = ChatGoogleGenerativeAI(
        model="gemini-2.5-pro",
        google_api_key=google_api_key,
        max_retries=5,
        request_timeout=120,
    )
    llm_gemini_pro = ChatGoogleGenerativeAI(
        model="gemini-2.5-pro",
        google_api_key=google_api_key,
        max_retries=5,
        request_timeout=120,
    )

    llm_gemini_flash = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=google_api_key,
        max_retries=5,
        request_timeout=120,
    )

    llm_gemini_3_pro_preview = ChatGoogleGenerativeAI(
        model="gemini-exp-1206",  # Latest experimental Gemini 3 Pro Preview
        google_api_key=google_api_key,
        max_retries=5,
        request_timeout=120,
    )
    print("✅ Gemini models configured")
else:
    print("⚠️ GOOGLE_API_KEY not set - Gemini models will be unavailable")

llm = llm_gemini

# Optional: OpenAI GPT models (only if API key is provided)
openai_key = os.getenv("OPENAI_API_KEY")
llm_gpt5 = None
llm_gpt4o = None
if openai_key:
    llm_gpt5 = ChatOpenAI(
        model="gpt-5",
        api_key=openai_key,
        max_retries=3,
        request_timeout=120,
        temperature=0,
    )
    llm_gpt4o = ChatOpenAI(
        model="gpt-4o",
        api_key=openai_key,
        max_retries=3,
        request_timeout=120,
        temperature=0,
    )
    print("✅ OpenAI GPT models configured (gpt-5, gpt-4o)")
else:
    print("⚠️ OPENAI_API_KEY not set - GPT models will fall back to Gemini")

# Optional: Claude (only if API key is provided)
anthropic_key = os.getenv("ANTHROPIC_API_KEY")
llm_claude = None
if anthropic_key:
    llm_claude = ChatAnthropic(
        model="claude-sonnet-4-5-20250929",
        anthropic_api_key=anthropic_key,
        temperature=0,
    )


def get_llm_by_name(model_name: str):
    """
    Get LLM instance based on model name from frontend

    Supported models:
    - gemini-2.5-pro (default)
    - gemini-2.5-flash
    - gemini-3-pro-preview (experimental)
    - gpt-5
    - gpt-4o
    - claude-3
    """
    model_name_lower = (model_name or "").lower().replace(" ", "-")
    if "gemini" in model_name_lower and "flash" in model_name_lower:
        if llm_gemini_flash:
            return llm_gemini_flash
        print("Gemini Flash requested but GOOGLE_API_KEY not configured, falling back")
    elif "gemini" in model_name_lower and ("3" in model_name_lower or "preview" in model_name_lower):
        if llm_gemini_3_pro_preview:
            return llm_gemini_3_pro_preview
        print("Gemini 3 preview requested but GOOGLE_API_KEY not configured, falling back")
    elif "gemini" in model_name_lower:
        if llm_gemini_pro:
            return llm_gemini_pro
        print("Gemini requested but GOOGLE_API_KEY not configured, falling back")
    elif "gpt-5" in model_name_lower or "gpt5" in model_name_lower:
        if llm_gpt5:
            return llm_gpt5
        print("GPT-5 requested but OPENAI_API_KEY not configured, falling back")
    elif "gpt-4o" in model_name_lower or "gpt4o" in model_name_lower:
        if llm_gpt4o:
            return llm_gpt4o
        print("GPT-4o requested but OPENAI_API_KEY not configured, falling back")
    elif "gpt" in model_name_lower:
        # Generic GPT request - use GPT-5 if available, else GPT-4o
        if llm_gpt5:
            return llm_gpt5
        if llm_gpt4o:
            return llm_gpt4o
        print("GPT requested but OPENAI_API_KEY not configured, falling back")
    elif "claude" in model_name_lower:
        if llm_claude:
            return llm_claude
        print("Claude requested but not configured, falling back")
    else:
        # No explicit model requested - fall through to the first available model.
        pass

    if llm_gpt4o:
        return llm_gpt4o
    if llm_gpt5:
        return llm_gpt5
    if llm_claude:
        return llm_claude
    if llm_gemini_pro:
        return llm_gemini_pro

    raise ValueError(
        "No LLM provider configured. Set OPENAI_API_KEY or GOOGLE_API_KEY or ANTHROPIC_API_KEY."
    )
