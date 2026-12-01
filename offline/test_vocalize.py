import unittest
from unittest.mock import patch

from app import for_browser
from biblical_forms import FORMS as BIBLICAL_FORMS
from compounds import COMPOUNDS
from vocabulary import ADDRESS_PAIRS, GLOSSES
from vocalize import (MEANINGS, REVIEWED_READINGS, display_readings, form_key, plain,
                      readings, restore_lexical_dagesh)
from names import NAMES
from grammar import ABBREVIATIONS


class VocalizeTests(unittest.TestCase):
    def test_reviewed_definitions_omit_usage_examples(self):
        definitions = list(NAMES.values())
        definitions.extend(meaning for _, meaning in COMPOUNDS.values())
        definitions.extend(meaning for _, _, meaning, _ in ADDRESS_PAIRS)
        for source in (MEANINGS, GLOSSES, REVIEWED_READINGS):
            for forms in source.values():
                for labels in forms.values():
                    definitions.extend((labels,) if isinstance(labels, str) else labels)
        for definition in definitions:
            with self.subTest(definition=definition):
                self.assertNotRegex(plain(definition), r"\b(?:למשל|לדוגמה|לדוגמא|כגון)\b|, כמו ")

    def test_shelo_distinguishes_meanings_and_types_in_both_interfaces(self):
        samples = (
            ("שֶׁלּוֹ", "שייך לו", "מ״י"),
            ("שָׁלֵו", "רגוע", "ש״ת"),
            ("שָׁלֵו", "שם משפחה", "ש״פ"),
            ("שְׂלָו", "עוף", "ש״ע"),
            ("שָׁלוּ", "מים", "פ׳"),
            ("שְׁלוּ", "הוראה", "פ׳"),
        )
        isolated, = for_browser("״שלו?״")
        self.assertEqual(isolated["selected"], -1)
        for rows in (isolated["choices"], display_readings("הספר שלו")[1]["readings"]):
            self.assertTrue(all(row["pos"] and plain(row["text"]) == "שלו" for row in rows))
            for form, clue, pos in samples:
                with self.subTest(form=form, clue=clue):
                    self.assertTrue(any(form_key(row["text"]) == form_key(form) and
                                        clue in row["meaning"] and row["pos"] == pos for row in rows))

    def test_quail_spellings_keep_the_typed_letters_in_words_and_phrases(self):
        for word, expected in (("שליו", "שְׂלָיו"), ("שלוים", "שַׂלְוִים"), ("שלווים", "שַׂלְוִוים")):
            with self.subTest(word=word):
                row, = for_browser(word)
                self.assertTrue(all(plain(choice["text"]) == word for choice in row["choices"]))
                self.assertIn((form_key(expected), "ש״ע"),
                              {(form_key(choice["text"]), choice["pos"]) for choice in row["choices"]})
        for spelling, bird in (("שלו", "שְׂלָו"), ("שליו", "שְׂלָיו")):
            first, _ = for_browser("ביצי " + spelling)
            self.assertEqual(first["compound"]["parts"], ["בֵּיצֵי", bird])

    def test_bird_homographs_keep_distinct_senses_with_their_own_types(self):
        for spelling, form, clues in (
            ("קורא", "קוֹרֵא", (("חוגלה", "ש״ע"), ("טקסט", "פ׳"))),
            ("דרור", "דְּרוֹר", (("ציפור", "ש״ע"), ("חופש", "ש״ע"), ("שם פרטי", "ש״פ"))),
            ("עורב", "עוֹרֵב", (("עוף", "ש״ע"), ("חוב", "פ׳"))),
        ):
            rows = display_readings(spelling)[0]["readings"]
            for clue, pos in clues:
                with self.subTest(spelling=spelling, clue=clue):
                    self.assertTrue(any(form_key(row["text"]) == form_key(form) and
                                        clue in row["meaning"] and row["pos"] == pos for row in rows))

    def test_source_labels_use_pos_and_only_an_unambiguous_lemma_gloss(self):
        from vocalize import lexical_label, option_type
        self.assertEqual(option_type("רְפָאִים", "צורה מקראית"), "ש״ע")
        self.assertEqual(set(option_type("אֱמוּנִים", "צורה מקראית").split("/")), {"ש״ע", "ש״ת"})
        self.assertEqual(lexical_label("תִּקֵּן", "תִּקּוּן", "V.MSDR"), ("N", "שם הפעולה של תִּקֵּן"))
        self.assertIn("התבטא בדיבור", lexical_label("דִּבֵּר", "מְדַבְּרִים", "V;PL;PRS;MASC")[1])
        self.assertEqual(lexical_label("מָשַׁל", "מָשְׁלוּ", "V;3;PL;PST"), ("V", "נטייה של מָשַׁל"))

    def test_shelcha_offers_both_addressees_and_the_bird_in_the_chooser(self):
        word, = for_browser("“שלך?”")
        self.assertEqual(word["selected"], -1)
        self.assertEqual(word["original"], "שלך")
        self.assertEqual(
            [(form_key(row["text"]), row["meaning"], row["pos"]) for row in word["choices"]],
            [(form_key("שֶׁלְּךָ"), "שייכות בפנייה לזכר", "מ״י"),
             (form_key("שֶׁלָּךְ"), "שייכות בפנייה לנקבה", "מ״י"),
             (form_key("שָׁלָךְ"), "עוף דורס הצולל למים כדי לצוד דגים", "ש״ע")])

    def test_address_pairs_survive_model_ranking_and_preserve_spelling(self):
        for masculine, feminine, gloss, code in ADDRESS_PAIRS:
            spelling = plain(masculine)
            with self.subTest(spelling=spelling, gloss=gloss):
                self.assertEqual(plain(feminine), spelling)
                self.assertNotEqual(form_key(masculine), form_key(feminine))
                word, = display_readings(spelling)
                self.assertEqual(word["preferred"], -1)
                rows = word["readings"]
                self.assertTrue(all(plain(row["text"]) == spelling for row in rows))
                for form, gender in ((masculine, "לזכר"), (feminine, "לנקבה")):
                    self.assertEqual(sum(
                        form_key(row["text"]) == form_key(form) and
                        row["meaning"] == f"{gloss} בפנייה {gender}" and row["pos"] == ABBREVIATIONS[code]
                        for row in rows), 1)

    def test_address_pairs_keep_other_senses_and_existing_marks(self):
        word, = display_readings("לך")
        self.assertIn((form_key("לֵךְ"), "פ׳"),
                      {(form_key(row["text"]), row["pos"]) for row in word["readings"]})
        word = readings("הספר שֶׁלָּךְ")[1]
        self.assertEqual(word["readings"], [{"text": "שֶׁלָּךְ", "meaning": ""}])
        for form in ("שֶׁלְּךָ", "שֶׁלָּךְ"):
            with self.subTest(form=form), patch("vocalize.predict", return_value="זֶה " + form):
                word = readings("זה שלך")[1]
                self.assertEqual(form_key(word["readings"][word["preferred"]]["text"]), form_key(form))
                self.assertEqual(len(word["readings"]), 3)

    def test_full_spelling_past_tense_keeps_the_typed_yod_in_both_genders(self):
        for spelling, masculine, feminine in (
            ("דיברת", "דִּיבַּרְתָּ", "דִּיבַּרְתְּ"),
            ("חיכית", "חִיכִּיתָ", "חִיכִּית"),
        ):
            with self.subTest(spelling=spelling):
                word, = for_browser(spelling)
                self.assertEqual(word["selected"], -1)
                verbs = {form_key(row["text"]) for row in word["choices"] if row["pos"] == "פ׳"}
                self.assertLessEqual({form_key(masculine), form_key(feminine)}, verbs)

    def test_grammar_distinguishes_meanings_with_identical_pointing(self):
        options = display_readings("שומר")[0]["readings"]
        self.assertEqual([item["pos"] for item in options], ["ש״ע", "פ׳", "ש״ע", "ש״פ"])
        sara = display_readings("שרה")[0]["readings"]
        self.assertIn(("שָׂרָה", "ש״פ"), {(row["text"], row["pos"]) for row in sara})
        self.assertIn(("שָׁרָה", "פ׳"), {(row["text"], row["pos"]) for row in sara})

    def test_all_reviewed_names_have_a_named_reading_and_keep_original_spelling(self):
        for form, meaning in NAMES.items():
            with self.subTest(form=form):
                rows = display_readings(plain(form))[0]["readings"]
                self.assertIn((form_key(form), meaning, ABBREVIATIONS["PROPN"]),
                              {(form_key(row["text"]), row["meaning"], row["pos"]) for row in rows})
                self.assertTrue(all(plain(row["text"]) == plain(form) for row in rows))

    def test_name_additions_keep_common_word_meanings(self):
        rows = display_readings("דוד")[0]["readings"]
        self.assertTrue(any(form_key(row["text"]) == form_key("דָּוִד") and row["pos"] == "ש״פ" for row in rows))
        self.assertTrue(any(form_key(row["text"]) == form_key("דּוֹד") and row["pos"] == "ש״ע" for row in rows))
        rows = display_readings("יונה")[0]["readings"]
        self.assertEqual({row["pos"] for row in rows}, {"ש״ע", "ש״פ"})

    def test_grammar_for_model_only_reading_is_blank_when_unknown(self):
        from vocalize import option_type
        self.assertEqual(option_type("סמפלון", "הצעת המודל"), "")

    def test_audit_restores_construct_nouns_and_ordinal_choices(self):
        for spelling, expected in (("חבר", "חֲבֵר"), ("שולחן", "שׁוּלְחַן"),
                                   ("חדש", "חֹדֶשׁ"), ("מועד", "מוּעָד"),
                                   ("שני", "שְׁנֵי"), ("שני", "שֵׁנִי")):
            with self.subTest(spelling=spelling, expected=expected):
                rows = display_readings(spelling)[0]["readings"]
                self.assertTrue(any(form_key(row["text"]) == form_key(expected) and
                                    row["pos"] != ABBREVIATIONS["UNKNOWN"] for row in rows))

    @patch("vocalize.model_session", side_effect=AssertionError("Model should not load"))
    @patch("vocalize.predict", side_effect=AssertionError("Prediction should not run"))
    def test_shomer_offers_all_three_readings_without_loading_the_model(self, _predict, _session):
        result = readings("שומר")[0]
        self.assertEqual(result["preferred"], -1)
        self.assertEqual({form_key(option["text"]) for option in result["readings"]},
                         {form_key(form) for form in ("שׁוֹמֵר", "שׁוּמָר", "שׁוּמֵר")})
        self.assertTrue(all(option["meaning"] for option in result["readings"]))

    def test_shomer_keeps_all_readings_in_sentence_context(self):
        for text, index in (("השומר שומר על השער", 1), ("קניתי שומר בשוק", 1),
                            ("למדתי על שומר העתיקה", 2)):
            with self.subTest(text=text):
                result = readings(text)[index]
                self.assertLessEqual({form_key(form) for form in ("שׁוֹמֵר", "שׁוּמָר", "שׁוּמֵר")},
                                     {form_key(option["text"]) for option in result["readings"]})

    def test_words_without_lexicon_entries_offer_only_the_model_reading(self):
        for word, expected in zip(readings("הילד החמוד"), ("הַיֶּלֶד", "הַחָמוּד"), strict=True):
            self.assertEqual(word["preferred"], 0)
            self.assertEqual(len(word["readings"]), 1)
            self.assertEqual(form_key(word["readings"][0]["text"]), form_key(expected))
            self.assertEqual(word["readings"][0]["meaning"], "הצעת המודל")

    def test_all_compounds_keep_spelling_and_appear_in_sentences(self):
        for spelling, (pointed, meaning) in COMPOUNDS.items():
            with self.subTest(spelling=spelling):
                self.assertEqual(tuple(plain(pointed).split()), spelling)
                result = readings("במשפט נכתב " + " ".join(spelling) + " במפורש.")
                self.assertEqual(result[2]["compound"], {"parts": pointed.split(), "meaning": meaning})
                self.assertNotIn("compound", result[3])

    def test_compounds_keep_individual_readings_and_pass_through_to_browser(self):
        house, school = for_browser("בית־ספר")
        self.assertEqual(house["compound"]["parts"], ["בֵּית", "סֵפֶר"])
        self.assertIn(form_key("בַּיִת"), {form_key(option["text"]) for option in house["choices"]})
        self.assertIn(form_key("סַפָּר"), {form_key(option["text"]) for option in school["choices"]})
        self.assertEqual(for_browser("זה בית ספרי")[1]["compound"]["parts"], ["בֵּית", "סִפְרִי"])
        self.assertEqual(for_browser("קניתי מוסר ים")[1]["compound"]["parts"], ["מוּסַר", "יָם"])

    def test_compounds_do_not_cross_punctuation_or_repoint_existing_marks(self):
        for text in ("בית, ספר", "בית\nספר", "בַּיִת ספר", "בֵּית סֵפֶר"):
            with self.subTest(text=text):
                self.assertNotIn("compound", for_browser(text)[0])

    def test_full_spelling_of_isha_keeps_both_readings_in_isolation(self):
        word = readings("אישה")[0]
        self.assertEqual(word["preferred"], -1)
        self.assertEqual({form_key(option["text"]) for option in word["readings"]},
                         {form_key("אִישָּׁה"), form_key("אִישָׁהּ")})
        self.assertEqual(len(word["readings"]), 3)

    def test_added_vocabulary_preserves_the_spelling(self):
        for entries in (GLOSSES, BIBLICAL_FORMS, MEANINGS, REVIEWED_READINGS):
            for spelling, forms in entries.items():
                for form in forms:
                    self.assertEqual(plain(form), spelling)

    def test_audit_homographs_offer_the_missing_forms_and_glosses(self):
        for spelling, forms in (
            ("מספר", {"מִסְפָּר", "מְסַפֵּר"}),
            ("עצב", {"עֶצֶב", "עָצָב", "עִצֵּב"}),
            ("שר", {"שַׂר", "שָׁר"}),
            ("באר", {"בְּאֵר", "בֵּאֵר"}),
        ):
            with self.subTest(spelling=spelling):
                result = readings(spelling)[0]
                glosses = {form_key(option["text"]) for option in result["readings"] if option["meaning"]}
                self.assertLessEqual({form_key(form) for form in forms}, glosses)
                self.assertEqual(result["preferred"], -1)

    def test_audit_rare_word_and_same_pointing_with_distinct_glosses(self):
        dvir = readings("דביר")[0]
        self.assertEqual(dvir["readings"][dvir["preferred"]]["text"], "דְּבִיר")
        etzba = readings("אצבע")[0]
        self.assertEqual(etzba["preferred"], -1)
        self.assertEqual({option["text"] for option in etzba["readings"]}, {"אֶצְבַּע"})
        self.assertEqual(len({option["meaning"] for option in etzba["readings"]}), 2)

    def test_audit_number_and_storyteller_use_context(self):
        for text, expected in (("זה מספר גדול", "מִסְפָּר"), ("הוא מספר סיפור", "מְסַפֵּר")):
            with self.subTest(text=text):
                word = readings(text)[1]
                self.assertGreaterEqual(word["preferred"], 0)
                self.assertEqual(form_key(word["readings"][word["preferred"]]["text"]), form_key(expected))
                self.assertEqual(len({form_key(option["text"]) for option in word["readings"]}), 3)

    def test_biblical_fallback_offers_an_attested_reading(self):
        word = readings("רפאים")[0]
        self.assertIn({"text": "רְפָאִים", "meaning": "צורה מקראית"}, word["readings"])

    def test_isha_achat_suggests_woman_and_keeps_other_readings(self):
        word = readings("אישה אחת")[0]
        self.assertEqual(form_key(word["readings"][word["preferred"]]["text"]),
                         form_key("אִישָּׁה"))
        self.assertEqual(len(word["readings"]), 3)
    def test_homographs_keep_separate_meanings_in_the_chooser(self):
        word = readings("קורה")[0]
        self.assertEqual(word["preferred"], -1)
        beam_form = [option["meaning"] for option in word["readings"]
                     if form_key(option["text"]) == form_key("קוֹרָה")]
        self.assertIn("קורת עץ או רכיב נושא במבנה", beam_form)
        self.assertIn("מתרחשת", beam_form)
        self.assertIn({"text": "קוֹרָהּ", "meaning": "הקור שלה"}, word["readings"])
        contextual = readings("מה קורה?")[-1]
        self.assertGreaterEqual(contextual["preferred"], 0)
        self.assertEqual(form_key(contextual["readings"][contextual["preferred"]]["text"]),
                         form_key("קוֹרֶה"))

    def test_superlative_suggests_agreement_and_keeps_alternatives(self):
        words = readings("את הכי יפה")
        picked = [form_key(word["readings"][word["preferred"]]["text"]) for word in words]
        self.assertEqual(picked, [form_key(item) for item in ("אַתְּ", "הֲכִי", "יָפָה")])
        self.assertEqual({form_key(item["text"]) for item in words[0]["readings"]},
                         {form_key(item) for item in ("אַתְּ", "אֶת", "אֵת")})
        self.assertEqual({form_key(item["text"]) for item in words[2]["readings"]},
                         {form_key(item) for item in ("יָפָה", "יָפֶה")})

    def test_clause_rule_leaves_medial_direct_object_marker(self):
        word = readings("אני אוהב את הכי יפה")[2]
        self.assertEqual(form_key(word["readings"][word["preferred"]]["text"]), form_key("אֶת"))

    def test_sentence_boundary_preserves_the_text_without_a_period(self):
        words = for_browser("היא שרה שיר")
        self.assertEqual([word["original"] for word in words], ["היא", "שרה", "שיר"])
        self.assertEqual(form_key(words[-1]["choices"][words[-1]["selected"]]["text"]), form_key("שִׁיר"))

    def test_et_offers_three_distinct_readings(self):
        result = readings("את")[0]
        self.assertEqual(result["preferred"], -1)
        self.assertEqual({form_key(item["text"]) for item in result["readings"]},
                         {form_key(word) for word in ("אֶת", "אֵת", "אַתְּ")})
        self.assertEqual({item["meaning"] for item in result["readings"] if item["text"] == "אֵת"},
                         {"כלי חפירה", "מילית לפני מושא ישיר במקרא"})

    def test_et_uses_context_for_a_direct_object_or_feminine_pronoun(self):
        for text, index, expected in (("ראיתי את הכלב.", 1, "אֶת"),
                                      ("את יודעת את התשובה.", 0, "אַתְּ")):
            with self.subTest(text=text):
                word = readings(text)[index]
                self.assertGreaterEqual(word["preferred"], 0)
                self.assertEqual(form_key(word["readings"][word["preferred"]]["text"]), form_key(expected))

    def test_single_word_offers_readings_without_a_default(self):
        result = readings("ספר")[0]
        forms = {form_key(choice["text"]) for choice in result["readings"]}
        self.assertTrue({form_key(word) for word in ("סֵפֶר", "סַפָּר", "סָפַר")} <= forms)
        self.assertEqual(result["preferred"], -1)
        labels = {form_key(choice["text"]): choice["meaning"] for choice in result["readings"]}
        self.assertEqual(labels[form_key("סַפֵּר")], "ציווי של סִפֵּר")

    def test_recovers_known_dagesh_after_shva(self):
        dotted = "נִכְתַּב"
        dictionary = {form_key(dotted): (dotted, "פועל")}
        self.assertEqual(restore_lexical_dagesh("נִכְתַב", dictionary), dotted)
        self.assertEqual(restore_lexical_dagesh("נִכְתֹב", dictionary), "נִכְתֹב")

    def test_preserves_lexicon_form_without_dagesh(self):
        form = "מַלְכֵי"
        dictionary = {form_key(form): (form, "נטייה של מֶלֶךְ")}
        self.assertEqual(restore_lexical_dagesh(form, dictionary), form)
        self.assertEqual(restore_lexical_dagesh(form, {}), form)

    def test_isolated_dictionary_words_use_attested_readings(self):
        for source, expected in (("שלום", "שָׁלוֹם"), ("מכתב", "מִכְתָּב")):
            result = readings(source)[0]
            self.assertEqual(result["preferred"], 0)
            self.assertEqual([form_key(item["text"]) for item in result["readings"]], [form_key(expected)])

    def test_real_model_uses_sentence_context(self):
        book = readings("קראתי ספר אתמול.")[1]
        put = readings("הוא שם את הספר על השולחן.")[1]
        there = readings("יש שם בית גדול.")[1]
        self.assertEqual(form_key(book["readings"][book["preferred"]]["text"]), form_key("סֵפֶר"))
        self.assertEqual(form_key(put["readings"][put["preferred"]]["text"]), form_key("שָׂם"))
        self.assertEqual(form_key(there["readings"][there["preferred"]]["text"]), form_key("שָׁם"))

    def test_yesterday_has_no_final_sheva_with_or_without_punctuation(self):
        for text in ("אתמול", "קראתי ספר אתמול", "קראתי ספר אתמול."):
            with self.subTest(text=text):
                word = readings(text)[-1]
                self.assertEqual(word["preferred"], 0)
                self.assertEqual([form["text"] for form in word["readings"]], ["אֶתְמוֹל"])

    def test_five_offers_the_number_and_never_the_invalid_model_form(self):
        for text, expected in (("חמש", "חָמֵשׁ"), ("חמש דקות", "חָמֵשׁ"),
                               ("חמש הדקות", "חֲמֵשׁ")):
            with self.subTest(text=text):
                word = readings(text)[0]
                forms = [form_key(form["text"]) for form in word["readings"]]
                self.assertEqual(forms[0], form_key(expected))
                self.assertNotIn(form_key("חֲמֵשָׁ"), forms)
                self.assertEqual(word["preferred"], -1 if text == "חמש" else 0)

    def test_masculine_numbers_keep_final_he_unmarked(self):
        for text, expected in (
            ("שלושה", "שְׁלוֹשָׁה"), ("שלשה", "שְׁלֹשָׁה"),
            ("ארבעה", "אַרְבָּעָה"), ("חמישה", "חֲמִישָּׁה"), ("חמשה", "חֲמִשָּׁה"),
        ):
            for source in (text, text + " ילדים"):
                with self.subTest(source=source):
                    word = readings(source)[0]
                    self.assertEqual([form["text"] for form in word["readings"]], [expected])

    def test_browser_utf16_offsets_and_spacing(self):
        source = "📚 קראתי  ספר!\nABC 42"
        words = for_browser(source)
        self.assertEqual([word["start"] for word in words], [3, 10])
        self.assertEqual([word["original"] for word in words], ["קראתי", "ספר"])

    @patch("app.readings")
    def test_browser_removes_marks_from_an_already_pointed_selection(self, model):
        words = for_browser("📚 סֵפֶר, שָׁלוֹם!")
        self.assertEqual([word["start"] for word in words], [3, 10])
        self.assertEqual([word["choices"][0]["text"] for word in words], ["ספר", "שלום"])
        model.assert_not_called()

    def test_browser_keeps_existing_marks_in_mixed_text(self):
        first, second = for_browser("סֵפֶר שלום")
        self.assertEqual(first["choices"][0]["text"], "סֵפֶר")
        suggested = second["choices"][second["selected"]]["text"]
        self.assertEqual(plain(suggested), "שלום")
        self.assertNotEqual(suggested, "שלום")

    def test_mixed_input_and_already_pointed_word(self):
        words = readings("שלום, שָׁלוֹם. ABC 42")
        self.assertTrue(all(plain(item["text"]) == "שלום" for word in words for item in word["readings"]))
        self.assertEqual(words[1]["readings"], [{"text": "שָׁלוֹם", "meaning": ""}])

    @patch("vocalize.predict", return_value="אבג")
    def test_rejects_a_model_result_that_changes_letters(self, _predict):
        with self.assertRaisesRegex(ValueError, "align"):
            readings("שלום עולם")

    def test_reviewed_homographs_keep_common_and_rarer_readings(self):
        for word, common, rare in (("שלו", "שֶׁלּוֹ", "שָׁלֵו"), ("אותה", "אוֹתָהּ", "אִוְּתָה"),
                                   ("גדול", "גָּדוֹל", "גִּדּוּל"), ("למשל", "לְמָשָׁל", "לִמְשֹׁל")):
            with self.subTest(word=word):
                result = readings(word)[0]
                forms = [form_key(option["text"]) for option in result["readings"]]
                self.assertEqual(forms[0], form_key(common))
                self.assertIn(form_key(rare), forms)
                self.assertEqual(result["preferred"], -1)

    def test_unreviewed_word_still_offers_the_model_beside_dictionary_readings(self):
        result, = display_readings("החלק")
        self.assertEqual(result["preferred"], -1)
        self.assertEqual(form_key(result["readings"][0]["text"]), form_key("הַחֵלֶק"))
        self.assertEqual(result["readings"][0]["meaning"], "הצעת המודל")
        self.assertIn(form_key("הַחְלֵק"), {form_key(row["text"]) for row in result["readings"]})

    def test_single_word_model_reading_has_no_boundary_marks(self):
        for word, expected in (("מחשב", "מַחְשֵׁב"), ("ילד", "יֶלֶד")):
            with self.subTest(word=word):
                forms = [form_key(option["text"]) for option in readings(word)[0]["readings"]]
                self.assertIn(form_key(expected), forms)

    def test_unpointed_lexicon_rows_are_not_offered(self):
        for word in ("ריקוד", "חוק"):
            with self.subTest(word=word):
                result = readings(word)[0]
                self.assertTrue(all(option["text"] != word for option in result["readings"]))
                self.assertEqual(result["preferred"], 0)


if __name__ == "__main__":
    unittest.main()
