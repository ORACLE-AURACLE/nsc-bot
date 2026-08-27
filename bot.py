import logging
import os

import certifi
from dotenv import load_dotenv
from supabase import create_client, Client

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)
from telegram.request import HTTPXRequest


logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# ============================================================
# ENVIRONMENT
# ============================================================

load_dotenv()
os.environ.setdefault("SSL_CERT_FILE", certifi.where())

BOT_TOKEN = os.getenv("BOT_TOKEN")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
ADMIN_CHANNEL_ID = os.getenv("ADMIN_CHANNEL_ID")

TEST_MODE = os.getenv("TEST_MODE", "true").lower() == "true"


if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is missing from .env")

if not SUPABASE_URL:
    raise ValueError("SUPABASE_URL is missing from .env")

if not SUPABASE_KEY:
    raise ValueError("SUPABASE_KEY is missing from .env")

if not ADMIN_CHANNEL_ID:
    raise ValueError("ADMIN_CHANNEL_ID is missing from .env")


ADMIN_CHANNEL_ID = int(ADMIN_CHANNEL_ID)


# ============================================================
# SUPABASE
# ============================================================

supabase: Client = create_client(
    SUPABASE_URL,
    SUPABASE_KEY,
)


# ============================================================
# CONVERSATION STATES
# ============================================================

(
    CONTINUE,
    NAME,
    PHONE,
    CATEGORY,
    TITLE,
    VIDEO,
    REVIEW,
    EDIT_MENU,
    EDIT_NAME,
    EDIT_PHONE,
    EDIT_CATEGORY,
    EDIT_TITLE,
    EDIT_VIDEO,
) = range(13)


# ============================================================
# OPTIONS
# ============================================================

CATEGORIES = [
    ["🎤 Vocal Arts"],
    ["🎹 Instrumental Arts"],
    ["💃 Dance Arts"],
    ["🎙️ Spoken Word & Poetry"],
    ["🎭 Dramatic Arts"],
]


REVIEW_OPTIONS = [
    ["✅ Confirm Submission"],
    ["✏️ Edit Details"],
    ["❌ Cancel Submission"],
]


EDIT_OPTIONS = [
    ["👤 Name"],
    ["📱 Phone Number"],
    ["🎨 Category"],
    ["🎬 Entry Title"],
    ["🎥 Video"],
    ["↩️ Back to Review"],
]


# ============================================================
# TEST ID GENERATOR
# ============================================================

def generate_test_id():

    response = (
        supabase
        .table("contestants")
        .select("contestant_id")
        .eq("is_test", True)
        .order("id", desc=True)
        .limit(1)
        .execute()
    )

    if not response.data:

        return "TEST/001"

    last_id = response.data[0]["contestant_id"]

    try:
        number = int(last_id.split("/")[-1])
        number += 1

        return f"TEST/{number:03d}"

    except (ValueError, AttributeError):

        return "TEST/001"

        # ============================================================
# PRODUCTION ID GENERATOR
# ============================================================

def generate_production_id():

    response = (
        supabase
        .table("contestants")
        .select("contestant_id")
        .eq("is_test", False)
        .order("id", desc=True)
        .limit(1)
        .execute()
    )

    if not response.data:
        return "NSC/26/001"

    last_id = response.data[0]["contestant_id"]

    try:
        number = int(last_id.split("/")[-1])
        number += 1

        return f"NSC/26/{number:03d}"

    except (ValueError, AttributeError):

        return "NSC/26/001"



# ============================================================
# START
# ============================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    context.user_data.clear()

    keyboard = ReplyKeyboardMarkup(
        [["▶️ Continue"]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )

    await update.message.reply_text(
        "⭐ **Welcome to Next Star of the Covenant 2026!**\n\n"
        "We are excited to have you join this year's competition.\n\n"
        "To complete your submission, you will be asked to provide "
        "the following details in this order:\n\n"
        "1️⃣ Full Name\n"
        "2️⃣ Phone Number\n"
        "3️⃣ Competition Category\n"
        "4️⃣ Performance/Entry Title\n"
        "5️⃣ Performance Video\n\n"
        "⚠️ Please provide each detail only when prompted.\n\n"
        "When you're ready to begin, tap **Continue**.",
        reply_markup=keyboard,
        parse_mode="Markdown",
    )

    return CONTINUE


# ============================================================
# CONTINUE
# ============================================================

async def continue_submission(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    if update.message.text != "▶️ Continue":

        await update.message.reply_text(
            "Please tap **▶️ Continue** when you're ready to begin."
        )

        return CONTINUE

    await update.message.reply_text(
        "👤 **1/5 — Full Name**\n\n"
        "Please enter your full name.",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="Markdown",
    )

    return NAME


# ============================================================
# NAME
# ============================================================

async def get_name(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    if not update.message.text:

        await update.message.reply_text(
            "⚠️ We're currently collecting your full name.\n\n"
            "Please enter your full name as text."
        )

        return NAME

    context.user_data["name"] = update.message.text.strip()

    await update.message.reply_text(
        "📱 **2/5 — Phone Number**\n\n"
        "Please enter your active phone number.",
        parse_mode="Markdown",
    )

    return PHONE


# ============================================================
# PHONE
# ============================================================

async def get_phone(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    if not update.message.text:

        await update.message.reply_text(
            "⚠️ We're currently collecting your phone number.\n\n"
            "Please enter your phone number as text."
        )

        return PHONE

    context.user_data["phone"] = update.message.text.strip()

    keyboard = ReplyKeyboardMarkup(
        CATEGORIES,
        one_time_keyboard=True,
        resize_keyboard=True,
    )

    await update.message.reply_text(
        "🎨 **3/5 — Competition Category**\n\n"
        "Please select the category you are participating in:",
        reply_markup=keyboard,
        parse_mode="Markdown",
    )

    return CATEGORY


# ============================================================
# CATEGORY
# ============================================================

async def get_category(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    valid_categories = [
        "🎤 Vocal Arts",
        "🎹 Instrumental Arts",
        "💃 Dance Arts",
        "🎙️ Spoken Word & Poetry",
        "🎭 Dramatic Arts",
    ]

    if update.message.text not in valid_categories:

        await update.message.reply_text(
            "⚠️ Please select one of the competition categories "
            "using the buttons provided."
        )

        return CATEGORY

    context.user_data["category"] = update.message.text

    await update.message.reply_text(
        "🎬 **4/5 — Performance/Entry Title**\n\n"
        "Please enter the title of your performance.",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="Markdown",
    )

    return TITLE


# ============================================================
# TITLE
# ============================================================

async def get_title(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    if not update.message.text:

        await update.message.reply_text(
            "⚠️ We're currently collecting your performance title.\n\n"
            "Please enter the title as text."
        )

        return TITLE

    context.user_data["title"] = update.message.text.strip()

    await update.message.reply_text(
        "🎥 **5/5 — Performance Video**\n\n"
        "Please send your performance video.\n\n"
        "⚠️ Only one video may be submitted for this stage.",
        parse_mode="Markdown",
    )

    return VIDEO


# ============================================================
# VIDEO
# ============================================================

async def get_video(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    if not update.message.video:

        await update.message.reply_text(
            "⚠️ We're currently collecting your performance video.\n\n"
            "Please send your video to continue."
        )

        return VIDEO

    context.user_data["video_file_id"] = update.message.video.file_id

    await show_review(update, context)

    return REVIEW


# ============================================================
# REVIEW
# ============================================================

async def show_review(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    name = context.user_data.get("name", "Not provided")
    phone = context.user_data.get("phone", "Not provided")
    category = context.user_data.get("category", "Not provided")
    title = context.user_data.get("title", "Not provided")

    review_keyboard = ReplyKeyboardMarkup(
        REVIEW_OPTIONS,
        resize_keyboard=True,
        one_time_keyboard=True,
    )

    await update.message.reply_text(
        "📋 **Review Your Submission**\n\n"
        f"👤 **Name:** {name}\n"
        f"📱 **Phone:** {phone}\n"
        f"🎨 **Category:** {category}\n"
        f"🎬 **Entry Title:** {title}\n"
        "🎥 **Video:** Attached\n\n"
        "Please review your details carefully before submitting.\n\n"
        "Are these details correct?",
        reply_markup=review_keyboard,
        parse_mode="Markdown",
    )


# ============================================================
# CONFIRM / EDIT / CANCEL
# ============================================================

async def review_submission(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    choice = update.message.text

    if choice == "✏️ Edit Details":

        keyboard = ReplyKeyboardMarkup(
            EDIT_OPTIONS,
            resize_keyboard=True,
            one_time_keyboard=True,
        )

        await update.message.reply_text(
            "✏️ **Edit Details**\n\n"
            "What would you like to edit?",
            reply_markup=keyboard,
            parse_mode="Markdown",
        )

        return EDIT_MENU


    if choice == "❌ Cancel Submission":

        context.user_data.clear()

        await update.message.reply_text(
            "❌ **Submission Cancelled.**\n\n"
            "Your information has not been submitted.\n\n"
            "You can type /start whenever you are ready to begin again.",
            reply_markup=ReplyKeyboardRemove(),
            parse_mode="Markdown",
        )

        return ConversationHandler.END


    if choice == "✅ Confirm Submission":

        try:

            # ------------------------------------------------
            # Generate contestant ID
            # ------------------------------------------------

            if TEST_MODE:

                contestant_id = generate_test_id()

            else:
                contestant_id = generate_production_id()


            # ------------------------------------------------
            # Save contestant
            # ------------------------------------------------

            contestant_data = {
                "contestant_id": contestant_id,
                "telegram_user_id": update.effective_user.id,
                "full_name": context.user_data["name"],
                "phone": context.user_data["phone"],
                "category": context.user_data["category"],
                "is_test": TEST_MODE,
            }


            contestant_response = (
                supabase
                .table("contestants")
                .insert(contestant_data)
                .execute()
            )


            if not contestant_response.data:

                raise Exception(
                    "Contestant was not saved to Supabase."
                )


            # ------------------------------------------------
            # Save submission
            # ------------------------------------------------

            submission_data = {
                "contestant_id": contestant_id,
                "stage": 1,
                "entry_title": context.user_data["title"],
                "video_file_id": context.user_data["video_file_id"],
                "status": "received",
                "is_test": TEST_MODE,
            }


            submission_response = (
                supabase
                .table("submissions")
                .insert(submission_data)
                .execute()
            )


            if not submission_response.data:

                raise Exception(
                    "Submission was not saved to Supabase."
                )


            # ------------------------------------------------
            # Send submission to admin channel
            # ------------------------------------------------

            admin_message = (
                "🆕 **NEW SUBMISSION**\n\n"
                f"🆔 **Contestant ID:** `{contestant_id}`\n"
                f"👤 **Name:** {context.user_data['name']}\n"
                f"📱 **Phone:** {context.user_data['phone']}\n"
                f"🎨 **Category:** {context.user_data['category']}\n"
                f"🎬 **Entry Title:** {context.user_data['title']}\n"
                "📍 **Stage:** 1\n"
                f"🧪 **Test Submission:** {'Yes' if TEST_MODE else 'No'}"
            )


            await context.bot.send_message(
                chat_id=ADMIN_CHANNEL_ID,
                text=admin_message,
                parse_mode="Markdown",
            )


            # ------------------------------------------------
            # Send video to admin channel
            # ------------------------------------------------

            await context.bot.send_video(
                chat_id=ADMIN_CHANNEL_ID,
                video=context.user_data["video_file_id"],
                caption=(
                    f"🎥 **Performance Video**\n\n"
                    f"🆔 Contestant ID: `{contestant_id}`\n"
                    f"🎬 Entry: {context.user_data['title']}"
                ),
                parse_mode="Markdown",
            )


            # ------------------------------------------------
            # Confirm to contestant
            # ------------------------------------------------

            await update.message.reply_text(
                "✅ **Submission Confirmed!**\n\n"
                "Your entry has been successfully received.\n\n"
                f"🆔 **Contestant ID:** `{contestant_id}`\n\n"
                "Please keep this ID safe. You will use it "
                "throughout the competition.",
                reply_markup=ReplyKeyboardRemove(),
                parse_mode="Markdown",
            )


            context.user_data.clear()

            return ConversationHandler.END


        except Exception as error:

            print("SUBMISSION ERROR:", error)

            await update.message.reply_text(
                "❌ **Something went wrong while processing your "
                "submission.**\n\n"
                "Your submission was not completed. Please try again.",
                reply_markup=ReplyKeyboardRemove(),
                parse_mode="Markdown",
            )

            return REVIEW


    await update.message.reply_text(
        "⚠️ Please select one of the available options."
    )

    return REVIEW


# ============================================================
# EDIT MENU
# ============================================================

async def edit_menu(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    choice = update.message.text


    if choice == "👤 Name":

        await update.message.reply_text(
            "👤 **Edit Name**\n\n"
            "Please enter your correct full name.",
            reply_markup=ReplyKeyboardRemove(),
            parse_mode="Markdown",
        )

        return EDIT_NAME


    if choice == "📱 Phone Number":

        await update.message.reply_text(
            "📱 **Edit Phone Number**\n\n"
            "Please enter your correct phone number.",
            reply_markup=ReplyKeyboardRemove(),
            parse_mode="Markdown",
        )

        return EDIT_PHONE


    if choice == "🎨 Category":

        keyboard = ReplyKeyboardMarkup(
            CATEGORIES,
            resize_keyboard=True,
            one_time_keyboard=True,
        )

        await update.message.reply_text(
            "🎨 **Edit Category**\n\n"
            "Select your correct category:",
            reply_markup=keyboard,
            parse_mode="Markdown",
        )

        return EDIT_CATEGORY


    if choice == "🎬 Entry Title":

        await update.message.reply_text(
            "🎬 **Edit Entry Title**\n\n"
            "Please enter the correct title.",
            reply_markup=ReplyKeyboardRemove(),
            parse_mode="Markdown",
        )

        return EDIT_TITLE


    if choice == "🎥 Video":

        await update.message.reply_text(
            "🎥 **Replace Video**\n\n"
            "Please send your new performance video.",
            reply_markup=ReplyKeyboardRemove(),
            parse_mode="Markdown",
        )

        return EDIT_VIDEO


    if choice == "↩️ Back to Review":

        await show_review(update, context)

        return REVIEW


    await update.message.reply_text(
        "⚠️ Please select one of the available options."
    )

    return EDIT_MENU


# ============================================================
# EDIT NAME
# ============================================================

async def edit_name(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    if not update.message.text:

        await update.message.reply_text(
            "Please enter your name as text."
        )

        return EDIT_NAME

    context.user_data["name"] = update.message.text.strip()

    await update.message.reply_text(
        "✅ Name updated."
    )

    await show_review(update, context)

    return REVIEW


# ============================================================
# EDIT PHONE
# ============================================================

async def edit_phone(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    if not update.message.text:

        await update.message.reply_text(
            "Please enter your phone number as text."
        )

        return EDIT_PHONE

    context.user_data["phone"] = update.message.text.strip()

    await update.message.reply_text(
        "✅ Phone number updated."
    )

    await show_review(update, context)

    return REVIEW


# ============================================================
# EDIT CATEGORY
# ============================================================

async def edit_category(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    valid_categories = [
        "🎤 Vocal Arts",
        "🎹 Instrumental Arts",
        "💃 Dance Arts",
        "🎙️ Spoken Word & Poetry",
        "🎭 Dramatic Arts",
    ]

    if update.message.text not in valid_categories:

        await update.message.reply_text(
            "⚠️ Please select one of the categories."
        )

        return EDIT_CATEGORY

    context.user_data["category"] = update.message.text

    await update.message.reply_text(
        "✅ Category updated.",
        reply_markup=ReplyKeyboardRemove(),
    )

    await show_review(update, context)

    return REVIEW


# ============================================================
# EDIT TITLE
# ============================================================

async def edit_title(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    if not update.message.text:

        await update.message.reply_text(
            "Please enter the title as text."
        )

        return EDIT_TITLE

    context.user_data["title"] = update.message.text.strip()

    await update.message.reply_text(
        "✅ Entry title updated."
    )

    await show_review(update, context)

    return REVIEW


# ============================================================
# EDIT VIDEO
# ============================================================

async def edit_video(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    if not update.message.video:

        await update.message.reply_text(
            "⚠️ Please send a video file."
        )

        return EDIT_VIDEO

    context.user_data["video_file_id"] = update.message.video.file_id

    await update.message.reply_text(
        "✅ Video updated."
    )

    await show_review(update, context)

    return REVIEW


# ============================================================
# CANCEL COMMAND
# ============================================================

async def cancel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    context.user_data.clear()

    await update.message.reply_text(
        "❌ Submission cancelled.\n\n"
        "You can type /start whenever you're ready to begin again.",
        reply_markup=ReplyKeyboardRemove(),
    )

    return ConversationHandler.END


async def handle_error(
    update: object,
    context: ContextTypes.DEFAULT_TYPE,
):

    logger.error("Exception while processing an update", exc_info=context.error)


# ============================================================
# MAIN
# ============================================================

def main():
    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )


    conversation = ConversationHandler(

        entry_points=[
            CommandHandler("start", start)
        ],


        states={

            CONTINUE: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    continue_submission,
                )
            ],


            NAME: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    get_name,
                )
            ],


            PHONE: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    get_phone,
                )
            ],


            CATEGORY: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    get_category,
                )
            ],


            TITLE: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    get_title,
                )
            ],


            VIDEO: [
                MessageHandler(
                    filters.VIDEO,
                    get_video,
                )
            ],


            REVIEW: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    review_submission,
                )
            ],


            EDIT_MENU: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    edit_menu,
                )
            ],


            EDIT_NAME: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    edit_name,
                )
            ],


            EDIT_PHONE: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    edit_phone,
                )
            ],


            EDIT_CATEGORY: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    edit_category,
                )
            ],


            EDIT_TITLE: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    edit_title,
                )
            ],


            EDIT_VIDEO: [
                MessageHandler(
                    filters.VIDEO,
                    edit_video,
                )
            ],
        },


        fallbacks=[
            CommandHandler("cancel", cancel)
        ],
    )


    app.add_handler(conversation)
    app.add_error_handler(handle_error)


    print("NSC Bot is running...")

    app.run_polling(bootstrap_retries=-1)


if __name__ == "__main__":
    main()
