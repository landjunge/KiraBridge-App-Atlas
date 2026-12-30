"""Specific result semantics and lookup terms, grounded in existing provider checks.

The conditions describe a comparison to make, never a successful observation.
"""

from . import core

# (app, class, property) -> provider, observed shape, independent check, de/en lookup
DAY = {"value_type": "calendar_day", "basis": "local_calendar_day",
       "encoding": "iso8601_timestamp", "timezone": "local_calendar"}
RESULTS = {
    ("AddressBook", "person", "birth date"): (
        "apps/contacts.py", DAY, "compare_birth_day_in_local_calendar",
        "Geburtstagsdatum", "contact birthday"),
    ("AddressBook", "custom date", "value"): (
        "apps/contacts.py", DAY, "compare_custom_day_on_same_person_and_item",
        "Zusatzdatum beim Kontakt", "custom contact date"),
    ("imageevents", "image", "bit depth"): (
        "apps/image_events.py", {"value_type": "string", "format": "color_depth_descriptor"},
        "compare_color_depth_descriptor_with_image_header", "Farbstufen im Bild", "color depth"),
    ("imageevents", "image", "color space"): (
        "apps/image_events.py", {"value_type": "string", "format": "color_space_name"},
        "compare_color_model_with_image_header", "Farbmodell des Bildes", "image color model"),
    ("imageevents", "image", "file type"): (
        "apps/image_events.py", {"value_type": "string", "format": "image_format_name"},
        "compare_file_signature_with_declared_format", "Bildformat erkennen", "image format"),
    ("imageevents", "image", "location"): (
        "apps/image_events.py", {"value_type": "string", "format": "opaque_parent_descriptor"},
        "compare_enclosing_directory_identity", "übergeordneter Bildordner", "parent directory"),
    ("imageevents", "image", "resolution"): (
        "apps/image_events.py", {"value_type": "number_pair", "unit": "ppi", "basis": "pixel_density"},
        "compare_both_density_values_with_image_metadata", "Pixeldichte in ppi", "pixel density"),
    ("mail", "signature", "content"): (
        "apps/mail.py", {"value_type": "string", "format": "signature_text",
                             "fixture_comparison": "rstrip"},
        "compare_same_signature_text_preserving_raw_value", "Signaturtext", "signature text"),
    ("reminders", "list", "color"): (
        "apps/reminders.py", {"value_type": "string", "format": "#RRGGBB"},
        "compare_list_rgb_code", "Listenfarbe als Hexwert", "list hex color"),
    ("reminders", "list", "emblem"): (
        "apps/reminders.py", {"value_type": "string", "format": "symbol_identifier"},
        "compare_list_symbol_identifier", "Listensymbol", "list icon"),
    ("systemevents", "property list item", "kind"): (
        "providers.py", {"value_type": "string", "format": "plist_type_name"},
        "compare_key_type_with_parsed_plist", "Plist Datentyp", "plist key type"),
    ("systemevents", "property list item", "value"): (
        "providers.py", {"value_type": "plist_value", "discriminator": "kind", "fixture_kind": "string"},
        "compare_key_type_and_value_with_parsed_plist", "Plist Schlüsselwert", "plist key value"),
    ("systemevents", "XML element", "value"): (
        "providers.py", {"value_type": "string", "format": "element_text"},
        "compare_element_text_with_parsed_xml", "XML Elementinhalt", "xml element text"),
    ("Terminal", "tab", "processes"): (
        "apps/terminal.py", {"kind": "list", "value_type": "process_name"},
        "compare_process_names_for_same_tty", "Prozessnamen im Tab", "tab process names"),
}


def describe(c, app, cls, prop):
    if not app.startswith("com.apple."):
        return
    spec = RESULTS.get((app.removeprefix("com.apple."), cls, prop))
    if spec:
        source, fields, check, de, en = spec
        c["result"].update(**fields, source=source)
        c["verification"]["after"].append(check)
        lookup(c, de, en)


def lookup(c, de, en):
    c["lookup"] = {"de": de, "en": en}
    core.terms(c, de, en)
