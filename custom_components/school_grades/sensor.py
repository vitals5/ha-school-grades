"""Sensor platform for Schulnoten (School Grades) integration."""
from __future__ import annotations

import copy
import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from .const import DOMAIN, SIGNAL_UPDATE_GRADES
from .storage import SchoolGradesStorage

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Schulnoten sensor entities from a config entry."""
    storage: SchoolGradesStorage = hass.data[DOMAIN][entry.entry_id]

    known_subjects: set[str] = set()

    @callback
    def update_entities() -> None:
        """Add new entities if new subjects were added."""
        new_entities: list[SensorEntity] = []

        current_subjects = set(storage.data.subjects)
        missing_subjects = current_subjects - known_subjects

        for subj in missing_subjects:
            known_subjects.add(subj)
            new_entities.append(
                SchoolGradeSubjectSensor(storage, entry.entry_id, subj)
            )

        if new_entities:
            async_add_entities(new_entities)

    # Register Total Average Sensor & Initial Subject Sensors
    initial_entities: list[SensorEntity] = [
        SchoolGradeTotalSensor(storage, entry.entry_id)
    ]

    for subj in storage.data.subjects:
        known_subjects.add(subj)
        initial_entities.append(
            SchoolGradeSubjectSensor(storage, entry.entry_id, subj)
        )

    async_add_entities(initial_entities)

    # Listen for update signals on ConfigEntry to dynamically add subject sensors
    entry.async_on_unload(
        async_dispatcher_connect(
            hass,
            SIGNAL_UPDATE_GRADES.format(entry_id=entry.entry_id),
            update_entities,
        )
    )


class SchoolGradeSubjectSensor(SensorEntity):
    """Sensor representing the weighted average grade for a specific subject."""

    _attr_icon = "mdi:school"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_has_entity_name = False
    # Exclude extra attributes (growing grades list, UI settings) from the recorder
    # database; the numeric grade average state and core metadata stay recorded.
    _unrecorded_attributes = frozenset({MATCH_ALL})

    def __init__(
        self, storage: SchoolGradesStorage, entry_id: str, subject: str
    ) -> None:
        """Initialize subject sensor."""
        self.storage = storage
        self.entry_id = entry_id
        self.subject = subject
        self._attr_name = f"{storage.child_name} {subject} Durchschnitt"
        self._attr_unique_id = f"school_grades_{entry_id}_{slugify(subject)}"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info to group entities under child device."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.entry_id)},
            name=f"Schulnoten ({self.storage.child_name})",
            manufacturer="Schulnoten",
            model="Notenverwaltung",
        )

    @property
    def native_value(self) -> float | None:
        """Return average grade as native state value."""
        return self.storage.data.calculate_subject_average(self.subject)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return detailed grade history and subject attributes."""
        grades = self.storage.data.get_grades(self.subject)
        return {
            "kind_name": self.storage.child_name,
            "country": self.storage.data.country,
            "section_visibility": self.storage.data.section_visibility,
            "calendar_entity": self.storage.data.calendar_entity,
            "subject_name": self.subject,
            "grade_count": len(grades),
            "grades": grades,
        }

    async def async_added_to_hass(self) -> None:
        """Register update listener when added to Home Assistant."""
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                SIGNAL_UPDATE_GRADES.format(entry_id=self.entry_id),
                self._handle_update,
            )
        )

    @callback
    def _handle_update(self) -> None:
        """Handle signal update and write state to Home Assistant."""
        if self.subject not in self.storage.data.subjects:
            self.hass.async_create_task(self.async_remove())
            return
        self.async_schedule_update_ha_state(True)


class SchoolGradeTotalSensor(SensorEntity):
    """Sensor representing the overall average grade across all subjects."""

    _attr_icon = "mdi:calculator-variant"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_has_entity_name = False
    # Exclude extra attributes (large UI/panel lists like timetable, upcoming_events,
    # portal_appointments, portal_exams, portal_substitutions, subject_aliases, plus
    # sensitive portal account details and high-churn timestamps) from the recorder
    # database so state_attributes never exceed HA's 16 KB limit. Live states,
    # frontend panel, templates, automations, and GPA history remain unaffected.
    _unrecorded_attributes = frozenset({MATCH_ALL})

    def __init__(self, storage: SchoolGradesStorage, entry_id: str) -> None:
        """Initialize total average sensor."""
        self.storage = storage
        self.entry_id = entry_id
        self._attr_name = f"{storage.child_name} Gesamtdurchschnitt"
        self._attr_unique_id = f"school_grades_{entry_id}_gesamtdurchschnitt"
        self._upcoming_events: list[dict[str, Any]] = []

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info to group entities under child device."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.entry_id)},
            name=f"Schulnoten ({self.storage.child_name})",
            manufacturer="Schulnoten",
            model="Notenverwaltung",
        )

    @property
    def native_value(self) -> float | None:
        """Return total weighted average as native state value."""
        return self.storage.data.calculate_total_average()

    async def async_update(self) -> None:
        """Fetch upcoming calendar events when sensor updates."""
        cal_entity = self.storage.data.calendar_entity
        if cal_entity and self.hass and self.hass.states.get(cal_entity):
            try:
                from datetime import timedelta
                from homeassistant.util import dt as dt_util
                from homeassistant.components.calendar import async_get_events

                start_date = dt_util.now()
                end_date = start_date + timedelta(days=365)
                raw_events = await async_get_events(self.hass, cal_entity, start_date, end_date)

                events = []
                for evt in raw_events:
                    start_str = (
                        evt.start.isoformat()
                        if hasattr(evt.start, "isoformat")
                        else str(evt.start)
                    )
                    end_str = (
                        evt.end.isoformat()
                        if hasattr(evt.end, "isoformat")
                        else str(evt.end)
                    )
                    uid_val = getattr(evt, "uid", None) or getattr(evt, "id", None) or getattr(evt, "event_id", None) or ""
                    events.append({
                        "uid": str(uid_val),
                        "summary": getattr(evt, "summary", "") or getattr(evt, "title", "Termin"),
                        "start": start_str,
                        "end": end_str,
                        "description": getattr(evt, "description", "") or "",
                        "location": getattr(evt, "location", "") or "",
                    })
                self._upcoming_events = sorted(events, key=lambda x: str(x["start"]))
                self.storage.data.calendar_events = self._upcoming_events
            except Exception as err:
                _LOGGER.debug("Could not fetch calendar events in sensor for %s: %s", cal_entity, err)
                self._upcoming_events = []
                self.storage.data.calendar_events = []
        else:
            self._upcoming_events = []
            self.storage.data.calendar_events = []

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return summary of all subject averages, assigned calendar entity, timetable, and upcoming events."""
        return {
            "kind_name": self.storage.child_name,
            "country": self.storage.data.country,
            "grade_level": self.storage.data.grade_level,
            "homework_done": self.storage.data.homework_done,
            "preparation_done": self.storage.data.preparation_done,
            "prepared_subjects": self.storage.data.prepared_subjects,
            "prepared_subjects_date": self.storage.data.prepared_subjects_date,
            "section_visibility": self.storage.data.section_visibility,
            "calendar_entity": self.storage.data.calendar_entity,
            "timetable": copy.deepcopy(self.storage.data.timetable),
            "timetable_version": getattr(self.storage.data, "timetable_version", 1),
            "upcoming_events": self._upcoming_events,
            "subjects_summary": {
                subj: self.storage.data.calculate_subject_average(subj)
                for subj in self.storage.data.subjects
            },
            "portal_enabled": self.storage.data.portal_enabled,
            "portal_school": self.storage.data.portal_school,
            "portal_username": self.storage.data.portal_username,
            "portal_has_password": bool(self.storage.data.portal_password),
            "portal_student_id": self.storage.data.portal_student_id,
            "portal_student_name": self.storage.data.portal_student_name,
            "portal_sync_timetable": self.storage.data.portal_sync_timetable,
            "portal_sync_substitutions": self.storage.data.portal_sync_substitutions,
            "portal_sync_exams": self.storage.data.portal_sync_exams,
            "portal_ignore_info_events": self.storage.data.portal_ignore_info_events,
            "portal_last_sync": self.storage.data.portal_last_sync,
            "portal_last_status": self.storage.data.portal_last_status,
            "subject_aliases": copy.deepcopy(self.storage.data.subject_aliases),
            "portal_substitutions": copy.deepcopy(self.storage.data.portal_substitutions),
            "portal_appointments": copy.deepcopy(self.storage.data.portal_appointments),
            "portal_exams": copy.deepcopy(self.storage.data.get_portal_appointments(only_exams=True)),
            "notify_entities": list(getattr(self.storage.data, "notify_entities", [])),
            "notify_on_entfall": bool(getattr(self.storage.data, "notify_on_entfall", True)),
            "notify_on_vertretung": bool(getattr(self.storage.data, "notify_on_vertretung", True)),
        }


    async def async_added_to_hass(self) -> None:
        """Register update listener when added to Home Assistant."""
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                SIGNAL_UPDATE_GRADES.format(entry_id=self.entry_id),
                self._handle_update,
            )
        )

    @callback
    def _handle_update(self) -> None:
        """Handle signal update and write state to Home Assistant."""
        self.async_schedule_update_ha_state(True)
