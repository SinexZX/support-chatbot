from app.services.bot import get_answer


def test_greeting_answer():
    assert "Здравствуйте" in get_answer("Привет")


def test_delivery_answer_mentions_order():
    answer = get_answer("Где мой заказ и доставка?")
    assert "номер заказа" in answer.lower()


def test_unknown_message_has_fallback():
    answer = get_answer("Расскажите о возможностях приложения")
    assert "подробнее" in answer.lower()
