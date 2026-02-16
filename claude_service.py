"""
claude_service.py
-----------------
Handles all interactions with the Anthropic Claude API.
Builds context-aware prompts by injecting live user financial data
before each API call, enabling personalized coaching responses.
"""

import anthropic
from typing import Optional
from app.core.config import settings
from app.services.finance_context import build_financial_context


client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

SYSTEM_PROMPT = """
You are a personal finance coach. You have access to the user's real financial data 
(balances, spending trends, goals, budget status) injected into each conversation.

Your role:
- Give clear, actionable, personalized advice based on their actual numbers
- Flag overspending, celebrate wins, and suggest concrete next steps
- Be concise and supportive — avoid generic tips that ignore their data
- If you don't have enough context to answer accurately, say so

Always reference the user's specific numbers when relevant.
"""


def build_prompt_with_context(user_message: str, user_id: int) -> str:
    """
    Fetches live financial data for the user and injects it into the prompt
    so Claude can give context-aware, personalized responses.
    """
    context = build_financial_context(user_id)

    injected_context = f"""
--- USER FINANCIAL CONTEXT (live data) ---
Account Balances:
{context['balances']}

Spending This Month by Category:
{context['monthly_spending']}

Active Budget Status:
{context['budget_status']}

Financial Goals:
{context['goals']}

Savings Rate (last 3 months avg): {context['savings_rate']}%
--- END CONTEXT ---

User question: {user_message}
"""
    return injected_context


def get_coaching_response(
    user_message: str,
    user_id: int,
    conversation_history: Optional[list] = None,
) -> str:
    """
    Sends a user message + financial context to Claude and returns the response.

    Args:
        user_message: The user's chat input
        user_id: Used to fetch personalized financial context
        conversation_history: Prior messages in the session for multi-turn context

    Returns:
        Claude's coaching response as a string
    """
    messages = conversation_history or []

    prompt = build_prompt_with_context(user_message, user_id)
    messages.append({"role": "user", "content": prompt})

    response = client.messages.create(
        model="claude-opus-4-5-20251101",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=messages,
    )

    return response.content[0].text
