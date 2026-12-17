"""Keyword rules for category and severity: the fallback when no LLM is set up.

All patterns run on :func:`app.text.normalize_text` output: lower-case, Persian
ye/kaf, ASCII digits, and a zero-width non-joiner turned into a space. So
"تحویل‌شده" is matched as "تحویل شده". The rules cover Persian, English and
Finglish.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .text import normalize_text


def _rx(*parts: str) -> re.Pattern[str]:
    return re.compile("|".join(f"(?:{p})" for p in parts))


# --- High severity -----------------------------------------------------------

_MONEY_TAKEN = r"(کسر|برداشت|کم ?شده|deduct|charged|taken|left my account|kam shode|kam shod)"

HIGH_SEVERITY_RULES: dict[str, re.Pattern[str]] = {
    "double_charge": _rx(
        r"دو ?بار.{0,30}(کسر|برداشت|کم)", r"(کسر|برداشت).{0,30}دو ?بار", r"تراکنش تکراری",
        r"charged .{0,40}twice", r"twice for (the same )?order", r"deducted twice", r"charged twice",
        r"do ?bar .{0,30}kam",
    ),
    "unauthorised_charge": _rx(
        r"did not authori[sz]e", r"unrecogni[sz]ed charge", r"برداشت غیر ?مجاز",
        r"برداشت شده که من انجام نداده",
    ),
    "charged_without_order": _rx(
        _MONEY_TAKEN + r".{0,60}(no order|سفارشی .{0,20}ثبت نشده|سفارشم ثبت نشد|هیچ سفارشی|no order appears)",
        r"(no order|سفارشی ثبت نشده).{0,40}" + _MONEY_TAKEN,
        r"اضافه ?تر از حسابم (کسر|برداشت)",
    ),
    "account_takeover": _rx(
        r"\bhack", r"هک شده", r"compromised", r"someone accessed my account", r"login i did not make",
        r"unfamiliar device", r"دستگاه ناشناس", r"شخص دیگری .{0,20}حساب", r"کسی وارد حساب من شده",
        r"بدون اطلاع من (عوض|تغییر)", r"لینک مشکوک.{0,60}رمز",
    ),
    "delivered_not_received": _rx(
        r"(marked|shows?) as delivered.{0,80}(not received|nothing|never)",
        r"(تحویل شده|delivered).{0,80}"
        r"(نرسیده|دریافت نکرده|have not received|tooye khune|nothing has arrived)",
    ),
    "lost_parcel": _rx(
        r"declared lost", r"گم شده", r"مفقود", r"gom shode", r"lost in transit",
    ),
    "dangerous_product": _rx(
        r"خطرناک", r"dangerous", r"fire hazard", r"آتش ?سوزی", r"جرقه", r"spark", r"دود کرد",
        r"بوی سوختگی", r"smok(e|ing)", r"باد کرده", r"swell", r"swollen", r"khatarnak", r"bad karde",
        r"لبه های تیز", r"لبه تیز",
    ),
}


def high_severity_reasons(text: str) -> list[str]:
    """Names of the high-severity rules that match normalized ``text``."""
    return [name for name, rx in HIGH_SEVERITY_RULES.items() if rx.search(text)]


# --- Category ----------------------------------------------------------------

# Explicit requests decide the category before topic keywords do, because the
# brief says to go with what the customer is actually asking for. First match wins.
INTENT_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("account", _rx(r"اول مشکل ورود", r"restore access first", r"وارد حسابم بشم")),
    ("payment", _rx(r"payment problem sorted", r"اولویتم بررسی کسر", r"apply the discount or adjust")),
    ("refund", _rx(r"موضوع اصلی بازگشت پول")),
    ("delivery", _rx(r"فقط بگید بسته کی", r"فقط تاخیر رو توضیح", r"فقط تأخیر رو توضیح")),
    ("refund", _rx(
        r"پولم رو (بر ?گردون|پس)", r"مبلغش رو کامل پس", r"money back", r"want my .{0,40}refunded",
        r"pulam ro (bargardun|refund)", r"refund begiram", r"پس بگیرم", r"پولش برگرده",
    )),
    ("product_quality", _rx(r"تعویض", r"\bswap", r"replacement for", r"taviz")),
    ("product_quality", _rx(
        r"کالای (دیگه|دیگری|اشتباه)", r"different item", r"wrong item", r"kala-?ye eshtebah",
    )),
    ("account", _rx(r"به حسابم اضافه")),
)

KEYWORDS: dict[str, tuple[str, ...]] = {
    "refund": (
        "refund", "money back", "return", "bargasht", "pas bedam", "morjui", "مرجوع", "بازگشت وجه",
        "برگشت پول", "پول برنگشته", "برنگشته", "استرداد", "عودت", "پس بدم", "پس دادم", "واریز نشده",
        "بازگشت کالا", "پول مرجوعی", "وجهش", "money go back", "monsaref", "پشیمون", "برگشته",
        "مابقی", "bargarde", "bargardun",
    ),
    "payment": (
        "payment", "paid", "charge", "card", "wallet", "invoice", "factor", "pardakht", "dargah",
        "installment", "cash on delivery", "kif pool", "kif pul", "پرداخت", "برداشت", "کسر",
        # "کارت" alone would also match "کارتن" (carton)
        "کارت بانکی", "کارتم", "کارت هدیه", "با کارت", "از کارت", "کارت های", "کیف پول", "فاکتور",
        "تراکنش", "درگاه", "کارمزد", "قسطی", "ارزش افزوده",
        "کد تخفیف", "discount code", "price", "قیمت", "toman", "بانک",
    ),
    "delivery": (
        "delivery", "deliver", "arrive", "shipping", "shipped", "courier", "tracking", "package", "parcel",
        "warehouse", "tahvil", "ersal", "peyk", "baste", "naresid", "ارسال", "تحویل", "مرسوله", "پیک",
        "بسته", "پست", "رهگیری", "نرسیده", "انبار", "address", "آدرس", "boxes", "اقلام", "reach",
        "residan", "mirese", "می رسه",
    ),
    "product_quality": (
        "broken", "damaged", "defective", "quality", "fake", "not working", "stopped working", "wrong item",
        "different item", "manual", "install", "colour", "color", "size", "warranty", "used", "missing",
        "power on", "kharab", "rang", "garanti", "seda", "roshan", "خراب", "شکسته", "کیفیت", "معیوب",
        "تقلبی", "کار نمی", "رنگ", "لک", "راهنما", "نصب", "مشخصات", "ترک", "گارانتی", "سایز",
        "روشن نشد", "انقضا", "آسیب", "ناقص", "دست دوم", "بو ", "بوی", "ولتاژ", "مدل",
        "بسته بندی", "packaging", "عکس", "تصویر", "photos",
    ),
    "account": (
        "account", "password", "login", "log in", "sign in", "otp", "verification", "profile", "hesab",
        "ramz", "حساب", "رمز", "ورود", "پسورد", "کد تایید", "تأیید ایمیل", "تایید ایمیل", "شماره موبایل",
        "پروفایل", "ثبت نام", "وارد نمی", "مسدود", "اطلاعات شخصی", "ایمیلم", "shomare mobile",
    ),
}

# Used only to break ties between equal keyword scores.
CATEGORY_ORDER: tuple[str, ...] = ("refund", "payment", "account", "product_quality", "delivery")

# Topics that are "other" even though they mention shop words.
OTHER_RULES = _rx(
    r"complaint", r"شکایت", r"(support agent|اپراتور|پشتیبان).{0,60}(rude|بی ?ادب)", r"ticket", r"تیکت",
    r"careers", r"open positions",
    r"استخدام", r"رزومه", r"sell on bazarcheh", r"befrosham", r"بفروشم", r"فروش در بازارچه",
    r"نمایندگی", r"همکاری", r"suggest", r"پیشنهاد", r"کاتالوگ", r"catalog", r"gift wrapping",
    r"کادویی", r"back in stock", r"mojud", r"تشکر کنم", r"thanks, my order", r"خبرنامه", r"newsletter",
    r"باشگاه مشتریان", r"زبان برنامه", r"search page", r"جستجوی سایت", r"لوگو", r"logo", r"font",
    r"فونت", r"typo", r"strange text", r"تولید داخل", r"فروش عمده", r"مدیریت", r"شعبه", r"تخفیف های",
    r"window\.__xss", r"دکمه های اپلیکیشن", r"button is \w+ instead",
)


def classify_category(text: str) -> str:
    """Category of normalized ``text`` from intent rules, then keyword counts."""
    for category, rx in INTENT_RULES:
        if rx.search(text):
            return category
    if OTHER_RULES.search(text):
        return "other"
    scores = {cat: sum(text.count(word) for word in words) for cat, words in KEYWORDS.items()}
    best = max(scores.values())
    if best == 0:
        return "other"
    return next(cat for cat in CATEGORY_ORDER if scores[cat] == best)


# In priority order: the first matching reason decides the category.
_CATEGORY_FOR_REASON: dict[str, str] = {
    "account_takeover": "account",
    "double_charge": "payment",
    "unauthorised_charge": "payment",
    "charged_without_order": "payment",
    "delivered_not_received": "delivery",
    "lost_parcel": "delivery",
    "dangerous_product": "product_quality",
}


@dataclass(frozen=True)
class RuleResult:
    category: str
    high_severity: bool
    reasons: tuple[str, ...]


def classify_rules(subject: str, body: str) -> RuleResult:
    """Classify one message with the keyword rules."""
    text = normalize_text(f"{subject} \n {body}")
    reasons = high_severity_reasons(text)
    category = classify_category(text)
    # The high-severity pattern also fixes the category: a takeover is an account
    # problem whatever else the message mentions, and so on.
    for reason in _CATEGORY_FOR_REASON:
        if reason in reasons:
            category = _CATEGORY_FOR_REASON[reason]
            break
    return RuleResult(category=category, high_severity=bool(reasons), reasons=tuple(reasons))
