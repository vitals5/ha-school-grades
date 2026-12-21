import sys
import unittest
import json
import importlib.util
from datetime import date, datetime
from pathlib import Path

project_root = Path(__file__).parent.parent

const_spec = importlib.util.spec_from_file_location(
    "custom_components.school_grades.const",
    project_root / "custom_components" / "school_grades" / "const.py",
)
const_mod = importlib.util.module_from_spec(const_spec)
sys.modules["custom_components.school_grades.const"] = const_mod
const_spec.loader.exec_module(const_mod)

portal_spec = importlib.util.spec_from_file_location(
    "custom_components.school_grades.portal",
    project_root / "custom_components" / "school_grades" / "portal.py",
)
portal_mod = importlib.util.module_from_spec(portal_spec)
sys.modules["custom_components.school_grades.portal"] = portal_mod
portal_spec.loader.exec_module(portal_mod)

storage_spec = importlib.util.spec_from_file_location(
    "custom_components.school_grades.storage",
    project_root / "custom_components" / "school_grades" / "storage.py",
)
storage_mod = importlib.util.module_from_spec(storage_spec)
sys.modules["custom_components.school_grades.storage"] = storage_mod
storage_spec.loader.exec_module(storage_mod)

SchoolGradesData = storage_mod.SchoolGradesData


class TestSchoolGradesLogic(unittest.TestCase):
    """Test suite for SchoolGradesData weighted calculations and operations."""

    def test_weighted_average_calculation(self):
        data = SchoolGradesData("Max")
        self.assertIsNone(data.calculate_subject_average("Mathematik"))

        data.add_grade(subject="Mathematik", grade=2.0, weight=1.0, name="Ex 1")
        self.assertEqual(data.calculate_subject_average("Mathematik"), 2.0)

        data.add_grade(subject="Mathematik", grade=3.0, weight=2.0, name="Schulaufgabe 1")
        self.assertEqual(data.calculate_subject_average("Mathematik"), 2.67)

        data.add_grade(subject="Mathematik", grade=1.0, weight=3.0, name="Großer Leistungstest")
        self.assertEqual(data.calculate_subject_average("Mathematik"), 1.83)

        data.add_grade(subject="Mathematik", grade=4.0, weight=4.0, name="Jahresschulaufgabe")
        self.assertEqual(data.calculate_subject_average("Mathematik"), 2.7)

    def test_multi_subject_and_total_average(self):
        data = SchoolGradesData("Emma")
        data.add_grade("Mathematik", 2.0, 1.0)
        data.add_grade("Deutsch", 1.0, 1.0)
        data.add_grade("Deutsch", 3.0, 1.0)
        data.add_grade("Englisch", 3.0, 2.0)
        data.add_grade("Englisch", 1.0, 1.0)

        self.assertEqual(data.calculate_subject_average("Mathematik"), 2.0)
        self.assertEqual(data.calculate_subject_average("Deutsch"), 2.0)
        self.assertEqual(data.calculate_subject_average("Englisch"), 2.33)
        self.assertEqual(data.calculate_total_average(), 2.11)

    def test_grade_removal(self):
        data = SchoolGradesData("Lukas")
        g1 = data.add_grade("Physik", 1.0, 1.0, "Test 1")
        g2 = data.add_grade("Physik", 5.0, 1.0, "Test 2")
        self.assertEqual(data.calculate_subject_average("Physik"), 3.0)

        success = data.remove_grade("Physik", g2["id"])
        self.assertTrue(success)
        self.assertEqual(data.calculate_subject_average("Physik"), 1.0)

    def test_subject_management(self):
        data = SchoolGradesData("Sophie")
        self.assertTrue(data.add_subject("Informatik"))
        self.assertIn("Informatik", data.subjects)
        self.assertFalse(data.add_subject("Informatik"))

        data.update_timetable_cell("slot_1", "tuesday", "Informatik", "R102", "Hr. Weber")
        self.assertEqual(data.timetable["schedule"]["slot_1"]["tuesday"]["subject"], "Informatik")

        data.add_grade("Informatik", 1.0, 1.0)
        self.assertTrue(data.remove_subject("Informatik"))
        self.assertNotIn("Informatik", data.subjects)
        # Verify timetable cell was also purged
        self.assertNotIn("tuesday", data.timetable["schedule"]["slot_1"])

    def test_timetable_cell_update(self):
        data = SchoolGradesData("Richard")
        self.assertIsNotNone(data.timetable)
        initial_version = data.timetable_version
        initial_timetable = data.timetable

        # Add new subject to cell
        data.update_timetable_cell("slot_1", "monday", "Informatik", "R101", "Fr. Müller")
        self.assertEqual(data.timetable["schedule"]["slot_1"]["monday"]["subject"], "Informatik")
        self.assertEqual(data.timetable["schedule"]["slot_1"]["monday"]["room"], "R101")
        self.assertEqual(data.timetable["schedule"]["slot_1"]["monday"]["teacher"], "Fr. Müller")
        # Ensure deep copy / different dict reference
        self.assertIsNot(data.timetable, initial_timetable)
        # Ensure version incremented
        self.assertEqual(data.timetable_version, initial_version + 1)
        # Ensure newly introduced subject is auto-registered
        self.assertIn("Informatik", data.subjects)
        self.assertEqual(data.get_grades("Informatik"), [])

        # Clear cell
        mid_timetable = data.timetable
        data.update_timetable_cell("slot_1", "monday", "", "", "")
        self.assertNotIn("monday", data.timetable["schedule"]["slot_1"])
        self.assertIsNot(data.timetable, mid_timetable)
        self.assertEqual(data.timetable_version, initial_version + 2)

        # Test cross-key variant clearing (schedule has "slot_1", cleared with "1")
        data.update_timetable_cell("1", "wednesday", "Chemie", "R300", "Hr. Nobel")
        self.assertEqual(data.timetable["schedule"]["slot_1"]["wednesday"]["subject"], "Chemie")
        data.update_timetable_cell("1", "wednesday", "", "", "")
        self.assertNotIn("wednesday", data.timetable["schedule"]["slot_1"])

        # Test schedule with key "2", cleared with "slot_2"
        data.timetable["schedule"]["2"] = {"thursday": {"subject": "Biologie", "room": "BIO1", "teacher": "Fr. Darwin"}}
        self.assertIn("thursday", data.timetable["schedule"]["2"])
        data.update_timetable_cell("slot_2", "thursday", "", "", "")
        self.assertNotIn("thursday", data.timetable["schedule"]["2"])

    def test_alternating_timetable_cell(self):
        data = SchoolGradesData("Lukas")
        # Configure alternating cell: Fach A = Chemie, Fach B = Physik
        data.update_timetable_cell(
            slot_id="slot_1",
            day="monday",
            subject="Chemie",
            room="CH1",
            teacher="Hr. Bunsen",
            is_alternating=True,
            alt_subject="Physik",
            alt_room="PH1",
            alt_teacher="Dr. Newton",
            alt_mode="even_odd",
            alt_week="even"  # Fach B (Physik) on even KW, Fach A (Chemie) on odd KW
        )
        cell = data.timetable["schedule"]["slot_1"]["monday"]
        self.assertTrue(cell["is_alternating"])
        self.assertEqual(cell["subject"], "Chemie")
        self.assertEqual(cell["alt_subject"], "Physik")
        self.assertEqual(cell["alt_mode"], "even_odd")
        self.assertEqual(cell["alt_week"], "even")
        self.assertIn("Chemie", data.subjects)
        self.assertIn("Physik", data.subjects)

        # Test resolution for even week vs odd week
        # 2026-10-05 was Monday in KW 41 (odd week)
        date_odd = date(2026, 10, 5)
        # 2026-10-12 is Monday in KW 42 (even week)
        date_even = date(2026, 10, 12)

        resolved_odd = data.get_active_cell_for_date(cell, date_odd)
        self.assertEqual(resolved_odd["subject"], "Chemie")
        self.assertEqual(resolved_odd["room"], "CH1")
        self.assertEqual(resolved_odd["other_subject"], "Physik")

        resolved_even = data.get_active_cell_for_date(cell, date_even)
        self.assertEqual(resolved_even["subject"], "Physik")
        self.assertEqual(resolved_even["room"], "PH1")
        self.assertEqual(resolved_even["other_subject"], "Chemie")

        # Test calendar mode
        cell_cal = dict(cell)
        cell_cal["alt_mode"] = "calendar"
        # Without matching calendar event, defaults to primary subject
        resolved_no_evt = data.get_active_cell_for_date(cell_cal, date_even, calendar_events=[])
        self.assertEqual(resolved_no_evt["subject"], "Chemie")

        # With calendar event for "Physik" on date_even
        cal_events = [{"summary": "Physik Ex", "start": "2026-10-12T08:00:00"}]
        resolved_with_evt = data.get_active_cell_for_date(cell_cal, date_even, calendar_events=cal_events)
        self.assertEqual(resolved_with_evt["subject"], "Physik")
        self.assertEqual(resolved_with_evt["room"], "PH1")
        self.assertEqual(resolved_with_evt["active_trigger"], "calendar")

        # Test calendar_or_kw mode:
        cell_cal_kw = dict(cell)
        cell_cal_kw["alt_mode"] = "calendar_or_kw"
        cell_cal_kw["alt_week"] = "even"
        # On odd week (normally Chemie), but calendar has Physik event -> Physik wins!
        cal_events_odd = [{"summary": "Physik Unterricht", "start": "2026-10-05T08:00:00"}]
        resolved_override = data.get_active_cell_for_date(cell_cal_kw, date_odd, calendar_events=cal_events_odd)
        self.assertEqual(resolved_override["subject"], "Physik")

        # Test YAML import with alternating parameters
        yaml_data = {
            "slots": [{"id": "slot_1", "label": "1. Stunde", "start": "08:00", "end": "08:45"}],
            "schedule": {
                "slot_1": {
                    "tuesday": {
                        "subject": "Kunst",
                        "room": "K1",
                        "teacher": "Fr. Picasso",
                        "is_alternating": True,
                        "alt_subject": "Musik",
                        "alt_room": "M1",
                        "alt_teacher": "Hr. Bach",
                        "alt_mode": "calendar",
                        "alt_week": "odd"
                    }
                }
            }
        }
        self.assertTrue(data.import_timetable_data(yaml_data))
        tues_cell = data.timetable["schedule"]["slot_1"]["tuesday"]
        self.assertTrue(tues_cell["is_alternating"])
        self.assertEqual(tues_cell["subject"], "Kunst")
        self.assertEqual(tues_cell["alt_subject"], "Musik")
        self.assertIn("Kunst", data.subjects)
        self.assertIn("Musik", data.subjects)

    def test_timetable_yaml_import(self):
        data = SchoolGradesData("Richard")
        prev_version = data.timetable_version
        import_data = {
            "slots": [
                {"id": "slot_1", "label": "1. Stunde", "start": "08:00", "end": "08:45"}
            ],
            "schedule": {
                "slot_1": {
                    "monday": {"subject": "Physik", "room": "R200", "teacher": "Dr. Einstein"}
                }
            }
        }
        res = data.import_timetable_data(import_data)
        self.assertTrue(res)
        self.assertEqual(data.timetable["slots"][0]["id"], "slot_1")
        self.assertEqual(data.timetable["schedule"]["slot_1"]["monday"]["subject"], "Physik")
        self.assertEqual(data.timetable_version, prev_version + 1)
        self.assertIn("Physik", data.subjects)
        self.assertEqual(data.get_grades("Physik"), [])

    def test_country_settings(self):
        data = SchoolGradesData("Nicole")
        self.assertEqual(data.country, "DE")
        self.assertTrue(data.set_country("CH"))
        self.assertEqual(data.country, "CH")
        self.assertTrue(data.set_country("US"))
        self.assertEqual(data.country, "US")
        self.assertFalse(data.set_country("INVALID_CODE"))
        self.assertEqual(data.country, "US")

    def test_grade_level_setting(self):
        data = SchoolGradesData("Richard")
        self.assertEqual(data.grade_level, "")
        data.set_grade_level("5a")
        self.assertEqual(data.grade_level, "5a")

    def test_homework_and_preparation_logic(self):
        data = SchoolGradesData("Richard")
        # Homework default
        self.assertFalse(data.homework_done)
        data.set_homework_done(True)
        self.assertTrue(data.homework_done)

        # Timetable setup for Tuesday (e.g. ref date Monday 2026-09-21)
        monday_ref = date(2026, 9, 21)
        day_key, target_date = data.get_next_school_day_date(monday_ref)
        self.assertEqual(day_key, "tuesday")
        self.assertEqual(target_date, date(2026, 9, 22))

        # Weekend test: Friday 2026-09-25 -> Monday 2026-09-28
        fri_ref = date(2026, 9, 25)
        fri_day_key, fri_target_date = data.get_next_school_day_date(fri_ref)
        self.assertEqual(fri_day_key, "monday")
        self.assertEqual(fri_target_date, date(2026, 9, 28))

        # Add timetable schedule for Tuesday: Mathematik and Deutsch
        data.update_timetable_cell("slot_1", "tuesday", "Mathematik")
        data.update_timetable_cell("slot_2", "tuesday", "Deutsch")
        needed = data.get_next_school_day_subjects(monday_ref)
        self.assertEqual(needed, ["Mathematik", "Deutsch"])

        # Initially, preparation is not done
        self.assertFalse(data.preparation_done)

        # Toggle first subject (Mathematik)
        res1 = data.toggle_prepared_subject("Mathematik", ref_date=monday_ref)
        self.assertTrue(res1)
        self.assertTrue(data.prepared_subjects.get("Mathematik"))
        # Only 1 of 2 subjects is prepared -> preparation_done MUST be False
        self.assertFalse(data.preparation_done)

        # Toggle second subject (Deutsch) -> all subjects for Tuesday are prepared!
        res2 = data.toggle_prepared_subject("Deutsch", ref_date=monday_ref)
        self.assertTrue(res2)
        self.assertTrue(data.prepared_subjects.get("Deutsch"))
        # All subjects prepared -> preparation_done MUST automatically become True!
        self.assertTrue(data.preparation_done)

        # Uncheck Deutsch -> preparation_done MUST revert to False!
        res3 = data.toggle_prepared_subject("Deutsch", ref_date=monday_ref)
        self.assertFalse(res3)
        self.assertFalse(data.preparation_done)

        # Programmatic set_preparation_done(True) marks overall done and all subjects prepared
        data.set_preparation_done(True, ref_date=monday_ref)
        self.assertTrue(data.preparation_done)
        self.assertTrue(data.prepared_subjects.get("Mathematik"))
        self.assertTrue(data.prepared_subjects.get("Deutsch"))

        # Programmatic set_preparation_done(False) clears overall done and unmarks subjects
        data.set_preparation_done(False, ref_date=monday_ref)
        self.assertFalse(data.preparation_done)
        self.assertFalse(data.prepared_subjects.get("Mathematik"))
        self.assertFalse(data.prepared_subjects.get("Deutsch"))

        # Daily reset when date advances to Tuesday (ref_date = 2026-09-22 -> prepares for Wednesday)
        data.set_preparation_done(True, ref_date=monday_ref)
        self.assertTrue(data.preparation_done)
        tue_ref = date(2026, 9, 22)
        has_reset = data.check_and_reset_preparation_daily(ref_date=tue_ref)
        self.assertTrue(has_reset)
        self.assertFalse(data.preparation_done)
        self.assertEqual(data.prepared_subjects, {})

    def test_section_visibility_settings(self):
        data = SchoolGradesData("Nicole")
        self.assertEqual(data.section_visibility, {
            "show_prep_card": True,
            "show_calendar_card": True,
            "show_timetable_card": True,
            "show_overview_card": True,
        })
        data.set_section_visibility({"show_prep_card": False, "show_timetable_card": False})
        self.assertEqual(data.section_visibility, {
            "show_prep_card": False,
            "show_calendar_card": True,
            "show_timetable_card": False,
            "show_overview_card": True,
        })

    def test_school_time_status(self):
        """Test SchoolGradesData.get_current_school_status for active lesson, break, free period, etc."""
        from datetime import datetime

        data = SchoolGradesData("Richard")
        data.timetable = {
            "slots": [
                {"id": "slot_1", "type": "lesson", "label": "1. Stunde", "start": "08:00", "end": "08:45"},
                {"id": "slot_2", "type": "lesson", "label": "2. Stunde", "start": "08:45", "end": "09:30"},
                {"id": "break_1", "type": "break", "label": "1. Pause", "start": "09:30", "end": "09:45"},
                {"id": "slot_3", "type": "lesson", "label": "3. Stunde", "start": "09:45", "end": "10:30"},
                {"id": "slot_4", "type": "lesson", "label": "4. Stunde", "start": "10:30", "end": "11:15"},
            ],
            "schedule": {
                "slot_1": {"monday": {"subject": "Mathematik", "room": "R101", "teacher": "Fr. Müller"}},
                "slot_2": {"monday": {"subject": "Deutsch", "room": "R102", "teacher": "Hr. Weber"}},
                "slot_3": {"monday": {"subject": ""}},  # Freistunde
                "slot_4": {"monday": {"subject": "Englisch", "room": "R103", "teacher": "Fr. Bauer"}},
            }
        }

        # 2026-09-21 is a Monday
        # 1. Before school (07:45)
        is_on, attrs = data.get_current_school_status(datetime(2026, 9, 21, 7, 45))
        self.assertFalse(is_on)
        self.assertTrue(attrs["before_school"])
        self.assertEqual(attrs["next_subject"], "Mathematik")
        self.assertEqual(attrs["next_slot_start"], "08:00")
        self.assertEqual(attrs["school_day_start"], "08:00")
        self.assertEqual(attrs["school_day_end"], "11:15")

        # 2. During 1st lesson (08:15)
        is_on, attrs = data.get_current_school_status(datetime(2026, 9, 21, 8, 15))
        self.assertTrue(is_on)
        self.assertEqual(attrs["current_subject"], "Mathematik")
        self.assertEqual(attrs["current_room"], "R101")
        self.assertEqual(attrs["current_teacher"], "Fr. Müller")
        self.assertEqual(attrs["current_slot"], "1. Stunde")
        self.assertEqual(attrs["current_slot_end"], "08:45")
        self.assertEqual(attrs["next_subject"], "Deutsch")

        # 3. During break (09:35) -> must be False
        is_on, attrs = data.get_current_school_status(datetime(2026, 9, 21, 9, 35))
        self.assertFalse(is_on)
        self.assertTrue(attrs["is_break"])
        self.assertEqual(attrs["current_slot"], "1. Pause")
        self.assertEqual(attrs["next_subject"], "Englisch")
        self.assertEqual(attrs["next_slot_start"], "10:30")

        # 4. During free period (10:00) -> must be False
        is_on, attrs = data.get_current_school_status(datetime(2026, 9, 21, 10, 0))
        self.assertFalse(is_on)
        self.assertTrue(attrs["is_free_period"])
        self.assertEqual(attrs["current_slot"], "3. Stunde")
        self.assertEqual(attrs["next_subject"], "Englisch")

        # 5. During 4th lesson (10:50) -> must be True
        is_on, attrs = data.get_current_school_status(datetime(2026, 9, 21, 10, 50))
        self.assertTrue(is_on)
        self.assertEqual(attrs["current_subject"], "Englisch")

        # 6. School finished (11:30) -> must be False
        is_on, attrs = data.get_current_school_status(datetime(2026, 9, 21, 11, 30))
        self.assertFalse(is_on)
        self.assertTrue(attrs["school_finished"])

        # 7. Weekend: Saturday 2026-09-26 -> must be False
        is_on, attrs = data.get_current_school_status(datetime(2026, 9, 26, 10, 0))
        self.assertFalse(is_on)
        self.assertFalse(attrs["is_school_day"])



class TestCalendarServicesLogic(unittest.TestCase):
    """Test suite for calendar event datetime parsing, action discovery, and deletion logic."""

    def test_parse_event_datetime_helper(self):
        """Test _parse_event_datetime with various date and time formats."""
        from datetime import datetime, timedelta

        def _parse_event_datetime(d_str: str, t_str: str) -> tuple[str, str]:
            c_date = d_str.strip()
            if "T" in c_date:
                c_date = c_date.split("T")[0]

            c_time = (t_str or "08:00").strip()
            if "T" in c_time:
                c_time = c_time.split("T")[-1]
            if len(c_time) >= 5 and ":" in c_time:
                c_time = c_time[:5]
            else:
                c_time = "08:00"

            start_dt = datetime.fromisoformat(f"{c_date}T{c_time}:00")
            end_dt = start_dt + timedelta(hours=1)
            return (start_dt.isoformat(), end_dt.isoformat())

        # 1. Standard YYYY-MM-DD + HH:MM
        start_iso, end_iso = _parse_event_datetime("2026-09-25", "10:30")
        self.assertEqual(start_iso, "2026-09-25T10:30:00")
        self.assertEqual(end_iso, "2026-09-25T11:30:00")

        # 2. ISO timestamp date string
        start_iso, end_iso = _parse_event_datetime("2026-09-25T14:00:00", "14:00")
        self.assertEqual(start_iso, "2026-09-25T14:00:00")
        self.assertEqual(end_iso, "2026-09-25T15:00:00")

        # 3. Empty time defaults to 08:00
        start_iso, end_iso = _parse_event_datetime("2026-09-25", "")
        self.assertEqual(start_iso, "2026-09-25T08:00:00")
        self.assertEqual(end_iso, "2026-09-25T09:00:00")

        # 4. Time string with seconds (14:30:00)
        start_iso, end_iso = _parse_event_datetime("2026-09-25", "14:30:00")
        self.assertEqual(start_iso, "2026-09-25T14:30:00")
        self.assertEqual(end_iso, "2026-09-25T15:30:00")

    def test_find_calendar_service_fallback(self):
        """Test fallback lookup for calendar actions (create, update, delete)."""
        class MockServices:
            def has_service(self, domain, service):
                return (domain, service) in [("calendar", "create_event"), ("calendar", "update_event")]

        mock_services = MockServices()

        def _find_calendar_service(action_type: str) -> tuple[str, str]:
            candidates = {
                "create": [("calendar", "create_event"), ("google", "create_event")],
                "update": [("calendar", "update_event"), ("google", "update_event")],
                "delete": [("calendar", "delete_event"), ("google", "delete_event")],
            }
            for domain, svc in candidates.get(action_type, []):
                if mock_services.has_service(domain, svc):
                    return (domain, svc)
            defaults = {
                "create": ("calendar", "create_event"),
                "update": ("calendar", "update_event"),
                "delete": ("calendar", "delete_event"),
            }
            return defaults[action_type]

        self.assertEqual(_find_calendar_service("create"), ("calendar", "create_event"))
        self.assertEqual(_find_calendar_service("update"), ("calendar", "update_event"))
        self.assertEqual(_find_calendar_service("delete"), ("calendar", "delete_event"))

    def test_direct_calendar_entity_deletion_mock(self):
        """Test direct CalendarEntity method call and service call fallbacks."""
        deleted_uids = []

        class MockCalendarEntity:
            async def async_delete_event(self, uid: str):
                deleted_uids.append(uid)

        class MockEntityComponent:
            def get_entity(self, entity_id):
                if entity_id == "calendar.richard_schule":
                    return MockCalendarEntity()
                return None

        hass_data = {
            "entity_components": {
                "calendar": MockEntityComponent()
            }
        }

        async def _async_delete_calendar_event(target_calendar: str, uid: str) -> bool:
            entity_components = hass_data.get("entity_components", {})
            cal_component = entity_components.get("calendar")
            if cal_component:
                entity = cal_component.get_entity(target_calendar)
                if entity and hasattr(entity, "async_delete_event"):
                    await entity.async_delete_event(uid)
                    return True
            return False

        import asyncio
        res = asyncio.run(_async_delete_calendar_event("calendar.richard_schule", "event123@google.com"))
        self.assertTrue(res)
        self.assertIn("event123@google.com", deleted_uids)

    def test_init_py_syntax_and_compilation(self):
        """Verify custom_components/school_grades/__init__.py compiles without syntax errors."""
        import py_compile
        init_path = project_root / "custom_components" / "school_grades" / "__init__.py"
        compiled_path = py_compile.compile(str(init_path), doraise=True)
        self.assertIsNotNone(compiled_path)

    def test_async_find_event_uid_and_duplicate_prevention(self):
        """Test finding existing calendar events and preventing duplicates during sync."""
        import asyncio

        mock_events = [
            {
                "summary": "Schulaufgabe in Latein (De)",
                "start": "2026-11-16T08:00:00",
                "end": "2026-11-16T09:00:00",
                "uid": "latin_uid_123",
            },
            {
                "summary": "Kurzarbeit Mathe",
                "start": "2026-11-20T09:00:00",
                "end": "2026-11-20T10:00:00",
            },
        ]

        class MockServices:
            async def async_call(self, domain, service, service_data, blocking=False, return_response=False):
                if domain == "calendar" and service == "get_events":
                    return {
                        service_data["entity_id"]: {
                            "events": mock_events
                        }
                    }
                return {}

        class MockHass:
            def __init__(self):
                self.services = MockServices()
                self.data = {}

        hass = MockHass()

        async def _async_find_event_uid(target_calendar: str, summary: str | None, date_str: str | None) -> str | None:
            if not summary or not date_str:
                return None
            try:
                from datetime import datetime, timedelta
                clean_date = date_str.strip()
                if len(clean_date) > 10:
                    clean_date = clean_date[:10]
                try:
                    from homeassistant.util import dt as dt_util
                    tz = dt_util.get_default_time_zone()
                    target_date = datetime.fromisoformat(f"{clean_date}T00:00:00").replace(tzinfo=tz)
                except Exception:
                    target_date = datetime.fromisoformat(f"{clean_date}T00:00:00")

                start_search = target_date - timedelta(days=2)
                end_search = target_date + timedelta(days=3)

                raw_events = []
                svc_res = await hass.services.async_call(
                    "calendar",
                    "get_events",
                    {
                        "entity_id": target_calendar,
                        "start_date_time": start_search.isoformat(),
                        "end_date_time": end_search.isoformat(),
                    },
                    blocking=True,
                    return_response=True,
                )
                if isinstance(svc_res, dict):
                    cal_data = svc_res.get(target_calendar)
                    if isinstance(cal_data, dict) and isinstance(cal_data.get("events"), list):
                        raw_events = cal_data["events"]

                clean_summary = summary.strip().lower()
                for evt in raw_events:
                    if isinstance(evt, dict):
                        evt_summary = str(evt.get("summary") or evt.get("title") or "").strip().lower()
                        uid_val = str(evt.get("uid") or evt.get("id") or evt.get("event_id") or "")
                        evt_start = evt.get("start")
                    else:
                        evt_summary = str(getattr(evt, "summary", "") or getattr(evt, "title", "") or "").strip().lower()
                        uid_val = str(getattr(evt, "uid", None) or getattr(evt, "id", None) or getattr(evt, "event_id", None) or "")
                        evt_start = getattr(evt, "start", None)

                    if not evt_summary:
                        continue
                    if evt_start:
                        evt_date_str = str(evt_start).split("T")[0].split(" ")[0]
                        if evt_date_str and evt_date_str != clean_date:
                            continue

                    if clean_summary == evt_summary or clean_summary in evt_summary or evt_summary in clean_summary:
                        return uid_val if uid_val else "existing_event"
            except Exception:
                pass
            return None

        async def run_test():
            # 1. Matches existing event with UID
            uid = await _async_find_event_uid("calendar.school", "Schulaufgabe in Latein (De)", "2026-11-16")
            self.assertEqual(uid, "latin_uid_123")

            # 2. Case insensitive partial match
            uid_partial = await _async_find_event_uid("calendar.school", "schulaufgabe in latein", "2026-11-16")
            self.assertEqual(uid_partial, "latin_uid_123")

            # 3. Matches existing event without UID -> returns "existing_event" truthy string
            uid_no_id = await _async_find_event_uid("calendar.school", "Kurzarbeit Mathe", "2026-11-20")
            self.assertEqual(uid_no_id, "existing_event")

            # 4. Same title but different date -> should NOT match
            uid_diff_date = await _async_find_event_uid("calendar.school", "Schulaufgabe in Latein (De)", "2026-11-17")
            self.assertIsNone(uid_diff_date)

            # 5. Non-existent title -> should NOT match
            uid_none = await _async_find_event_uid("calendar.school", "Englisch Vokabeltest", "2026-11-16")
            self.assertIsNone(uid_none)

        asyncio.run(run_test())

    def test_async_cleanup_info_events_from_calendar(self):
        """Test finding and deleting obsolete event-info calendar entries while preserving user events and exams."""
        import asyncio

        deleted_uids = []

        class MockCalendarEntity:
            async def async_delete_event(self, uid: str):
                deleted_uids.append(uid)

            async def async_get_events(self, hass, start_date, end_date):
                return [
                    # 1. Info event with Kategorie: event-info (should be deleted)
                    {
                        "uid": "info_event_1",
                        "summary": "Schulfest der gesamten Schule",
                        "description": "Kategorie: event-info | Eltern-Portal ID: 101",
                        "start": "2026-10-15T08:00:00",
                    },
                    # 2. Info event matching excluded_ids (should be deleted)
                    {
                        "uid": "info_event_2",
                        "summary": "Infoabend Übertritt",
                        "description": "Eltern-Portal ID: 102",
                        "start": "2026-10-16T19:00:00",
                    },
                    # 3. Duplicate copy of info event (should also be deleted)
                    {
                        "uid": "info_event_2_dup",
                        "summary": "Infoabend Übertritt",
                        "description": "Eltern-Portal ID: 102",
                        "start": "2026-10-16T19:00:00",
                    },
                    # 4. Exam event (must NOT be deleted)
                    {
                        "uid": "exam_event_3",
                        "summary": "Schulaufgabe in Latein (De)",
                        "description": "Prüfung / Klausur | Fach: Latein | Kategorie: event-important | Eltern-Portal ID: 103",
                        "start": "2026-11-16T08:00:00",
                    },
                    # 5. User private personal event (must NEVER be deleted)
                    {
                        "uid": "personal_event_4",
                        "summary": "Zahnarzttermin Max",
                        "description": "Dr. Schmidt, Praxis Zentrum",
                        "start": "2026-10-20T15:00:00",
                    },
                ]

        class MockEntityComponent:
            def get_entity(self, entity_id):
                if entity_id == "calendar.google_school":
                    return MockCalendarEntity()
                return None

        hass_data = {
            "entity_components": {
                "calendar": MockEntityComponent()
            }
        }

        class MockHass:
            def __init__(self):
                self.data = hass_data

        hass = MockHass()

        async def _async_cleanup_info_events_from_calendar(
            target_calendar: str,
            excluded_info_appointments: list = None,
        ) -> int:
            cal_component = hass.data.get("entity_components", {}).get("calendar")
            entity = cal_component.get_entity(target_calendar)
            raw_events = await entity.async_get_events(hass, None, None)

            excluded_ids = set()
            if excluded_info_appointments:
                for apt in excluded_info_appointments:
                    apt_id = str(apt.get("id", "")).strip()
                    if apt_id:
                        excluded_ids.add(apt_id)

            del_count = 0
            for evt in raw_events:
                uid = evt.get("uid")
                desc = (evt.get("description") or "").lower()
                is_info = False
                if "kategorie: event-info" in desc or ("event-info" in desc and "eltern-portal" in desc):
                    is_info = True
                elif excluded_ids:
                    for eid in excluded_ids:
                        if f"eltern-portal id: {eid.lower()}" in desc:
                            is_info = True
                            break

                if is_info:
                    await entity.async_delete_event(uid)
                    del_count += 1
            return del_count

        async def run_test():
            excluded_info = [
                {"id": "101", "title": "Schulfest der gesamten Schule", "class": "event-info"},
                {"id": "102", "title": "Infoabend Übertritt", "class": "event-info"},
            ]
            count = await _async_cleanup_info_events_from_calendar("calendar.google_school", excluded_info)
            self.assertEqual(count, 3)
            self.assertIn("info_event_1", deleted_uids)
            self.assertIn("info_event_2", deleted_uids)
            self.assertIn("info_event_2_dup", deleted_uids)
            self.assertNotIn("exam_event_3", deleted_uids)
            self.assertNotIn("personal_event_4", deleted_uids)

        asyncio.run(run_test())


class TestMultiLanguageSupport(unittest.TestCase):
    """Test suite for multi-language translations and language helpers."""

    EXPECTED_LANGUAGES = ["de", "en", "fr", "it", "es", "nl", "pl", "ru", "zh-Hans", "zh"]
    EXPECTED_SERVICES = [
        "add_subject",
        "remove_subject",
        "add_grade",
        "remove_grade",
        "set_calendar",
        "update_timetable_cell",
        "import_timetable",
        "update_settings",
        "add_calendar_event",
        "update_calendar_event",
        "remove_calendar_event",
        "set_homework_done",
        "set_preparation_done",
        "toggle_prepared_subject",
        "import_portal_exams",
        "send_test_notification",
    ]
    EXPECTED_DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]

    def test_translation_files_integrity(self):
        """Verify all translation JSON files exist and have valid structure with all services."""
        trans_dir = project_root / "custom_components" / "school_grades" / "translations"
        for lang in self.EXPECTED_LANGUAGES:
            file_path = trans_dir / f"{lang}.json"
            self.assertTrue(file_path.exists(), f"Translation file {lang}.json missing!")
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Check config flow step user
            self.assertIn("config", data)
            self.assertIn("step", data["config"])
            self.assertIn("user", data["config"]["step"])
            user_step = data["config"]["step"]["user"]
            self.assertTrue(user_step.get("title"))
            self.assertTrue(user_step.get("description"))
            self.assertIn("data", user_step)
            self.assertIn("child_name", user_step["data"])
            self.assertIn("country", user_step["data"])

            # Check services
            self.assertIn("services", data)
            services = data["services"]
            for s in self.EXPECTED_SERVICES:
                self.assertIn(s, services, f"Service {s} missing in {lang}.json")
                self.assertTrue(services[s].get("name"))
                self.assertTrue(services[s].get("description"))

    def test_day_names_and_normalize_lang(self):
        """Test DAY_NAMES dictionary and _normalize_lang helper in binary_sensor.py."""
        import ast

        bs_path = project_root / "custom_components" / "school_grades" / "binary_sensor.py"
        with open(bs_path, "r", encoding="utf-8") as f:
            bs_code = f.read()

        # Parse AST to extract DAY_NAMES dict
        parsed = ast.parse(bs_code)
        day_names_dict = None
        for node in ast.walk(parsed):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "DAY_NAMES":
                        day_names_dict = ast.literal_eval(node.value)
            elif isinstance(node, ast.AnnAssign):
                if isinstance(node.target, ast.Name) and node.target.id == "DAY_NAMES":
                    day_names_dict = ast.literal_eval(node.value)

        self.assertIsNotNone(day_names_dict, "DAY_NAMES dictionary not found in binary_sensor.py")
        primary_langs = ["de", "en", "fr", "it", "es", "nl", "pl", "ru", "zh"]
        for pl in primary_langs:
            self.assertIn(pl, day_names_dict, f"Language {pl} missing in DAY_NAMES")
            for day in self.EXPECTED_DAYS:
                self.assertIn(day, day_names_dict[pl], f"Day {day} missing in DAY_NAMES[{pl}]")
                self.assertTrue(day_names_dict[pl][day], f"Empty day name for {day} in {pl}")

        # Test normalize logic
        def normalize_lang(raw):
            if not raw:
                return "de"
            code = str(raw).lower().replace("_", "-")
            for prefix in ("de", "en", "fr", "it", "es", "nl", "pl", "ru", "zh"):
                if code.startswith(prefix):
                    return prefix
            return "de"

        self.assertEqual(normalize_lang("de_DE"), "de")
        self.assertEqual(normalize_lang("en-US"), "en")
        self.assertEqual(normalize_lang("fr-FR"), "fr")
        self.assertEqual(normalize_lang("it-IT"), "it")
        self.assertEqual(normalize_lang("es-ES"), "es")
        self.assertEqual(normalize_lang("nl-NL"), "nl")
        self.assertEqual(normalize_lang("pl-PL"), "pl")
        self.assertEqual(normalize_lang("ru-RU"), "ru")
        self.assertEqual(normalize_lang("zh-Hans"), "zh")
        self.assertEqual(normalize_lang("zh-CN"), "zh")
        self.assertEqual(normalize_lang("pt-BR"), "de")  # Fallback to German

    def test_panel_js_i18n_support(self):
        """Verify school-grades-panel.js includes all supported language dictionaries."""
        panel_path = project_root / "custom_components" / "school_grades" / "frontend" / "school-grades-panel.js"
        with open(panel_path, "r", encoding="utf-8") as f:
            content = f.read()

        primary_langs = ["de", "en", "fr", "it", "es", "nl", "pl", "ru", "zh"]
        for pl in primary_langs:
            self.assertIn(f"{pl}: {{", content, f"Language {pl} block missing in school-grades-panel.js I18N")

    def test_panel_js_runtime_execution(self):
        """Verify school-grades-panel.js can be evaluated and executed by Node.js without runtime/syntax errors."""
        import subprocess
        panel_path = project_root / "custom_components" / "school_grades" / "frontend" / "school-grades-panel.js"
        node_script = f"""
let PanelClass;
global.HTMLElement = class {{
  attachShadow() {{
    this.shadowRoot = {{
      innerHTML: "",
      querySelector: () => ({{ addEventListener: () => {{}}, value: "", checked: false, style: {{}} }}),
      querySelectorAll: () => []
    }};
    return this.shadowRoot;
  }}
}};
global.customElements = {{
  define: (tag, cls) => {{ PanelClass = cls; }}
}};

const fs = require("fs");
let code = fs.readFileSync({json.dumps(str(panel_path))}, "utf8");
eval(code);

const panel = new PanelClass();
const mockHass = {{
  states: {{
    "sensor.richard_schulnoten": {{
      state: "2.1",
      attributes: {{
        kind_name: "Richard",
        country: "DE",
        grade_level: "5a",
        homework_done: false,
        preparation_done: false,
        prepared_subjects: {{}},
        timetable: {{
          slots: [
            {{ id: "slot_1", label: "1. Stunde", start: "08:00", end: "08:45" }}
          ],
          schedule: {{
            slot_1: {{
              monday: {{
                subject: "Mathe",
                room: "R101",
                teacher: "Hr. A",
                is_alternating: true,
                alt_subject: "Physik",
                alt_room: "PH1",
                alt_teacher: "Dr. N",
                alt_mode: "calendar",
                alt_week: "even"
              }}
            }}
          }}
        }},
        subjects: {{
          Mathe: {{ grades: [2], weight: 1 }}
        }}
      }}
    }}
  }},
  language: "de",
  callWS: async () => []
}};

panel.hass = mockHass;
panel.render();
if (!panel.shadowRoot.innerHTML || panel.shadowRoot.innerHTML.length < 100) {{
  throw new Error("Render produced empty HTML");
}}
console.log("OK");
"""
        proc = subprocess.run(["node", "-e", node_script], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, f"Node execution failed:\n{proc.stderr}")
        self.assertIn("OK", proc.stdout)

    def test_school_from_input_parsing(self):
        """Test URL and identifier parsing for Eltern-Portal."""
        sfi = portal_mod.school_from_input
        self.assertEqual(sfi("https://bspgym.eltern-portal.org"), "bspgym")
        self.assertEqual(sfi("https://bspgym.eltern-portal.org/start"), "bspgym")
        self.assertEqual(sfi("bspgym"), "bspgym")
        self.assertEqual(sfi("demo"), "demo")
        self.assertEqual(sfi("  https://my-school.eltern-portal.org/  "), "my-school")

    def test_portal_settings_storage(self):
        """Test storing, updating and serializing Eltern-Portal settings."""
        data = SchoolGradesData("Felix")
        self.assertFalse(data.portal_enabled)
        self.assertEqual(data.portal_school, "")

        data.set_portal_settings(
            enabled=True,
            school="https://bspgym.eltern-portal.org",
            username="parent@example.com",
            password="secretpassword",
            student_id="12345",
            student_name="Felix Mustermann (7a)",
            sync_timetable=True,
            sync_substitutions=False,
            sync_exams=True,
        )
        self.assertTrue(data.portal_enabled)
        self.assertEqual(data.portal_school, "bspgym")
        self.assertEqual(data.portal_username, "parent@example.com")
        self.assertEqual(data.portal_password, "secretpassword")
        self.assertEqual(data.portal_student_id, "12345")
        self.assertEqual(data.portal_student_name, "Felix Mustermann (7a)")
        self.assertTrue(data.portal_sync_timetable)
        self.assertFalse(data.portal_sync_substitutions)
        self.assertTrue(data.portal_sync_exams)

        # Update without re-entering password
        data.set_portal_settings(
            enabled=True,
            school="bspgym",
            username="newuser@example.com",
            password="",  # Preserves existing password
            student_id="12345",
            student_name="Felix Mustermann (7a)",
        )
        self.assertEqual(data.portal_password, "secretpassword")
        self.assertEqual(data.portal_username, "newuser@example.com")

        # Serialized dictionary contains portal fields
        d = data.to_dict()
        self.assertTrue(d["portal_enabled"])
        self.assertEqual(d["portal_school"], "bspgym")
        self.assertEqual(d["portal_username"], "newuser@example.com")
        self.assertEqual(d["portal_password"], "secretpassword")
        self.assertEqual(d["portal_student_id"], "12345")
        self.assertFalse(d["portal_sync_substitutions"])

    def test_subject_alias_resolution(self):
        """Test resolving abbreviations to full subject names."""
        aliases = {
            "Mathematik": ["M", "Ma", "Math"],
            "Deutsch": ["D", "De"],
            "Wirtschaft und Recht": ["WR", "WiRe"],
        }
        existing = ["Mathematik", "Deutsch", "Englisch", "Sport"]

        # Matches existing
        self.assertEqual(portal_mod.resolve_subject_name("Mathematik", aliases, existing), "Mathematik")
        # Matches alias list -> key
        self.assertEqual(portal_mod.resolve_subject_name("Ma", aliases, existing), "Mathematik")
        self.assertEqual(portal_mod.resolve_subject_name("De", aliases, existing), "Deutsch")
        self.assertEqual(portal_mod.resolve_subject_name("WR", aliases, existing), "Wirtschaft und Recht")
        # Exact alias key
        self.assertEqual(portal_mod.resolve_subject_name("wirtschaft und recht", aliases, existing), "Wirtschaft und Recht")
        # Prefix match
        self.assertEqual(portal_mod.resolve_subject_name("Engl", aliases, existing), "Englisch")
        # Unknown fallback
        self.assertEqual(portal_mod.resolve_subject_name("Astronomie", aliases, existing), "Astronomie")

        # Trailing digit stripping (e.g. L1 -> Latein, E2 -> Englisch)
        alias_with_langs = {
            "Latein": ["L", "Lat"],
            "Englisch": ["E", "Eng"],
            "Französisch": ["F", "Fra"],
        }
        langs_existing = ["Latein", "Englisch", "Französisch"]
        self.assertEqual(portal_mod.resolve_subject_name("L1", alias_with_langs, langs_existing), "Latein")
        self.assertEqual(portal_mod.resolve_subject_name("E2", alias_with_langs, langs_existing), "Englisch")
        self.assertEqual(portal_mod.resolve_subject_name("F3", alias_with_langs, langs_existing), "Französisch")

        # Slash-separated subjects
        full_aliases = {
            "Mathematik": ["M", "Ma"],
            "Deutsch": ["D", "De"],
            "Religion": ["Rel", "K", "Ev", "Kath", "Evang"],
            "Ethik": ["Eth"],
            "Musik": ["Mu", "Mus"],
            "Chor": ["Cho"],
            "Sport": ["Sp", "Spo", "Sm", "Sw", "Smd", "Swd"],
        }
        # 1. Child enrolled in Religion (Catholic): 'Eth/K/Ev' matches Religion
        self.assertEqual(
            portal_mod.resolve_subject_name("Eth/K/Ev", full_aliases, ["Mathematik", "Deutsch", "Religion"]),
            "Religion"
        )
        # 2. Child enrolled in Ethik: 'Eth/K/Ev' matches Ethik
        self.assertEqual(
            portal_mod.resolve_subject_name("Eth/K/Ev", full_aliases, ["Mathematik", "Deutsch", "Ethik"]),
            "Ethik"
        )
        # 3. Child enrolled in Musik: 'Mu/Cho' matches Musik
        self.assertEqual(
            portal_mod.resolve_subject_name("Mu/Cho", full_aliases, ["Mathematik", "Musik"]),
            "Musik"
        )
        # 4. Homogeneous slash (e.g. boys/girls gym split Smd/Swd -> both map to Sport)
        self.assertEqual(
            portal_mod.resolve_subject_name("Smd/Swd", full_aliases, ["Mathematik", "Sport"]),
            "Sport"
        )
        # 5. Direct alias override in child YAML: 'Eth/K/Ev' configured explicitly
        override_aliases = dict(full_aliases)
        override_aliases["Religion"] = ["Rel", "Eth/K/Ev"]
        self.assertEqual(
            portal_mod.resolve_subject_name("Eth/K/Ev", override_aliases, ["Mathematik"]),
            "Religion"
        )

        # 6. resolve_subject_with_index: returns matched index for slash-separated subjects
        res_subj, matched_idx = portal_mod.resolve_subject_with_index(
            "Eth/K/Ev",
            {"Religion": ["Rel", "K"]},
            ["Mathematik", "Religion"]
        )
        self.assertEqual(res_subj, "Religion")
        self.assertEqual(matched_idx, 1)

        res_subj, matched_idx = portal_mod.resolve_subject_with_index(
            "Eth/K/Ev",
            const_mod.DEFAULT_SUBJECT_ALIASES,
            ["Mathematik", "Katholische Religion"]
        )
        self.assertEqual(res_subj, "Katholische Religion")
        self.assertEqual(matched_idx, 1)

        res_subj, matched_idx = portal_mod.resolve_subject_with_index(
            "Mu/Cho",
            full_aliases,
            ["Mathematik", "Musik"]
        )
        self.assertEqual(res_subj, "Musik")
        self.assertEqual(matched_idx, 0)

        res_subj, matched_idx = portal_mod.resolve_subject_with_index(
            "Mu/Cho",
            full_aliases,
            ["Mathematik", "Chor"]
        )
        self.assertEqual(res_subj, "Chor")
        self.assertEqual(matched_idx, 1)

        res_subj, matched_idx = portal_mod.resolve_subject_with_index(
            "Mathematik",
            full_aliases,
            ["Mathematik"]
        )
        self.assertEqual(res_subj, "Mathematik")
        self.assertIsNone(matched_idx)

        # 7. Arrow syntax mapping: 'Eth/K/Ev -> K' or 'Eth/K/Ev -> 1'
        arrow_aliases = {"Religion": ["Rel", "Eth/K/Ev -> K"]}
        res_subj, matched_idx = portal_mod.resolve_subject_with_index(
            "Eth/K/Ev",
            arrow_aliases,
            []
        )
        self.assertEqual(res_subj, "Religion")
        self.assertEqual(matched_idx, 1)

        arrow_num_aliases = {"Religion": ["Rel", "Eth/K/Ev -> 1"]}
        res_subj, matched_idx = portal_mod.resolve_subject_with_index(
            "Eth/K/Ev",
            arrow_num_aliases,
            []
        )
        self.assertEqual(res_subj, "Religion")
        self.assertEqual(matched_idx, 1)

        mu_arrow_aliases = {"Musik": ["Mu", "Mu/Cho -> Mu"]}
        res_subj, matched_idx = portal_mod.resolve_subject_with_index(
            "Mu/Cho",
            mu_arrow_aliases,
            []
        )
        self.assertEqual(res_subj, "Musik")
        self.assertEqual(matched_idx, 0)

        # 8. User intentionally pruned YAML: deleted Ethik and Evangelische Religion, kept only Religion: [K]
        pruned_aliases = {"Religion": ["K"]}
        res_subj, matched_idx = portal_mod.resolve_subject_with_index(
            "Eth/K/Ev",
            pruned_aliases,
            []
        )
        self.assertEqual(res_subj, "Religion")
        self.assertEqual(matched_idx, 1)

    def test_subject_aliases_yaml_parsing_and_dumping(self):
        """Test parsing and dumping subject aliases YAML."""
        yaml_text = """
Mathematik:
  - M
  - Ma
Deutsch:
  - D
  - De
"""
        parsed = portal_mod.parse_subject_aliases_yaml(yaml_text)
        self.assertIn("Mathematik", parsed)
        self.assertEqual(parsed["Mathematik"], ["M", "Ma"])
        self.assertEqual(parsed["Deutsch"], ["D", "De"])

        dumped = portal_mod.dump_subject_aliases_yaml(parsed)
        reparsed = portal_mod.parse_subject_aliases_yaml(dumped)
        self.assertEqual(parsed, reparsed)

        # Empty input returns empty dict, never resurrects defaults
        empty_parsed = portal_mod.parse_subject_aliases_yaml("")
        self.assertEqual(empty_parsed, {})
        spaces_parsed = portal_mod.parse_subject_aliases_yaml("   \n  ")
        self.assertEqual(spaces_parsed, {})

        # Intentionally pruned YAML preserves only the specified keys
        pruned_yaml = "Religion:\n  - K\n  - Eth/K/Ev -> K\n"
        pruned_res = portal_mod.parse_subject_aliases_yaml(pruned_yaml)
        self.assertEqual(list(pruned_res.keys()), ["Religion"])
        self.assertEqual(pruned_res["Religion"], ["K", "Eth/K/Ev -> K"])

        # Invalid YAML raises ValueError
        with self.assertRaises(ValueError):
            portal_mod.parse_subject_aliases_yaml("Mathematik: [unclosed")

    def test_substitutions_storage_and_matching(self):
        """Test storing substitutions and slot/day matching in SchoolGradesData."""
        data = SchoolGradesData("Max")
        data.timetable = {
            "slots": [
                {"id": "slot_1", "type": "lesson", "number": "1", "label": "1. Stunde", "start": "08:00", "end": "08:45"},
                {"id": "slot_2", "type": "lesson", "number": "2", "label": "2. Stunde", "start": "08:45", "end": "09:30"},
            ],
            "schedule": {
                "slot_1": {"monday": {"subject": "Mathematik", "room": "R101"}},
                "slot_2": {"monday": {"subject": "Deutsch", "room": "R101"}},
            },
        }

        subst_data = {
            "available": True,
            "stand": "06.10.2026 07:30",
            "days": [
                {
                    "date": "2026-10-06",
                    "entries": [
                        {
                            "lesson": "1",
                            "teacher": "Mst",
                            "substitute": "Sch",
                            "subject": "Ma",
                            "room": "R204",
                            "info": "Vertretung",
                            "kind": "vertretung",
                        },
                        {
                            "lesson": "2",
                            "teacher": "Lrn",
                            "substitute": "---",
                            "subject": "De",
                            "room": "",
                            "info": "Entfällt",
                            "kind": "entfall",
                        },
                    ],
                }
            ],
        }

        data.set_portal_substitutions(subst_data)
        entries = data.get_substitutions_for_date("2026-10-06")
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["subject_resolved"], "Mathematik")
        self.assertEqual(entries[1]["subject_resolved"], "Deutsch")
        self.assertEqual(entries[1]["kind"], "entfall")

        slot1_subst = data.get_substitution_for_slot("2026-10-06", "slot_1")
        self.assertIsNotNone(slot1_subst)
        self.assertEqual(slot1_subst["substitute"], "Sch")

        slot2_subst = data.get_substitution_for_slot("2026-10-06", "2")
        self.assertIsNotNone(slot2_subst)
        self.assertEqual(slot2_subst["kind"], "entfall")

        # Test substitution entry with slash subject/teacher/room
        subst_slash = {
            "days": [
                {
                    "date": "2026-10-07",
                    "entries": [
                        {
                            "lesson": "3",
                            "subject": "Eth/K/Ev",
                            "teacher": "Re/Li/Ma",
                            "room": "105/853/333",
                            "substitute": "Vertretung",
                            "kind": "vertretung",
                        }
                    ],
                }
            ]
        }
        child = SchoolGradesData("Lena")
        child.subject_aliases = {"Religion": ["Rel", "K"]}
        child._subjects = ["Mathematik", "Religion"]
        child.set_portal_substitutions(subst_slash)
        entries_slash = child.get_substitutions_for_date("2026-10-07")
        self.assertEqual(len(entries_slash), 1)
        self.assertEqual(entries_slash[0]["subject_resolved"], "Religion")
        self.assertEqual(entries_slash[0]["teacher"], "Li")
        self.assertEqual(entries_slash[0]["room"], "853")

    def test_substitution_subject_resolution_and_elective_filtering_and_prep_timing(self):
        """Test multi-token subject resolution, elective filtering, and prep timing."""
        # 1. Multi-token resolution ('Sm Sm', 'Sm (Fb)' -> 'Sport')
        aliases = const_mod.DEFAULT_SUBJECT_ALIASES
        enrolled = ["Mathematik", "Deutsch", "Religion", "Sport"]
        self.assertEqual(portal_mod.resolve_subject_name("Sm Sm", aliases, enrolled), "Sport")
        self.assertEqual(portal_mod.resolve_subject_name("Sm (Fb)", aliases, enrolled), "Sport")

        # 2. HTML deduplication in parse_substitutions
        html_dup = """
        <div id="asam_content">
          <div class="main_center">
            <div class="list">Mittwoch, 07.10.2026</div>
            <table class="table-striped">
              <tr>
                <td>5</td><td>LehrerA</td><td>VertretungB</td>
                <td><span>Sm</span> <span>Sm</span></td>
                <td>TH1</td><td>Vertretung</td>
              </tr>
            </table>
          </div>
        </div>
        """
        parsed_subst = portal_mod.parse_substitutions(html_dup)
        self.assertTrue(parsed_subst.get("available"))
        self.assertEqual(parsed_subst["days"][0]["entries"][0]["subject"], "Sm")

        # 3. Elective filtering in SchoolGradesData
        child = SchoolGradesData("Felix")
        child._subjects = ["Mathematik", "Deutsch", "Religion", "Sport"]
        child.subject_aliases = {"Religion": ["Rel", "K"]}

        # Catholic/Religion enrolled: 'K' is relevant, 'Ev' is NOT relevant
        self.assertTrue(child.is_substitution_relevant_for_child({"subject": "K", "lesson": "3"}))
        self.assertFalse(child.is_substitution_relevant_for_child({"subject": "Ev", "lesson": "3"}))
        self.assertFalse(child.is_substitution_relevant_for_child({"subject": "Eth", "lesson": "3"}))

        # Enrolled in Sport: 'Sm' and 'Sm Sm' are relevant
        self.assertTrue(child.is_substitution_relevant_for_child({"subject": "Sm Sm", "lesson": "5"}))
        self.assertTrue(child.is_substitution_relevant_for_child({"subject": "Sm", "lesson": "5"}))

        # Not enrolled in Französisch: 'F' is NOT relevant
        self.assertFalse(child.is_substitution_relevant_for_child({"subject": "F", "lesson": "2"}))

        # Set portal substitutions with both relevant and irrelevant entries
        subst_bundle = {
            "days": [
                {
                    "date": "2026-10-07",
                    "entries": [
                        {"lesson": "3", "subject": "Ev", "kind": "entfall"},
                        {"lesson": "5", "subject": "Sm Sm", "kind": "vertretung", "substitute": "Hr. Schmidt"},
                    ]
                }
            ]
        }
        child.set_portal_substitutions(subst_bundle)
        # only_relevant=True returns only the Sport entry
        rel_entries = child.get_substitutions_for_date("2026-10-07", only_relevant=True)
        self.assertEqual(len(rel_entries), 1)
        self.assertEqual(rel_entries[0]["subject_resolved"], "Sport")
        self.assertEqual(rel_entries[0]["substitute"], "Hr. Schmidt")

        # only_relevant=False returns all entries
        all_entries = child.get_substitutions_for_date("2026-10-07", only_relevant=False)
        self.assertEqual(len(all_entries), 2)

        # 4. Preparation timing logic (before school vs during school vs after school)
        child.timetable = {
            "slots": [
                {"id": "slot_1", "type": "lesson", "number": "1", "label": "1. Stunde", "start": "08:00", "end": "08:45"},
                {"id": "slot_2", "type": "lesson", "number": "2", "label": "2. Stunde", "start": "08:45", "end": "09:30"},
                {"id": "slot_3", "type": "lesson", "number": "3", "label": "3. Stunde", "start": "09:45", "end": "10:30"},
                {"id": "slot_4", "type": "lesson", "number": "4", "label": "4. Stunde", "start": "10:30", "end": "11:15"},
                {"id": "slot_5", "type": "lesson", "number": "5", "label": "5. Stunde", "start": "11:30", "end": "12:15"},
                {"id": "slot_6", "type": "lesson", "number": "6", "label": "6. Stunde", "start": "12:15", "end": "13:00"},
            ],
            "schedule": {
                "slot_1": {"wednesday": {"subject": "Mathematik"}},
                "slot_2": {"wednesday": {"subject": "Deutsch"}},
                "slot_3": {"wednesday": {"subject": "Religion"}},
                "slot_4": {"wednesday": {"subject": "Geschichte"}},
                "slot_5": {"wednesday": {"subject": "Sport"}},
                "slot_6": {"wednesday": {"subject": "Sport"}},
            }
        }

        # Wednesday 2026-10-07 at 07:15 AM (before school start of 1st lesson):
        # Must return TODAY (Wednesday)
        wed_morning = datetime(2026, 10, 7, 7, 15)
        day_key, target_date = child.get_next_school_day_date(ref_dt=wed_morning)
        self.assertEqual(day_key, "wednesday")
        self.assertEqual(target_date, date(2026, 10, 7))

        # Wednesday 2026-10-07 at 14:00 (after school end):
        # Must advance to tomorrow (Thursday)
        wed_afternoon = datetime(2026, 10, 7, 14, 0)
        day_key, target_date = child.get_next_school_day_date(ref_dt=wed_afternoon)
        self.assertEqual(day_key, "thursday")
        self.assertEqual(target_date, date(2026, 10, 8))

        # Friday 2026-10-09 at 14:00 (after school):
        # Must advance to Monday
        fri_afternoon = datetime(2026, 10, 9, 14, 0)
        day_key, target_date = child.get_next_school_day_date(ref_dt=fri_afternoon)
        self.assertEqual(day_key, "monday")
        self.assertEqual(target_date, date(2026, 10, 12))

    def test_convert_portal_lessons_to_timetable(self):
        """Test converting parsed portal lessons into SchoolGrades timetable structure."""
        lessons = [
            {"weekday": 1, "lesson": "1", "start": "08:00", "end": "08:45", "subject": "Ma", "room": "R101"},
            {"weekday": 1, "lesson": "2", "start": "08:45", "end": "09:30", "subject": "De", "room": "R101"},
            {
                "weekday": 2,
                "lesson": "3",
                "start": "09:45",
                "end": "10:30",
                "subject": "Eth/K/Ev",
                "teacher": "Re/Li/Ma",
                "room": "105/853/333",
            },
        ]
        tt = portal_mod.convert_portal_lessons_to_timetable(
            lessons,
            aliases={"Religion": ["Rel", "K"]},
            existing_subjects=["Mathematik", "Religion"],
        )
        self.assertIn("slots", tt)
        self.assertIn("schedule", tt)
        slot1_data = tt["schedule"]["slot_1"]["monday"]
        self.assertEqual(slot1_data["subject"], "Mathematik")
        self.assertEqual(slot1_data["raw_subject"], "Ma")
        self.assertEqual(slot1_data["room"], "R101")

        # Verify positional slash resolution: Eth/K/Ev (index 1 for K) -> Li and 853
        slot3_tuesday = tt["schedule"]["slot_3"]["tuesday"]
        self.assertEqual(slot3_tuesday["subject"], "Religion")
        self.assertEqual(slot3_tuesday["teacher"], "Li")
        self.assertEqual(slot3_tuesday["room"], "853")
        self.assertEqual(slot3_tuesday["raw_subject"], "Eth/K/Ev")
        self.assertEqual(slot3_tuesday["raw_teacher"], "Re/Li/Ma")
        self.assertEqual(slot3_tuesday["raw_room"], "105/853/333")

        # Verify slots are sorted chronologically by start time: breaks appear in correct order
        slot_ids = [s["id"] for s in tt["slots"]]
        self.assertEqual(slot_ids[:6], ["slot_1", "slot_2", "break_1", "slot_3", "slot_4", "break_2"])

    def test_portal_sync_timetable_default_is_false(self):
        """Test that portal_sync_timetable defaults to False to prevent overwriting manual timetables."""
        data = SchoolGradesData("Paul")
        self.assertFalse(data.portal_sync_timetable)
        self.assertTrue(data.portal_sync_substitutions)
        self.assertTrue(data.portal_sync_exams)

    def test_portal_error_handling_exceptions(self):
        """Test that async_fetch_child_portal_data returns user-friendly messages on portal exceptions."""
        import asyncio
        from unittest.mock import AsyncMock, MagicMock, patch

        class MockBadCredentialsException(Exception): pass
        class MockCannotConnectException(Exception): pass
        class MockResolveHostnameException(Exception): pass
        class MockStudentListException(Exception): pass

        async def run_test():
            with patch.object(portal_mod, "HAVE_PYELTERNPORTAL", True), \
                 patch.object(portal_mod, "BadCredentialsException", MockBadCredentialsException), \
                 patch.object(portal_mod, "CannotConnectException", MockCannotConnectException), \
                 patch.object(portal_mod, "ResolveHostnameException", MockResolveHostnameException), \
                 patch.object(portal_mod, "StudentListException", MockStudentListException), \
                 patch.object(portal_mod, "ElternPortalAPI") as mock_api_cls:

                mock_instance = mock_api_cls.return_value
                mock_instance.async_base_online = AsyncMock()

                # 1. BadCredentialsException (e.g. pupil-selector tag error caused by bad auth)
                mock_instance.async_login_online = AsyncMock(side_effect=MockBadCredentialsException("The tag with class 'pupil-selector' could not be found."))
                res = await portal_mod.async_fetch_child_portal_data(
                    session=None,
                    school="gy-peissenberg",
                    username="user@example.com",
                    password="wrong_password",
                    student_id="12345",
                )
                self.assertFalse(res["success"])
                self.assertEqual(res["error"], "bad_credentials")
                self.assertIn("Benutzername oder Passwort falsch", res["message"])

                # 2. CannotConnectException
                mock_instance.async_login_online = AsyncMock(side_effect=MockCannotConnectException("Timeout"))
                res = await portal_mod.async_fetch_child_portal_data(
                    session=None,
                    school="gy-peissenberg",
                    username="user@example.com",
                    password="secret",
                    student_id="12345",
                )
                self.assertFalse(res["success"])
                self.assertEqual(res["error"], "cannot_connect")

                # 3. ResolveHostnameException
                mock_instance.async_login_online = AsyncMock(side_effect=MockResolveHostnameException("Unknown host"))
                res = await portal_mod.async_fetch_child_portal_data(
                    session=None,
                    school="invalid-school-name",
                    username="user@example.com",
                    password="secret",
                    student_id="12345",
                )
                self.assertFalse(res["success"])
                self.assertEqual(res["error"], "invalid_school")

                # 4. StudentListException
                mock_instance.async_login_online = AsyncMock(side_effect=MockStudentListException("No students found"))
                res = await portal_mod.async_fetch_child_portal_data(
                    session=None,
                    school="gy-peissenberg",
                    username="user@example.com",
                    password="secret",
                    student_id="12345",
                )
                self.assertFalse(res["success"])
                self.assertEqual(res["error"], "no_students")

        asyncio.run(run_test())

    def test_copy_sibling_portal_credentials(self):
        """Test sharing and copying portal settings from sibling child."""
        child1 = SchoolGradesData("ChildA")
        child1.set_portal_settings(
            enabled=True,
            school="gymnasium-test",
            username="parent@example.com",
            password="securePassword123!",
            student_id="101",
            student_name="Child A",
        )
        self.assertEqual(child1.portal_school, "gymnasium-test")
        self.assertEqual(child1.portal_username, "parent@example.com")
        self.assertEqual(child1.portal_password, "securePassword123!")

        # Child B copies credentials from sibling Child A
        child2 = SchoolGradesData("ChildB")
        child2.set_portal_settings(
            enabled=True,
            school=child1.portal_school,
            username=child1.portal_username,
            password=child1.portal_password,
            student_id="102",
            student_name="Child B",
        )
        self.assertEqual(child2.portal_school, "gymnasium-test")
        self.assertEqual(child2.portal_username, "parent@example.com")
        self.assertEqual(child2.portal_password, "securePassword123!")
        self.assertEqual(child2.portal_student_id, "102")

    def test_parse_appointments_and_exam_detection(self):
        """Test parsing raw appointment JSON from Eltern-Portal, detecting exams and resolving subjects."""
        demo_appointments = portal_mod.DEMO_JSON_APPOINTMENT
        aliases = {"Englisch": ["E", "Eng"], "Mathematik": ["M", "Ma"], "Latein": ["L", "Lat"]}
        subjects = ["Englisch", "Mathematik", "Deutsch", "Latein"]

        parsed = portal_mod.parse_appointments(demo_appointments, aliases=aliases, existing_subjects=subjects)
        self.assertIsInstance(parsed, list)
        self.assertGreater(len(parsed), 0)

        # Check the demo appointment item (ID id_1: Schulaufgabe in Englisch)
        exam_item = next((a for a in parsed if a["id"] == "id_1"), None)
        self.assertIsNotNone(exam_item)
        self.assertEqual(exam_item["title"], "Schulaufgabe in Englisch")
        self.assertEqual(exam_item["date"], "2024-10-24")
        self.assertTrue(exam_item["is_exam"])
        self.assertEqual(exam_item["subject"], "Englisch")
        self.assertEqual(exam_item["class_name"], "event-important")

        # Test additional appointment varieties
        custom_raw = [
            {
                "id": "2",
                "title": "Wandertag der 7. Klassen",
                "start": "1729807200000",
                "end": "1729836000000",
                "className": "event-info",
            },
            {
                "id": "3",
                "title": "1. Schulaufgabe Mathematik",
                "start": "1730000000000",
                "end": "1730003600000",
                "className": "",
            },
            {
                "id": "4",
                "title": "Vokabeltest L",
                "start": "1730100000000",
                "end": "1730103600000",
                "className": "",
            },
        ]
        parsed_custom = portal_mod.parse_appointments(custom_raw, aliases=aliases, existing_subjects=subjects)
        self.assertEqual(len(parsed_custom), 3)

        wandertag = parsed_custom[0]
        self.assertFalse(wandertag["is_exam"])
        self.assertEqual(wandertag["subject"], "")

        mathe_exam = parsed_custom[1]
        self.assertTrue(mathe_exam["is_exam"])
        self.assertEqual(mathe_exam["subject"], "Mathematik")

        latein_test = parsed_custom[2]
        self.assertTrue(latein_test["is_exam"])
        self.assertEqual(latein_test["subject"], "Latein")

    def test_portal_appointments_storage_and_query(self):
        """Test storing and querying portal appointments and exams in SchoolGradesData."""
        child = SchoolGradesData("Richard")
        self.assertEqual(child.get_portal_appointments(), [])
        self.assertEqual(child.get_exams_for_date("2024-10-24"), [])

        sample_appts = [
            {
                "id": "1",
                "title": "Schulaufgabe in Englisch",
                "title_short": "",
                "class_name": "event-important",
                "start": "2024-10-24T00:00:00+02:00",
                "end": "2024-10-24T23:59:59+02:00",
                "date": "2024-10-24",
                "is_exam": True,
                "subject": "Englisch",
            },
            {
                "id": "2",
                "title": "Herbstfest",
                "title_short": "",
                "class_name": "event-info",
                "start": "2024-10-24T14:00:00+02:00",
                "end": "2024-10-24T18:00:00+02:00",
                "date": "2024-10-24",
                "is_exam": False,
                "subject": "",
            },
            {
                "id": "3",
                "title": "Klausur Deutsch",
                "title_short": "",
                "class_name": "",
                "start": "2024-10-28T08:00:00+01:00",
                "end": "2024-10-28T09:30:00+01:00",
                "date": "2024-10-28",
                "is_exam": True,
                "subject": "Deutsch",
            },
        ]
        child.set_portal_appointments(sample_appts)
        self.assertEqual(len(child.get_portal_appointments()), 3)

        # Query exams for date 2024-10-24 -> should only return the 1 exam, not the festival
        exams_24 = child.get_exams_for_date("2024-10-24")
        self.assertEqual(len(exams_24), 1)
        self.assertEqual(exams_24[0]["title"], "Schulaufgabe in Englisch")
        self.assertEqual(exams_24[0]["subject"], "Englisch")

        # Query exams for date 2024-10-28 -> should return 1 exam
        exams_28 = child.get_exams_for_date("2024-10-28")
        self.assertEqual(len(exams_28), 1)
        self.assertEqual(exams_28[0]["subject"], "Deutsch")

        # Query exams for date without exams
        exams_empty = child.get_exams_for_date("2024-10-25")
        self.assertEqual(exams_empty, [])

        # Test serialization to dict
        data_dict = child.to_dict()
        self.assertIn("portal_appointments", data_dict)
        self.assertEqual(len(data_dict["portal_appointments"]), 3)

        # Test reload from dict
        child_restored = SchoolGradesData("Richard", data=data_dict)
        self.assertEqual(len(child_restored.get_portal_appointments()), 3)
        self.assertEqual(child_restored.get_exams_for_date("2024-10-24")[0]["subject"], "Englisch")

    def test_async_fetch_child_portal_data_appointments(self):
        """Test async fetching child portal appointments with demo data."""
        import asyncio
        from unittest.mock import AsyncMock, patch

        class MockStudent:
            student_id = "demo_1"
            name = "Demo Kind"

        async def run_test():
            with patch.object(portal_mod, "HAVE_PYELTERNPORTAL", True), \
                 patch.object(portal_mod, "ElternPortalAPI") as mock_api_cls:
                mock_instance = mock_api_cls.return_value
                mock_instance.students = [MockStudent()]
                mock_instance.async_base_demo = AsyncMock()
                mock_instance.async_login_demo = AsyncMock()
                mock_instance.async_set_child_demo = AsyncMock()

                result = await portal_mod.async_fetch_child_portal_data(
                    session=None,
                    school="demo",
                    username="demo",
                    password="demo",
                    student_id="demo_1",
                    fetch_timetable=False,
                    fetch_substitutions=False,
                    fetch_appointments=True,
                    ignore_info_events=False,
                )
                self.assertTrue(result["success"])
                self.assertIn("appointments", result)
                appts = result["appointments"]
                self.assertIsInstance(appts, list)
                self.assertGreater(len(appts), 0)
                self.assertTrue(any(a.get("is_exam") for a in appts))
                self.assertIn("excluded_info_appointments", result)

                # Test with ignore_info_events=True
                result_ignored = await portal_mod.async_fetch_child_portal_data(
                    session=None,
                    school="demo",
                    username="demo",
                    password="demo",
                    student_id="demo_1",
                    fetch_timetable=False,
                    fetch_substitutions=False,
                    fetch_appointments=True,
                    ignore_info_events=True,
                )
                self.assertTrue(result_ignored["success"])
                self.assertIn("appointments", result_ignored)
                self.assertIn("excluded_info_appointments", result_ignored)
                self.assertIsInstance(result_ignored["excluded_info_appointments"], list)

        asyncio.run(run_test())

    def test_portal_ignore_info_events_filter(self):
        """Test filtering out 'event-info' non-exam appointments while preserving exams and warning/important events."""
        from custom_components.school_grades.portal import parse_appointments
        from custom_components.school_grades.storage import SchoolGradesData
        from datetime import date, timedelta

        raw_events = [
            {
                "id": 1,
                "title": "Schulfest der gesamten Schule",
                "class": "event-info",
                "start": (date.today() + timedelta(days=2)).isoformat(),
            },
            {
                "id": 2,
                "title": "Vokabeltest Englisch",
                "class": "event-info",
                "start": (date.today() + timedelta(days=3)).isoformat(),
            },
            {
                "id": 3,
                "title": "Wichtiger Elternabend",
                "class": "event-important",
                "start": (date.today() + timedelta(days=4)).isoformat(),
            },
            {
                "id": 4,
                "title": "Hitzefrei Warnung",
                "class": "event-warning",
                "start": (date.today() + timedelta(days=5)).isoformat(),
            },
            {
                "id": 5,
                "title": "Vergangener Termin",
                "class": "event-important",
                "start": (date.today() - timedelta(days=5)).isoformat(),
            },
        ]

        # 1. With ignore_info_events=False: all 5 are parsed
        all_parsed = parse_appointments(raw_events, ignore_info_events=False)
        self.assertEqual(len(all_parsed), 5)

        # 2. With ignore_info_events=True: ALL event-info appointments are strictly ignored!
        filtered = parse_appointments(raw_events, ignore_info_events=True)
        self.assertEqual(len(filtered), 3)
        titles = [e["title"] for e in filtered]
        self.assertNotIn("Schulfest der gesamten Schule", titles)
        self.assertNotIn("Vokabeltest Englisch", titles)
        self.assertIn("Wichtiger Elternabend", titles)
        self.assertIn("Hitzefrei Warnung", titles)
        self.assertIn("Vergangener Termin", titles)

        # 3. Test storage integration and retroactive re-filtering
        data = SchoolGradesData("Max")
        data.set_portal_settings(enabled=True, ignore_info_events=False)
        data.set_portal_appointments(all_parsed)
        self.assertEqual(len(data.portal_appointments), 5)

        # Update settings to ignore info events -> strictly re-filters all event-info appointments
        data.set_portal_settings(enabled=True, ignore_info_events=True)
        self.assertEqual(len(data.portal_appointments), 3)
        self.assertNotIn("Schulfest der gesamten Schule", [e["title"] for e in data.portal_appointments])
        self.assertNotIn("Vokabeltest Englisch", [e["title"] for e in data.portal_appointments])

        # 4. Test only_upcoming in get_portal_appointments
        upcoming = data.get_portal_appointments(only_upcoming=True)
        upcoming_titles = [e["title"] for e in upcoming]
        self.assertNotIn("Vergangener Termin", upcoming_titles)
        self.assertNotIn("Vokabeltest Englisch", upcoming_titles)
        self.assertIn("Wichtiger Elternabend", upcoming_titles)
        self.assertIn("Hitzefrei Warnung", upcoming_titles)


class TestNotificationServicesAndFormatting(unittest.TestCase):
    """Test suite for notification settings, deduplication, filtering, and message formatting."""

    def test_notification_settings_storage_and_serialization(self):
        """Test storing, serializing and deserializing notification settings."""
        data = SchoolGradesData("Max")
        self.assertEqual(data.notify_entities, [])
        self.assertTrue(data.notify_on_entfall)
        self.assertTrue(data.notify_on_vertretung)
        self.assertEqual(data.notified_substitutions, [])

        # Update settings
        changed = data.set_notification_settings(
            notify_entities=["notify.mobile_app_papa", "notify.mobile_app_mama"],
            notify_on_entfall=True,
            notify_on_vertretung=False,
        )
        self.assertTrue(changed)
        self.assertEqual(data.notify_entities, ["notify.mobile_app_papa", "notify.mobile_app_mama"])
        self.assertTrue(data.notify_on_entfall)
        self.assertFalse(data.notify_on_vertretung)

        # Calling again with identical settings should return False
        self.assertFalse(data.set_notification_settings(
            notify_entities=["notify.mobile_app_papa", "notify.mobile_app_mama"],
            notify_on_entfall=True,
            notify_on_vertretung=False,
        ))

        # Test to_dict and restoration
        d = data.to_dict()
        self.assertEqual(d["notify_entities"], ["notify.mobile_app_papa", "notify.mobile_app_mama"])
        self.assertTrue(d["notify_on_entfall"])
        self.assertFalse(d["notify_on_vertretung"])

        data2 = SchoolGradesData("Max", d)
        self.assertEqual(data2.notify_entities, ["notify.mobile_app_papa", "notify.mobile_app_mama"])
        self.assertTrue(data2.notify_on_entfall)
        self.assertFalse(data2.notify_on_vertretung)

    def test_substitution_signature_and_pruning(self):
        """Test signature generation, deduplication tracking, and 14-day pruning."""
        data = SchoolGradesData("Max")
        entry = {
            "lesson": "2",
            "subject": "Mathematik",
            "subject_resolved": "Mathematik",
            "kind": "entfall",
            "substitute": "",
            "room": "",
            "info": "Krankheit",
        }
        sig = data.compute_substitution_signature("2026-11-05", entry)
        self.assertEqual(sig, "2026-11-05|2|mathematik|entfall|||krankheit")

        data.mark_substitutions_notified([sig])
        self.assertIn(sig, data.notified_substitutions)

        # Test pruning: add signature older than 14 days
        from datetime import date as dt_date, timedelta
        old_date = (dt_date.today() - timedelta(days=20)).isoformat()
        old_sig = f"{old_date}|1|deutsch|entfall|||"
        data.notified_substitutions.append(old_sig)

        recent_date = (dt_date.today() - timedelta(days=2)).isoformat()
        recent_sig = f"{recent_date}|3|englisch|vertretung|schmidt|r101|"
        data.mark_substitutions_notified([recent_sig])

        # old_sig should have been pruned, recent_sig and sig should remain
        self.assertNotIn(old_sig, data.notified_substitutions)
        self.assertIn(recent_sig, data.notified_substitutions)

    def test_get_new_substitutions_to_notify_filtering(self):
        """Test filtering substitutions by child relevance, trigger checkboxes, and deduplication."""
        from datetime import date as dt_date, timedelta
        today_iso = dt_date.today().isoformat()
        tomorrow_iso = (dt_date.today() + timedelta(days=1)).isoformat()
        past_iso = (dt_date.today() - timedelta(days=2)).isoformat()

        data = SchoolGradesData("Max")
        subst_data = {
            "available": True,
            "stand": "Heute 07:30",
            "days": [
                {
                    "date": today_iso,
                    "entries": [
                        {
                            "lesson": "1",
                            "subject": "Mathematik",
                            "kind": "entfall",
                            "applies_to_child": True,
                            "info": "Krank",
                        },
                        {
                            "lesson": "2",
                            "subject": "Latein",
                            "kind": "entfall",
                            "applies_to_child": False,  # Not child's course
                            "info": "Entfällt",
                        },
                        {
                            "lesson": "3",
                            "subject": "Deutsch",
                            "kind": "vertretung",
                            "substitute": "Hr. Weber",
                            "room": "R102",
                            "applies_to_child": True,
                            "info": "Stillarbeit",
                        },
                    ],
                },
                {
                    "date": tomorrow_iso,
                    "entries": [
                        {
                            "lesson": "4",
                            "subject": "Englisch",
                            "kind": "raum",
                            "room": "R205",
                            "applies_to_child": True,
                            "info": "Raumtausch",
                        },
                    ],
                },
                {
                    "date": past_iso,
                    "entries": [
                        {
                            "lesson": "1",
                            "subject": "Physik",
                            "kind": "entfall",
                            "applies_to_child": True,
                        },
                    ],
                },
            ],
        }
        data.portal_substitutions = subst_data

        # 1. Without notify entities configured -> nothing returned
        data.notify_entities = []
        self.assertEqual(data.get_new_substitutions_to_notify(), {})

        # 2. With notify entities configured and both triggers enabled
        data.notify_entities = ["notify.mobile_app_papa"]
        data.notify_on_entfall = True
        data.notify_on_vertretung = True

        to_notify = data.get_new_substitutions_to_notify()
        self.assertIn(today_iso, to_notify)
        self.assertIn(tomorrow_iso, to_notify)
        self.assertNotIn(past_iso, to_notify)  # Past dates must be skipped

        today_entries = to_notify[today_iso]
        # Only relevant entries: lesson 1 (Math) and lesson 3 (German), but NOT lesson 2 (Latin)
        self.assertEqual(len(today_entries), 2)
        subjects = [e["subject"] for e in today_entries]
        self.assertIn("Mathematik", subjects)
        self.assertIn("Deutsch", subjects)
        self.assertNotIn("Latein", subjects)

        # 3. Only notify_on_entfall enabled -> no vertretung or raum
        data.notify_on_entfall = True
        data.notify_on_vertretung = False
        to_notify_entfall = data.get_new_substitutions_to_notify()
        self.assertIn(today_iso, to_notify_entfall)
        self.assertNotIn(tomorrow_iso, to_notify_entfall)  # Tomorrow only has raum
        self.assertEqual(len(to_notify_entfall[today_iso]), 1)
        self.assertEqual(to_notify_entfall[today_iso][0]["subject"], "Mathematik")

        # 4. Only notify_on_vertretung enabled -> no entfall
        data.notify_on_entfall = False
        data.notify_on_vertretung = True
        to_notify_vert = data.get_new_substitutions_to_notify()
        self.assertIn(today_iso, to_notify_vert)
        self.assertIn(tomorrow_iso, to_notify_vert)
        self.assertEqual(len(to_notify_vert[today_iso]), 1)
        self.assertEqual(to_notify_vert[today_iso][0]["subject"], "Deutsch")
        self.assertEqual(len(to_notify_vert[tomorrow_iso]), 1)
        self.assertEqual(to_notify_vert[tomorrow_iso][0]["subject"], "Englisch")

        # 5. Deduplication: mark notified
        data.notify_on_entfall = True
        data.notify_on_vertretung = True
        all_new = data.get_new_substitutions_to_notify()
        signatures = [e["_signature"] for day in all_new.values() for e in day]
        data.mark_substitutions_notified(signatures)

        # Next check should be empty!
        self.assertEqual(data.get_new_substitutions_to_notify(), {})

    def test_format_substitution_notification_message(self):
        """Test message text and title formatting for cancellation and substitution notifications."""
        format_msg = portal_mod.format_substitution_notification_message
        from datetime import date as dt_date, timedelta
        today_iso = dt_date.today().isoformat()
        tomorrow_iso = (dt_date.today() + timedelta(days=1)).isoformat()

        # Case 1: Empty input
        title, msg = format_msg("Max", {})
        self.assertEqual(title, "")
        self.assertEqual(msg, "")

        # Case 2: Only cancellations (Unterrichtsausfall)
        grouped_entfall = {
            today_iso: [
                {
                    "lesson": "1",
                    "subject": "Mathematik",
                    "kind": "entfall",
                    "info": "Krankheit",
                },
                {
                    "lesson": "2",
                    "subject": "Mathematik",
                    "kind": "entfall",
                    "info": "",
                },
            ]
        }
        title, body = format_msg("Max", grouped_entfall)
        self.assertIn("🎓 Unterrichtsausfall (Max)", title)
        self.assertIn("Heute", body)
        self.assertIn("1. Std: Mathematik — Entfällt (Krankheit)", body)
        self.assertIn("2. Std: Mathematik — Entfällt", body)

        # Case 3: Only substitutions (Vertretungsplan)
        grouped_vert = {
            tomorrow_iso: [
                {
                    "lesson": "3",
                    "subject": "Deutsch",
                    "kind": "vertretung",
                    "substitute": "Fr. Schmidt",
                    "room": "R102",
                    "info": "Stillarbeit",
                },
                {
                    "lesson": "4",
                    "subject": "Englisch",
                    "kind": "raum",
                    "room": "R205",
                    "info": "",
                },
            ]
        }
        title, body = format_msg("Emma", grouped_vert)
        self.assertIn("🔄 Vertretungsplan (Emma)", title)
        self.assertIn("Morgen", body)
        self.assertIn("3. Std: Deutsch — Vertretung (durch Fr. Schmidt, in R102, Stillarbeit)", body)
        self.assertIn("4. Std: Englisch — Raumänderung → R205", body)

        # Case 4: Both cancellations and substitutions (Stundenplan-Änderung)
        grouped_both = {
            today_iso: [
                {
                    "lesson": "1",
                    "subject": "Mathematik",
                    "kind": "entfall",
                    "info": "Lehrkraft abwesend",
                },
                {
                    "lesson": "2",
                    "subject": "Physik",
                    "kind": "vertretung",
                    "substitute": "Hr. Meyer",
                    "room": "Phy-Saal",
                    "info": "",
                },
            ]
        }
        title, body = format_msg("Max", grouped_both)
        self.assertIn("📢 Stundenplan-Änderung (Max)", title)
        self.assertIn("1. Std: Mathematik — Entfällt (Lehrkraft abwesend)", body)
        self.assertIn("2. Std: Physik — Vertretung (durch Hr. Meyer, in Phy-Saal)", body)


class TestSubstitutionPlanParsingLayouts(unittest.TestCase):
    """Tests for header-based column mapping of the substitution plan (layout differs per school)."""

    HTML_6COL = """
    <div id="asam_content"><div class="main_center">
      <div class="list bold full_width text_center">Mo., 09.11.2026 - KW 46</div>
      <table class="table">
        <tr class="vp_plan_head"><td class="table_header">Std.</td><td class="table_header">Betrifft.</td><td class="table_header">Vertretung</td><td class="table_header">Fach</td><td class="table_header">Raum</td><td class="table_header">Info</td></tr>
        <tr class="liste_grau"><td>1.</td><td>abc</td><td>xyz</td><td><s>M</s> D</td><td>R102</td><td>Stillarbeit</td></tr>
        <tr class="liste_weiss"><td>2.</td><td>def</td><td>&nbsp;</td><td>Geo</td><td>1</td><td>entfällt</td></tr>
      </table>
    </div></div>
    """

    HTML_5COL = """
    <div id="asam_content"><div class="main_center">
      <div class="list bold full_width text_center">Di., 10.11.2026 - KW 46</div>
      <table class="table">
        <tr class="vp_plan_head"><td class="table_header">Std.</td><td class="table_header">Betrifft.</td><td class="table_header">Vertretung</td><td class="table_header">Raum</td><td class="table_header">Info</td></tr>
        <tr><td>3.</td><td>5a M</td><td>Fr. Schmidt</td><td>R205</td><td>Aufgaben</td></tr>
      </table>
    </div></div>
    """

    HTML_LEGACY_NOHEAD = """
    <div id="asam_content"><div class="main_center">
      <div class="list">Mi, 11.11.2026</div>
      <table class="table-striped">
        <tr><td>5</td><td>LehrerA</td><td>VertretungB</td><td><span>Sm</span> <span>Sm</span></td><td>TH1</td><td>Vertretung</td></tr>
      </table>
    </div></div>
    """

    def test_map_substitution_columns(self):
        m = portal_mod.map_substitution_columns(["Std.", "Betrifft.", "Vertretung", "Fach", "Raum", "Info"])
        self.assertEqual(m.get("lesson"), 0)
        self.assertEqual(m.get("teacher"), 1)
        self.assertEqual(m.get("substitute"), 2)
        self.assertEqual(m.get("subject"), 3)
        self.assertEqual(m.get("room"), 4)
        self.assertEqual(m.get("info"), 5)

        m5 = portal_mod.map_substitution_columns(["Std.", "Betrifft.", "Vertretung", "Raum", "Info"])
        self.assertNotIn("subject", m5)
        self.assertEqual(m5.get("room"), 3)
        self.assertEqual(m5.get("info"), 4)

    def test_parse_6col_layout_with_struck_subject(self):
        for use_bs4 in (True, False):
            old_bs4 = portal_mod.bs4
            portal_mod.bs4 = __import__("bs4") if use_bs4 else None
            try:
                r = portal_mod.parse_substitutions(self.HTML_6COL)
            finally:
                portal_mod.bs4 = old_bs4
            self.assertTrue(r["available"])
            entries = r["days"][0]["entries"]
            self.assertEqual(len(entries), 2)  # header row must be skipped
            e1, e2 = entries
            self.assertEqual(e1["lesson"], "1")
            self.assertEqual(e1["subject"], "D")  # struck-through old subject removed
            self.assertEqual(e1.get("old_subject"), "M")
            self.assertEqual(e1["kind"], "vertretung")
            self.assertEqual(e2["kind"], "entfall")  # "entfällt" in info
            self.assertEqual(e2["substitute"], "")  # &nbsp; normalized to empty

    def test_parse_5col_layout_subject_from_betrifft(self):
        r = portal_mod.parse_substitutions(self.HTML_5COL)
        self.assertTrue(r["available"])
        entries = r["days"][0]["entries"]
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertEqual(e["lesson"], "3")
        # No dedicated Fach column: subject folded into Betrifft cell
        self.assertEqual(e["subject"], "5a M")
        self.assertEqual(e["room"], "R205")
        self.assertEqual(e["info"], "Aufgaben")

    def test_parse_legacy_layout_without_header(self):
        r = portal_mod.parse_substitutions(self.HTML_LEGACY_NOHEAD)
        self.assertTrue(r["available"])
        entries = r["days"][0]["entries"]
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertEqual(e["lesson"], "5")
        self.assertEqual(e["subject"], "Sm")  # duplicate spans deduped
        self.assertEqual(e["room"], "TH1")

    def test_relevance_with_subject_from_betrifft(self):
        child = SchoolGradesData("Felix")
        child._subjects = ["Mathematik", "Deutsch", "Sport"]
        child.subject_aliases = {"Mathematik": ["M", "Ma"]}
        # subject "5a M" comes from a Betrifft cell: token "M" must match the alias
        self.assertTrue(child.is_substitution_relevant_for_child({"subject": "5a M", "lesson": "3"}))
        self.assertFalse(child.is_substitution_relevant_for_child({"subject": "5a F", "lesson": "3"}))

    def test_notification_flow_with_parsed_5col(self):
        """End-to-end: parse 5-col HTML, store, and expect a pending notification."""
        from datetime import date as dt_date, timedelta
        today_iso = dt_date.today().isoformat()
        html = self.HTML_5COL.replace("Di., 10.11.2026", "X., " + dt_date.today().strftime("%d.%m.%Y"))
        r = portal_mod.parse_substitutions(html)
        data = SchoolGradesData("Emma")
        data._subjects = ["Mathematik"]
        data.subject_aliases = {"Mathematik": ["M"]}
        data.notify_entities = ["notify.mobile_app_mama"]
        data.notify_on_entfall = True
        data.notify_on_vertretung = True
        data.set_portal_substitutions(r)
        entries = data.get_substitutions_for_date(today_iso)
        self.assertEqual(len(entries), 1)
        self.assertTrue(entries[0]["applies_to_child"])
        grouped = data.get_new_substitutions_to_notify()
        self.assertIn(today_iso, grouped)
        self.assertEqual(len(grouped[today_iso]), 1)


class TestDayLevelSubstitutionComments(unittest.TestCase):
    """Day-level comments like 'Allg. Schulschluss' / 'Unterrichtsende' must be captured as kind='info'."""

    HTML_DAY_COMMENTS = """
    <div id="asam_content"><div class="main_center">
      <div class="list bold full_width text_center">Mo., 09.11.2026 - KW 46, Allg. Schulschluss 12:00 Uhr</div>
      <div class="info">Unterrichtsende nach der 6. Stunde</div>
      <table class="table">
        <tr class="vp_plan_head"><td class="table_header">Std.</td><td class="table_header">Betrifft.</td><td class="table_header">Vertretung</td><td class="table_header">Fach</td><td class="table_header">Raum</td><td class="table_header">Info</td></tr>
        <tr><td colspan="6" class="text_center">Elternsprechstunde entfällt heute</td></tr>
        <tr class="liste_grau"><td>1.</td><td>abc</td><td>xyz</td><td>D</td><td>R102</td><td>Stillarbeit</td></tr>
      </table>
    </div></div>
    """

    def test_day_comments_captured_as_info(self):
        for use_bs4 in (True, False):
            old_bs4 = portal_mod.bs4
            portal_mod.bs4 = __import__("bs4") if use_bs4 else None
            try:
                r = portal_mod.parse_substitutions(self.HTML_DAY_COMMENTS)
            finally:
                portal_mod.bs4 = old_bs4
            self.assertTrue(r["available"])
            entries = r["days"][0]["entries"]
            infos = [e for e in entries if e.get("kind") == "info"]
            infos_text = " | ".join(e.get("info", "") for e in infos)
            self.assertIn("Allg. Schulschluss 12:00 Uhr", infos_text)
            self.assertIn("Unterrichtsende nach der 6. Stunde", infos_text)
            self.assertIn("Elternsprechstunde entfällt heute", infos_text)
            for e in infos:
                self.assertEqual(e["lesson"], "")
            # the real substitution row is still parsed
            rows = [e for e in entries if e.get("kind") != "info"]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["lesson"], "1")
            self.assertEqual(rows[0]["subject"], "D")

    def test_info_included_even_when_both_switches_off(self):
        from datetime import date as dt_date
        today_iso = dt_date.today().isoformat()
        html = self.HTML_DAY_COMMENTS.replace("Mo., 09.11.2026", "X., " + dt_date.today().strftime("%d.%m.%Y"))
        r = portal_mod.parse_substitutions(html)
        data = SchoolGradesData("Emma")
        data._subjects = ["Deutsch"]
        data.subject_aliases = {"Deutsch": ["D"]}
        data.notify_entities = ["notify.mobile_app_mama"]
        data.notify_on_entfall = False
        data.notify_on_vertretung = False  # both off: only info entries should remain
        data.set_portal_substitutions(r)
        grouped = data.get_new_substitutions_to_notify()
        self.assertIn(today_iso, grouped)
        kinds = [e["kind"] for e in grouped[today_iso]]
        self.assertTrue(kinds)
        self.assertTrue(all(k == "info" for k in kinds))

    def test_info_in_notification_message(self):
        from datetime import date as dt_date
        today_iso = dt_date.today().isoformat()
        grouped = {
            today_iso: [
                {"lesson": "", "kind": "info", "info": "Allg. Schulschluss 12:00 Uhr"},
            ]
        }
        title, body = portal_mod.format_substitution_notification_message("Max", grouped)
        self.assertIn("Hinweis (Max)", title)
        self.assertIn("ℹ️ Allg. Schulschluss 12:00 Uhr", body)
        self.assertNotIn("Std:", body)

        # mixed: info + entfall -> combined title, info line without lesson
        grouped2 = {
            today_iso: [
                {"lesson": "", "kind": "info", "info": "Unterrichtsende nach der 6. Stunde"},
                {"lesson": "2", "subject": "Mathematik", "kind": "entfall", "info": "Krank"},
            ]
        }
        title2, body2 = portal_mod.format_substitution_notification_message("Max", grouped2)
        self.assertIn("Stundenplan-Änderung (Max)", title2)
        self.assertIn("ℹ️ Unterrichtsende nach der 6. Stunde", body2)
        self.assertIn("2. Std: Mathematik — Entfällt (Krank)", body2)


class TestSubstitutionKindDetection(unittest.TestCase):
    """kind detection: 'Hitzefrei'/'Schulfrei' count as entfall, day comments as info."""

    def test_kind_detection(self):
        sk = portal_mod.substitution_kind
        self.assertEqual(sk({"substitute": "", "subject": "M", "room": "", "info": "entfällt"}), "entfall")
        self.assertEqual(sk({"substitute": "", "subject": "M", "room": "", "info": "Hitzefrei"}), "entfall")
        self.assertEqual(sk({"substitute": "", "subject": "M", "room": "", "info": "Schulfrei ab 10 Uhr"}), "entfall")
        self.assertEqual(sk({"substitute": "---", "subject": "M", "room": "", "info": ""}), "entfall")
        self.assertEqual(sk({"substitute": "xyz", "subject": "D", "room": "R102", "info": "Stillarbeit"}), "vertretung")
        self.assertEqual(sk({"substitute": "", "subject": "D", "room": "R205", "info": "Raumänderung"}), "raum")


class TestRealWorldVertretungsplan(unittest.TestCase):
    """Real-world Eltern-Portal page (Gymnasium, class 5E): 6-col header, nested comment div,
    Stand line with class 'list', trailing class-division table."""

    HTML = """
    <div class="" id="asam_content">
      <h2>Vertretungsplan der Klasse 5E</h2><div class="main_center"><div class="list bold full_width text_center">Mo., 09.11.2026 - KW 46</div><div class="main_center"><p class="pull-left">Klasse 7C: Zammgraufft in 323<br><br>Q12 ev. Religion:<br>Klausur findet heute bei Herrn Bazanov in R. C13 statt!<br></p></div><table class="table"><tbody><tr class="vp_plan_head"><td class="table_header text-center">Std.</td><td class="table_header text-center">Betrifft</td><td class="table_header text-center">Vertretung</td><td class="table_header text-center">Fach</td><td class="table_header text-center">Raum</td><td class="table_header text-center">Info</td></tr><tr class="liste_grau"><td class="text_center">3.</td><td class="text_center">KUB</td><td class="text_center">GAV</td><td class="text_center">M</td><td class="text_center">313</td><td class="text_center">Vertretung</td></tr></tbody></table><div class="list bold full_width text_center">Di., 10.11.2026 - KW 46</div><div class="main_center"><p class="pull-left">1. Stunde: Verfassungsviertelstunde<br><br>Klasse 7C: Zammgraufft in 323<br><br>morgen: Treffen der Bunker-Buddies um 13:45 Uhr<br>in 234!<br></p></div><table class="table"><tbody><tr class="vp_plan_head"><td class="table_header text-center">Std.</td><td class="table_header text-center">Betrifft</td><td class="table_header text-center">Vertretung</td><td class="table_header text-center">Fach</td><td class="table_header text-center">Raum</td><td class="table_header text-center">Info</td></tr><tr class="liste_grau"><td class="text_center">6.</td><td class="text_center">KUB</td><td class="text_center">TEK</td><td class="text_center">M</td><td class="text_center">313</td><td class="text_center">anstelle Klasse 7C (6. Std.)</td></tr></tbody></table><div class="list full_width">Stand:&nbsp;09.11.2026&nbsp;16:40:00</div><p class="pull-left">Der hier dargestellte Vertretungsplan ist unverbindlich.</p></div><hr><table class="" width="100%" border="0"><tbody><tr><td><b>Mitglied in Klassenteilungen</b></td></tr><tr><td valign="top">5_Eth_5CE_STX, Ethik<br>5_S_5CE_RÄD, Sport<br></td></tr></tbody></table>
    </div>
    """

    def test_real_world_parse(self):
        for use_bs4 in (True, False):
            old_bs4 = portal_mod.bs4
            portal_mod.bs4 = __import__("bs4") if use_bs4 else None
            try:
                r = portal_mod.parse_substitutions(self.HTML)
            finally:
                portal_mod.bs4 = old_bs4
            self.assertTrue(r["available"])
            self.assertEqual(r["stand"], "09.11.2026 16:40:00")
            # exactly 2 days: the "Stand:" list-div must not create a bogus day
            self.assertEqual([d["date"] for d in r["days"]], ["2026-11-09", "2026-11-10"])
            day1 = r["days"][0]["entries"]
            kinds = [e["kind"] for e in day1]
            self.assertEqual(kinds.count("info"), 3)
            self.assertEqual(kinds.count("vertretung"), 1)
            sub = [e for e in day1 if e["kind"] == "vertretung"][0]
            self.assertEqual(sub["lesson"], "3")
            self.assertEqual(sub["subject"], "M")
            self.assertEqual(sub["teacher"], "KUB")
            self.assertEqual(sub["substitute"], "GAV")
            self.assertEqual(sub["room"], "313")
            # comment lines split per <br>
            infos = [e["info"] for e in day1 if e["kind"] == "info"]
            self.assertIn("Klasse 7C: Zammgraufft in 323", infos)
            self.assertIn("Q12 ev. Religion:", infos)
            self.assertIn("Klausur findet heute bei Herrn Bazanov in R. C13 statt!", infos)
            # no leakage from the class-division table
            all_text = " ".join(e.get("info", "") for d in r["days"] for e in d["entries"])
            self.assertNotIn("Mitglied in Klassenteilungen", all_text)
            self.assertNotIn("5_Eth_5CE_STX", all_text)
            self.assertNotIn("16:40:00", all_text)

    def test_real_world_class_filter(self):
        r = portal_mod.parse_substitutions(self.HTML)
        data = SchoolGradesData("Monika")
        data.grade_level = "5E"
        data._subjects = ["Mathematik", "Ethik", "Sport", "Englisch"]
        data.subject_aliases = {"Mathematik": ["M", "Ma"]}
        data.set_portal_substitutions(r)
        day1 = data.portal_substitutions["days"][0]["entries"]
        by_info = {e.get("info", ""): e.get("applies_to_child") for e in day1 if e["kind"] == "info"}
        self.assertFalse(by_info.get("Klasse 7C: Zammgraufft in 323"))
        self.assertFalse(by_info.get("Q12 ev. Religion:"))
        self.assertTrue(by_info.get("Klausur findet heute bei Herrn Bazanov in R. C13 statt!"))
        sub = [e for e in day1 if e["kind"] == "vertretung"][0]
        self.assertTrue(sub["applies_to_child"])


class TestRecorderAttributesAndDefensivePortalJson(unittest.TestCase):
    """Tests for Recorder _unrecorded_attributes and defensive portal appointments JSON handling."""

    def test_sensor_unrecorded_attributes_config(self):
        """Verify sensors exclude extra attributes from recorder while keeping live values & panel attributes."""
        import types
        from unittest.mock import patch

        MATCH_ALL_SENTINEL = "*"

        ha_mod = types.ModuleType("homeassistant")
        ha_components = types.ModuleType("homeassistant.components")
        ha_sensor = types.ModuleType("homeassistant.components.sensor")
        ha_config_entries = types.ModuleType("homeassistant.config_entries")
        ha_const = types.ModuleType("homeassistant.const")
        ha_core = types.ModuleType("homeassistant.core")
        ha_helpers = types.ModuleType("homeassistant.helpers")
        ha_dispatcher = types.ModuleType("homeassistant.helpers.dispatcher")
        ha_entity = types.ModuleType("homeassistant.helpers.entity")
        ha_entity_platform = types.ModuleType("homeassistant.helpers.entity_platform")
        ha_util = types.ModuleType("homeassistant.util")

        class _SensorEntity:
            pass

        class _SensorStateClass:
            MEASUREMENT = "measurement"

        ha_sensor.SensorEntity = _SensorEntity
        ha_sensor.SensorStateClass = _SensorStateClass
        ha_config_entries.ConfigEntry = object
        ha_const.MATCH_ALL = MATCH_ALL_SENTINEL
        ha_core.HomeAssistant = object
        ha_core.callback = lambda fn: fn
        ha_dispatcher.async_dispatcher_connect = lambda *args, **kwargs: (lambda: None)
        ha_entity.DeviceInfo = dict
        ha_entity_platform.AddEntitiesCallback = object
        ha_util.slugify = lambda value: str(value).lower().replace(" ", "_")

        stub_modules = {
            "homeassistant": ha_mod,
            "homeassistant.components": ha_components,
            "homeassistant.components.sensor": ha_sensor,
            "homeassistant.config_entries": ha_config_entries,
            "homeassistant.const": ha_const,
            "homeassistant.core": ha_core,
            "homeassistant.helpers": ha_helpers,
            "homeassistant.helpers.dispatcher": ha_dispatcher,
            "homeassistant.helpers.entity": ha_entity,
            "homeassistant.helpers.entity_platform": ha_entity_platform,
            "homeassistant.util": ha_util,
        }
        if "custom_components" not in sys.modules:
            cc_pkg = types.ModuleType("custom_components")
            cc_pkg.__path__ = [str(project_root / "custom_components")]
            stub_modules["custom_components"] = cc_pkg
        if "custom_components.school_grades" not in sys.modules:
            sg_pkg = types.ModuleType("custom_components.school_grades")
            sg_pkg.__path__ = [str(project_root / "custom_components" / "school_grades")]
            stub_modules["custom_components.school_grades"] = sg_pkg

        with patch.dict(sys.modules, stub_modules):
            sensor_spec = importlib.util.spec_from_file_location(
                "custom_components.school_grades.sensor",
                project_root / "custom_components" / "school_grades" / "sensor.py",
            )
            sensor_mod = importlib.util.module_from_spec(sensor_spec)
            sensor_spec.loader.exec_module(sensor_mod)

        TotalSensor = sensor_mod.SchoolGradeTotalSensor
        SubjectSensor = sensor_mod.SchoolGradeSubjectSensor

        self.assertIsInstance(TotalSensor._unrecorded_attributes, frozenset)
        self.assertIn(MATCH_ALL_SENTINEL, TotalSensor._unrecorded_attributes)
        self.assertIsInstance(SubjectSensor._unrecorded_attributes, frozenset)
        self.assertIn(MATCH_ALL_SENTINEL, SubjectSensor._unrecorded_attributes)

        data = SchoolGradesData("Richard")
        data.add_grade("Mathematik", 2.0, 2.0, "Schulaufgabe")
        data.update_timetable_cell("slot_1", "monday", "Mathematik", "R101", "Hr. Meyer")
        data.set_portal_settings(
            enabled=True,
            school="demo-gym",
            username="eltern@example.com",
            student_id="42",
            student_name="Richard M.",
        )
        data.set_portal_appointments([
            {
                "id": "1",
                "title": "Schulaufgabe in Mathematik",
                "date": "2026-12-20",
                "start": "2026-12-20T08:00:00",
                "end": "2026-12-20T09:00:00",
                "class": "event-important",
                "is_exam": True,
                "subject": "Mathematik",
            }
        ])
        data.set_portal_substitutions({"available": True, "stand": "15.12.2026", "days": []})
        data.set_subject_aliases({"Mathematik": ["M", "Ma"]})
        data.set_notification_settings(["notify.mobile_app_papa"], True, True)

        class _FakeStorage:
            def __init__(self, d):
                self.child_name = d.child_name
                self.data = d

        fake_storage = _FakeStorage(data)
        total_sensor = TotalSensor(fake_storage, "entry_1")
        subj_sensor = SubjectSensor(fake_storage, "entry_1", "Mathematik")

        self.assertEqual(total_sensor.native_value, 2.0)
        self.assertEqual(subj_sensor.native_value, 2.0)

        total_attrs = total_sensor.extra_state_attributes
        for expected_key in (
            "kind_name",
            "timetable",
            "upcoming_events",
            "portal_appointments",
            "portal_exams",
            "portal_substitutions",
            "subject_aliases",
            "subjects_summary",
            "prepared_subjects",
            "notify_entities",
            "portal_school",
            "portal_username",
        ):
            self.assertIn(expected_key, total_attrs)

        subj_attrs = subj_sensor.extra_state_attributes
        for expected_key in (
            "kind_name",
            "subject_name",
            "grade_count",
            "grades",
            "section_visibility",
        ):
            self.assertIn(expected_key, subj_attrs)
        self.assertEqual(subj_attrs["grade_count"], 1)

    def test_decode_appointments_payload_defensive(self):
        """Verify decode_appointments_payload handles BOM, HTML, empty, scalar, and HTTP error payloads."""
        decode = portal_mod.decode_appointments_payload

        # Valid JSON dict with UTF-8 BOM and text/html PHP Content-Type
        payload, err = decode(
            '\ufeff  {"success": 1, "result": [{"id": "1", "title": "Test"}]}  ',
            content_type="text/html; charset=utf-8",
            status=200,
        )
        self.assertIsNone(err)
        self.assertIsInstance(payload, dict)
        self.assertEqual(payload["success"], 1)

        # Valid JSON list
        payload_list, err_list = decode('[{"id": "1", "title": "Klausur"}]', content_type="application/json")
        self.assertIsNone(err_list)
        self.assertIsInstance(payload_list, list)

        # Empty / None / whitespace-only
        for empty_val in ("", None, "\n        \t  "):
            res, err_empty = decode(empty_val)
            self.assertIsNone(res)
            self.assertEqual(err_empty, "empty response")

        # HTML login/error page starting on line 2 column 9 (the reported real-world pattern)
        html_resp = "\n        <!DOCTYPE html><html><body>Login</body></html>"
        res_html, err_html = decode(html_resp, content_type="text/html", status=200)
        self.assertIsNone(res_html)
        self.assertIsNotNone(err_html)
        self.assertTrue(err_html.startswith("non-JSON/HTML response"))

        # Plain text PHP warning
        res_php, err_php = decode("Warning: Undefined array key 1 in /api/ws_get_termine.php", content_type="text/html")
        self.assertIsNone(res_php)
        self.assertTrue(err_php.startswith("invalid JSON:"))

        # Truncated JSON
        res_trunc, err_trunc = decode('{"success": 1, "result": [')
        self.assertIsNone(res_trunc)
        self.assertTrue(err_trunc.startswith("invalid JSON:"))

        # Non-container JSON scalars
        for scalar in ("null", "false", "0"):
            res_sc, err_sc = decode(scalar)
            self.assertIsNone(res_sc)
            self.assertTrue(err_sc.startswith("unexpected JSON payload type"))

        # Non-200 HTTP statuses
        res_503, err_503 = decode("{}", status=503)
        self.assertIsNone(res_503)
        self.assertEqual(err_503, "HTTP 503")

        res_403, err_403 = decode("Forbidden", status=403)
        self.assertIsNone(res_403)
        self.assertEqual(err_403, "HTTP 403")

    def test_parse_appointments_defensive_inputs(self):
        """Verify parse_appointments rejects HTML/whitespace/error payloads cleanly and accepts BOM JSON."""
        self.assertEqual(
            portal_mod.parse_appointments("\n        <!DOCTYPE html><html><body>Login</body></html>"),
            [],
        )
        self.assertEqual(portal_mod.parse_appointments("\n        "), [])
        self.assertEqual(
            portal_mod.parse_appointments({"success": 0, "error": "session expired"}),
            [],
        )

        bom_parsed = portal_mod.parse_appointments("\ufeff" + portal_mod.DEMO_JSON_APPOINTMENT)
        self.assertEqual(len(bom_parsed), 3)

    def test_async_fetch_child_portal_data_html_appointments_fallback(self):
        """Verify async_fetch_child_portal_data handles HTML/error responses without WARNING and uses fallback."""
        import asyncio
        from unittest.mock import AsyncMock, patch

        class _FakeResponse:
            def __init__(self, status=200, text="", content_type="text/html", headers=None):
                self.status = status
                self._text = text
                self.content_type = content_type
                self.headers = headers or {"Content-Type": content_type}

            async def text(self):
                return self._text

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return False

        class _FakeSession:
            def __init__(self, response):
                self._response = response

            def get(self, url):
                return self._response

        class _FakeStudent:
            def __init__(self, appointments=None):
                self.student_id = "123"
                self.fullname = "Max Mustermann"
                self.appointments = appointments

        async def run_cases():
            with patch.object(portal_mod, "HAVE_PYELTERNPORTAL", True), patch.object(
                portal_mod, "ElternPortalAPI"
            ) as mock_api_cls:
                mock_api = mock_api_cls.return_value
                mock_api.base_url = "https://demo.eltern-portal.org"
                mock_api.async_base_online = AsyncMock()
                mock_api.async_login_online = AsyncMock()
                mock_api.async_set_child_online = AsyncMock()
                mock_api.async_logout_online = AsyncMock()

                # 1. HTTP 200 HTML response, no fallback -> success=True, [], NO warning logs
                mock_api.students = [_FakeStudent(appointments=None)]
                sess_html = _FakeSession(
                    _FakeResponse(
                        status=200,
                        text="\n        <!DOCTYPE html><html><body>Login</body></html>",
                        content_type="text/html",
                    )
                )
                with self.assertLogs(portal_mod._LOGGER, level="DEBUG") as log_ctx:
                    res_html = await portal_mod.async_fetch_child_portal_data(
                        session=sess_html,
                        school="testgym",
                        username="u",
                        password="p",
                        student_id="123",
                        fetch_timetable=False,
                        fetch_substitutions=False,
                        fetch_appointments=True,
                    )
                self.assertTrue(res_html["success"])
                self.assertEqual(res_html["appointments"], [])
                self.assertFalse(any(r.levelname == "WARNING" for r in log_ctx.records))

                # 2. HTTP 200 HTML response WITH student.appointments fallback -> fallback parsed
                mock_api.students = [_FakeStudent(appointments=portal_mod.DEMO_JSON_APPOINTMENT)]
                res_fb = await portal_mod.async_fetch_child_portal_data(
                    session=sess_html,
                    school="testgym",
                    username="u",
                    password="p",
                    student_id="123",
                    fetch_timetable=False,
                    fetch_substitutions=False,
                    fetch_appointments=True,
                )
                self.assertTrue(res_fb["success"])
                self.assertEqual(len(res_fb["appointments"]), 3)

                # 3. HTTP 200 valid JSON with content_type='text/html' and BOM -> parsed normally
                mock_api.students = [_FakeStudent(appointments=None)]
                sess_bom_json = _FakeSession(
                    _FakeResponse(
                        status=200,
                        text="\ufeff" + portal_mod.DEMO_JSON_APPOINTMENT,
                        content_type="text/html",
                    )
                )
                res_bom = await portal_mod.async_fetch_child_portal_data(
                    session=sess_bom_json,
                    school="testgym",
                    username="u",
                    password="p",
                    student_id="123",
                    fetch_timetable=False,
                    fetch_substitutions=False,
                    fetch_appointments=True,
                )
                self.assertTrue(res_bom["success"])
                self.assertEqual(len(res_bom["appointments"]), 3)

                # 4. HTTP 500 error -> success=True, [], NO warning logs
                sess_500 = _FakeSession(
                    _FakeResponse(
                        status=500,
                        text="Internal Server Error",
                        content_type="text/html",
                    )
                )
                with self.assertLogs(portal_mod._LOGGER, level="DEBUG") as log_ctx_500:
                    res_500 = await portal_mod.async_fetch_child_portal_data(
                        session=sess_500,
                        school="testgym",
                        username="u",
                        password="p",
                        student_id="123",
                        fetch_timetable=False,
                        fetch_substitutions=False,
                        fetch_appointments=True,
                    )
                self.assertTrue(res_500["success"])
                self.assertEqual(res_500["appointments"], [])
                self.assertFalse(any(r.levelname == "WARNING" for r in log_ctx_500.records))

        asyncio.run(run_cases())


class TestPwaViewsAndCorsProxy(unittest.TestCase):
    """Tests for standalone PWA routes, manifest, icons, OAuth CORS proxy, and JS unit tests."""

    def _load_pwa_module(self):
        import types
        from unittest.mock import patch

        aiohttp_mod = types.ModuleType("aiohttp")
        web_mod = types.ModuleType("aiohttp.web")

        class _FakeResponse:
            def __init__(self, status=200, text="", body=None, headers=None):
                self.status = status
                self.text = text
                self.body = body
                self.headers = dict(headers or {})

        class _FakeHTTPFound(Exception):
            def __init__(self, location):
                self.location = location
                self.headers = {}

        class _FakeHTTPBadRequest(Exception):
            def __init__(self, text=""):
                self.text = text
                self.headers = {}

        web_mod.Response = _FakeResponse
        web_mod.StreamResponse = _FakeResponse
        web_mod.HTTPFound = _FakeHTTPFound
        web_mod.HTTPException = Exception
        web_mod.Request = object
        web_mod.Application = object
        web_mod.UrlDispatcher = object
        aiohttp_mod.web = web_mod

        ha_mod = types.ModuleType("homeassistant")
        ha_components = types.ModuleType("homeassistant.components")
        ha_http = types.ModuleType("homeassistant.components.http")
        ha_core = types.ModuleType("homeassistant.core")
        ha_helpers = types.ModuleType("homeassistant.helpers")
        ha_helpers_http = types.ModuleType("homeassistant.helpers.http")

        class _FakeHomeAssistantView:
            url = ""
            name = ""
            requires_auth = True

        ha_http.HomeAssistantView = _FakeHomeAssistantView
        ha_core.HomeAssistant = object
        ha_helpers_http.request_handler_factory = lambda hass, view, handler: handler

        stubs = {
            "aiohttp": aiohttp_mod,
            "aiohttp.web": web_mod,
            "homeassistant": ha_mod,
            "homeassistant.components": ha_components,
            "homeassistant.components.http": ha_http,
            "homeassistant.core": ha_core,
            "homeassistant.helpers": ha_helpers,
            "homeassistant.helpers.http": ha_helpers_http,
        }
        if "custom_components" not in sys.modules:
            cc_pkg = types.ModuleType("custom_components")
            cc_pkg.__path__ = [str(project_root / "custom_components")]
            stubs["custom_components"] = cc_pkg
        if "custom_components.school_grades" not in sys.modules:
            sg_pkg = types.ModuleType("custom_components.school_grades")
            sg_pkg.__path__ = [str(project_root / "custom_components" / "school_grades")]
            stubs["custom_components.school_grades"] = sg_pkg

        with patch.dict(sys.modules, stubs):
            spec = importlib.util.spec_from_file_location(
                "custom_components.school_grades.pwa",
                project_root / "custom_components" / "school_grades" / "pwa.py",
            )
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        return mod, web_mod

    def test_resolve_pwa_asset_and_traversal_protection(self):
        pwa_mod, _ = self._load_pwa_module()
        frontend_dir = project_root / "custom_components" / "school_grades" / "frontend"
        pwa_dir = frontend_dir / "pwa"

        idx = pwa_mod.resolve_pwa_asset(frontend_dir, pwa_dir, "index.html")
        self.assertIsNotNone(idx)
        self.assertEqual(idx[0].name, "index.html")
        self.assertEqual(idx[2], "no-cache")

        sw = pwa_mod.resolve_pwa_asset(frontend_dir, pwa_dir, "sw.js")
        self.assertIsNotNone(sw)
        self.assertEqual(sw[3].get("Service-Worker-Allowed"), "/schulnoten-app/")

        panel = pwa_mod.resolve_pwa_asset(frontend_dir, pwa_dir, "school-grades-panel.js")
        self.assertIsNotNone(panel)
        self.assertEqual(panel[0], (frontend_dir / "school-grades-panel.js").resolve())

        for bad_path in ("", "/etc/passwd", "\\windows\\win.ini", "../school-grades-panel.js", "a\x00b", "missing.js"):
            self.assertIsNone(pwa_mod.resolve_pwa_asset(frontend_dir, pwa_dir, bad_path))

    def test_manifests_and_icon_dimensions(self):
        import struct

        pwa_mod, _ = self._load_pwa_module()
        same_origin = json.loads(pwa_mod.build_same_origin_manifest().decode("utf-8"))
        self.assertEqual(same_origin["id"], "/schulnoten-app/")
        self.assertEqual(same_origin["start_url"], "/schulnoten-app/")
        self.assertEqual(same_origin["scope"], "/schulnoten-app/")
        self.assertEqual(same_origin["display"], "standalone")

        pwa_dir = project_root / "custom_components" / "school_grades" / "frontend" / "pwa"
        hosted = json.loads((pwa_dir / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(hosted["id"], "/")
        self.assertEqual(hosted["start_url"], "/")
        self.assertEqual(hosted["scope"], "/")

        for fname, expected in (
            ("pwa-192x192.png", (192, 192)),
            ("pwa-512x512.png", (512, 512)),
            ("apple-touch-icon.png", (180, 180)),
        ):
            data = (pwa_dir / fname).read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            dims = struct.unpack(">II", data[16:24])
            self.assertEqual(dims, expected, f"Unexpected dimensions for {fname}: {dims}")

    def test_oauth_cors_proxy_register_options_and_post(self):
        import asyncio
        import types
        from unittest.mock import patch

        pwa_mod, web_mod = self._load_pwa_module()

        class _FakeReq:
            def __init__(self, headers=None, scheme="https", host="ha.example.com", form=None, app=None):
                self.headers = dict(headers or {})
                self.scheme = scheme
                self.host = host
                self._form = dict(form or {})
                self.app = app

            async def post(self):
                return self._form

        # Origin allowlist checks
        self.assertEqual(
            pwa_mod.resolve_allowed_cors_origin(_FakeReq(headers={"Origin": "https://schulnoten.vs-net.uk"})),
            "https://schulnoten.vs-net.uk",
        )
        self.assertEqual(
            pwa_mod.resolve_allowed_cors_origin(_FakeReq(headers={"Origin": "https://vitals5.github.io"})),
            "https://vitals5.github.io",
        )
        self.assertEqual(
            pwa_mod.resolve_allowed_cors_origin(_FakeReq(headers={"Origin": "https://ha.example.com"})),
            "https://ha.example.com",
        )
        self.assertEqual(pwa_mod.resolve_allowed_cors_origin(_FakeReq(headers={})), "")
        self.assertIsNone(
            pwa_mod.resolve_allowed_cors_origin(_FakeReq(headers={"Origin": "https://evil.example.com"}))
        )

        # Direct register() adds POST & OPTIONS without calling allow_cors
        view = pwa_mod.SchoolGradesOAuthTokenView()
        added_routes = []

        class _FakeRouter:
            def add_route(self, method, url, handler):
                added_routes.append((method, url, handler))
                return (method, url)

        ha_helpers_http = types.ModuleType("homeassistant.helpers.http")
        ha_helpers_http.request_handler_factory = lambda hass, v, h: h
        with patch.dict(sys.modules, {"homeassistant.helpers.http": ha_helpers_http}):
            routes = view.register(object(), object(), _FakeRouter())
        self.assertEqual(len(routes), 2)
        self.assertEqual({r[0] for r in added_routes}, {"post", "options"})
        self.assertTrue(all(r[1] == "/schulnoten-app/oauth/token" for r in added_routes))

        async def run_http():
            # OPTIONS allowed vs denied
            opt_ok = await view.options(_FakeReq(headers={"Origin": "https://schulnoten.vs-net.uk"}))
            self.assertEqual(opt_ok.status, 204)
            self.assertEqual(opt_ok.headers["Access-Control-Allow-Origin"], "https://schulnoten.vs-net.uk")
            self.assertIn("Origin", opt_ok.headers["Vary"])

            opt_bad = await view.options(_FakeReq(headers={"Origin": "https://evil.example.com"}))
            self.assertEqual(opt_bad.status, 403)

            # POST rejects unsupported grant_type
            post_bad_grant = await view.post(
                _FakeReq(
                    headers={"Origin": "https://schulnoten.vs-net.uk"},
                    form={"grant_type": "password"},
                )
            )
            self.assertEqual(post_bad_grant.status, 400)
            self.assertEqual(post_bad_grant.headers["Access-Control-Allow-Origin"], "https://schulnoten.vs-net.uk")

            # POST rejects mismatched client_id for official PWA origins
            post_bad_client = await view.post(
                _FakeReq(
                    headers={"Origin": "https://schulnoten.vs-net.uk"},
                    form={"grant_type": "authorization_code", "client_id": "https://evil.example.com/"},
                )
            )
            self.assertEqual(post_bad_client.status, 403)

            # POST delegates valid request to HA's /auth/token handler and attaches CORS headers
            async def fake_token_handler(req):
                return web_mod.Response(status=200, text='{"access_token":"ok"}')

            class _FakeRoute:
                method = "POST"
                handler = staticmethod(fake_token_handler)

            class _AppRouter:
                def get(self, name):
                    return [_FakeRoute()] if name == "api:auth:token" else None

            fake_app = types.SimpleNamespace(router=_AppRouter())
            post_ok = await view.post(
                _FakeReq(
                    headers={"Origin": "https://schulnoten.vs-net.uk"},
                    form={
                        "grant_type": "authorization_code",
                        "client_id": "https://schulnoten.vs-net.uk/",
                        "code": "abc",
                    },
                    app=fake_app,
                )
            )
            self.assertEqual(post_ok.status, 200)
            self.assertEqual(post_ok.headers["Access-Control-Allow-Origin"], "https://schulnoten.vs-net.uk")

        asyncio.run(run_http())

    def test_pwa_js_unit_tests(self):
        import subprocess

        proc = subprocess.run(
            ["node", "--test", str(project_root / "tests" / "test_pwa.mjs")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"node --test failed:\n{proc.stdout}\n{proc.stderr}")


def validate_json_yaml_files():
    json_files = list(project_root.glob("**/*.json"))
    for jf in json_files:
        with open(jf, "r", encoding="utf-8") as f:
            json.load(f)

    yaml_files = list(project_root.glob("**/*.yaml"))
    for yf in yaml_files:
        with open(yf, "r", encoding="utf-8") as f:
            content = f.read()
            assert ":" in content, f"Basic check failed for {yf}"


if __name__ == "__main__":
    print("Validating JSON & YAML files...")
    validate_json_yaml_files()
    print("\nRunning Logic Unit Tests...")
    suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
