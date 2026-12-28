
"""Telegram channel for the Receivables Follow-up Agent."""

import asyncio
import os

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, ToolMessage
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from app.graph import build_graph
from app.tracing import build_run_config

load_dotenv(override=True)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN is missing from .env")

graph = build_graph()


def get_message_text(message):
    """Convert an agent message into readable text."""
    content = getattr(message, "content", "")

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        return "\n".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )

    return str(content)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Welcome the user."""
    if update.message:
        await update.message.reply_text(
            "Hello! I am your Receivables Follow-up Agent.\n\n"
            "You can ask me to check outstanding invoices, "
            "calculate overdue amounts, or draft payment reminders."
        )


async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    """Send a user's message to the agent."""
    if not update.message or not update.effective_chat:
        return

    chat_id = update.effective_chat.id
    thread_id = f"telegram-{chat_id}"
    config = build_run_config(
        thread_id=thread_id,
        trace_name="telegram:message",
        user_id=str(chat_id),
        tags=["telegram", "chat"],
    )

    user_message = update.message.text

    try:
        out = await asyncio.to_thread(
            graph.invoke,
            {"messages": [HumanMessage(content=user_message)]},
            config,
        )

        reply = get_message_text(out["messages"][-1])
        pending_action = out.get("pending_action")

        if pending_action:
            keyboard = InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "Approve",
                            callback_data="approve",
                        ),
                        InlineKeyboardButton(
                            "Reject",
                            callback_data="reject",
                        ),
                    ]
                ]
            )

            await update.message.reply_text(
                f"{reply}\n\nPlease choose Approve or Reject.",
                reply_markup=keyboard,
            )
        else:
            await update.message.reply_text(
                reply or "I couldn't generate a response."
            )

    except Exception:  # noqa: BLE001
        await update.message.reply_text(
            "Sorry, something went wrong. Please try again."
        )


async def handle_approval(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    """Process an approval or rejection."""
    query = update.callback_query
    await query.answer()

    if not update.effective_chat:
        return

    chat_id = update.effective_chat.id
    thread_id = f"telegram-{chat_id}"
    config = build_run_config(
        thread_id=thread_id,
        trace_name="telegram:approve",
        user_id=str(chat_id),
        tags=["telegram", "approve"],
        metadata={"decision": query.data},
    )

    try:
        current_state = await asyncio.to_thread(
            graph.get_state,
            config,
        )
        pending_action = current_state.values.get("pending_action")

        if not pending_action:
            await query.edit_message_text(
                "There is no action waiting for approval."
            )
            return

        if query.data == "reject":
            await asyncio.to_thread(
                graph.update_state,
                config,
                {"pending_action": None, "approved": False},
            )

            await query.edit_message_text(
                "You rejected the action. No message was sent."
            )
            return

        await asyncio.to_thread(
            graph.update_state,
            config,
            {"approved": True},
            as_node="agent",
        )

        out = await asyncio.to_thread(
            graph.invoke,
            None,
            config,
        )

        tool_messages = [
            message
            for message in out["messages"]
            if isinstance(message, ToolMessage)
        ]

        if tool_messages:
            reply = get_message_text(tool_messages[-1])
        else:
            reply = get_message_text(out["messages"][-1])

        await query.edit_message_text(
            f"Approved.\n\n{reply}"
        )

    except Exception:  # noqa: BLE001
        await query.edit_message_text(
            "Something went wrong while processing your approval."
        )


def main():
    """Start the Telegram bot."""
    application = Application.builder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )
    application.add_handler(CallbackQueryHandler(handle_approval))

    print("Telegram bot is running...")
    application.run_polling()


if __name__ == "__main__":
    main()
