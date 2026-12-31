"""Apple events, application adapters and file tools have different target lifetimes."""

from . import core, inputs, properties

# Semantic types. A native adapter may encode dates or identifiers differently.
BOOLEAN = {
    "visible", "busy status", "package folder", "stationery", "shared", "modified",
    "smart", "disliked", "favorited", "locked", "password protected", "writable",
    "allday event", "completed", "flagged", "busy", "genius", "modifiable",
}
TEXT = {
    "name", "name extension", "displayed name", "description", "label", "text", "comment",
    "plaintext", "summary", "subject", "nickname", "organization", "maiden name", "suffix",
    "title", "department", "note", "job title", "last name", "first name", "middle name",
    "city", "street", "zip", "country", "country code", "state", "formatted address",
    "phonetic first name", "phonetic middle name", "phonetic last name",
    "custom title", "type identifier", "service name", "user name", "user identifier",
    "class", "path", "POSIX path", "volume", "creator type", "vcard", "tty", "source",
}
DATES = {"creation date", "modification date", "stamp date", "start date", "end date",
         "completion date", "due date", "allday due date"}
CONTAINER = {
    "event": "calendar", "reminder": "list", "list": "account", "note": "folder",
    "file": "folder", "folder": "folder", "disk item": "folder", "to recipient": "outgoing message",
    "email": "person", "phone": "person", "address": "person", "url": "person",
    "custom date": "person", "related name": "person", "social profile": "person",
    "person": "group", "group": "group", "album": "folder", "user playlist": "folder playlist",
    "folder playlist": "folder playlist", "property list item": "property list file",
}


def _reference(c, app, route):
    cls = route["class"]
    for key, ref in c["references"].items():
        if c["inputs"][key]["type"] != "app_object":
            continue
        target = CONTAINER.get(cls, "unknown") if key == "container" else cls
        ref["object_class"] = target
        if app in ("com.apple.finder", "com.apple.systemevents"):
            ref.update(by="posix_path", scope=["device", "filesystem"],
                       lifetime="until_moved_replaced_or_deleted")
        elif app in ("com.apple.reminders", "com.apple.Notes", "com.apple.iCal", "com.apple.mail"):
            ref["scope"] = ["app", "account"]
            if app == "com.apple.reminders":
                ref.update(by="id", alternative="typed_single_object_kbref")
                if target == "reminder":
                    ref["scope"].append("list")
            elif app == "com.apple.iCal":
                ref["by"] = "name" if target == "calendar" else "id"
                if target == "event":
                    ref["scope"].append("calendar")
            elif app == "com.apple.mail":
                ref["by"] = "id" if target == "outgoing message" else "name"
            elif target == "note":
                ref["scope"].append("folder")
        elif app == "com.apple.Terminal":
            ref.update(by="reference", lifetime="current_session_only")
    if app == "com.apple.AddressBook" and "item" in c["inputs"]:
        core.reference(c, "object", "person", "id", "app", "account")
        core.reference(c, "item", cls, "id", "app", "account", "person")
    if app == "com.apple.systemevents" and "item" in c["inputs"]:
        c["references"]["object"]["object_class"] = "property list file"
        core.reference(c, "item", cls, "name", "property_list_file")
    if "calendar" in c["inputs"]:
        core.reference(c, "calendar", "calendar", "name", "app", "account")


def _property(c, app, cls, prop):
    output = {"kind": "value", "value_type": None, "missing": "report_absence_separately"}
    if prop in BOOLEAN:
        output["value_type"] = "boolean"
    elif prop in TEXT:
        output["value_type"] = "string"
    elif prop in {"URL", "url", "home page"}:
        output.update(value_type="string", format="url")
    elif prop == "value" and cls in {"email", "phone", "url", "related name", "XML attribute"}:
        output["value_type"] = "string"
    elif prop == "company" and cls == "person":
        output["value_type"] = "boolean"
    elif prop in {"location", "recurrence"} and cls == "event":
        output["value_type"] = "string"
    elif cls == "EQ preset" and (prop == "preamp" or prop.startswith("band ")):
        output.update(value_type="number", unit="dB")
    elif prop == "dimensions" and cls == "image":
        output.update(value_type="integer_pair", unit="px", basis="width_height")
    elif prop == "file type" and app == "com.apple.systemevents":
        output.update(value_type="string", format="four_character_code")
    elif prop == "body" and cls in {"note", "reminder"}:
        output.update(value_type="string", format="html" if cls == "note" else "plain_text")
    elif prop in {"unread count", "label index", "priority"}:
        output["value_type"] = "integer"
    elif prop in DATES:
        output.update(value_type="timestamp", timezone="retain_instant_and_explicit_zone")
        if prop == "allday due date":
            output.update(value_type="calendar_day", timezone="local_calendar",
                          basis="date_without_time")
            core.terms(c, "Fälligkeit ohne Uhrzeit", "all-day due date")
            c["lookup"] = {"de": "Fälligkeitstag"}
            core.terms(c, "Fälligkeitstag")
        elif prop == "due date":
            core.terms(c, "Fälligkeitszeitpunkt mit Uhrzeit", "due date and time")
        if "due date" in prop:
            output["missing"] = "no_due_date_never_midnight"
    elif prop in {"size", "physical size"} and (
        (app == "com.apple.finder" and cls == "file") or app == "com.apple.systemevents"
    ):
        allocated = prop == "physical size"
        output.update(value_type="integer", unit="byte",
                      basis="allocated_storage" if allocated else "logical_length")
        if app == "com.apple.systemevents":
            output["scope"] = "item_or_recursive_tree"
        core.terms(c, *(("belegter Speicherplatz", "size on disk", "allocated bytes") if allocated
                        else ("logische Dateigröße", "Dateilänge in Bytes", "file length in bytes")))
        c["verification"]["after"].append("filesystem_allocated_bytes" if allocated
                                           else "filesystem_logical_length")
    elif prop == "duration" and app in {"com.apple.Music", "com.apple.TV",
                                      "com.apple.QuickTimePlayerX"}:
        output.update(value_type="number", unit="s")
    elif prop == "size" and app in {"com.apple.Music", "com.apple.TV"}:
        output.update(value_type="integer", unit="byte", basis="playlist_media_size")
    elif prop == "data size" and app == "com.apple.QuickTimePlayerX":
        output.update(value_type="integer", unit="byte")
    elif prop in {"id", "uid", "container", "parent"}:
        output["value_type"] = "object_id"
    c["result"] = output
    properties.describe(c, app, cls, prop)


def _apple_event(c, app, route):
    cls, command, prop = route["class"], route["command"], route.get("property")
    before, after = c["verification"]["before"], c["verification"]["after"]
    c["subject"] = cls
    if prop:
        c["property"] = prop
    c["operation"] = {"get": "read_property", "set": "set_property", "make": "create",
                      "remove": "remove_membership", "add": "add_membership"}.get(command, command)
    before.append("verify_apple_events_permission")
    _reference(c, app, route)
    inputs.apple(c, app, cls, prop)
    if "name" in c["inputs"]:
        c["inputs"]["name"]["format"] = "object_name"
    if app in ("com.apple.iCal", "com.apple.reminders"):
        for name in c["inputs"].keys() & {"start", "end", "due"}:
            c["inputs"][name]["format"] = "iso8601_timestamp_with_zone"
    if command == "get":
        _property(c, app, cls, prop)
        after.append("cross_check_same_object_property")
    elif command == "exists":
        core.result(c, "value", "boolean", missing="distinguish_absent_from_access_failure")
        after.append("independent_object_lookup")
    elif command == "make":
        if app == "com.apple.mail" and cls == "to recipient":
            core.result(c, "state_change", "draft_recipient", source="apps/mail.py")
            before.append("snapshot_draft_recipient_addresses")
            after.append("same_draft_has_requested_recipient_added_once")
            properties.lookup(c, "Adressaten ergänzen", "add draft recipient")
        else:
            core.result(c, "value", "object_id")
        after.append("unique_new_object_in_expected_container")
    else:
        core.result(c, "state_change")
        before.append("capture_target_identity_and_version")
        if command == "set":
            after.append("same_identity_with_requested_property")
            if prop in DATES and "value" in c["inputs"]:
                c["inputs"]["value"]["format"] = "iso8601_timestamp_with_zone"
                if prop == "allday due date":
                    c["inputs"]["value"]["basis"] = "local_calendar_day"
            if prop in TEXT and c["inputs"].get("value", {}).get("type") == "text":
                c["inputs"]["value"].setdefault("format", "plain_text")
            if cls == "file" and prop == "name":
                core.rename(c, "value")
        elif command == "delete":
            after.append("identity_absent_from_original_container")
        elif command == "move":
            after.append("same_identity_in_destination_only")
        elif command in {"add", "remove"}:
            after.append("verify_membership_and_preserved_object")
        elif command == "duplicate":
            after.append("distinct_copy_and_unchanged_original")
    if app == "com.apple.finder":
        if command == "duplicate":
            before.append("snapshot_source_bytes_and_identity")
            after.append("copy_bytes_match_snapshot_including_trailing_newline")
        if command == "set" and prop in {"comment", "label index", "name extension", "locked"}:
            after.append("read_property_again_by_current_identity")
            if prop == "name extension":
                after.extend(["content_bytes_unchanged", "old_path_no_longer_resolves_to_item"])
            elif prop == "label index":
                before.append("require_numeric_label_not_visual_tag_color")
                after.append("numeric_label_index_matches")
            elif prop == "locked":
                before.append("remember_original_lock_state")
        if prop == "label index":
            core.terms(c, "Etikettennummer", "numeric label index")
    if app == "com.apple.Notes" and cls == "note":
        if command == "move":
            _note_move(c)
        if command == "set" and prop == "body":
            before.extend(["capture_note_identity_and_body_revision", "check_formatting_loss_consent"])
            after.extend(["same_account_and_folder", "read_full_body_without_truncation",
                          "rendered_plaintext_matches_requested_text"])
            c["verification"]["on_interruption"].append("read_by_note_id_before_any_retry")
            c["side_effects"].append("rewrites_entire_note")
            c["inputs"]["value"]["format"] = "notes_html_body"
    if app == "com.apple.reminders" and command == "delete" and cls == "list":
        c["operation"] = "delete_list"
        before.extend(["bind_list_id_within_account", "inventory_child_reminder_ids",
                       "confirm_scope_including_all_children"])
        after.extend(["other_accounts_and_lists_unchanged", "reconcile_all_child_reminders"])
        c["side_effects"].append("contained_reminders_at_risk")
        c["gaps"].append("deletion.child_disposition")
        core.terms(c, "Erinnerungsliste löschen", "delete a reminder list")
    if app == "com.apple.mail" and cls in {"outgoing message", "to recipient"}:
        c["safety"]["publication"] = "draft_only_never_send"
        before.append("bind_unsent_draft_id")
        after.append("same_draft_still_unsent")
        if command == "set" and prop == "subject":
            c["operation"] = "change_draft_subject"
            c["inputs"]["value"]["format"] = "single_line_subject"
            core.terms(c, "Betreff des Mailentwurfs ändern", "change the draft email subject")


def _note_move(c):
    checks = c["verification"]
    checks["before"].extend(["bind_account_source_folder_and_note_id",
                             "resolve_distinct_destination_folder_in_account"])
    checks["after"].extend(["same_note_id_in_destination", "note_id_absent_from_source",
                            "same_account_and_unchanged_note_content"])
    checks["on_interruption"].append("inspect_both_folders_before_retry_or_cleanup")
    core.terms(c, "Notiz ablegen", "file a note in another folder")


def _notes(c, op):
    before, after = c["verification"]["before"], c["verification"]["after"]
    inputs.formats(c, {"name": "folder_name", "title": "note_title", "query": "search_text"},
                   max_characters=500)
    if "note" in c["inputs"]:
        by = "id_or_title_fragment" if c["effect"] == "read" else "id_or_exact_title"
        core.reference(c, "note", "note", by, "account", "folder")
    if "folder" in c["inputs"]:
        core.reference(c, "folder", "folder", "id_or_name", "account")
    for field in ("text", "old", "new"):
        if field in c["inputs"]:
            c["inputs"][field].update(format="plain_text", max_characters=20000)
    if "formatting" in c["inputs"]:
        c["inputs"]["formatting"].update(format="explicit_consent", choices=["may_change"])
    if c["effect"] == "read":
        core.result(c, "list" if op in {"accounts", "folders"} else "value", "object")
        after.append("compare_note_or_folder_ids_and_check_for_truncation")
    elif op in {"create", "create_in", "create_folder"}:
        after.append("new_identity_in_intended_account_and_folder")
    elif op in {"delete", "delete_empty_folder"}:
        if op == "delete_empty_folder":
            before.append("confirm_empty_folder_and_exact_name")
        after.append("identity_absent_from_original_container")
    elif op in {"rename_folder", "move"}:
        after.append("same_identity_at_requested_destination")
        if op == "move":
            _note_move(c)
    if op in {"append", "edit", "rename", "replace"}:
        before.extend(["capture_note_identity_and_body_revision", "unlocked_without_attachments",
                       "check_formatting_loss_consent"])
        c["side_effects"].extend(["rewrites_entire_note", "formatting_may_change"])
        after.append("same_note_identity_and_requested_body_change")
        after.extend(["same_account_and_folder", "read_full_body_without_truncation"])
        if op == "replace":
            after.append("complete_plaintext_matches_request")
            core.terms(c, "gesamten Notiztext ersetzen", "replace entire note text")
    if op == "append":
        c["operation"] = "append_note"
        before.append("check_section_not_already_present")
        after.extend(["original_prefix_unchanged", "requested_suffix_added_exactly_once"])
        c["verification"]["on_interruption"].append("check_exact_suffix_before_new_decision")
        core.terms(c, "Absatz an bestehende Notiz anhängen", "append text to an existing note")


def _adapter(c, app, action, route):
    adapter, op = route["adapter"], route["operation"]
    c["interfaces"] = [adapter]
    c["operation"] = action.get("capability") or op
    before, after = c["verification"]["before"], c["verification"]["after"]
    if c["effect"] != "read" and c["result"]["kind"] == "unknown":
        core.result(c, "state_change")
    if adapter == "macos.notes" and app == "com.apple.Notes":
        _notes(c, op)
    elif adapter == "macos.safari" and app == "com.apple.Safari":
        inputs.formats(c, {"query": "tab_search_text"}, max_characters=2000)
        if op in {"tabs", "find"}:
            core.result(c, "list", "tab")
        if op == "read":
            core.result(c, "value", "object", text_limit=20000, truncation="explicit_flag")
        if "tab" in c["inputs"]:
            core.reference(c, "tab", "browser_tab", "reference_or_unique_url_or_title",
                           "browser", "window", lifetime="current_tab_generation", source="tabs")
        if "url" in c["inputs"]:
            c["inputs"]["url"]["format"] = "http_or_https"
        after.append("verify_tab_identity_and_url_or_confirm_closure")
    elif adapter == "macos.photos" and app == "com.apple.Photos":
        inputs.formats(c, {"name": "album_name"})
        if op in {"status", "asset", "album_assets"}:
            core.result(c, "list" if op == "album_assets" else "value", "object")
        elif op in {"album_create", "import"}:
            core.result(c, "list" if op == "import" else "value", "object_id")
        for name in sorted(c["references"].keys() & {"id", "ids", "album"}):
            c["references"][name].update(object_class="album" if name == "album" else "asset",
                                         by="adapter_id", scope=["photo_library"])
        after.append("independent_photo_library_lookup")
    elif adapter == "macos.logic" and app == "com.apple.logic10":
        before.append("bind_saved_project_revision")
        after.append("independent_project_file_check")
        if op in {"tempo", "sample_rate", "track_count"}:
            kind, unit = {"tempo": ("number", "BPM"), "sample_rate": ("integer", "Hz"),
                          "track_count": ("integer", "count")}[op]
            core.result(c, "value", kind, unit=unit, basis="saved_project")
        elif op in {"key", "time_signature", "missing_files", "track_list"}:
            core.result(c, "list" if op == "track_list" else "value", "object",
                        basis="saved_project")
    elif adapter == "macos.logic.live" and app == "com.apple.logic10":
        inputs.formats(c, inputs.LOGIC)
        if "level_db" in c["inputs"]:
            c["inputs"]["level_db"]["unit"] = "dB"
        before.append("verify_accessibility_permission")
        if "project" in c["inputs"]:
            before.append("bind_open_project_and_window")
        if op in {"tracks", "mixer", "transport", "parameters", "automation_points", "presets",
                  "regions", "markers", "dialogs"}:
            scope = {"tracks": "visible_headers_only", "regions": "visible_tracks_only"}.get(op)
            core.result(c, "value", "object", basis="live_project", scope=scope or "current_view")
        if op == "mixer":
            before.append("capture_transport_and_playhead_position")
            after.append("compare_at_same_playhead_position")
        if "window" in c["inputs"]:
            core.reference(c, "window", "plugin_window", "title_and_plugin", "session",
                           lifetime="current_window_generation")
        if "project" in c["inputs"]:
            core.reference(c, "project", "project", "name", "session", "window",
                           lifetime="current_window_generation")
        after.append("reread_live_project_state")
        c["measurement"]["retest_on_change"].extend(["surface", "locale"])
    elif adapter == "macos.logic.keys" and app == "com.apple.logic10":
        inputs.formats(c, inputs.LOGIC_KEYS)
        before.append("verify_accessibility_permission")
        if op == "search_commands":
            core.result(c, "list", "object", basis="current_key_assignments", scope="first_50_matches")
        else:
            before.extend(["bind_open_project_and_window", "resolve_command_name_to_one_unshared_key",
                           "verify_focused_area"])
            core.reference(c, "project", "project", "name", "session", "window",
                           lifetime="current_window_generation")
            after.append("compare_project_window_before_and_after")
        c["measurement"]["retest_on_change"].extend(["surface", "locale", "keyboard_layout"])
    else:
        c["gaps"].append("adapter.semantics")


def _file_checks(c, action, route, rule):
    verification = c["verification"]
    before, after = verification["before"], verification["after"]
    verification["output_plan"] = rule
    after.append("validate_output_against_applicable_plan_checks_and_requested_inputs")
    if "writes_output_path" in c["side_effects"]:
        if c["effect"] == "read":
            # The manifest says read. Preserve the discrepancy until the route is reviewed.
            c["safety"]["authorization"] = "resolve_output_write_before_use"
            if route.get("stdout") == "{target}":
                c["side_effects"].append("stdout_saved_as_new_file")
        return
    tool, args = route["tool"], route["args"]
    before.append("snapshot_source_bytes_and_identity")
    if tool == "plutil" and args == ["-convert", "xml1", "{source}"]:
        core.result(c, "file", "file", format="xml_plist", destination="source")
        c["side_effects"].append("replaces_original")
        before.append("confirm_replacement_of_source")
        after.append("same_plist_values_in_xml_at_original_path")
    elif tool in {"bzip2", "gzip"}:
        suffix = ".bz2" if tool == "bzip2" else ".gz"
        if "-S" in args:
            suffix = ".{suffix}"
        destination = "strip_suffix" if "-d" in args else "append_suffix"
        core.result(c, "file", "file", destination=destination, suffix=suffix)
        c["side_effects"].append("creates_derived_file")
        before.extend(["require_known_suffix_and_distinct_output", "destination_absent"])
        after.append("decompressed_bytes_match_uncompressed_bytes")
        if "-k" in args:
            after.append("source_unchanged")
        else:
            c["side_effects"].append("removes_original")
            before.append("confirm_removal_of_source")
            after.append("old_source_absent")
    else:
        c["gaps"].append("effect.implicit_output")


def describe(c, app, action, route, rule=None):
    if route["kind"] == "apple_event":
        _apple_event(c, app, route)
    elif route["kind"] == "adapter":
        _adapter(c, app, action, route)
    else:
        core.generic(c, action, route, output_plan=rule)
        if route["kind"] == "cli":
            inputs.cli(c, route)
            if rule:
                _file_checks(c, action, route, rule)
            if app == "org.blenderfoundation.blender":
                for key in c["inputs"].keys() & {"height", "width", "depth", "radius"}:
                    c["inputs"][key]["unit"] = "blender_unit"
    for ref in c["references"].values():
        if ref["lifetime"] == "unknown" and ref["by"] in {
            "id", "adapter_id", "name", "id_or_exact_title", "id_or_title_fragment", "id_or_name"
        }:
            ref.update(lifetime="single_resolution_only", lifetime_basis="conservative_policy")
            c["verification"]["before"].append("resolve_again_in_same_scope_and_compare_identity")
