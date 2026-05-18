import telebot
import json
from telebot import types

TOKEN = "7972115749:AAGFq6eLAhj4n0x10JofdNW5wx3oe2sdZsg"

bot = telebot.TeleBot(TOKEN)

menu_items = [
    {"name": "Грибной суп", "price": "450 руб.", "photo": "mushroom_soup.png"},
    {"name": "Салат Цезарь", "price": "550 руб.", "photo": "caesar.png"},
    {"name": "Утка с апельсинами", "price": "700 руб.", "photo": "duck_orange.png"},
    {"name": "Бефстроганов", "price": "650 руб.", "photo": "stroganoff.png"},
    {"name": "Ризотто", "price": "500 руб.", "photo": "risotto.png"},
    {"name": "Тирамису", "price": "400 руб.", "photo": "tiramisu.png"},
    {"name": "Блины", "price": "300 руб.", "photo": "pancakes.png"},
    {"name": "Паста Карбонара", "price": "550 руб.", "photo": "carbonara.png"},
    {"name": "Гаспачо", "price": "350 руб.", "photo": "gazpacho.png"},
    {"name": "Фалафель", "price": "400 руб.", "photo": "falafel.png"}

]


@bot.message_handler(commands=['start'])
def handle_start(message):
    bot.send_message(message.chat.id, "Я бот", reply_markup=generate_markup_kb())


def generate_markup_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    bt1 = types.KeyboardButton("Меню🍜")
    bt2 = types.KeyboardButton("Корзина🧺")
    bt3 = types.KeyboardButton("Заказать ")
    kb.add(bt1, bt2, bt3)
    return kb


@bot.message_handler(commands=['add_info'])
def handle_add_info(message):
    bot.send_message(message.chat.id, "Введите имя")
    bot.register_next_step_handler_by_chat_id(message.chat.id, func_for_name)


def func_for_name(message):
    name = message.text
    bot.send_message(message.chat.id, "Введите телефон")
    bot.register_next_step_handler_by_chat_id(message.chat.id, func_for_phone, str(name))


def func_for_phone(message, name):
    phone = str(message.text)
    with open("data.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    data["clients"].append({
        "id": str(message.chat.id),
        "name": name,
        "phone": phone
    })
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    bot.send_message(message.chat.id, 'Данные сохранены')


@bot.message_handler(func=lambda message: True)
def echo_all(message):
    if message.text == "Меню🍜":
        bot.send_message(message.chat.id, text="Доступное меню", reply_markup=generate_markup())
    elif message.text == "Корзина🧺":
        kb = generate_markup_1(message.chat.id)
        if kb == 0:
            bot.send_message(message.chat.id, "У вас ничего нет в корзине")
        elif kb == None:
            bot.send_message(message.chat.id, "Вы не зарегистрировались, для регистрации используйте /add_info")
        else:
            bot.send_message(message.chat.id, "Ваша корзина", reply_markup=kb)
    elif message.text == "Заказать":
        with open("data.json", "r", encoding="utf-8") as f:
            data = json.load(f)
        for item in data["clients"]:
            if item["id"] == str(message.chat.id):
                cart = item.get("cart", False)
                if cart is not False:
                    text = ""
                    for i in item["cart"]:
                        text += f"Блюдо: {i[0]}, количество {i[1]}\n"
                    bot.send_message(message.chat.id, text=f"Ваш заказ: \n {text}", reply_markup=generate_markup_2())
                else:
                    bot.send_message(message.chat.id, text="Ваша корзина пуста")
    elif message.text == "Отмена❌":
        bot.send_message(message.chat.id, text="Заказ не принят в работу, можете изменить заказ",
                         reply_markup=generate_markup_kb())
    elif message.text == "Потвердить✅":
        bot.send_message(message.chat.id, text="Укажите адрес")
        bot.register_next_step_handler_by_chat_id(message.chat.id, create_order)


def generate_markup(page=0):
    keyb = types.InlineKeyboardMarkup()
    start_index = page * 4
    end_index = start_index + 4
    for index, item in enumerate(menu_items[start_index:end_index]):
        button = types.InlineKeyboardButton(text=f"{item["name"]} {item["price"]}", callback_data=f"item_{index}")
        keyb.add(button)

    if page > 0:
        btm = types.InlineKeyboardButton(text="<<", callback_data=f"page_{page - 1}")
        keyb.add(btm)
    if end_index < len(menu_items):
        button = types.InlineKeyboardButton(text=">>", callback_data=f"page_{page + 1}")
        keyb.add(button)
    return keyb


@bot.callback_query_handler(func=lambda call: True)
def query_handler(call):
    if call.data.startswith("page_"):
        page = int(call.data.split("_")[1])
        kb = generate_markup(page)
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="Выбор элемента",
                              reply_markup=kb)
    elif call.data.startswith("item_"):
        text, item_index = call.data.split("_")
        data = menu_items[int(item_index)]
        dish_name = data["name"]
        price = int(data["price"].split()[0])
        add_dishes(chat_id=call.message.chat.id, dish_name=dish_name, price= price)
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                              text=f"{data["name"]} добавлено в заказ")
    elif call.data.startswith("minus_"):
        dish = str(call.data.split("_")[1])
        delete_dishes(call.message.chat.id, dish)
        b = generate_markup_1(str(call.message.chat.id))
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="Ваша корзина: ",
                              reply_markup=b)
        bot.answer_callback_query(call.id, text="Корзина пуста")

    elif call.data.startswith("plus_"):
        dish = call.data.split("_")[1]
        add_dishes(call.message.chat.id, dish)
        k = generate_markup_1(str(call.message.chat.id))
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="Ваша корзина: ",
                              reply_markup=k)
        bot.answer_callback_query(call.id, text="Корзина пуста")


def generate_markup_1(chat_id):
    keyboard = types.InlineKeyboardMarkup()
    with open("data.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    clients = data["clients"]
    for item in clients:
        if item["id"] == str(chat_id):
            cart = item.get("cart", False)
            if not cart:
                return 0
            else:
                for bl in cart:
                    button = types.InlineKeyboardButton(text="-", callback_data=f"minus_{bl[0]}_{bl[1]}")
                    button_2 = types.InlineKeyboardButton(text=f"{bl[0]} x{bl[1]}",
                                                          callback_data=f"name_{bl[0]}_{bl[1]}")
                    button_3 = types.InlineKeyboardButton(text="+", callback_data=f"plus_{bl[0]}_{bl[1]}")
                    keyboard.add(button, button_2, button_3)
                return keyboard
    return None


def add_dishes(chat_id, dish_name, price=None):
    with open("data.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    for item in data["clients"]:
        if item["id"] == str(chat_id):
            cart = item.setdefault("cart", [])
            for i in cart:
                if dish_name == i[0]:
                    i[1] += 1
                    break
            else:
               cart.append([dish_name, 1, price])
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def delete_dishes(chat_id, dish_name):
    with open("data.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    for item in data["clients"]:
        if item["id"] == str(chat_id):
            for index, i in enumerate(item["cart"]):
                if dish_name == i[0]:
                    i[1] -= 1
                    if i[1] == 0:
                        item["cart"].pop(index)
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def create_order(message):
    if message.content_type == "text":
        bot.send_message(message.chat.id, text=f"Вы указали адрес: {message.text}")
        total_price = calculate_cart(message.chat.id)
        bot.send_message(message.chat.id, text=f"Стоимость заказа {total_price}")
        bot.send_message(message.chat.id, text="Оплата доступна только курьеру наличными")
        bot.send_message(message.chat.id, text=f"Заказ принят в работу", reply_markup=generate_markup_kb())
    elif message.content_type == "location":
        coord1 = str(message.location.latitude)
        coord2 = str(message.location.longitude)
        total_price = calculate_cart(message.chat.id)
        bot.send_message(message.chat.id, text=f"Вы указали адрес: {coord1}, {coord2}")
        bot.send_message(message.chat.id, text=f"Стоимость заказа {total_price}")
        bot.send_message(message.chat.id, text="Оплата доступна только курьеру наличными")
        bot.send_message(message.chat.id, text=f"Заказ принят в работу", reply_markup=generate_markup_kb())


def generate_markup_2():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    button1 = types.KeyboardButton("Потвердить✅")
    button2 = types.KeyboardButton("Отмена❌")
    keyboard.add(button1, button2)
    return keyboard

def calculate_cart(chat_id):
    total_price = 0
    with open("data.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    for item in data["clients"]:
        if item["id"] == str(chat_id):
            for i in item["cart"]:
                a = i[1] * i[2]
                total_price += a
    return total_price


if __name__ == "__main__":
    bot.polling()
