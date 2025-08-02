import logging
import requests
from bs4 import BeautifulSoup
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
import os

# === Настройки ===
BOT_TOKEN = os.getenv("BOT_TOKEN")
ALLOWED_USER_ID = int(os.getenv("USER_ID"))

# Логирование
logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)

# Функция поиска минимальной цены
def find_min_price(query):
    search_url = f"https://rozetka.com.ua/search/?text={query.replace(' ', '%20')}"
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(search_url, headers=headers)
    soup = BeautifulSoup(r.text, "html.parser")

    products = []
    for product in soup.select("li.catalog-grid__cell"):
        name_tag = product.select_one("span.goods-tile__title")
        price_tag = product.select_one("span.goods-tile__price-value")
        link_tag = product.select_one("a.goods-tile__heading")

        if name_tag and price_tag and link_tag:
            try:
                price = int(price_tag.get_text(strip=True).replace(" ", ""))
                name = name_tag.get_text(strip=True)
                link = link_tag["href"]
                products.append({"name": name, "price": price, "link": link})
            except ValueError:
                pass

    if not products:
        return None

    return min(products, key=lambda x: x["price"])

# /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ALLOWED_USER_ID:
        return
    await update.message.reply_text("Привет! Напиши название товара, и я найду минимальную цену на Rozetka.\nНапиши /help для инструкции.")

# /help
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ALLOWED_USER_ID:
        return
    await update.message.reply_text(
        "📌 Инструкция:\n"
        "1. Напишите название товара (например: iPhone 13).\n"
        "2. Я найду самую низкую цену на Rozetka.\n"
        "3. Получите:\n"
        "   - минимальную цену\n"
        "   - название товара\n"
        "   - ссылку на страницу"
    )

# Обработка текстовых сообщений
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ALLOWED_USER_ID:
        return
    query = update.message.text
    await update.message.reply_text(f"Ищу '{query}' на Rozetka...")
    result = find_min_price(query)
    if result:
        await update.message.reply_text(
            f"Самая низкая цена: {result['price']} грн\n"
            f"{result['name']}\n"
            f"{result['link']}"
        )
    else:
        await update.message.reply_text("Товар не найден.")

# Запуск бота
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()

if __name__ == "__main__":
    main()
