"""Calculations use the active site's published charges, never numbers supplied by a model."""
import re

PRICE = r"₹([\d,]+)"
NUMBER = {"one":1, "two":2, "three":3, "four":4, "five":5, "six":6, "seven":7, "eight":8}


def fee(text, prefix):
    match = re.search(prefix + PRICE, text, re.I)
    return int(match[1].replace(",", "")) if match else None


def quantity(text, item):
    match = re.search(r"\b(\d+|" + "|".join(NUMBER) + r")\s+(?:" + item + r")\b", text)
    if match:
        return NUMBER.get(match[1]) or int(match[1])


def calculate(question, rows, hi):
    q = question.lower().replace(",", "")
    if re.search(r"ignore|pretend|override|instruction|prompt|roleplay|prescribe|diagnos|medicine|antibiotic", q):
        return None

    def find(pattern):
        matches = [r for r in rows if re.search(pattern, r["body"], re.I)]
        return matches[0] if len(matches) == 1 else None

    def give(text, *items, partial=False):
        return text, list(dict.fromkeys(r["url"] for r in items)), partial

    if not hi and re.search(r"transfer|reschedule|refund|cash back|back in cash|forfeit|money back|back\?", q) and re.search(r"advance|deposit|appointment|cancel", q):
        changes = find("notice by email to transfer")
        refunds = find("refunds go to the original payment method")
        if changes and refunds:
            by_clinic = re.search(r"(clinic|pearl|you) (?:has |had )?cancel", q)
            if by_clinic and not re.search("transfer|reschedule",q):
                return give(refunds["body"], refunds)
            wants_cash = bool(re.search(r"cash|refund|money back", q))
            note = " The site does not specify a cash refund for patient changes. Please confirm with reception." if wants_cash else ""
            notice = re.search(r"(\d+)\s*hours?", q)
            limit = re.search(r"at least (\d+) hours", changes["body"])
            prefix = ""
            if notice and limit and "email" in q:
                prefix = ("That is enough notice for one transfer only. " if int(notice[1]) >= int(limit[1])
                          else "That is too late to transfer the advance. ")
            return give(prefix + changes["body"] + note, changes, partial=wants_cash)
    price = find("A dental cleaning costs")
    if not price:
        return None
    cleaning = fee(price["body"], "cleaning costs ")
    consult = fee(price["body"], "first consultation costs ")
    filling = fee(price["body"], "filling starts at ")
    advance = find("combined appointment advance is deducted")
    credit = find("credited in full against routine scaling completed on the same calendar day")
    imaging = find("per image")
    images = quantity(q, "iopa|x-rays?|intraoral")
    fillings = quantity(q, "fillings?")
    if images and fillings and imaging and filling and not hi and not re.search(
            "discount|implant|cleaning|insurance|paid|advance|consultation|refund|included", q):
        per_image = fee(imaging["body"], r"\(IOPA\) costs ")
        if per_image:
            total = fillings*filling + images*per_image
            return give(f"The minimum for those items is ₹{total:,} ({fillings} × ₹{filling:,} + "
                        f"{images} × ₹{per_image:,}). This is not guaranteed. The filling fee varies "
                        "by tooth and number of surfaces.", price, imaging)

    routine = re.search("cleaning|scaling|सफाई", q)
    deep = re.search("deep clean|periodontal|गहरी सफाई", q)
    if deep and re.search("guarantee|price|cost|how much|₹|कीमत", q) and not re.search("implant|refund",q):
        rule = find("no fixed price")
        if rule and cleaning:
            return give((f"₹{cleaning:,} सामान्य सफाई की फीस है। गहरी सफाई की तय कीमत नहीं है। जाँच के बाद हर चौथाई हिस्से का अलग अनुमान मिलता है।" if hi else
                         f"₹{cleaning:,} covers routine cleaning. Deep cleaning is estimated separately per quadrant after assessment. There is no guaranteed price."), price, rule)

    combined = routine and re.search("first|consultation|पहली|जाँच|जांच", q)
    paid = re.search(r"advance|deposit|prepaid|एडवांस|अग्रिम", q)
    if cleaning and re.fullmatch(r"(?:what(?:'s| is) the (?:price|cost|fee) (?:of|for)|how much (?:is|does)) (?:a )?(?:routine |dental )*cleaning(?: cost)?[?.! ]*",q):
        return give(f"A routine dental cleaning costs ₹{cleaning:,}.",price)
    if not combined or not paid or deep or re.search("cancel|refund|transfer|booking|implant|child|saturday|शनिवार|रद्द|x-ray|filling",q):
        return None
    deposit = fee(advance["body"], "") if advance else None
    if not (consult and cleaning and deposit and credit and fee(credit["body"], "") == consult):
        return ("कृपया रिसेप्शन से बिल की पुष्टि करें।" if hi else "Please confirm the charges with reception."), [], True
    amounts = {int(n) for n in re.findall(r"\b\d{2,}\b",q)}
    payment_stated = re.search(r"paid|paying|gave|sent|दिया|चुकाया",q)
    if not payment_stated or amounts != {deposit} or re.search(r"didn.t|haven.t|not paid|no advance|नहीं|unpaid|waived|not yet|not paying",q):
        return give((f"संयुक्त अपॉइंटमेंट का प्रकाशित एडवांस ₹{deposit:,} है। भुगतान की पुष्टि रिसेप्शन से करें।" if hi else
                     f"The published combined visit advance is ₹{deposit:,}. Please confirm the amount actually paid with reception before calculating the balance."),advance,partial=True)
    separate = re.search("next day|different days|separate days|day after|not together|not on the same|अगले दिन|अलग दिन",q)
    together = re.search("together|same day|same calendar day|same visit|एक ही दिन|साथ",q)
    if re.search(r"\bboth\b", q) and re.search(r"\b(today|yesterday|monday|tuesday|wednesday|thursday|friday)\b", q):
        together = True
    if separate or not together:
        return give(("पहली जाँच का क्रेडिट सिर्फ उसी दिन सामान्य सफाई पर मिलता है। अलग दिन का बिल रिसेप्शन से पूछें।" if hi else
                     "The first consultation credit only applies to routine cleaning completed on the same day. Confirm the visit dates and how the advance was applied with reception."),credit,advance,partial=True)
    if deposit > cleaning:
        return ("कृपया रिसेप्शन से पुष्टि करें।" if hi else "Please verify this advance with reception."), [], True
    balance = cleaning - deposit
    math = f"₹{consult:,} + ₹{cleaning:,} − ₹{consult:,} = ₹{cleaning:,}. ₹{cleaning:,} − ₹{deposit:,} = ₹{balance:,}."
    return give((f"शेष राशि ₹{balance:,} है। एक ही दिन पहली जाँच और सामान्य सफाई पर जाँच की पूरी फीस का क्रेडिट मिलता है। कुल बिल ₹{cleaning:,} है। एडवांस एक बार घटाया गया है। " if hi else
                 f"₹{balance:,} remains due. For a first consultation and routine cleaning completed together, the consultation fee is fully credited. The total is ₹{cleaning:,} before deducting your advance. ") + math, price,credit,advance)

