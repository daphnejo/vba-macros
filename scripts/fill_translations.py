"""
Fill locale/<lang>/LC_MESSAGES/django.po with the curated translations below.

Usage (from the project root):
    python manage.py makemessages -l uz -l ru -l en --ignore=.venv --no-obsolete
    python scripts/fill_translations.py
    python manage.py compilemessages --ignore=.venv

Only entries listed here are touched; existing translations of other entries are
kept. English msgids are the source strings, so the English catalog only needs
entries whose msgid is not English (the legacy Uzbek status labels).
Uzbek translations reproduce the original (pre-i18n) interface wording.
"""
import re
import sys
from pathlib import Path

# msgid: (uz, ru)
TRANSLATIONS = {
    # --- account: models / services / views ---
    "The e-mail address must be set.": ("Email kiritish majburiy.", "Необходимо указать адрес электронной почты."),
    "Superuser must have is_staff=True.": ("Superfoydalanuvchida is_staff=True bo‘lishi kerak.", "У суперпользователя должно быть is_staff=True."),
    "Superuser must have is_superuser=True.": ("Superfoydalanuvchida is_superuser=True bo‘lishi kerak.", "У суперпользователя должно быть is_superuser=True."),
    "MacroHub verification code": ("Tasdiqlash kodi", "Код подтверждения"),
    "Your verification code: %(code)s": ("Sizning tasdiqlash kodingiz: %(code)s", "Ваш код подтверждения: %(code)s"),
    "Your session has expired. Please enter your e-mail again.": (
        "Sessiya muddati tugagan. Iltimos, emailingizni qaytadan kiriting.",
        "Срок сессии истёк. Пожалуйста, введите адрес электронной почты ещё раз."),
    "Please enter a valid e-mail address.": ("Iltimos, to‘g‘ri email manzilini kiriting.", "Пожалуйста, введите корректный адрес электронной почты."),
    "Incorrect password. Please try again.": ("Parol noto‘g‘ri. Iltimos, qayta urinib ko‘ring.", "Неверный пароль. Пожалуйста, попробуйте ещё раз."),
    "Please enter your first and last name.": ("Iltimos, ism va familiyangizni kiriting.", "Пожалуйста, введите имя и фамилию."),
    "The passwords do not match.": ("Parollar mos kelmadi.", "Пароли не совпадают."),
    "Too many incorrect attempts.": ("Noto‘g‘ri urinishlar soni juda ko‘p.", "Слишком много неверных попыток."),
    "The code is incorrect.": ("Kod noto‘g‘ri.", "Неверный код."),
    "A verification code has been sent to your e-mail.": ("Tasdiqlash kodi emailingizga yuborildi.", "Код подтверждения отправлен на вашу почту."),
    "We could not send the verification e-mail. Please try again later.": (
        "Tasdiqlash xatini yuborib bo‘lmadi. Iltimos, keyinroq qayta urinib ko‘ring.",
        "Не удалось отправить письмо с кодом. Пожалуйста, попробуйте позже."),
    "Please complete the registration steps first.": ("Iltimos, avval ro‘yxatdan o‘tish bosqichlarini yakunlang.", "Пожалуйста, сначала пройдите все шаги регистрации."),
    "An account with this e-mail already exists. Please log in.": (
        "Bu email bilan akkaunt allaqachon mavjud. Iltimos, tizimga kiring.",
        "Аккаунт с этим адресом уже существует. Пожалуйста, войдите."),

    # --- macros: admin / models / services / views ---
    "Solution file": ("Yechim fayli", "Файл решения"),
    "Download": ("Yuklab olish", "Скачать"),
    "Yuborilgan": ("Yuborilgan", "Отправлено"),
    "Tekshirilgan": ("Tekshirilgan", "Проверено"),
    "Qaytarilgan": ("Qaytarilgan", "Возвращено"),
    "Excellent": ("A'lo", "Отлично"),
    "Good": ("Yaxshi", "Хорошо"),
    "Satisfactory": ("Qoniqarli", "Удовлетворительно"),
    "Unsatisfactory": ("Qoniqarsiz", "Неудовлетворительно"),
    "Please choose a file to upload.": ("Iltimos, yuklash uchun faylni tanlang.", "Пожалуйста, выберите файл для загрузки."),
    "This file type is not allowed.": ("Bu turdagi faylga ruxsat berilmagan.", "Этот тип файла не разрешён."),
    "The file is too large (maximum %(size)s MB).": ("Fayl juda katta (maksimal %(size)s MB).", "Файл слишком большой (максимум %(size)s МБ)."),
    "An error occurred while generating the PDF.": ("PDF yaratishda xatolik yuz berdi.", "Произошла ошибка при создании PDF."),
    "This test has no questions yet.": ("Bu testda hozircha savollar yo‘q.", "В этом тесте пока нет вопросов."),
    "The assignment was submitted successfully!": ("Topshiriq muvaffaqiyatli yuborildi!", "Задание успешно отправлено!"),

    # --- account templates ---
    "Registration complete": ("Ro‘yxatdan o‘tish yakunlandi", "Регистрация завершена"),
    "You have registered successfully": ("Ro’yxatdan muvaffaqiyatli o’tdingiz", "Вы успешно зарегистрировались"),
    "Please remember your registration details well or write them down somewhere.": (
        "Iltimos, ro’yxatdan o’tilgandagi ma’lumotlarni yaxshilab eslab qoling yoki biror joyga yozib qo’ying.",
        "Пожалуйста, хорошо запомните свои регистрационные данные или запишите их."),
    "Go to the main page": ("Asosiy sahifaga o'tish", "Перейти на главную страницу"),
    "Welcome": ("Xush kelibsiz", "Добро пожаловать"),
    "Enter your e-mail to log in or create an account.": (
        "Tizimga kirish yoki ro‘yxatdan o‘tish uchun emailingizni kiriting.",
        "Введите адрес электронной почты, чтобы войти или создать аккаунт."),
    "E-mail": ("Elektron pochta", "Электронная почта"),
    "Continue": ("Davom etish", "Продолжить"),
    "Enter your password": ("Parolingizni kiriting", "Введите пароль"),
    "Password": ("Parol", "Пароль"),
    "Log in": ("Kirish", "Войти"),
    "Use a different e-mail": ("Boshqa email kiritish", "Использовать другой адрес"),
    "Sign up": ("Ro'yxatdan o'tish", "Регистрация"),
    "First name": ("Ism", "Имя"),
    "Enter your first name": ("Ismingizni yozing", "Введите имя"),
    "Last name": ("Familiya", "Фамилия"),
    "Enter your last name": ("Familiyangizni yozing", "Введите фамилию"),
    "Create a password": ("Parol yarating", "Создайте пароль"),
    "New password": ("Yangi parol", "Новый пароль"),
    "Confirm password": ("Parol tasdig'i", "Подтверждение пароля"),
    "Set password": ("Parolni o'rnatish", "Установить пароль"),
    "Confirm your e-mail": ("Pochtani tasdiqlash", "Подтверждение почты"),
    "We sent a 6-digit code to %(email)s.": ("%(email)s manziliga 6 xonali kod yuborildi.", "Мы отправили 6-значный код на %(email)s."),
    "Verification code": ("Tasdiqlash kodi", "Код подтверждения"),
    "Please enter the 6-digit numeric code.": ("Iltimos, 6 xonali raqamli kod kiriting.", "Пожалуйста, введите 6-значный цифровой код."),
    "Confirm": ("Tasdiqlash", "Подтвердить"),
    "Send a new code": ("Yangi kod yuborish", "Отправить новый код"),

    # --- macros templates ---
    "Practice": ("Amaliy", "Практика"),
    "Practical exercises": ("Amaliy mashg'ulotlar", "Практические занятия"),
    "Reinforce the theory by learning through real examples.": (
        "Nazariyani mustahkamlash uchun real misollar orqali o‘rganing",
        "Закрепляйте теорию, изучая реальные примеры."),
    "Get started": ("Boshlash", "Начать"),
    "Videos": ("Videolar", "Видео"),
    "Lesson %(module)s.%(order)s": ("%(module)s.%(order)s-dars", "Урок %(module)s.%(order)s"),
    "There are no lessons in this module yet.": ("Bu modulda hozircha darslar yo‘q.", "В этом модуле пока нет уроков."),
    "No practical exercises yet.": ("Hozircha amaliy mashg‘ulotlar yo‘q.", "Практических занятий пока нет."),
    "All practical topics": ("Barcha amaliy mavzular", "Все практические темы"),
    "Steps": ("Bosqichlar", "Шаги"),
    "Explanation": ("Tushuntirish", "Объяснение"),
    "Practice file": ("Amaliy fayl", "Практический файл"),
    "Download file": ("Faylni yuklab olish", "Скачать файл"),
    "Task description": ("Vazifa tavsifi", "Описание задания"),
    "Step-by-step guide": ("Bosqichma-bosqich ko‘rsatma", "Пошаговая инструкция"),
    "Code example": ("Kod namunasi", "Пример кода"),
    "Additional explanation": ("Qo‘shimcha tushuntirish", "Дополнительное объяснение"),
    "Created": ("Yaratilgan", "Создано"),
    "Toggle sidebar": ("Yon panelni ochish/yopish", "Показать/скрыть боковую панель"),
    "Log out": ("Chiqish", "Выйти"),
    "Main navigation": ("Asosiy navigatsiya", "Основная навигация"),
    "Pages": ("Sahifalar", "Страницы"),
    "Home": ("Bosh sahifa", "Главная"),
    "Theory": ("Nazariy", "Теория"),
    "Media": ("Media", "Медиа"),
    "Tests": ("Testlar", "Тесты"),
    "Assignments": ("Topshiriqlar", "Задания"),
    "MS Macros lessons": ("MS Macros - darslari", "Уроки MS Macros"),
    "MS | Macros is a platform that helps you learn Microsoft Office macros. You can get the material from paid courses for free. Everything in one place!": (
        "MS | Macros - bu sizga Microsoft Office Makroslarini o'rganishda yordam beradigan platforma. Pullik darslardagi ma'lumotlarni bepul olishingiz mumkin. Barchasi bir joyda!",
        "MS | Macros — платформа, которая помогает изучать макросы Microsoft Office. Материалы платных курсов здесь доступны бесплатно. Всё в одном месте!"),
    "No videos yet.": ("Hozircha videolar yo‘q.", "Видео пока нет."),
    "All topics": ("Barcha mavzular", "Все темы"),
    "Theoretical concept": ("Nazariy tushuncha", "Теоретическое понятие"),
    "Theoretical materials": ("Nazariy Ma’lumotlar", "Теоретические материалы"),
    "All the theory about macros in one place — from the basics to advanced concepts.": (
        "Makros haqida barcha nazariy bilimlar bir joyda — asoslardan to ilg‘or tushunchalargacha.",
        "Вся теория о макросах в одном месте — от основ до продвинутых понятий."),
    "No theoretical materials yet.": ("Hozircha nazariy ma’lumotlar yo‘q.", "Теоретических материалов пока нет."),
    "Copied": ("Nusxalandi", "Скопировано"),
    "Copy": ("Nusxalash", "Копировать"),
    "Watch": ("Ko'rish", "Смотреть"),
    "Video guide": ("Video ko‘rsatma", "Видеоинструкция"),
    "Play video: %(title)s": ("Videoni ko‘rish: %(title)s", "Воспроизвести видео: %(title)s"),
    "MS Macros tests": ("MS Macros - testlari", "Тесты MS Macros"),
    "In this section you will strengthen your theoretical knowledge of macros with tests.": (
        "Bu bo‘limda siz makrosga oid nazariy bilimlaringizni testlar orqali mustahkamlaysiz.",
        "В этом разделе вы закрепите теоретические знания о макросах с помощью тестов."),
    "Online tests": ("Onlayn Testlar", "Онлайн-тесты"),
    "Test %(number)s": ("%(number)s-test", "Тест %(number)s"),
    "Start the test": ("Testni Boshlash", "Начать тест"),
    "There are no tests yet.": ("Hozircha testlar mavjud emas.", "Тестов пока нет."),
    "%(name)s test": ("%(name)s Testi", "Тест: %(name)s"),
    "Submit answers": ("Javoblarni Yuborish", "Отправить ответы"),
    "Test result": ("Test natijasi", "Результат теста"),
    "You answered <strong>%(correct)s</strong> out of <strong>%(total)s</strong> questions correctly.": (
        "Siz <strong>%(total)s</strong> ta savoldan <strong>%(correct)s</strong> tasiga to‘g‘ri javob berdingiz.",
        "Вы правильно ответили на <strong>%(correct)s</strong> из <strong>%(total)s</strong> вопросов."),
    "Overall score": ("Umumiy foiz", "Общий результат"),
    "Grade": ("Baho", "Оценка"),
    "Correct": ("To‘g‘ri", "Правильно"),
    "Incorrect": ("Noto‘g‘ri", "Неправильно"),
    "Back to other tests": ("Boshqa testga qaytish", "Вернуться к другим тестам"),
    "Requirements": ("Talablar", "Требования"),
    "Deadline": ("Muddati", "Срок сдачи"),
    "No deadline": ("Muddatsiz", "Без срока"),
    "Download the sample file": ("Namuna faylni yuklab olish", "Скачать файл-образец"),
    "Status": ("Status", "Статус"),
    "Your submitted file": ("Siz yuborgan fayl", "Отправленный вами файл"),
    "Submit again": ("Qayta yuborish", "Отправить повторно"),
    "Submit your solution": ("Yechimingizni yuboring", "Отправьте ваше решение"),
    "Maximum size: %(size)s MB.": ("Maksimal hajm: %(size)s MB.", "Максимальный размер: %(size)s МБ."),
    "Allowed formats": ("Ruxsat etilgan formatlar", "Допустимые форматы"),
    "Comment": ("Izoh", "Комментарий"),
    "Leave a comment (optional)": ("Izoh qoldiring (ixtiyoriy)", "Оставьте комментарий (необязательно)"),
    "Submit": ("Yuborish", "Отправить"),
    "This assignment has already been submitted.": ("Bu topshiriq allaqachon yuborilgan.", "Это задание уже отправлено."),
    "Details": ("Batafsil", "Подробнее"),
    "There are no assignments yet.": ("Hozircha topshiriqlar yo‘q.", "Заданий пока нет."),
    "Video lessons on macros": ("Makros bo‘yicha video darslar", "Видеоуроки по макросам"),
    "Learn faster by watching — video guides for every topic!": (
        "Ko‘rish orqali tezroq o‘rganing – har bir mavzuga oid video qo‘llanmalar!",
        "Учитесь быстрее, смотря видео — видеоинструкции по каждой теме!"),
    "Topics": ("Mavzular", "Темы"),
    "All media lessons": ("Barcha media darslar", "Все медиауроки"),
    "There is no video for this lesson yet.": ("Bu dars uchun hozircha video yo‘q.", "Для этого урока пока нет видео."),

    # --- shared partials ---
    "Close": ("Yopish", "Закрыть"),
    "Choose language": ("Tilni tanlash", "Выбрать язык"),
    "Switch to dark mode": ("Tungi rejimga o‘tish", "Включить тёмную тему"),
    "Switch to light mode": ("Kunduzgi rejimga o‘tish", "Включить светлую тему"),
}

# English catalog: only msgids that are not English need an entry.
EN_TRANSLATIONS = {
    "Yuborilgan": "Submitted",
    "Tekshirilgan": "Reviewed",
    "Qaytarilgan": "Returned",
}

LANG_INDEX = {"uz": 0, "ru": 1}


def _po_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _po_unescape(value: str) -> str:
    return value.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")


ENTRY_RE = re.compile(
    r'(?P<head>(?:^#.*\n)*)'
    r'(?P<msgid>^msgid (?:".*"\n)(?:^".*"\n)*)'
    r'(?P<msgstr>^msgstr (?:".*"\n?)(?:^".*"\n?)*)',
    re.M,
)


def _join(block: str, keyword: str) -> str:
    body = block[len(keyword) + 1:]
    return "".join(_po_unescape(part) for part in re.findall(r'"(.*)"', body))


def fill(po_path: Path, lookup) -> tuple[int, list[str]]:
    text = po_path.read_text(encoding="utf-8")
    filled = 0
    missing = []

    def replace(match):
        nonlocal filled
        msgid = _join(match.group("msgid"), "msgid")
        if not msgid:  # header entry
            return match.group(0)
        translation = lookup(msgid)
        if translation is None:
            if not _join(match.group("msgstr"), "msgstr"):
                missing.append(msgid)
            return match.group(0)
        filled += 1
        head = match.group("head").replace("#, fuzzy\n", "")
        head = re.sub(r"^#, fuzzy, ", "#, ", head, flags=re.M)
        head = re.sub(r"^#\| .*\n", "", head, flags=re.M)
        return f'{head}{match.group("msgid")}msgstr "{_po_escape(translation)}"\n'

    text = ENTRY_RE.sub(replace, text)
    # Mark the catalog itself as UTF-8 and non-fuzzy.
    text = text.replace("charset=CHARSET", "charset=UTF-8")
    po_path.write_text(text, encoding="utf-8")
    return filled, missing


def main() -> int:
    root = Path(__file__).resolve().parent.parent / "locale"
    exit_code = 0
    for lang in ("uz", "ru"):
        index = LANG_INDEX[lang]
        filled, missing = fill(
            root / lang / "LC_MESSAGES" / "django.po",
            lambda msgid, i=index: TRANSLATIONS[msgid][i] if msgid in TRANSLATIONS else None,
        )
        print(f"{lang}: {filled} entries filled, {len(missing)} untranslated")
        for msgid in missing:
            print(f"   MISSING: {msgid!r}")
            exit_code = 1
    filled, _ = fill(root / "en" / "LC_MESSAGES" / "django.po", EN_TRANSLATIONS.get)
    print(f"en: {filled} entries filled (English msgids fall back to the source text)")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
