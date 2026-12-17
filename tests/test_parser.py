import pathlib
import unittest

from kastelli_menu.parser import Item, Section, parse_day, parse_week, week_is_published

FIXTURES = pathlib.Path(__file__).parent / "fixtures"


def fixture(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


class ParseWeekTest(unittest.TestCase):
    def setUp(self):
        self.week = parse_week(fixture("week34_full.html"))

    def test_returns_every_school_day(self):
        self.assertEqual(
            sorted(self.week),
            [
                "2026-08-17",
                "2026-08-18",
                "2026-08-19",
                "2026-08-20",
                "2026-08-21",
            ],
        )

    def test_sections_and_items_of_a_day(self):
        self.assertEqual(
            self.week["2026-08-20"],
            [
                Section("Lounas", [Item("Lohipastavuoka")]),
                Section("Kasvislounas", [Item("Juustoinen pastavuoka")]),
                Section("Lisäkkeet", [Item("Jäävuori-kurkku-hernesalaatti, punajuuri")]),
            ],
        )

    def test_decodes_html_entities(self):
        names = [section.name for section in self.week["2026-08-19"]]
        self.assertIn("Lisäkkeet", names)
        self.assertIn("Jälkiruoka", names)

    def test_normalizes_kasvisruoka_to_kasvislounas(self):
        # Mon uses "Kasvisruoka" in the source, Wed uses "Kasvislounas".
        for date in ("2026-08-17", "2026-08-19"):
            names = [section.name for section in self.week[date]]
            self.assertIn("Kasvislounas", names)
            self.assertNotIn("Kasvisruoka", names)

    def test_keeps_source_order_of_sections(self):
        self.assertEqual(
            [section.name for section in self.week["2026-08-19"]],
            ["Lounas", "Kasvislounas", "Lisäkkeet", "Jälkiruoka"],
        )

    def test_ignores_markup_outside_the_week_menu(self):
        # The nutrition popup after the menu contains an <h3> reading
        # "Ravintoarvot / 100 g"; it must not attach to the last day.
        friday = [section.name for section in self.week["2026-08-21"]]
        self.assertEqual(friday, ["Lounas", "Lisäkkeet"])

    def test_empty_week_yields_no_days(self):
        self.assertEqual(parse_week(fixture("week35_empty.html")), {})

    def test_unrelated_html_yields_no_days(self):
        self.assertEqual(parse_week("<html><body>hello</body></html>"), {})


if __name__ == "__main__":
    unittest.main()


class ContainerAttributesTest(unittest.TestCase):
    """ISS added `data-contact-print` to the container in December 2026."""

    def test_extra_attributes_on_menu_container(self):
        page = fixture("week34_full.html").replace(
            'id="week-menu">', 'id="week-menu" data-contact-print="yes">', 1
        )
        self.assertEqual(len(parse_week(page)), 5)

    def test_not_found_notice_seen_with_extra_attributes(self):
        page = fixture("week35_empty.html").replace(
            'id="week-menu">', 'id="week-menu" data-contact-print="yes">', 1
        )
        self.assertFalse(week_is_published(page))


class NumberedContainerIdTest(unittest.TestCase):
    """ISS suffixed the container id with the restaurant number in December 2026."""

    def test_full_week(self):
        week = parse_week(fixture("week51_full.html"))
        self.assertEqual(
            sorted(week),
            [
                "2026-12-14",
                "2026-12-15",
                "2026-12-16",
                "2026-12-17",
                "2026-12-18",
            ],
        )
        self.assertEqual(
            week["2026-12-18"],
            [
                Section("Lounas", [Item("Kalanugetit, perunasose, sweet chilimajoneesi", ("L", "G"))]),
                Section("Kasvislounas", [Item("Kasvis-jalapenonugetit", ("M", "G"))]),
                Section("Lisäkkeet", [Item("Tuore salaatti")]),
            ],
        )

    def test_not_found_notice(self):
        page = fixture("week52_empty.html")
        self.assertEqual(parse_week(page), {})
        self.assertFalse(week_is_published(page))


class DietTest(unittest.TestCase):
    HEADER = '<div class="name_price_container"> <h3>Lounas</h3></div>'

    @staticmethod
    def dish(name, *codes):
        return f'<span class="menu_item_name">{name}</span>' + "".join(
            f'<div class="diet diet_{code}" title="x"></div>' for code in codes
        )

    def test_diets_attach_to_their_own_dish(self):
        page = self.HEADER + self.dish("Keitto", "L", "G") + self.dish("Leipä") + self.dish("Puuro", "V")
        self.assertEqual(
            parse_day(page),
            [Section("Lounas", [Item("Keitto", ("L", "G")), Item("Leipä"), Item("Puuro", ("V",))])],
        )

    def test_diets_of_a_nameless_dish_never_mark_the_previous_one(self):
        page = self.HEADER + self.dish("Leipä") + self.dish("", "G")
        self.assertEqual(parse_day(page), [Section("Lounas", [Item("Leipä")])])

    def test_side_dishes_are_unmarked(self):
        week = parse_week(fixture("week51_full.html"))
        sides = [s for day in week.values() for s in day if s.name == "Lisäkkeet"]
        self.assertEqual(len(sides), 5)
        self.assertTrue(all(item.diets == () for s in sides for item in s.items))
