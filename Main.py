import os
import threading
import telebot
from flask import Flask, request
from openai import OpenAI

# 1. Fetch Environment Variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")
HF_TOKEN = os.environ.get("HF_TOKEN")

if not BOT_TOKEN or not HF_TOKEN:
    raise ValueError("Missing BOT_TOKEN or HF_TOKEN in environment variables.")

# 2. Initialize Telegram Bot and Flask App
bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

# 3. Initialize OpenAI Client (using HuggingFace Router)
client = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key=HF_TOKEN,
)

# 4. Background task to get AI response (prevents Telegram webhook timeout)
def process_chat_completion(message):
    try:
        # Show "typing..." status in Telegram
        bot.send_chat_action(message.chat.id, 'typing')
        
        # Call the HuggingFace / OpenAI API
        chat_completion = client.chat.completions.create(
            model="deepseek-ai/DeepSeek-R1:novita",
            messages=[
                {
                    "role": "user",
                    "content": message.text,
                }
            ],
        )
        
        # Extract response and send back to the user
        reply = chat_completion.choices[0].message.content
        bot.reply_to(message, reply)

    except Exception as e:
        bot.reply_to(message, f"An error occurred: {str(e)}")

# 5. Telegram Message Handler
@bot.message_handler(func=lambda message: True)
def handle_messages(message):
    # Process the AI logic in a separate thread to immediately acknowledge the Telegram webhook
    threading.Thread(target=process_chat_completion, args=(message,)).start()

# 6. Flask Routes for Telegram Webhook
@app.route('/' + BOT_TOKEN, methods=['POST'])
def get_message():
    # Telegram sends updates to this route
    json_string = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_string)
    bot.process_new_updates([update])
    return "!", 200

@app.route('/')
def index():
    return "Bot is running!", 200

# 7. Start the Application
if __name__ == "__main__":
    # Render assigns a port automatically
    port = int(os.environ.get("PORT", 5000))
    
    # Render provides 'RENDER_EXTERNAL_URL' automatically to web services
    # We use this to automatically set up the Telegram webhook!
    render_url = os.environ.get("RENDER_EXTERNAL_URL")
    
    bot.remove_webhook()
    if render_url:
        bot.set_webhook(url=f"{render_url}/{BOT_TOKEN}")
        print(f"Webhook set to {render_url}")
    else:
        print("RENDER_EXTERNAL_URL not found. Webhook not set.")
        
    # Run the Flask app
    app.run(host="0.0.0.0", port=port)
