"""Contracts for site.export entries. Historical levels never authorize publication."""

from copy import deepcopy

from . import core

OPERATIONS = {
    "oeffnen": "open_page", "suchen": "search", "text": "prepare_text",
    "entwurf": "prepare_draft", "nachricht": "prepare_message", "grenzen": "describe_limits",
    "bedingungen": "read_terms", "stand": "read_service_status", "lesen": "read",
    "kosten": "estimate_cost", "modelle": "list_models", "orte": "manage_saved_channels",
    "gebot": "set_auction_reminder", "uebung": "simulate_bid",
}
MARKET = {
    "anzeige.neu": "publish_listing", "anzeige.ausfuellen": "fill_listing",
    "entwurf.verwalten": "manage_drafts", "entwurf.vorschau": "preview_listing",
    "anzeigen.liste": "list_own_listings", "anzeigen.bearbeiten": "edit_listing",
    "anzeigen.reservieren": "reserve_listing", "anzeigen.reservierung_aufheben": "release_reservation",
    "anzeigen.verlaengern": "extend_listing", "anzeigen.entfernen": "delete_listing",
    "nachrichten.lesen": "read_enquiries", "nachrichten.antworten": "send_reply",
    "suche.schnaeppchen": "prepare_saved_search", "suche.verwalten": "manage_saved_searches",
    "suche.treffer": "evaluate_matches", "schablone.stand": "read_overlay_status",
    "schablone.schalten": "toggle_overlay", "schablone.karte": "check_surface",
}
RELEASE = {
    "publish_listing": "new_listing_matches_approved_draft",
    "edit_listing": "same_listing_matches_approved_changes",
    "reserve_listing": "same_listing_reserved",
    "release_reservation": "same_listing_no_longer_reserved",
    "extend_listing": "same_listing_expiry_extended",
    "delete_listing": "same_listing_confirmed_deleted",
    "send_reply": "same_thread_contains_exact_approved_reply_once",
}


READS = {
    "describe_limits": ("site_limits", "compare_supported_actions_and_exclusions"),
    "read_terms": ("terms_summary", "check_source_scope_and_terms_version"),
    "read_service_status": ("service_status", "check_service_components_and_timestamp"),
    "search": ("offer_results", "distinguish_unavailable_sources_from_no_matches"),
    "read": ("repository_data", "match_repository_kind_and_truncation"),
    "estimate_cost": ("token_cost_estimate", "recompute_total_from_token_counts_and_prices"),
    "list_models": ("model_catalog", "compare_filters_prices_and_availability"),
    "list_own_listings": ("account_listings", "verify_account_and_listing_ids"),
    "read_enquiries": ("enquiry_thread", "verify_account_listing_thread_and_no_reply"),
    "read_overlay_status": ("overlay_status", "compare_current_overlay_state_without_toggling"),
    "check_surface": ("surface_comparison", "compare_saved_anchors_to_same_live_document"),
}
BRANCHES = {
    "discord.orte": "saved_channels", "discord.merken": "channel_saved",
    "discord.vergessen": "channel_removed", "entwurf.liste": "draft_list",
    "entwurf.lesen": "draft_record", "entwurf.aendern": "draft_revision",
    "entwurf.loeschen": "draft_absent", "suche.liste": "saved_searches",
    "suche.loeschen": "saved_search_absent", "treffer.aufnehmen": "local_match_added",
    "vergleich.hinzufuegen": "comparison_added", "treffer.liste": "ranked_matches",
}


def describe(site_id, function):
    from .catalog import steps as step_contracts

    key, effect = function["id"], function["wirkung"]
    c = core.contract("web", effect)
    steps = list(function["ablauf"])
    if site_id != "kleinanzeigen" and not key.startswith(site_id + "."):
        raise ValueError("function belongs to a different website")
    c["steps"] = steps
    c["interfaces"] = ["site_function"]
    c["operation"] = (MARKET.get(key, "unknown") if site_id == "kleinanzeigen"
                      else OPERATIONS.get(key.removeprefix(site_id + "."), "unknown"))
    op = c["operation"]
    safety, checks = c["safety"], c["verification"]
    before, after = checks["before"], checks["after"]
    terms = function.get("worte", {})
    for lang in ("de", "en"):
        phrases = (phrase for phrase in terms.get(lang, ()) if len(phrase.split()) >= 2)
        core.terms(c, function["titel"].get(lang), *phrases)
    if effect not in {"lesen", "schreiben", "bedienen", "freigabe"}:
        c["gaps"].append("effect")
    specs = step_contracts(site_id, function)
    if specs:
        c["step_contracts"] = specs
        before.append("validate_required_fields_for_selected_steps_only")
        if any(s["effect"] == "schreiben" for s in specs):
            c["side_effects"].append("may_change_local_records")
        if effect == "lesen" and any(s["effect"] != "lesen" for s in specs):
            safety["authorization"] = "read_steps_only_until_separately_authorized"
            safety["excluded_from_read"] = [s["id"] for s in specs if s["effect"] != "lesen"]
            c["gaps"].append("effect.non_read_step_in_read_function")
    else:
        c["gaps"].append("input.step_parameters_not_exported")
        safety["authorization"] = "blocked_unknown_steps"
    c["measurement"]["retest_on_change"].extend(["site_profile", "step_sequence", "surface_digest"])
    core.reference(c, "site", "website", "site_id", "device", "browser_profile",
                   lifetime="current_profile_version")
    c["references"]["site"]["id"] = site_id
    if masks := function.get("masken"):
        before.extend(["match_live_viewport_zoom_and_display_scale", "reject_covered_or_stale_anchor"])
        c["measurement"]["retest_on_change"].extend(["document_generation", "viewport", "display_scale"])
        c["surfaces"] = [{k: deepcopy(m[k]) for k in ("host", "zustand", "karte", "version", "sha256", "anker")}
                         for m in masks]
        core.reference(c, "page", "document", "tab_and_document_identity",
                       "origin", "window", "tab", lifetime="until_navigation")
        before.extend(["verify_host_and_surface_digest", "verify_unique_live_anchors",
                       "verify_same_window_tab_and_document"])
    elif effect in {"freigabe", "bedienen"}:
        c["gaps"].append("surface.binding_not_exported")
    if op == "search":
        after.extend(["verify_requested_filters_and_sort_selection",
                      "distinguish_exact_empty_results_from_suggestions"])
    if op in {"manage_drafts", "preview_listing", "manage_saved_searches", "evaluate_matches"}:
        safety["publication"] = "local_only_never_submit"
        before.extend(["bind_local_record_and_revision", "exclude_live_listing_or_saved_site_search"])
        after.append("no_live_form_saved_or_submitted")
        if op == "manage_drafts":
            after.append("read_price_and_description_or_verify_deleted_id_absent")
            core.terms(c, "lokalen Anzeigenentwurf ändern", "edit a local listing draft")
        if op == "evaluate_matches":
            after.append("use_reference_price_and_distinguish_synthetic_matches")
    if op in RELEASE or effect == "freigabe":
        safety.update(publication="explicit_human_release_only", authorization="one_bound_release")
        release_step = {"publish_listing": "anzeige.veroeffentlichen",
                        "edit_listing": "anzeige.veroeffentlichen",
                        "send_reply": "antwort.senden"}.get(op, key)
        if (effect != "freigabe" or not specs or steps[-1] != "freigabe.stand"
                or op not in RELEASE or release_step not in steps[:-1]):
            c["gaps"].append("release.invalid_boundary")
            safety["publication"] = "blocked_unknown_boundary"
            safety["authorization"] = "blocked_unknown_steps"
        c["side_effects"].append("external_state_change")
        obj = "thread" if op == "send_reply" else "draft" if op == "publish_listing" else "listing"
        core.reference(c, obj, obj, "unique_id", "site", "account",
                       lifetime="until_target_or_approved_content_changes")
        before.extend(["bind_account_target_and_content_revision", "show_exact_effect_for_approval",
                       "require_human_release_for_unchanged_target"])
        after.extend(["read_matching_release_status", "independent_account_readback"])
        if op in RELEASE:
            after.append(RELEASE[op])
        checks["on_interruption"].extend(["lookup_same_release", "reconcile_external_state_no_resubmit"])
        core.result(c, "state_change", "confirmed_external_state", missing="unconfirmed")
        if op == "publish_listing":
            core.terms(c, "Anzeige nach Freigabe veröffentlichen", "publish approved listing")
    elif op in {"fill_listing", "preview_listing", "prepare_draft", "prepare_message", "prepare_text"}:
        safety["publication"] = "draft_only_never_send"
        core.result(c, "state_change", "prepared_content")
        after.extend(["prepared_content_matches_input", "nothing_submitted_or_sent"])
        if op == "fill_listing":
            core.terms(c, "Inserat nur ausfüllen", "fill listing form only")
    elif op in {"set_auction_reminder", "simulate_bid"}:
        safety["publication"] = "no_real_bid"
        core.result(c, "state_change", "reminder" if op == "set_auction_reminder" else "simulation")
        after.extend(["read_back_local_plan_or_simulation", "no_bid_placed"])
    elif op in {"manage_saved_channels", "manage_drafts", "manage_saved_searches", "evaluate_matches"}:
        before.append("bind_requested_suboperation_and_record_identity")
        after.append("verify_selected_result_or_reread_only_the_selected_record_change")
        if specs and all(s["id"] in BRANCHES for s in specs):
            outcomes = {s["id"]: {"kind": "value" if s["effect"] == "lesen" else "state_change",
                                  "value_type": BRANCHES[s["id"]]} for s in specs}
            core.result(c, "branch_dependent", "selected_step", outcomes=outcomes)
        else:
            c["gaps"].append("effect.multiple_step_outcomes")
    elif effect == "lesen":
        if specs and op in READS:
            shape, check = READS[op]
            core.result(c, "value", "object", format=shape)
            if op == "estimate_cost":
                c["result"]["unit"] = "USD"
            after.append(check)
        else:
            core.result(c, "value")
        after.append("cross_check_response_scope_and_freshness")
    elif op == "prepare_saved_search":
        core.result(c, "state_change", "local_search_and_browser_state")
        after.extend(["read_local_search_criteria", "verify_open_search_without_site_subscription"])
    elif effect == "bedienen":
        core.result(c, "state_change", "browser_state")
        after.append("verify_expected_page_or_overlay_state")
    else:
        c["gaps"].append("effect.multiple_step_outcomes")
    if effect != "freigabe" and {"anzeige.veroeffentlichen", "antwort.senden"} & set(steps):
        safety["publication"] = "blocked_unknown_boundary"
        c["gaps"].append("release.invalid_boundary")
    return c
