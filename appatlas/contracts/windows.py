"""Windows adapter semantics from winapps. The route id alone does not imply UIA."""

from . import core

APPS = {
    "windows.notepad": "Microsoft.WindowsNotepad",
    "windows.calculator": "Microsoft.WindowsCalculator",
    "windows.paint": "Microsoft.Paint",
    "windows.explorer": "Microsoft.Windows.Explorer",
}

MATH = {
    "add": ("Zahlen zusammenzählen", "add two numbers"),
    "subtract": ("Differenz ausrechnen", "subtract one number from another"),
    "divide": ("durch eine Zahl teilen", "divide into equal parts"),
    "multiply": ("zwei Zahlen malnehmen", "multiply two numbers"),
    "square": ("Zahl hoch zwei", "square a number"),
    "square_root": ("Quadratwurzel ziehen", "find the square root"),
    "reciprocal": ("Kehrwert berechnen", "one divided by a number"),
}

LOOKUP = {
    ("windows.calculator", "subtract"): "Restbetrag",
    ("windows.calculator", "multiply"): "Zahlen malnehmen",
    ("windows.calculator", "reciprocal"): "Multiplikationsinverse",
    ("windows.explorer", "list"): "Verzeichnisinhalt",
    ("windows.explorer", "reveal"): "Speicherort zeigen",
    ("windows.paint", "rotate_right"): "Rechtsdrehung",
}


def describe(c, app, action, route):
    adapter = route.get("adapter")
    if route["kind"] != "adapter" or adapter not in APPS or APPS[adapter] != app:
        return core.generic(c, action, route)
    op = route["operation"]
    if phrase := LOOKUP.get((adapter, op)):
        c["lookup"] = {"de": phrase}
        core.terms(c, phrase)
    before, after = c["verification"]["before"], c["verification"]["after"]
    if adapter in {"windows.notepad", "windows.calculator"}:
        c["interfaces"] = ["uia"]
        core.reference(c, "window", "window", "process_and_window_identity", "desktop", "app",
                       lifetime="current_window_generation")
        before.extend(["interactive_session", "unique_uia_target", "match_de_control_labels"])
        before.extend(["bind_hwnd_pid_thread_and_process_start", "check_foreground_and_dpi_context"])
        c["measurement"]["retest_on_change"].extend(["uia_tree", "locale", "display_scale"])
    if adapter == "windows.notepad":
        c["inputs"]["file"]["max_bytes"] = 200000
        before.extend(["existing_text_file", "basename_not_already_open", "selected_tab_matches_file"])
        c["side_effects"].append("opens_and_closes_own_tab")
        if op == "read_text":
            c["operation"] = "read_file_text"
            core.result(c, "value", "string", format="plain_text")
            after.append("compare_decoded_file_to_document")
            core.terms(c, "Inhalt einer Textdatei anzeigen", "read the contents of a text file")
        elif op == "write_text":
            c["operation"] = "replace_file_text"
            c["inputs"]["text"]["format"] = "plain_text_controls_only_lf_and_tab"
            c["safety"].update(on_existing="replace_existing_file_only",
                               authorization="explicit_replacement_scope")
            c["side_effects"].append("previous_contents_replaced")
            before.extend(["capture_file_version_and_encoding", "confirm_full_replacement"])
            after.extend(["same_target_on_disk", "independently_decode_saved_file",
                          "normalized_text_equals_requested_content", "verify_encoding_and_newlines"])
            core.result(c, "state_change", "saved_file")
            c["gaps"].append("file.encoding_preservation")
            core.terms(c, "Dateiinhalt ersetzen und speichern", "overwrite the existing text file")
    elif adapter == "windows.calculator" and op in MATH:
        c["operation"] = "calculate_" + op
        before.append("calculator_standard_mode")
        for spec in c["inputs"].values():
            spec.update(format="decimal_comma", max_integer_digits=9, max_fraction_digits=6)
        c["side_effects"].append("replaces_calculator_display")
        if op in {"divide", "reciprocal", "square_root"}:
            before.append({"divide": "b_nonzero", "reciprocal": "a_nonzero",
                           "square_root": "a_nonnegative"}[op])
        core.result(c, "value", "string", format="de_decimal_display", missing="reject_error_display")
        after.extend(["read_calculator_display", "compare_to_independent_arithmetic"])
        core.terms(c, *MATH[op])
    elif adapter == "windows.paint" and op != "open":
        c["interfaces"] = ["system_drawing"]
        c["operation"] = "image_" + op
        c["inputs"]["target"]["extensions"] = [".png", ".bmp", ".jpg"]
        before.append("source_image_decodable")
        if op == "crop":
            before.append("crop_rectangle_within_source")
        after.extend(["original_image_unchanged", "expected_format_and_dimensions",
                      "independent_pixel_check_" + op])
        core.result(c, "file", "image", dimensions_unit="px")
        phrases = {"flip_horizontal": ("Bild links und rechts vertauschen", "mirror left to right"),
                   "rotate_right": ("Bild im Uhrzeigersinn drehen", "rotate clockwise"),
                   "convert": ("Bildformat ändern", "save in another image format"),
                   "resize": ("Bild auf Pixelmaß bringen", "change the image dimensions"),
                   "crop": ("Bildausschnitt auswählen", "save part of the image")}
        core.terms(c, *phrases.get(op, ()))
    elif op in {"open", "open_folder", "reveal"}:
        c["operation"] = {"open": "open_image", "open_folder": "open_directory",
                          "reveal": "reveal_file"}[op]
        c["interfaces"] = ["windows_shell" if adapter == "windows.explorer" else "paint_window"]
        c["side_effects"].append("opens_or_changes_window")
        core.result(c, "state_change", "window")
        after.append("selected_file_matches_path" if op == "reveal" else "window_shows_exact_path")
        if op == "reveal":
            core.terms(c, "Datei im Ordner markieren", "show and select file in Explorer")
    elif adapter == "windows.explorer":
        c["interfaces"] = ["windows_filesystem"]
        c["operation"] = {"copy": "copy_file", "move": "move_file", "list": "list_directory",
                          "create_folder": "create_directory", "recycle": "recycle_file"}.get(op, "unknown")
        if op == "rename":
            core.rename(c, "name")
            c["inputs"]["name"]["format"] = "windows_leaf_no_leading_or_trailing_dots_or_spaces"
            core.result(c, "state_change", "file")
        elif op == "list":
            core.result(c, "list", "directory_entry", max_items=500, overflow="blocked",
                        file_size_unit="byte")
            after.append("compare_names_types_and_file_sizes")
            core.terms(c, "Ordnerinhalt auflisten", "list files and folders")
        elif op == "recycle":
            core.result(c, "state_change", "recycled_file")
            before.extend(["capture_file_identity", "verify_recycle_bin_available"])
            after.extend(["old_path_absent", "confirm_matching_recycle_bin_entry"])
            c["gaps"].append("recycle_bin.recovery_unconfirmed")
            core.terms(c, "in den Papierkorb legen", "move file to recycle bin")
        elif op == "create_folder":
            before.append("parent_directory_exists")
            after.append("directory_exists_at_target")
            core.terms(c, "Unterverzeichnis erstellen", "create a new folder")
        elif op in {"copy", "move"}:
            before.extend(["capture_volume_and_file_identity", "reject_source_target_alias",
                           "snapshot_source_bytes_and_identity"])
            after.append("reopen_exact_destination_and_check_volume")
            after.extend(["destination_bytes_match_source_snapshot",
                          "source_unchanged" if op == "copy" else "old_source_absent"])
            core.terms(c, *({"copy": ("Dateikopie anlegen", "make a copy of the file"),
                             "move": ("Datei in anderen Ordner verschieben", "move file to another folder")}[op]))
