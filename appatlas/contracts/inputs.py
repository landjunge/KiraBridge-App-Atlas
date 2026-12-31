"""Descriptive constraints. They neither widen nor replace the runtime validators."""

LOGIC = {
    "name": "current_track_or_strip_name", "new_name": "new_object_name",
    "plugin": "plugin_name", "parameter": "parameter_name", "preset": "preset_name",
    "path": "slash_separated_effect_menu_path", "region": "region_name",
    "position": "four_positive_integers_space_or_dot_separated",
    "to": "four_positive_integers_space_or_dot_separated", "start": "displayed_region_start",
    "bus": "Bus <1..256>", "level_db": "number_at_most_6_or_-inf",
    "output": "output_menu_label", "source": "input_menu_label",
    "title": "dialog_title", "button": "dialog_button_label", "file_name": "file_basename",
}
LOGIC_KEYS = {
    "text": "part_of_a_logic_command_name", "area": "logic_command_area_heading",
    "command": "logic_command_name",
}
TOOLS = {
    "automator-filter": {"term": "workflow_search_text"},
    "atlas-dictionary": {"word": "dictionary_headword"},
    "atlas-fonts": {"family": "font_family_name", "font": "font_name"},
    "atlas-authority": {"source_id": "registered_source_identifier"},
    "books-epub": {"book_title": "plain_text"},
    "cut": {"positions": "one_based_range_list", "fields": "one_based_range_list",
            "delimiter": "single_delimiter"},
    "join": {"delimiter": "single_delimiter"}, "sort": {"delimiter": "single_delimiter"},
    "paste": {"delimiter": "delimiter_list"}, "md5": {"digest": "32_hex_digits"},
    "pkgutil": {"package": "package_identifier"}, "plutil": {"key": "plist_key_path"},
    "say": {"text": "speech_text"}, "split": {"pattern": "regular_expression"},
    "sips": {"value": "image_metadata_text"}, "textutil": {"value": "document_metadata_text"},
    "unzip": {"member": "archive_member_pattern"}, "xmllint": {"expression": "xpath"},
}


def formats(c, mapping, **constraints):
    for name in mapping.keys() & c["inputs"].keys():
        spec = c["inputs"][name]
        if spec["type"] == "text":
            spec.update(format=mapping[name], **constraints)


def apple(c, app, cls, prop):
    if app == "com.apple.AddressBook":
        formats(c, dict.fromkeys(("first_name", "last_name", "city", "country", "label", "state",
                                  "street", "zip", "service_name", "user_identifier", "user_name"),
                                 "plain_text"))
        formats(c, {"country_code": "two_letters", "url": "url"})
        if prop == "country code":
            formats(c, {"value": "two_letters"})
        elif prop == "birth date" or cls == "custom date" and prop in {None, "value"}:
            formats(c, {"value": "iso8601_timestamp_with_zone"}, basis="local_calendar_day")
        elif prop in {"url", "home page"}:
            formats(c, {"value": "url"})
        elif prop in {None, "value"} and cls in {"email", "phone", "url", "related name"}:
            formats(c, {"value": {"email": "email_address", "phone": "phone_number",
                                   "url": "url", "related name": "person_name"}[cls]})
    elif app == "com.apple.iCal":
        formats(c, {"summary": "plain_text"})
        kinds = {"recurrence": "ical_rrule_value", "location": "plain_text", "url": "url"}
        if prop in kinds:
            formats(c, {"value": kinds[prop]})
    elif app == "com.apple.Notes":
        formats(c, {"body": "notes_html_body"})
    elif app == "com.apple.reminders":
        formats(c, {"body": "plain_text"})
        kinds = {"body": "plain_text", "color": "#RRGGBB", "emblem": "symbol_identifier"}
        if prop in kinds:
            formats(c, {"value": kinds[prop]})
    elif app == "com.apple.mail":
        formats(c, {"address": "email_address"})
        if cls == "signature" and prop == "content":
            formats(c, {"value": "signature_text"})
    elif app == "com.apple.Safari" and prop == "URL":
        formats(c, {"value": "url"})
    elif app == "com.apple.systemevents":
        formats(c, {"element": "xml_element_name", "attribute": "xml_attribute_name"})
        if prop == "file type":
            formats(c, {"value": "four_character_code"})
        elif cls == "property list item" and prop in {None, "value"}:
            formats(c, {"value": "plist_string"})
    value = c["inputs"].get("value", {})
    if value.get("type") == "integer":
        if app == "com.apple.finder" and prop == "label index":
            value.update(min=0, max=7, unit="index", basis="finder_info_color_bits")
        elif app == "com.apple.Music" and cls == "EQ preset":
            value.update(unit="dB")
        elif app == "com.apple.reminders" and prop == "priority":
            value.update(unit="priority_code")


def cli(c, route):
    tool, args = route.get("tool"), route.get("args", [])
    formats(c, TOOLS.get(tool, {}))
    if tool == "grep":
        mode = "literal" if "-F" in args else "extended_regex" if "-E" in args else "basic_regex"
        formats(c, {"pattern": mode})
    if tool == "plutil" and "{value}" in args:
        at = args.index("{value}")
        if at and args[at - 1] in {"-string", "-bool", "-integer", "-float", "-json"}:
            formats(c, {"value": "plist_" + args[at - 1][1:]})
    if tool == "sips" and "--cropOffset" in args:
        for name, dimension in (("left", "width"), ("top", "height")):
            c["inputs"][name].update(unit="px", min=0, max_from="source." + dimension + "-" + dimension,
                                     basis="require_crop_within_source")
        c["verification"]["before"].append("validate_crop_rectangle_in_source_pixels")
