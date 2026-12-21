# 🎓 Schulnoten & Stundenplan (inkl. Eltern-Portal Sync) - Home Assistant Integration (Marketplace)

<p align="center">
  <img src="custom_components/school_grades/brand/logo.png" alt="Schulnoten Logo" width="450">
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=vitals5&repository=ha-school-grades&category=integration">
    <img src="https://my.home-assistant.io/badges/marketplace_repository.svg" alt="Open your Home Assistant instance and open a repository in the Marketplace.">
  </a>
</p>

[ 🇩🇪 **Deutsch** ](#-deutsch) | [ 🇬🇧 **English** ](#-english)

---

## 🇩🇪 Deutsch

Eine moderne, umfassende Home Assistant Custom Integration zur einfachen Verwaltung von Schulnoten, Klausuren-Kalendern, Vorbereitung für den nächsten Schultag und interaktiven Wochenstundenplänen für deine Kinder – **inklusive optionaler Synchronisation mit dem Eltern-Portal** (`eltern-portal.org`) für Termine, Klausuren, Vertretungspläne und Stundenpläne!

Mit dem **integrierten Sidebar-Panel** (`/schulnoten`) verwaltest du Noten, Fächer, Klausurtermine, Hausaufgaben-Status, Vorbereitung und Stundenpläne bequem an einem zentralen Ort – komplett ohne Dashboard-YAML-Cards!

### 🌟 Features

- 📱 **Zentrales Custom Sidebar-Panel (`🎓 Schulnoten`)**:
  - Erscheint automatisch in der linken Menüleiste von Home Assistant.
  - Komplette Verwaltung von Kindern, Noten, Fächern, Kalendern & Stundenplänen direkt in der Benutzeroberfläche.
- 🏫 **Optionale Eltern-Portal Synchronisation (`eltern-portal.org`)**:
  - Nahtlose, optionale Anbindung an das bayerische Eltern-Portal (über die Python-Bibliothek `pyelternportal`).
  - **Automatischer Datenabruf**: Synchronisiert Termine, Klausuren/Schulaufgaben, den tagesaktuellen Vertretungsplan sowie den Stundenplan.
  - **Vertretungsplan-Live-Integration**: Ausfälle, Vertretungen und Raumänderungen werden farblich hervorgehoben und fließen direkt in den Stundenplan sowie in die Schultaschen-Vorbereitung für den nächsten Schultag ein!
  - **Klausuren & Termine im Kalender**: Automatisches Übertragen von Schulklausuren und Terminen in deinen verknüpften Home Assistant Kalender – mit integriertem Filter gegen irrelevante Info-Termine (`event-info`) und intelligenter Duplikatsvermeidung.
  - **Fächer-Kürzel & Aliase**: Flexibler YAML-Editor in den Einstellungen zur perfekten Zuordnung schulischer Kürzel (z. B. `M -> Mathematik`, `NT -> Natur und Technik`).
  - **Geschwister-Komfort**: Anmeldedaten und Schulkennung können mit einem Klick für Geschwisterkinder übernommen werden.
  - **Schnell-Synchronisation**: Über das dezente `🏫`-Badge direkt am Kind-Reiter im Header (max. 1x pro Minute).
- 👨‍👩‍👧‍👦 **Multi-Kind Verwaltung**: Beliebig viele Kinder-Instanzen anlegen (z. B. Richard, Max, Emma) und per Tab-Reiter umschalten (inkl. Klassenanzeige z. B. `👤 Richard (5a)`).
- 🎒 **Vorbereitung auf den nächsten Schultag & interaktiver Abhaken-Modus**:
  - Unterrichtsfächer für den morgigen Schultag werden übersichtlich aufgelistet (unter Berücksichtigung des Vertretungsplans!).
  - Durch Klick auf ein Fach wird dieses grün umrandet und als vorbereitet markiert.
  - **Gesamt-Status binary_sensor (`binary_sensor.<kind>_vorbereitung_erledigt`)**: Wechselt automatisch auf `on`, wenn alle Schulfächer für morgen als vorbereitet abgehakt wurden.
- 📝 **Hausaufgaben-Status (`binary_sensor.<kind>_hausaufgaben_erledigt`)**:
  - Interaktiver Status-Button im Banner mit grüner Umrandung bei Erledigung.
  - Setzt sich an jedem Schultag morgens automatisch auf `off` zurück.
- 📅 **Wochenstundenplan (Timetable Matrix)**:
  - Übersichtlicher Stundenplan von Montag bis Freitag inkl. Unterrichtsstunden & Pausen.
  - **Tages-Highlighting**: Heutiger Wochentag wird automatisch im Header und in den Spalten hervorgehoben (`HEUTE`).
  - **Live-Unterrichtsanzeige (`⚡ JETZT`)**: Markiert die aktuell laufende Unterrichtsstunde in Echtzeit.
  - **Visueller Cell-Editor**: Klick auf eine Zelle zum Bearbeiten von Fach, Raumnummer (📍) und Lehrkraft (👨‍🏫). Eigene Fächer können direkt im Dialog erstellt werden.
  - **14-tägige Wechselfächer (jede 2. Woche)**: Volle Unterstützung für Fächer im zweiwöchigen Turnus (z. B. Fach A im Wechsel mit Fach B oder Fach A im Wechsel mit einer Freistunde).
    - **Kalender-gesteuert (`calendar`)**: Ein Kalendereintrag (Home Assistant / Google Kalender) an dem Tag bestimmt dynamisch das Fach – ideal bei unregelmäßigen Terminen oder Verschiebungen durch Schulferien/Feiertage.
    - **Kalenderwoche mit Termin-Vorrang (`calendar_or_kw`)**: Rotation nach A/B-Wochen (gerade/ungerade KW), wobei ein konkreter Kalendereintrag jederzeit Vorrang hat.
    - **Feste Kalenderwochen (`even_odd`)**: Feste Zuordnung nach geraden/ungeraden ISO-Kalenderwochen.
    - Voll integriert in die Schultaschen-Packliste für den nächsten Schultag und den Schulzeit-Sensor!
  - **YAML Import & Export**: Stundenpläne bequem im YAML-Format importieren oder exportieren.
- 📆 **Klausuren- & Termine-Kalender**:
  - Verknüpfung mit jedem beliebigen Home Assistant Kalender (z. B. Google Kalender, CalDAV, lokaler Kalender).
  - Übersicht anstehender Klausuren mit Countdown-Badges (`⚡ HEUTE`, `⚠️ Morgen`, `In X Tagen`) und **Farbkodierung nach Dringlichkeit** (Rot ≤ 1 Tag, Orange 2-3 Tage, Gelb 4-7 Tage).
  - Interaktives Bearbeiten und Löschen von Terminen direkt per Klick im Modal.
- 📘 **Fächer- & Notenverwaltung**:
  - **Einklappbares Noten-Formular (`➕ Neue Note eintragen`)**: Standardmäßig ausgeblendet für ein aufgeräumtes Dashboard; lässt sich per Action-Button aufklappen.
  - Eintragen von Noten (1.0 bis 6.0) mit frei wählbarer Gewichtung (1-fach, 2-fach, 3-fach, 4-fach).
  - Automatische Errechnung des gewichteten Fachdurchschnitts sowie des Gesamtdurchschnitts.
  - Notenhistorie mit Datum, Bezeichnung (z. B. *1. Schulaufgabe*) und Löschoption.
- ⚙️ **6-Tab Einstellungen-Modal (`⚙️ Allgemein`, `📘 Fächer verwalten`, `📅 Stundenplan YAML`, `🏫 Eltern-Portal`, `🔔 Benachrichtigungen` & `📱 App / PWA`)**:
  - **Allgemein**: Notenskala (🇩🇪, 🇦🇹, 🇨🇭, 🇫🇷, 🇮🇹, 🇪🇸, 🇳🇱, 🇵🇱, 🇬🇧, 🇺🇸, 🇷🇺, 🇨🇳), Eingabe der Klasse (z. B. `5a`), Kalender-Auswahl, **Standard-Schüler auf diesem Gerät** sowie Bereichs-Sichtbarkeiten.
  - **Fächer verwalten**: Bequemes Anlegen neuer Schulfächer sowie Löschen bestehender Fächer.
  - **Stundenplan YAML**: Direkter YAML-Import/Export des Wochenstundenplans.
  - **Eltern-Portal**: Zugangsdaten (Schulkennung, Benutzername, Passwort), Kind-Verknüpfung, Synchronisations-Optionen (Klausuren, Vertretungen, Stundenplan, Info-Termine filtern), Fächer-Aliase bearbeiten, Geschwister-Zugangsdaten kopieren und Verbindungstest.
  - **Benachrichtigungen (Push Notifications)**:
    - Hinterlege pro Kind beliebig viele Home Assistant `notify`-Empfänger (z. B. Papa, Mama, Familien-Gruppe).
    - Wähle gezielt aus, worüber benachrichtigt werden soll: **Unterrichtsausfall (`Entfällt`)** und/oder **Vertretungen & Raumänderungen**.
    - Die Push-Nachricht listet Datum, Kind, Schulstunde, Fach, Vertretungslehrkraft, Raum und Anmerkungen übersichtlich auf.
    - **Automatischer Sync**: Der Vertretungsplan wird zusätzlich zum manuellen Sync alle 15 Minuten automatisch abgerufen, damit neue Vertretungen/Entfälle zeitnah erkannt und gemeldet werden.
    - **Intelligente Duplikatsvermeidung**: Benachrichtigungen werden nur für neue oder geänderte Einträge verschickt. Wird kein Empfänger erreicht (z. B. Tippfehler bei der Entity), bleiben die Einträge offen und werden beim nächsten Sync erneut versucht.
    - **Robustes Parsing**: Das Vertretungsplan-Tabellenlayout unterscheidet sich je Schule (mit/ohne Fach- oder Klassenspalte) – die Spalten werden anhand der Kopfzeile erkannt.
    - **Test-Benachrichtigung**: Sofortiger Funktionstest aller hinterlegten Empfänger direkt per Klick im Modal.
  - **App / PWA**: Direkter Start- und Teilen-Link zur eigenständigen PWA (inkl. optional vorausgewähltem Schüler), Standard-Schüler pro Gerät sowie in der App: Verbindungsstatus, Installations-Button und Design-Auswahl (System / Dunkel / Hell).
- 🌐 **Mehrsprachigkeit (Multi-Language i18n)**:
  - Vollständige Lokalisierung für alle unterstützten Ländernormen: **Deutsch 🇩🇪**, **Englisch 🇬🇧/🇺🇸**, **Französisch 🇫🇷**, **Italienisch 🇮🇹**, **Spanisch 🇪🇸**, **Niederländisch 🇳🇱**, **Polnisch 🇵🇱**, **Russisch 🇷🇺** und **Chinesisch 🇨🇳**.
  - Passt sich automatisch der eingestellten Home Assistant Sprache des Benutzers an (inkl. UI-Panel, Sensoren-Statusansagen und Dienste-Beschreibungen).

### 📱 Standalone PWA (`https://schulnoten.vs-net.uk/`)

Schulnoten kann wie [SchichtPlan](https://github.com/vitals5/schichtplan/) als eigenständige App (PWA) auf **iOS, iPadOS, Android und Windows** installiert werden – **separat neben einer bereits installierten Home Assistant PWA**:

```text
https://schulnoten.vs-net.uk/
```

- **Kein CORS-Setup & keine Access-Tokens:** Die gesamte Kommunikation läuft über Home Assistants natives WebSocket (`/api/websocket`). Die OAuth2-Anmeldung nutzt den integrierten Zero-Config-Proxy `/schulnoten-app/oauth/token` mit vorkonfiguriertem CORS ausschließlich für die offiziellen PWA-Origins.
- **Standard-Schüler pro Gerät:** Jedes Gerät speichert lokal (`localStorage`), welcher Schüler beim Öffnen zuerst angezeigt wird – einstellbar unter **`⚙️ Einstellungen` → `📱 App / PWA`** oder **`⚙️ Allgemein`**. Ein Tab-Wechsel ändert diese Voreinstellung nicht.
- **Personalisierter Start-Link:** Im Einstellungen-Tab **`📱 App / PWA`** lässt sich direkt ein Link wie `https://schulnoten.vs-net.uk/?ha=https%3A%2F%2Fdein-ha.example.com&child=Richard` öffnen, kopieren oder teilen. Der gewählte Schüler überlebt auch den OAuth-Login und wird auf dem Endgerät automatisch als Standard hinterlegt.
- **Lokaler Fallback:** Dieselbe PWA ist zusätzlich direkt über deine Home Assistant Instanz unter `https://<dein-ha-host>/schulnoten-app/` erreichbar.

### 📦 Installation über den Home Assistant Marketplace

> 💡 Der **Home Assistant Marketplace** ist ab **Home Assistant 2026.11** direkt integriert und ersetzt HACS. Nutzer älterer Home-Assistant-Versionen können das Repository weiterhin wie gewohnt als benutzerdefiniertes Repository in HACS hinzufügen.

#### 🚀 Option 1: 1-Klick Installation via My Home Assistant (Empfohlen)

Klicke einfach auf den folgenden Button, um das Repository direkt im **Marketplace** deiner Home Assistant Instanz zu öffnen und hinzuzufügen:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=vitals5&repository=ha-school-grades&category=integration)

#### 🛠️ Option 2: Manuelle Installation im Marketplace

1. Gehe in Home Assistant zu **Einstellungen** ➔ **Marketplace**. *(Hinweis: Du musst als Administrator angemeldet sein.)*
2. Klicke oben rechts auf **Über Link hinzufügen** (*Add from link*).
3. Gib unter **GitHub-Link** (*GitHub link*) die Repository-URL ein: `https://github.com/vitals5/ha-school-grades` (oder `vitals5/ha-school-grades`).
4. Klicke auf **Hinzufügen** (*Add*). *(Falls dein GitHub-Konto noch nicht verbunden ist, fordert dich der Marketplace dabei automatisch zur Verknüpfung auf. Falls nach dem **Typ** gefragt wird, wähle **Integration** und klicke erneut auf **Hinzufügen**.)*
5. Öffne **Schulnoten (School Grades)** in der Liste, klicke auf **Installieren** (*Install*) und starte Home Assistant bei Aufforderung neu.

### ⚙️ Einrichtung

Nach der Installation (und ggf. einem Neustart) kannst du die Integration direkt über den folgenden Button hinzufügen:

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=school_grades)

Oder manuell:
1. Gehe zu **Einstellungen** ➔ **Geräte & Dienste** ➔ **Integration hinzufügen**.
2. Suche nach **Schulnoten**.
3. Gib den **Namen des Kindes** ein (z. B. `Richard`) und wähle das Land / Schulsystem aus.
4. Nach dem Speichern erscheint in der linken Navigationsleiste automatisch das Icon **🎓 Schulnoten**.

### ⚡ Home Assistant Aktionen / Services

Die Integration stellt folgende Aktionen (Services) für Automatisierungen oder Skripte zur Verfügung:

| Aktion | Beschreibung | Parameter |
| :--- | :--- | :--- |
| `school_grades.add_grade` | Note hinzufügen | `child_name`, `subject`, `grade`, `weight`, `name`, `date` |
| `school_grades.remove_grade` | Note löschen | `child_name`, `subject`, `grade_id` |
| `school_grades.add_subject` | Schulfach anlegen | `child_name`, `subject` |
| `school_grades.remove_subject` | Schulfach löschen | `child_name`, `subject` |
| `school_grades.set_homework_done` | Hausaufgaben-Status setzen | `child_name`, `homework_done` (boolean) |
| `school_grades.set_preparation_done` | Vorbereitungs-Status setzen | `child_name`, `preparation_done` (boolean) |
| `school_grades.toggle_prepared_subject` | Schulfach-Vorbereitung umschalten | `child_name`, `subject` |
| `school_grades.set_calendar` | Kalender zuweisen | `child_name`, `calendar_entity` |
| `school_grades.add_calendar_event` | Termin/Klausur im Kalender eintragen | `child_name`, `summary`, `start_time`, `end_time`, `description` |
| `school_grades.update_calendar_event` | Kalendertermin bearbeiten | `child_name`, `event_uid`, `summary`, `start_time`, `end_time`, `description` |
| `school_grades.remove_calendar_event` | Termin aus Kalender löschen | `child_name`, `event_uid` |
| `school_grades.update_timetable_cell` | Stundenplan-Zelle bearbeiten | `child_name`, `slot_id`, `day`, `subject`, `room`, `teacher`, `is_alternating`, `alt_subject`, `alt_room`, `alt_teacher`, `alt_mode`, `alt_week` |
| `school_grades.import_timetable` | Stundenplan per YAML importieren | `child_name`, `yaml_content` |
| `school_grades.update_settings` | Land, Klasse & Einstellungen aktualisieren | `child_name`, `country`, `grade_level`, `calendar_entity`, `show_prep_card`, ... |
| `school_grades.sync_elternportal` | Eltern-Portal synchronisieren | `child_name` (optional: leer für alle Kinder) |
| `school_grades.import_portal_exams` | Klausuren aus Eltern-Portal importieren | `child_name` |
| `school_grades.import_portal_timetable` | Stundenplan aus Eltern-Portal importieren | `child_name` |
| `school_grades.update_portal_settings` | Eltern-Portal Zugangsdaten & Optionen speichern | `child_name`, `portal_enabled`, `portal_school`, `portal_username`, `portal_password`, `portal_student_id`, `portal_student_name`, `portal_sync_timetable`, `portal_sync_substitutions`, `portal_sync_exams`, `portal_ignore_info_events` |
| `school_grades.update_subject_aliases` | Fächer-Kürzel/Aliase per YAML aktualisieren | `child_name`, `aliases_yaml` |
| `school_grades.send_test_notification` | Test-Benachrichtigung an Empfänger senden | `child_name` |

### 🤖 Automatischer Stundenplan-Import per KI (Prompt-Vorlage)

Hast du den Stundenplan deines Kindes als **PDF, Bild oder Foto** vorliegen? Du kannst ihn mit einer KI (z. B. **ChatGPT**, **Claude** oder **Gemini**) in wenigen Sekunden automatisch in das passende YAML-Format umwandeln lassen!

#### 💡 Workflow:
1. Kopiere die untenstehende **KI Prompt-Vorlage**.
2. Lade dein Stundenplan-Foto oder ein PDF zusammen mit dem Prompt in ChatGPT, Claude oder Gemini hoch.
3. Kopiere den von der KI generierten YAML-Code.
4. Klicke im Schulnoten-Panel im Einstellungen-Modal auf den Tab **`📅 Stundenplan YAML`** und füge den Code ein. Fertig!

> 📄 **Beispiel-Vorlage im Repository**: [example_timetable.yaml](file:///example_timetable.yaml)

#### 📋 KI Prompt-Vorlage (zum Kopieren):

```text
Du bist ein Assistent zur Datenstrukturierung. Analysiere das angehängte Bild / PDF meines Schulstundenplans und erstelle eine valide YAML-Datei für meine Home Assistant Schulnoten-Integration im exakt folgenden Format.

Gib AUSSCHLIESSLICH den fertigen YAML-Codeblock aus, keine Einleitungen oder Erklärungen.

YAML-Format-Vorlage:
slots:
  - id: slot_1
    type: lesson
    label: "1. Stunde"
    start: "08:00"
    end: "08:45"
  - id: slot_2
    type: lesson
    label: "2. Stunde"
    start: "08:45"
    end: "09:30"
  - id: break_1
    type: break
    label: "1. Pause"
    start: "09:30"
    end: "09:45"

schedule:
  slot_1:
    monday:
      subject: "Mathematik"
      room: "R101"
      teacher: "Fr. Müller"
    tuesday:
      subject: "Deutsch"
      room: "R205"
      teacher: "Hr. Weber"

Regeln:
1. Nutze als Wochentags-Schlüssel exakt: monday, tuesday, wednesday, thursday, friday.
2. Wenn ein Fach keine Raum- oder Lehrerangabe hat, lasse room und teacher weg.
3. Pausen (type: break) benötigen keinen Eintrag unter schedule.
```

### 🔔 Binary Sensoren für Sprachansagen & Benachrichtigungen

Die Integration erstellt für jedes Kind automatisch folgende Binary Sensoren:
- `binary_sensor.<kind_name>_anstehende_termine_morgen`: Steht auf `on`, wenn am nächsten Schultag Klausuren oder Termine anstehen. Attribute wie `event_titles`, `target_day_name`, `message` und `kind_name` ermöglichen einfache Sprachansagen.
- `binary_sensor.<kind_name>_hausaufgaben_erledigt`: Zeigt an, ob die Hausaufgaben für heute erledigt sind.
- `binary_sensor.<kind_name>_vorbereitung_erledigt`: Schaltet automatisch auf `on`, sobald alle Schulfächer für den nächsten Schultag als vorbereitet angeklickt wurden (oder programmatisch per Service). Stellt nützliche Attribute wie `missing_subjects`, `needed_subjects` und `target_school_day` für Automationen bereit.
- `binary_sensor.<kind_name>_schulzeit`: Steht auf `on` (`true`), solange sich das Kind aktuell in einer regulären Unterrichtsstunde befindet. Wechselt auf `off` (`false`) bei Pausen, Freistunden, vor der Schule, nach Schulende sowie am Wochenende. Bietet viele Attribute wie `current_subject`, `current_room`, `current_teacher`, `current_slot`, `current_slot_start`, `current_slot_end`, `is_break`, `is_free_period`, `school_finished`, `next_subject`, `next_slot_start` u.v.m.

#### 🤖 Beispiel-Automatisierungen

##### 1. Internet-Sperre & Benachrichtigung bei unerledigter Schultaschen-Vorbereitung

Sperrt um 17:00 Uhr das WLAN/Internet der Spielekonsole oder des Kinder-Handys und sendet eine Erinnerung mit den noch fehlenden Fächern, bis der Binary Sensor `binary_sensor.richard_vorbereitung_erledigt` auf `on` steht:

```yaml
alias: "Schulnoten - Internet-Sperre bei unerledigter Schultaschen-Vorbereitung"
trigger:
  - platform: time
    at: "17:00:00"
condition:
  - condition: state
    entity_id: binary_sensor.richard_vorbereitung_erledigt
    state: "off"
action:
  - service: switch.turn_off
    target:
      entity_id: switch.kinder_internet_zugang
  - service: notify.mobile_app_richard
    data:
      title: "🎒 Schultasche vorbereiten!"
      message: >-
        Dein Internet wurde gesperrt. Bitte packe deine Schultasche für morgen und hake die Fächer ab!
        {% set missing = state_attr('binary_sensor.richard_vorbereitung_erledigt', 'missing_subjects') %}
        {% if missing %}
        Noch fehlend: {{ missing | join(', ') }}
        {% endif %}
```

Automatisches Freischalten & Lob, sobald alle Fächer im Panel abgehakt wurden:

```yaml
alias: "Schulnoten - Internet wieder freigeben"
trigger:
  - platform: state
    entity_id: binary_sensor.richard_vorbereitung_erledigt
    to: "on"
action:
  - service: switch.turn_on
    target:
      entity_id: switch.kinder_internet_zugang
  - service: notify.mobile_app_richard
    data:
      title: "✅ Super gemacht!"
      message: "Alle Fächer sind vorbereitet. Das Internet wurde wieder freigeschaltet."
```

Programmatisches Setzen per Home Assistant Service (z. B. für Sprachassistenten oder Schalter):

```yaml
service: school_grades.set_preparation_done
data:
  child_name: "Richard"
  preparation_done: true
```

##### 2. Abendliche Klausur-Erinnerung per Sprachansage (TTS)

Erinnert das Kind abends automatisch über Smart Speaker (z. B. Google Home, Amazon Echo / Alexa oder Home Assistant Voice / Piper) an Klausuren und Tests am nächsten Schultag:

```yaml
alias: "Schulnoten - Klausur-Ansage für morgen"
description: "Erinnert das Kind abends per Sprachansage an anstehende Klausuren/Termine am nächsten Schultag"
trigger:
  - platform: time
    at: "18:00:00"
condition:
  - condition: state
    entity_id: binary_sensor.richard_anstehende_termine_morgen
    state: "on"
action:
  - service: tts.speak
    target:
      entity_id: tts.google_de_de   # oder tts.piper / tts.cloud
    data:
      media_player_entity_id: media_player.kinderzimmer_lautsprecher
      message: >-
        {% set kind = state_attr('binary_sensor.richard_anstehende_termine_morgen', 'kind_name') %}
        {% set tag = state_attr('binary_sensor.richard_anstehende_termine_morgen', 'target_day_name') %}
        {% set termine = state_attr('binary_sensor.richard_anstehende_termine_morgen', 'event_titles') %}
        Achtung {{ kind }}! Am morgigen {{ tag }} steht folgende Klausur an: {{ termine }}. Bitte denke daran, deine Schulsachen vorzubereiten und noch einmal zu wiederholen!
```

##### 3. Benachrichtigungs-Erinnerung für Hausaufgaben

```yaml
alias: "Schulnoten - Abendliche Erinnerung an unerledigte Hausaufgaben"
trigger:
  - platform: time
    at: "18:30:00"
condition:
  - condition: state
    entity_id: binary_sensor.richard_hausaufgaben_erledigt
    state: "off"
action:
  - service: notify.mobile_app_richard
    data:
      title: "📝 Hausaufgaben-Erinnerung"
      message: "Du hast deine Hausaufgaben für heute noch nicht als erledigt markiert!"
```

##### 4. Smartphone-Einschränkung während der Schulzeit (z. B. mit Google Family Link)

Sperrt während des Unterrichts das Smartphone (oder aktiviert den Schulmodus) und gibt es in Pausen oder nach Schulschluss automatisch wieder frei:

```yaml
alias: "Schulnoten - Smartphone während der Unterrichtszeit sperren"
trigger:
  - platform: state
    entity_id: binary_sensor.richard_schulzeit
action:
  - choose:
      - conditions:
          - condition: state
            entity_id: binary_sensor.richard_schulzeit
            state: "on"
        sequence:
          # Beispiel Google Family Link Sperre / Fokusmodus
          - service: switch.turn_on
            target:
              entity_id: switch.richard_handy_schulmodus_oder_family_link_sperre
          - service: notify.mobile_app_richard
            data:
              title: "🏫 Unterrichtszeit"
              message: "Unterricht ({{ state_attr('binary_sensor.richard_schulzeit', 'current_subject') }}) läuft. Das Handy ist stummgeschaltet."
      - conditions:
          - condition: state
            entity_id: binary_sensor.richard_schulzeit
            state: "off"
        sequence:
          # Freigabe in Pause oder nach Schulende
          - service: switch.turn_off
            target:
              entity_id: switch.richard_handy_schulmodus_oder_family_link_sperre
```

---

## 🇬🇧 English

A modern, comprehensive Home Assistant Custom Integration for easily managing school grades, exam calendars, next-day preparations, and interactive weekly timetables for your children — **featuring optional direct synchronization with Eltern-Portal** (`eltern-portal.org`) for appointments, exams, substitution schedules, and timetables!

With the **built-in Sidebar Panel** (`/schulnoten`), you can manage grades, subjects, exam dates, homework status, preparations, and timetables conveniently in one central location — completely without dashboard YAML cards!

### 🌟 Features

- 📱 **Central Custom Sidebar Panel (`🎓 Schulnoten`)**:
  - Automatically appears in Home Assistant's left navigation sidebar.
  - Complete management of children, grades, subjects, calendars & timetables directly inside the interface.
- 🏫 **Optional Eltern-Portal Synchronization (`eltern-portal.org`)**:
  - Seamless, optional integration with the Bavarian Eltern-Portal (via the `pyelternportal` Python library).
  - **Automatic Data Fetching**: Synchronizes appointments, exams/class tests, the daily substitution plan, and the school timetable.
  - **Live Substitution Schedule**: Cancelled classes, room changes, and substitute teachers are highlighted with colored tags and dynamically factored into the timetable and school bag preparation for the next day!
  - **Exams & Events in Calendar**: Automatically syncs school exams and events to your linked Home Assistant calendar — with an intelligent filter to exclude irrelevant info events (`event-info`) and automatic duplicate prevention.
  - **Subject Aliases & Abbreviations**: Flexible YAML editor in settings for mapping school subject codes (e.g., `M -> Mathematics`, `NT -> Science and Technology`).
  - **Sibling Convenience**: Portal login credentials can be copied to sibling children with a single click.
  - **Quick Sync**: Compact `🏫` badge on each child tab in the top header for on-demand synchronization (rate-limited to 1x/minute).
- 👨‍👩‍👧‍👦 **Multi-Child Management**: Create as many child instances as needed (e.g. Richard, Max, Emma) and switch between them via tab buttons (including class/grade display e.g. `👤 Richard (5a)`).
- 🎒 **Preparation for Next School Day & Interactive Check-off Mode**:
  - Clear overview of subjects scheduled for the next school day (taking substitution changes into account!).
  - Click any subject card to highlight it with a green border and mark it as prepared.
  - **Overall Status Binary Sensor (`binary_sensor.<child>_preparation_done`)**: Automatically turns `on` when all subjects for tomorrow are checked off as prepared.
- 📝 **Homework Status (`binary_sensor.<child>_homework_done`)**:
  - Interactive status button in the banner with a green border when completed.
  - Automatically resets to `off` at the start of each school day morning.
- 📅 **Weekly Timetable Matrix**:
  - Clear timetable from Monday to Friday including lesson periods & breaks.
  - **Day Highlighting**: Automatically highlights current day in header and columns (`TODAY`).
  - **Live Class Indicator (`⚡ NOW`)**: Marks the currently active lesson period in real time.
  - **Visual Cell Editor**: Click any cell to edit subject, room number (📍), and teacher (👨🏫). Custom subjects can be created directly within the dialog.
  - **14-Day Alternating Subjects (Bi-weekly)**: Full support for subjects alternating every 2nd week (e.g. Subject A alternating with Subject B, or Subject A alternating with a free period).
    - **Calendar-driven (`calendar`)**: An event in your linked calendar on that day dynamically chooses the active subject – ideal when school holidays or breaks shift the rotation.
    - **Calendar week with event override (`calendar_or_kw`)**: Standard A/B week rotation (even/odd CW) with priority given to any specific calendar event.
    - **Fixed calendar weeks (`even_odd`)**: Alternates based on even/odd ISO calendar weeks.
    - Fully reflected in the next school day bag preparation checklist and the active school time sensor!
  - **YAML Import & Export**: Import or export timetables conveniently in YAML format.
- 📆 **Exams & Events Calendar**:
  - Link any Home Assistant calendar (e.g. Google Calendar, CalDAV, Local HA Calendar).
  - Overview of upcoming exams with countdown badges (`⚡ TODAY`, `⚠️ Tomorrow`, `In X days`) and **urgency color-coding** (Red ≤ 1 day, Orange 2-3 days, Yellow 4-7 days).
  - Interactive modal dialog to view, edit, or delete events directly.
- 📘 **Subject & Grade Management**:
  - **Collapsible Grade Form (`➕ Record New Grade`)**: Hidden by default for a clean UI; can be expanded on demand via an action button.
  - Record grades (1.0 to 6.0) with configurable weights (1x, 2x, 3x, 4x).
  - Automatic calculation of weighted subject average and overall GPA.
  - Grade history with date, label (e.g., *1st Exam*), and deletion option.
- ⚙️ **6-Tab Settings Modal (`⚙️ General`, `📘 Manage Subjects`, `📅 Timetable YAML`, `🏫 Eltern-Portal`, `🔔 Notifications` & `📱 App / PWA`)**:
  - **General**: Customize country-specific grading systems (🇩🇪, 🇦🇹, 🇨🇭, 🇫🇷, 🇮🇹, 🇪🇸, 🇳🇱, 🇵🇱, 🇬🇧, 🇺🇸, 🇷🇺, 🇨🇳), class level (e.g. `5a`), calendar selection, **default student on this device**, and section visibilities.
  - **Manage Subjects**: Easily add new subjects or delete existing ones.
  - **Timetable YAML**: Direct YAML import/export of weekly timetables.
  - **Eltern-Portal**: Credentials (school ID, username, password), student linking, sync toggles (exams, substitutions, timetable, exclude info events), subject aliases editor, copy sibling credentials, and connection test.
  - **Notifications (Push Notifications)**:
    - Configure multiple Home Assistant `notify` entities per child (e.g., Mom, Dad, family group).
    - Choose notification triggers: **Lesson cancellations (`Entfällt`)** and/or **Substitutions & Room changes**.
    - Notification messages clearly display date, child name, affected lesson/period, subject, substitute teacher, room, and info notes.
    - **Smart Deduplication**: Only sends push alerts for new or modified substitution changes.
    - **Test Notification**: Send a test push notification to all configured recipients directly from the modal.
  - **App / PWA**: Direct launch/share link for the standalone PWA (with optional pre-selected student), per-device default student, and inside the app: connection status, install button, and theme selector (System / Dark / Light).
- 🌐 **Multi-Language Support (i18n)**:
  - Complete native localization for all supported country standards: **German 🇩🇪**, **English 🇬🇧/🇺🇸**, **French 🇫🇷**, **Italian 🇮🇹**, **Spanish 🇪🇸**, **Dutch 🇳🇱**, **Polish 🇵🇱**, **Russian 🇷🇺**, and **Chinese 🇨🇳**.
  - Automatically adapts to the active Home Assistant user language (including UI panel, sensor TTS announcements, and service descriptions).

### 📱 Standalone PWA (`https://schulnoten.vs-net.uk/`)

Just like [SchichtPlan](https://github.com/vitals5/schichtplan/), Schulnoten can be installed as a standalone app (PWA) on **iOS, iPadOS, Android, and Windows** — **separately alongside an already-installed Home Assistant PWA**:

```text
https://schulnoten.vs-net.uk/
```

- **No CORS setup & no access tokens:** All traffic uses Home Assistant's native WebSocket (`/api/websocket`). Regular OAuth2 sign-in exchanges and refreshes tokens through the built-in `/schulnoten-app/oauth/token` proxy with CORS pre-configured exclusively for the official PWA origins.
- **Per-device default student:** Each device stores locally (`localStorage`) which student opens by default — configurable under **`⚙️ Settings` → `📱 App / PWA`** or **`⚙️ General`**. Switching tabs never overwrites this default.
- **Personalized launch links:** From **`⚙️ Settings` → `📱 App / PWA`**, open, copy, or share links like `https://schulnoten.vs-net.uk/?ha=https%3A%2F%2Fyour-ha.example.com&child=Richard`. The chosen student survives the OAuth redirect and is automatically saved as the device default.
- **Local fallback:** The same PWA is also served directly from your Home Assistant instance at `https://<your-ha-host>/schulnoten-app/`.

### 📦 Installation via Home Assistant Marketplace

> 💡 The **Home Assistant Marketplace** is built directly into **Home Assistant 2026.11+** and replaces HACS. Users on older Home Assistant versions can continue to add this repository as a custom repository in HACS.

#### 🚀 Option 1: 1-Click Install via My Home Assistant (Recommended)

Click the button below to directly open and add this repository in the **Marketplace** on your Home Assistant instance:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=vitals5&repository=ha-school-grades&category=integration)

#### 🛠️ Option 2: Manual Installation in Marketplace

1. Navigate to **Settings** ➔ **Marketplace** in your Home Assistant instance. *(Note: Administrator access is required.)*
2. In the upper-right corner, select **Add from link**.
3. Under **GitHub link**, enter the repository URL: `https://github.com/vitals5/ha-school-grades` (or `vitals5/ha-school-grades`).
4. Select **Add**. *(If you have not connected GitHub yet, the Marketplace will prompt you to connect it. If prompted for **Type**, select **Integration** and click **Add** again.)*
5. Open **Schulnoten (School Grades)** from the list, select **Install**, and restart Home Assistant if prompted.

### ⚙️ Setup

After installation (and restarting if prompted), you can add the integration with one click:

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=school_grades)

Or manually:
1. Navigate to **Settings** ➔ **Devices & Services** ➔ **Add Integration**.
2. Search for **Schulnoten**.
3. Enter the **child's name** (e.g. `Richard`) and select your country / grading system.
4. After saving, the **🎓 Schulnoten** panel icon will automatically appear in your left sidebar.

### ⚡ Home Assistant Actions / Services

The integration provides the following actions (services) for automations and scripts:

| Action | Description | Parameters |
| :--- | :--- | :--- |
| `school_grades.add_grade` | Add grade | `child_name`, `subject`, `grade`, `weight`, `name`, `date` |
| `school_grades.remove_grade` | Delete grade | `child_name`, `subject`, `grade_id` |
| `school_grades.add_subject` | Add school subject | `child_name`, `subject` |
| `school_grades.remove_subject` | Delete subject | `child_name`, `subject` |
| `school_grades.set_homework_done` | Set homework status | `child_name`, `homework_done` (boolean) |
| `school_grades.set_preparation_done` | Set preparation status | `child_name`, `preparation_done` (boolean) |
| `school_grades.toggle_prepared_subject` | Toggle subject preparation | `child_name`, `subject` |
| `school_grades.set_calendar` | Assign calendar | `child_name`, `calendar_entity` |
| `school_grades.add_calendar_event` | Add exam/event to calendar | `child_name`, `summary`, `start_time`, `end_time`, `description` |
| `school_grades.update_calendar_event` | Update calendar event | `child_name`, `event_uid`, `summary`, `start_time`, `end_time`, `description` |
| `school_grades.remove_calendar_event` | Delete event from calendar | `child_name`, `event_uid` |
| `school_grades.update_timetable_cell` | Edit timetable slot | `child_name`, `slot_id`, `day`, `subject`, `room`, `teacher`, `is_alternating`, `alt_subject`, `alt_room`, `alt_teacher`, `alt_mode`, `alt_week` |
| `school_grades.import_timetable` | Import timetable via YAML | `child_name`, `yaml_content` |
| `school_grades.update_settings` | Update settings & grade level | `child_name`, `country`, `grade_level`, `calendar_entity`, ... |
| `school_grades.sync_elternportal` | Synchronize Eltern-Portal | `child_name` (optional: empty for all children) |
| `school_grades.import_portal_exams` | Import exams from Eltern-Portal | `child_name` |
| `school_grades.import_portal_timetable` | Import timetable from Eltern-Portal | `child_name` |
| `school_grades.update_portal_settings` | Save Eltern-Portal credentials & options | `child_name`, `portal_enabled`, `portal_school`, `portal_username`, `portal_password`, `portal_student_id`, `portal_student_name`, `portal_sync_timetable`, `portal_sync_substitutions`, `portal_sync_exams`, `portal_ignore_info_events` |
| `school_grades.update_subject_aliases` | Update subject aliases via YAML | `child_name`, `aliases_yaml` |
| `school_grades.send_test_notification` | Send test notification to configured recipients | `child_name` |

### 🤖 Automatic Timetable Import via AI (Prompt Template)

Do you have your child's timetable as a **PDF, photo, or image**? You can use an AI (e.g., **ChatGPT**, **Claude**, or **Gemini**) to convert it into the required YAML format within seconds!

#### 💡 Workflow:
1. Copy the **AI Prompt Template** below.
2. Upload a picture or PDF of the timetable together with the prompt into ChatGPT, Claude, or Gemini.
3. Copy the resulting YAML code snippet.
4. In the Schulnoten sidebar panel, open the Settings modal and go to the **`📅 Timetable YAML`** tab, paste the YAML, and click Import. Done!

> 📄 **Example template file in repository**: [example_timetable.yaml](file:///example_timetable.yaml)

#### 📋 AI Prompt Template (Ready to Copy):

```text
You are a data structuring assistant. Analyze the attached image / PDF of my school timetable and generate a valid YAML configuration for my Home Assistant School Grades integration in the exact format shown below.

Output ONLY the final YAML code block without any surrounding text or explanations.

YAML Format Template:
slots:
  - id: slot_1
    type: lesson
    label: "1st Period"
    start: "08:00"
    end: "08:45"
  - id: break_1
    type: break
    label: "Break"
    start: "09:30"
    end: "09:45"

schedule:
  slot_1:
    monday:
      subject: "Mathematics"
      room: "R101"
      teacher: "Mrs. Smith"
    tuesday:
      subject: "English"
      room: "R205"
      teacher: "Mr. Jones"

Rules:
1. Use exact weekday keys: monday, tuesday, wednesday, thursday, friday.
2. Omit room or teacher keys if not specified in the source document.
3. Break slots (type: break) do not require an entry under schedule.
```

### 🔔 Binary Sensors for Voice Announcements & Notifications

The integration automatically creates binary sensors for each child:
- `binary_sensor.<child_name>_anstehende_termine_morgen`: Turns `on` if exams or appointments are scheduled for the next school day. Exposes attributes such as `event_titles`, `target_day_name`, `message`, and `kind_name` for voice announcements.
- `binary_sensor.<child_name>_hausaufgaben_erledigt`: Indicates whether homework has been completed for today.
- `binary_sensor.<child_name>_vorbereitung_erledigt`: Automatically switches to `on` once all subjects scheduled for the next school day have been checked off in the panel (or programmatically via service). Provides useful attributes like `missing_subjects`, `needed_subjects`, and `target_school_day` for automations.
- `binary_sensor.<child_name>_schulzeit`: Stays `on` (`true`) as long as the child is currently in an active school lesson period. Switches to `off` (`false`) during breaks, free periods, before school, after school ends, and on weekends. Exposes rich attributes like `current_subject`, `current_room`, `current_teacher`, `current_slot`, `current_slot_start`, `current_slot_end`, `is_break`, `is_free_period`, `school_finished`, `next_subject`, `next_slot_start`, and more.

#### 🤖 Example Automations

##### 1. Activate Internet Block & Notification Until School Bag Preparation Is Completed

Blocks internet access at 17:00 and sends a reminder with the still missing subjects until `binary_sensor.richard_vorbereitung_erledigt` is `on`:

```yaml
alias: "School Grades - Internet Block on Unprepared School Bag"
trigger:
  - platform: time
    at: "17:00:00"
condition:
  - condition: state
    entity_id: binary_sensor.richard_vorbereitung_erledigt
    state: "off"
action:
  - service: switch.turn_off
    target:
      entity_id: switch.kids_internet_access
  - service: notify.mobile_app_richard
    data:
      title: "🎒 Prepare School Bag!"
      message: >-
        Your internet access has been paused. Please pack your school bag for tomorrow and check off your subjects!
        {% set missing = state_attr('binary_sensor.richard_vorbereitung_erledigt', 'missing_subjects') %}
        {% if missing %}
        Still missing: {{ missing | join(', ') }}
        {% endif %}
```

Unblocks internet automatically and praises the child as soon as all subjects are checked off:

```yaml
alias: "School Grades - Unblock Internet Access"
trigger:
  - platform: state
    entity_id: binary_sensor.richard_vorbereitung_erledigt
    to: "on"
action:
  - service: switch.turn_on
    target:
      entity_id: switch.kids_internet_access
  - service: notify.mobile_app_richard
    data:
      title: "✅ Great Job!"
      message: "All subjects are prepared. Internet access has been restored."
```

Programmatic update via Home Assistant Service (e.g. for voice assistants or smart buttons):

```yaml
service: school_grades.set_preparation_done
data:
  child_name: "Richard"
  preparation_done: true
```

##### 2. Evening Exam Reminder via Voice Announcement (TTS)

Reminds the child in the evening via smart speaker (e.g. Google Home, Amazon Echo / Alexa or Home Assistant Voice / Piper) about exams and tests scheduled for the next school day:

```yaml
alias: "School Grades - Exam Voice Announcement for Tomorrow"
description: "Reminds the child in the evening via smart speaker about upcoming exams/events on the next school day"
trigger:
  - platform: time
    at: "18:00:00"
condition:
  - condition: state
    entity_id: binary_sensor.richard_anstehende_termine_morgen
    state: "on"
action:
  - service: tts.speak
    target:
      entity_id: tts.google_en
    data:
      media_player_entity_id: media_player.kids_room_speaker
      message: >-
        {% set child = state_attr('binary_sensor.richard_anstehende_termine_morgen', 'kind_name') %}
        {% set day = state_attr('binary_sensor.richard_anstehende_termine_morgen', 'target_day_name') %}
        {% set events = state_attr('binary_sensor.richard_anstehende_termine_morgen', 'event_titles') %}
        Attention {{ child }}! On {{ day }} you have: {{ events }}. Please make sure your school supplies are ready!
```

##### 3. Notification Reminder for Unfinished Homework

```yaml
alias: "School Grades - Evening Homework Reminder"
trigger:
  - platform: time
    at: "18:30:00"
condition:
  - condition: state
    entity_id: binary_sensor.richard_hausaufgaben_erledigt
    state: "off"
action:
  - service: notify.mobile_app_richard
    data:
      title: "📝 Homework Reminder"
      message: "You haven't marked your homework as completed today yet!"
```

##### 4. Restrict Smartphone Usage During School Lessons (e.g. Google Family Link / Focus Mode)

Locks the child's smartphone during active lessons and automatically restores access during breaks or after school:

```yaml
alias: "School Grades - Lock Phone During School Lessons"
trigger:
  - platform: state
    entity_id: binary_sensor.richard_schulzeit
action:
  - choose:
      - conditions:
          - condition: state
            entity_id: binary_sensor.richard_schulzeit
            state: "on"
        sequence:
          # Enable Google Family Link lock / School Focus mode
          - service: switch.turn_on
            target:
              entity_id: switch.richard_phone_school_mode_or_family_link_lock
          - service: notify.mobile_app_richard
            data:
              title: "🏫 School Time"
              message: "Class ({{ state_attr('binary_sensor.richard_schulzeit', 'current_subject') }}) is in session. Phone is muted."
      - conditions:
          - condition: state
            entity_id: binary_sensor.richard_schulzeit
            state: "off"
        sequence:
          # Restore access during recess/breaks or after school ends
          - service: switch.turn_off
            target:
              entity_id: switch.richard_phone_school_mode_or_family_link_lock
```

---

## 📄 License / Lizenz

This project is licensed under the [MIT License](LICENSE).
