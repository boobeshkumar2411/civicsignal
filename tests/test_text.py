"""Every website text exists in every language with the same placeholders. Run with: python -m unittest"""
import string
import unittest

from civicsignal import i18n
from civicsignal.domain import DEPARTMENTS, ISSUES, LANGUAGES, STATUS_LABELS, URGENCY_HOURS
from ui.text import CODES, MONTHS, TEXT


def placeholders(text):
    return {field for _, field, _, _ in string.Formatter().parse(text) if field}


class TextTests(unittest.TestCase):
    def test_every_text_has_six_languages_with_the_same_placeholders(self):
        self.assertEqual(CODES, list(LANGUAGES))
        for key, entries in TEXT.items():
            self.assertEqual(len(entries), len(CODES), key)
            for code, entry in zip(CODES, entries):
                self.assertTrue(entry.strip(), f"{key} is empty in {code}")
                self.assertEqual(placeholders(entry), placeholders(entries[0]), f"{key} in {code}")

    def test_every_domain_term_is_translated(self):
        for table, keys in ((i18n.ISSUE_NAMES, ISSUES), (i18n.ISSUE_HINTS, ISSUES), (i18n.STATUS_NAMES, STATUS_LABELS),
                            (i18n.DEPARTMENT_NAMES, DEPARTMENTS), (i18n.URGENCY_NAMES, URGENCY_HOURS)):
            for key in keys:
                self.assertEqual(set(table[key]), set(LANGUAGES), key)

    def test_twelve_months_in_every_language(self):
        for code in CODES:
            self.assertEqual(len(MONTHS[code].split()), 12, code)


if __name__ == "__main__":
    unittest.main()
