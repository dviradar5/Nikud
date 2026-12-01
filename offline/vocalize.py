"""Serve one local niqqud request over UTF-8 stdin and stdout."""

import json
import re
import sys
import unicodedata
from collections import defaultdict
from functools import cache
from pathlib import Path

from biblical_forms import FORMS as BIBLICAL_FORMS
from compounds import COMPOUNDS
from vocabulary import ADDRESS_PAIRS, GLOSSES
from names import NAMES
from grammar import ABBREVIATIONS, FORM_GROUPS, SENSE_TYPES


DATA = Path(__file__).resolve().parent
MARKS = r"\u05b0-\u05bd\u05bf\u05c1\u05c2\u05c7"
ACCENTS = r"\u0591-\u05af\u05c4\u05c5"
WORD = re.compile(rf"[א-ת](?:[א-ת{MARKS}{ACCENTS}]|['\"׳״](?=[א-ת]))*")
LETTER = re.compile(rf"[א-ת][{MARKS}]*")
REMOVE_MARKS = re.compile(rf"[{MARKS}{ACCENTS}]")
COMPOUND_GAP = re.compile(r"(?:[^\S\r\n]+|[^\S\r\n]*[־-][^\S\r\n]*)")
MEANINGS = {
    "אשה": {"אִשָּׁה": "אדם בוגר ממין נקבה"},
    "ספר": {
        "סֵפֶר": "יצירה כתובה",
        "סַפָּר": "מעצב שיער",
        "סָפַר": "מָנָה פריטים",
        "סְפָר": "אזור גבול",
        "סַפֵּר": "ציווי של סִפֵּר",
        "סִפֵּר": "תיאר במילים",
        "סְפֹר": "ציווי של סָפַר",
    },
    "בקר": {"בֹּקֶר": "ראשית היום", "בָּקָר": "פרות ושוורים", "בִּקֵּר": "ערך ביקור או מתח ביקורת", "בַּקֵּר": "ציווי של בִּקֵּר"},
    "עבר": {"עָבַר": "חלף או התקדם ממקום למקום", "עָבָר": "הזמן שקדם להווה", "עֵבֶר": "צד או כיוון"},
    "דבר": {"דָּבָר": "עניין או חפץ", "דִּבֵּר": "התבטא בדיבור", "דַּבֵּר": "ציווי של דִּבֵּר", "דֶּבֶר": "מחלה זיהומית"},
    "שם": {"שֵׁם": "כינוי של אדם או דבר", "שָׁם": "במקום ההוא", "שָׂם": "הניח"},
    "שלח": {"שָׁלַח": "העביר אל יעד", "שְׁלַח": "ציווי של שָׁלַח"},
    "אכל": {"אֹכֶל": "מזון"},
    "בית": {"בַּיִת": "מקום מגורים", "בֵּית": "צורת הנסמך של בַּיִת"},
    "בערב": {"בָּעֶרֶב": "בשעות הערב", "בְּעֶרֶב": "בערב של יום או אירוע מסוים"},
    "בחול": {"בַּחוֹל": "בחול מסוים או ביום חול", "בְּחוֹל": "בחול שאינו מיודע"},
    "בעיר": {"בָּעִיר": "בעיר מסוימת", "בְּעִיר": "בעיר שאינה מיודעת"},
    "הדף": {"הַדַּף": "עמוד או גיליון נייר מיודע", "הָדַף": "דחק לאחור"},
    "לגנה": {"לַגִּנָּה": "אל הגינה", "לְגִנָּה": "אל גינה", "לְגִנָּהּ": "אל הגינה שלה"},
}
PREDICATE_FORMS = {
    "יפה": ("יָפֶה", "יָפָה"),
    "רוצה": ("רוֹצֶה", "רוֹצָה"),
    "שותה": ("שׁוֹתֶה", "שׁוֹתָה"),
    "קונה": ("קוֹנֶה", "קוֹנָה"),
    "בוכה": ("בּוֹכֶה", "בּוֹכָה"),
    "עושה": ("עוֹשֶׂה", "עוֹשָׂה"),
}
SUBJECTS = {"את": 1, "היא": 1, "אתה": 0, "הוא": 0}
PREDICATE_PATTERN = re.compile(
    r"(?:^|[.!?׃;])\s*(?P<subject>את|אתה|היא|הוא)\s+(?:הכי\s+)?(?P<predicate>"
    + "|".join(PREDICATE_FORMS) + r")(?![א-ת])"
)
# Common spellings reviewed against the number tables and standard pointed forms.
REVIEWED_READINGS = {
    "גדול": {"גָּדוֹל": "בעל ממדים, היקף או חשיבות רבים",
             "גִּדּוּל": ("צמיחה או עלייה בכמות", "טיפוח צמחים או בעלי חיים", "רקמה שהתפתחה בגוף באופן חריג")},
    "למשל": {"לְמָשָׁל": "לדוגמה, כשמציגים מקרה שממחיש רעיון",
             "לִמְשֹׁל": ("לשלוט או להנהיג", "לספר משל כדי להמחיש רעיון")},
    "שומר": GLOSSES["שומר"],
    "אישה": {
        "אִישָּׁה": ("אדם בוגר ממין נקבה", "בת זוג נשואה"),
        "אִישָׁהּ": "בעלה",
    },
    "את": {
        "אֶת": "מילית לפני מושא ישיר מיודע",
        "אֵת": ("כלי חפירה", "מילית לפני מושא ישיר במקרא"),
        "אַתְּ": "כינוי גוף שני בנקבה יחידה",
    },
    "קורה": {
        "קוֹרֶה": "מתרחש",
        "קוֹרָה": ("קורת עץ או רכיב נושא במבנה", "מתרחשת", "כוסה בגג"),
        "קוֹרָהּ": "הקור שלה",
    },
    "הכי": {"הֲכִי": "ביותר או מילת שאלה במקרא", "הָכִי": "כך בארמית"},
    "ללכת": {"לָלֶכֶת": "שם הפועל של הָלַךְ"},
    "אפס": {"אֶפֶס": "המספר 0", "אָפַס": "תַּם או אזל", "אִפֵּס": "החזיר לערך אפס"},
    "אחת": {"אַחַת": "המספר 1 בנקבה"},
    "שתים": {"שְׁתַּיִם": "המספר 2 בנקבה", "שְׁתֵּים": "הצורה שבצירוף שתים עשרה"},
    "שתיים": {"שְׁתַּיִים": "המספר 2 בנקבה"},
    "שלוש": {"שָׁלוֹשׁ": "המספר 3 בנקבה", "שְׁלוֹשׁ": "צורת הנסמך של שָׁלוֹשׁ"},
    "שלושה": {"שְׁלוֹשָׁה": "המספר 3 בזכר"},
    "שלשה": {"שְׁלֹשָׁה": "המספר 3 בזכר"},
    "ארבע": {"אַרְבַּע": "המספר 4 בנקבה"},
    "ארבעה": {"אַרְבָּעָה": "המספר 4 בזכר"},
    "חמש": {
        "חָמֵשׁ": "המספר 5 בנקבה",
        "חֲמֵשׁ": "צורת הנסמך של חָמֵשׁ",
        "חִמֵּשׁ": "צייד בנשק",
        "חַמֵּשׁ": "ציווי של חִמֵּשׁ",
        "חֻמַּשׁ": "צוּיַּד בנשק",
    },
    "חמשה": {"חֲמִשָּׁה": "המספר 5 בזכר"},
    "חמישה": {"חֲמִישָּׁה": "המספר 5 בזכר"},
    "שש": {"שֵׁשׁ": "המספר 6 בנקבה", "שָׂשׂ": "שָׂמַח"},
    "שבע": {"שֶׁבַע": "המספר 7 בנקבה", "שְׁבַע": "צורת הנסמך של שֶׁבַע", "שָׂבֵעַ": "שאכל די צורכו", "שָׂבַע": "אכל די צורכו"},
    "שמונה": {"שְׁמוֹנֶה": "המספר 8 בנקבה", "שְׁמוֹנָה": "המספר 8 בזכר", "שֶׁמּוּנָּה": "שקיבל מינוי"},
    "תשע": {"תֵּשַׁע": "המספר 9 בנקבה", "תְּשַׁע": "צורת הנסמך של תֵּשַׁע"},
    "עשר": {"עֶשֶׂר": "המספר 10 בנקבה", "עָשָׂר": "הרכיב השני במספרים 11–19 בזכר"},
    "מאה": {"מֵאָה": "המספר 100"},
    "אלף": {"אֶלֶף": "המספר 1000", "אִלֵּף": "הרגיל או אימן", "אַלֵּף": "ציווי של אִלֵּף"},
    "אתמול": {"אֶתְמוֹל": "היום שלפני היום הנוכחי"},
    "מחר": {"מָחָר": "היום שלאחר היום הנוכחי"},
    "עכשיו": {"עַכְשָׁיו": "בעת הזאת"},
    "שלום": {"שָׁלוֹם": "ברכת מפגש או מצב של פיוס"},
    "תפוח": {"תַּפּוּחַ": "פרי עץ התפוח", "תָּפוּחַ": "שהתנפח"},
    "פתוח": {"פָּתוּחַ": "שאינו סגור"},
    "גבוה": {"גָּבוֹהַּ": "שגובהו רב"},
    "מכתב": {"מִכְתָּב": "מסר כתוב לנמען"},
    "כפתור": {"כַּפְתּוֹר": "אביזר רכיסה או לחצן"},
    "בוקר": {"בּוֹקֶר": "ראשית היום", "בּוֹקֵר": "רועה בקר"},
    "אוכל": {"אוֹכֶל": "מזון", "אוֹכֵל": "צורך מזון", "אוּכַל": "אהיה מסוגל"},
}
REVIEWED_CONTEXT = {
    ("אישה", "אחת"): "אִישָּׁה",
    ("חמש", "דקות"): "חָמֵשׁ",
    ("חמש", "הדקות"): "חֲמֵשׁ",
    ("חמש", "עשרה"): "חֲמֵשׁ",
    ("מספר", "גדול"): "מִסְפָּר",
    ("מספר", "קטן"): "מִסְפָּר",
    ("מספר", "ראשוני"): "מִסְפָּר",
    ("מספר", "הטלפון"): "מִסְפַּר",
}
PARTS_OF_SPEECH = {
    "N": "שם עצם", "V": "פועל", "ADJ": "שם תואר", "ADV": "תואר הפועל",
    "PRO": "כינוי", "ADP": "מילת יחס", "NUM": "שם מספר",
}
SHVA = "\u05b0"
DAGESH = "\u05bc"
BEGED_KEFET = "בגדכךפףת"
LEXICAL_TYPES = defaultdict(dict)


def plain(text):
    return REMOVE_MARKS.sub("", text)


def form_key(text):
    return unicodedata.normalize("NFC", text).replace("\u05c7", "\u05b8")


def predicate_suggestions(text):
    """Use agreement in short clauses with an explicit personal pronoun."""
    suggestions = {}
    for clause in PREDICATE_PATTERN.finditer(text):
        subject = clause["subject"]
        chosen = PREDICATE_FORMS[clause["predicate"]][SUBJECTS[subject]]
        suggestions[clause.start("predicate")] = chosen
        if subject == "את":
            suggestions[clause.start("subject")] = "אַתְּ"
    return suggestions


def after_shva_signature(form):
    form = form_key(form)
    previous_end = 0
    previous = ""
    chunks = []
    for match in LETTER.finditer(form):
        letter = match.group()
        separator = match.string[previous_end:match.start()]
        if not separator and SHVA in previous and letter[0] in BEGED_KEFET:
            letter = letter.replace(DAGESH, "")
        chunks.extend((separator, letter))
        previous = match.group()
        previous_end = match.end()
    return "".join(chunks) + form[previous_end:]


def restore_lexical_dagesh(model, candidates):
    key = form_key(model)
    if SHVA not in key or key in candidates:
        return model
    signature = after_shva_signature(key)
    matches = [form for candidate, (form, _) in candidates.items()
               if after_shva_signature(candidate) == signature]
    if len(matches) == 1:
        old = LETTER.findall(model)
        new = LETTER.findall(matches[0])
        if matches[0].count(DAGESH) > model.count(DAGESH) and all(
            DAGESH not in before or DAGESH in after for before, after in zip(old, new, strict=True)
        ):
            return matches[0]
    return model


@cache
def model_session():
    from onnxruntime import InferenceSession, SessionOptions
    from nakdimon.config import MAIN_MODEL

    options = SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    return InferenceSession(str(MAIN_MODEL), sess_options=options, providers=["CPUExecutionProvider"])


def predict(*args, **kwargs):
    from nakdimon.predict import predict as run_prediction

    return run_prediction(*args, **kwargs)


def biblical_readings(word):
    return {form_key(form): (form, {"צורה מקראית": None})
            for form in BIBLICAL_FORMS.get(word, ())}


@cache
def lemma_glosses():
    labels = defaultdict(set)
    for (form, meaning), code in reviewed_types().items():
        if code in {"N", "V", "ADJ"} and meaning not in {"צורת הזכר", "צורת הנקבה"}:
            labels[form, code].add(meaning)
    return {key: next(iter(senses)) for key, senses in labels.items() if len(senses) == 1}


def lexical_label(lemma, form, tags):
    source_type = tags.split(";", 1)[0]
    code = source_type.split(".", 1)[0]
    gloss = lemma_glosses().get((form_key(lemma), code))
    if source_type == "V.MSDR":
        # UniMorph groups action nouns with the verb they derive from.
        code = "N"
        label = f"שם הפעולה של {lemma}"
    elif form_key(lemma) == form_key(form):
        return code, gloss or PARTS_OF_SPEECH.get(code, "")
    else:
        label = f"נטייה של {lemma}"
    return code, f"{label} ({gloss})" if gloss else label


@cache
def lexicon():
    entries = defaultdict(dict)
    with (DATA / "heb_voc.tsv").open(encoding="utf-8") as source:
        for line in source:
            columns = line.rstrip("\n").split("\t")
            if len(columns) != 3:
                continue
            lemma, form, tags = columns
            # A few UniMorph rows list an unpointed form; they would offer the
            # original spelling back as the only reading.
            if WORD.fullmatch(form) and re.search(rf"[{MARKS}]", form):
                code, meaning = lexical_label(lemma, form, tags)
                LEXICAL_TYPES[form_key(form)].setdefault(meaning, set()).add(code)
                _, meanings = entries[plain(form)].setdefault(form_key(form), (form, {}))
                if meaning or not meanings:
                    if meaning:
                        meanings.pop("", None)
                    meanings[meaning] = None
    for masculine, feminine, gloss, code in ADDRESS_PAIRS:
        for form, gender in ((masculine, "לזכר"), (feminine, "לנקבה")):
            spelling = plain(form)
            if spelling not in entries:
                entries[spelling] = biblical_readings(spelling)
            key = form_key(form)
            meaning = f"{gloss} בפנייה {gender}"
            _, meanings = entries[spelling].setdefault(key, (form, {}))
            meanings[meaning] = None
            LEXICAL_TYPES[key].setdefault(meaning, set()).add(code)
    for word, forms in MEANINGS.items():
        for form, meaning in forms.items():
            entries[word][form_key(form)] = (form, {meaning: None})
    for word, forms in GLOSSES.items():
        for form, meanings in forms.items():
            labels = (meanings,) if isinstance(meanings, str) else meanings
            entries[word][form_key(form)] = (form, dict.fromkeys(labels))
    for form, meaning in NAMES.items():
        _, meanings = entries[plain(form)].setdefault(form_key(form), (form, {}))
        meanings[meaning] = None
    return entries


def expand_readings(groups):
    return [(form, meaning) for form, meanings in groups for meaning in meanings]


@cache
def reviewed_types():
    defaults = {form_key(form): code for code, forms in FORM_GROUPS.items() for form in forms.split()}
    senses = {form_key(form): codes for form, codes in SENSE_TYPES.items()}
    entries = {}
    for groups in (MEANINGS, GLOSSES, REVIEWED_READINGS):
        for forms in groups.values():
            for form, labels in forms.items():
                labels = (labels,) if isinstance(labels, str) else labels
                codes = senses.get(form_key(form))
                for index, label in enumerate(labels):
                    code = codes[index] if codes and index < len(codes) else defaults.get(form_key(form))
                    if code:
                        entries[form_key(form), label] = code
    for spelling, forms in PREDICATE_FORMS.items():
        for form, label in zip(forms, ("צורת הזכר", "צורת הנקבה"), strict=True):
            entries[form_key(form), label] = "ADJ" if spelling == "יפה" else "V"
    for form, meaning in NAMES.items():
        entries[form_key(form), meaning] = "PROPN"
    return entries


def option_type(form, meaning):
    key = form_key(form)
    code = reviewed_types().get((key, meaning))
    if code:
        return ABBREVIATIONS[code]
    if meaning == "צורה מקראית":
        for source, codes in BIBLICAL_FORMS.get(plain(form), {}).items():
            if form_key(source) == key:
                return "/".join(ABBREVIATIONS[code] for code in codes.split("/"))
    lexicon()
    labels = LEXICAL_TYPES.get(key, {})
    codes = set()
    if meaning in labels:
        codes.update(labels[meaning])
    else:
        for tagged_codes in labels.values():
            codes.update(tagged_codes)
    return "/".join(ABBREVIATIONS[code] for code in sorted(codes) if code in ABBREVIATIONS) or ABBREVIATIONS["UNKNOWN"]


def display_readings(text):
    results = readings(text)
    for word in results:
        for option in word["readings"]:
            option["pos"] = option_type(option["text"], option["meaning"])
        if "compound" in word:
            word["compound"]["pos"] = ABBREVIATIONS["N"]
    return results




def readings(text):
    spans = list(WORD.finditer(text))
    words = [match.group() for match in spans]
    if not words:
        raise ValueError("Enter at least one Hebrew word.")
    if len(words) == 1:
        word = words[0]
        if re.search(rf"[{MARKS}{ACCENTS}]", word):
            return [{"preferred": 0, "readings": [{"text": word, "meaning": ""}]}]
        if word in REVIEWED_READINGS:
            forms = REVIEWED_READINGS[word]
            choices = expand_readings((form, (labels,) if isinstance(labels, str) else labels)
                                      for form, labels in forms.items())
        elif word in PREDICATE_FORMS:
            choices = list(zip(PREDICATE_FORMS[word], ("צורת הזכר", "צורת הנקבה"), strict=True))
        elif word in GLOSSES or word in MEANINGS:
            # Hand-reviewed spellings list their readings in full, so the
            # model is not needed to complete the chooser.
            choices = expand_readings(lexicon().get(word, {}).values())
        else:
            # UniMorph is mostly verb forms and the Biblical list is archaic, so
            # their readings alone can miss the common one.
            # Fall through to the model and offer its reading beside them.
            choices = []
        if choices:
            return [{"preferred": 0 if len(choices) == 1 else -1,
                     "readings": [{"text": form, "meaning": label} for form, label in choices]}]
    unpointed = plain(text)
    model_input = unpointed
    if not unpointed.rstrip(" \t\r\n\"׳״”’)]").endswith((".", "!", "?", "׃", "…")):
        # The model can confuse a selection boundary with the middle of a word.
        # A lone word is affected most: without the period, גדול becomes גְּדוֹלְ.
        model_input = unpointed.rstrip() + "."
    predicted = LETTER.findall(predict(model_input, model=model_session(), maxlen=len(model_input) + 1))
    original = LETTER.findall(unpointed)
    if [item[0] for item in predicted] != original:
        raise ValueError("The vocalizer could not align the result. Try a shorter selection.")
    letters = iter(predicted)
    result = []
    dictionary = lexicon()
    suggestions = predicate_suggestions(text)
    for index, word in enumerate(words):
        model = LETTER.sub(lambda _match: next(letters), plain(word))
        model = suggestions.get(spans[index].start(), model)
        if index + 1 < len(words):
            gap = text[spans[index].end():spans[index + 1].start()]
            if re.fullmatch(r"[\s־-]+", gap):
                model = REVIEWED_CONTEXT.get((word, plain(words[index + 1])), model)
        if re.search(rf"[{MARKS}{ACCENTS}]", word):
            options = [(word, "")]
            preferred = 0
        elif word in REVIEWED_READINGS or word in PREDICATE_FORMS:
            candidates = (REVIEWED_READINGS[word] if word in REVIEWED_READINGS else
                          dict(zip(PREDICATE_FORMS[word], ("צורת הזכר", "צורת הנקבה"), strict=True)))
            options = expand_readings((form, (meaning,) if isinstance(meaning, str) else meaning)
                                      for form, meaning in candidates.items())
            preferred = 0 if len(options) == 1 else -1
            if len(words) > 1:
                preferred = next((i for i, (form, _) in enumerate(options)
                                  if form_key(form) == form_key(model)), preferred)
                if preferred > 0:
                    options.insert(0, options.pop(preferred))
                    preferred = 0
        else:
            candidates = dictionary.get(word, {}).copy()
            if not candidates:
                candidates = biblical_readings(word)
            model = restore_lexical_dagesh(model, candidates)
            model_key = form_key(model)
            if word in GLOSSES and model_key not in candidates and len(words) > 1:
                # Accept a uniquely attested reading when only the final letter's
                # marks differ. This preserves legitimate final marks in the lexicon.
                letter_keys = LETTER.findall(model_key)
                stem = "".join(letter_keys[:-1])
                matches = [key for key in candidates if "".join(LETTER.findall(key)[:-1]) == stem]
                if len(matches) == 1:
                    model_key = matches[0]
                    model = candidates[model_key][0]
            allow_model_only = (word not in GLOSSES and model != word and len(words) > 1)
            if not candidates:
                options = [(model, "הצעת המודל")]
                preferred = 0
            elif model_key in candidates or allow_model_only:
                _, meanings = candidates.pop(model_key, (model, ("",)))
                options = expand_readings([(model, meanings), *candidates.values()])
                preferred = 0
            elif len(words) == 1 and model != word:
                # Without context, neither source is trusted over the other.
                options = expand_readings([(model, ("הצעת המודל",)), *candidates.values()])
                preferred = -1
            else:
                options = expand_readings(candidates.values())
                preferred = 0 if len(candidates) == 1 else -1
            if len(words) == 1 and len(options) > 1:
                preferred = -1
        result.append({
            "preferred": preferred,
            "readings": [{"text": form, "meaning": meaning} for form, meaning in options],
        })
    previous_end = -1
    for index, (left, right) in enumerate(zip(spans, spans[1:])):
        if index == previous_end:
            continue
        entry = COMPOUNDS.get((left.group(), right.group()))
        if entry and COMPOUND_GAP.fullmatch(text[left.end():right.start()]):
            phrase, meaning = entry
            result[index]["compound"] = {"parts": phrase.split(), "meaning": meaning}
            previous_end = index + 1
    return result


def main():
    try:
        text = json.loads(sys.stdin.buffer.read(16000))["text"]
        if not isinstance(text, str) or not 0 < len(text) <= 1500:
            raise ValueError("Enter up to 1,500 characters of Hebrew text.")
        reply = {"words": display_readings(text)}
    except ValueError as error:
        reply = {"error": str(error)}
    sys.stdout.buffer.write(json.dumps(reply, ensure_ascii=False).encode("utf-8"))


if __name__ == "__main__":
    main()
