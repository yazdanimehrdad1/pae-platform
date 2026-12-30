// GENERATED from contracts/openapi/intelli-gateway.openapi.json by scripts/api-types.mjs.
// Do not edit: run `make api-types`. Import it as `@contracts/intelli-gateway`.

export interface paths {
    "/api/.well-known/jwks.json": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The public keys access tokens are signed with (JWK Set) */
        get: operations["jwks_api__well_known_jwks_json_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/.well-known/openid-configuration": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** OIDC discovery: the issuer and where its keys are */
        get: operations["discovery_api__well_known_openid_configuration_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/healthz": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Liveness
         * @description Dependency-free liveness check (the Docker HEALTHCHECK hits it).
         */
        get: operations["healthz_api_healthz_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/readyz": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Readiness
         * @description Ready to serve: its own Postgres answers (when one is configured). The deploy waits on it.
         */
        get: operations["readyz_api_readyz_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/audit-events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Logins, logouts and account changes, newest first (super admins) */
        get: operations["list_audit_events_api_v1_audit_events_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/introspect": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * nginx's login check: the session's access token, in the X-Auth-Token header
         * @description For web-plusdas's nginx only (its auth_request; nginx serves this path to nobody else):
         *     turns the session cookie into a short-lived signed JWT (header X-Auth-Token) that nginx
         *     forwards to backend-ot as `Authorization: Bearer`, and the role (X-Auth-Role).
         */
        get: operations["introspect_api_v1_auth_introspect_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/login": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Log in: sets the session cookie */
        post: operations["login_api_v1_auth_login_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/logout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Log out: ends the session and clears the cookie */
        post: operations["logout_api_v1_auth_logout_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/conversations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Your AI conversations, newest first */
        get: operations["list_conversations_api_v1_conversations_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/conversations/{conversation_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One of your conversations: every question, answer, what the AI read, tokens */
        get: operations["get_conversation_api_v1_conversations__conversation_id__get"];
        put?: never;
        post?: never;
        /** Delete one of your conversations for good, with every question and answer */
        delete: operations["delete_conversation_api_v1_conversations__conversation_id__delete"];
        options?: never;
        head?: never;
        /** Rename one of your conversations */
        patch: operations["rename_conversation_api_v1_conversations__conversation_id__patch"];
        trace?: never;
    };
    "/api/v1/conversations/{conversation_id}/turns/{turn_id}/feedback": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Rate an answer (up / down, optional comment); a null rating clears it */
        put: operations["set_feedback_api_v1_conversations__conversation_id__turns__turn_id__feedback_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/forecast/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** PV forecast health: active provider, fallbacks, last success per site */
        get: operations["forecast_health_api_v1_forecast_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/forecast/refresh": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Fetch new PV forecasts now (admin) */
        post: operations["refresh_forecast_api_v1_forecast_refresh_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/load-forecast/refresh": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Rebuild load forecasts now (admin) */
        post: operations["refresh_load_forecast_api_v1_load_forecast_refresh_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The logged-in user (also while two-factor sign-in still has to be set up) */
        get: operations["me_api_v1_me_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/mfa/confirm": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Finish setting up two-factor sign-in with a code from the app */
        post: operations["confirm_mfa_setup_api_v1_me_mfa_confirm_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/mfa/disable": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Turn two-factor sign-in off (engineers only; needs a current code) */
        post: operations["disable_mfa_api_v1_me_mfa_disable_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/mfa/setup": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Start setting up two-factor sign-in: a new secret for your authenticator app */
        post: operations["start_mfa_setup_api_v1_me_mfa_setup_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/notes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Your notes, most recently updated first */
        get: operations["list_notes_api_v1_me_notes_get"];
        put?: never;
        /** Add a note */
        post: operations["create_note_api_v1_me_notes_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/notes/{note_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Edit a note */
        put: operations["update_note_api_v1_me_notes__note_id__put"];
        post?: never;
        /** Delete a note */
        delete: operations["delete_note_api_v1_me_notes__note_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/password": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Change your own password (your other sessions end; this one stays) */
        put: operations["change_password_api_v1_me_password_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/preferences": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** All your preferences */
        get: operations["list_preferences_api_v1_me_preferences_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/preferences/{key}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One preference */
        get: operations["get_preference_api_v1_me_preferences__key__get"];
        /** Set a preference (any JSON value) */
        put: operations["put_preference_api_v1_me_preferences__key__put"];
        post?: never;
        /** Remove a preference */
        delete: operations["delete_preference_api_v1_me_preferences__key__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/sessions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Your logged-in browsers, most recently used first */
        get: operations["list_sessions_api_v1_me_sessions_get"];
        put?: never;
        post?: never;
        /** Log out everywhere else (every session but this one) */
        delete: operations["end_other_sessions_api_v1_me_sessions_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/sessions/{session_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** Log one of your browsers out */
        delete: operations["end_session_api_v1_me_sessions__session_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/trends": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Your saved trends, in your order */
        get: operations["list_trends_api_v1_me_trends_get"];
        put?: never;
        /** Save a trend (added last) */
        post: operations["create_trend_api_v1_me_trends_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/trends/order": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Reorder your trends */
        put: operations["reorder_trends_api_v1_me_trends_order_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/trends/{trend_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Replace a trend's name, points, scale and styles */
        put: operations["update_trend_api_v1_me_trends__trend_id__put"];
        post?: never;
        /** Delete a trend */
        delete: operations["delete_trend_api_v1_me_trends__trend_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/site-profiles": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Every synced or onboarded site: approved version and pending change count */
        get: operations["list_site_profiles_api_v1_site_profiles_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/site-profiles/sync": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Read every site from backend-ot now (approves nothing) */
        post: operations["sync_all_site_profiles_api_v1_site_profiles_sync_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Sites the user can access */
        get: operations["list_sites_api_v1_sites_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/ask": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Ask a question about a site (saved in your conversations) */
        post: operations["ask_api_v1_sites__site_id__ask_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/forecast/series": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The PV forecast over a window: AC power and weather (past: as forecast then)
         * @description Each 15-minute interval comes from the newest forecast issued at or before its start, so
         *     past intervals show what was predicted just before them (compare with actual output) and
         *     future ones the latest forecast. For charting next to measurements.
         */
        get: operations["get_forecast_series_api_v1_sites__site_id__forecast_series_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/functions/{name}/test-run": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Run an approved site function exactly as the AI would, and see what it gets */
        post: operations["test_run_site_function_api_v1_sites__site_id__functions__name__test_run_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The draft (or published) knowledge */
        get: operations["get_knowledge_api_v1_sites__site_id__knowledge_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/coverage": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Which status/alarm points still need a guide, devices without facts, orphans */
        get: operations["get_coverage_api_v1_sites__site_id__knowledge_coverage_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/device-facts/{device_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Write a device's ratings and notes into the draft */
        put: operations["put_device_facts_api_v1_sites__site_id__knowledge_device_facts__device_id__put"];
        post?: never;
        /** Remove a device's ratings and notes in the draft */
        delete: operations["delete_device_facts_api_v1_sites__site_id__knowledge_device_facts__device_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/documents": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Add a document (manual, IM script, procedure, experience note) to the draft */
        post: operations["create_document_api_v1_sites__site_id__knowledge_documents_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/documents/{document_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Change a document in the draft */
        put: operations["update_document_api_v1_sites__site_id__knowledge_documents__document_id__put"];
        post?: never;
        /** Remove a document in the draft */
        delete: operations["delete_document_api_v1_sites__site_id__knowledge_documents__document_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/draft": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** Discard the whole draft */
        delete: operations["discard_draft_api_v1_sites__site_id__knowledge_draft_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/draft/revert": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Put some draft changes back as published */
        post: operations["revert_draft_items_api_v1_sites__site_id__knowledge_draft_revert_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/point-guides/{device_id}/{point_name}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Write a point's guide into the draft (point name within its device) */
        put: operations["put_point_guide_api_v1_sites__site_id__knowledge_point_guides__device_id___point_name__put"];
        post?: never;
        /** Remove a point's guide in the draft */
        delete: operations["delete_point_guide_api_v1_sites__site_id__knowledge_point_guides__device_id___point_name__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/publish": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Publish the whole draft: the AI uses it from now on */
        post: operations["publish_api_v1_sites__site_id__knowledge_publish_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/site-prompts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Add a site prompt (general information about the site) after the others, to the draft */
        post: operations["create_site_prompt_api_v1_sites__site_id__knowledge_site_prompts_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/site-prompts/{prompt_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Change a site prompt's name, text and links in the draft */
        put: operations["update_site_prompt_api_v1_sites__site_id__knowledge_site_prompts__prompt_id__put"];
        post?: never;
        /** Remove a site prompt in the draft */
        delete: operations["delete_site_prompt_api_v1_sites__site_id__knowledge_site_prompts__prompt_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/versions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Every published version, newest first */
        get: operations["list_versions_api_v1_sites__site_id__knowledge_versions_get"];
        put?: never;
        post?: never;
        /** Delete older published versions (never the one the AI uses); the versions left */
        delete: operations["delete_versions_api_v1_sites__site_id__knowledge_versions_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/versions/{version}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One published version */
        get: operations["get_version_api_v1_sites__site_id__knowledge_versions__version__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/knowledge/versions/{version}/restore": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Publish an earlier version's content again, as a new version */
        post: operations["restore_version_api_v1_sites__site_id__knowledge_versions__version__restore_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/load-forecast/series": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The site load forecast over a window (past: as forecast then)
         * @description 15-minute intervals, each from the newest forecast issued at or before its start: past
         *     intervals show what was predicted then (compare with the measured load).
         */
        get: operations["get_load_forecast_series_api_v1_sites__site_id__load_forecast_series_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/load-forecast/source": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The point the site's load forecast is built from */
        get: operations["get_load_source_api_v1_sites__site_id__load_forecast_source_get"];
        /** Choose the point the site's load is read from (admin); forecasts it right away */
        put: operations["put_load_source_api_v1_sites__site_id__load_forecast_source_put"];
        post?: never;
        /** Stop forecasting the site's load (admin); its stored forecasts go too */
        delete: operations["delete_load_source_api_v1_sites__site_id__load_forecast_source_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/profile": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The site's approved profile: what the AI knows of its facts */
        get: operations["get_site_profile_api_v1_sites__site_id__profile_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/profile/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Approve pending changes into a new profile version (onboards a new site) */
        post: operations["approve_site_profile_changes_api_v1_sites__site_id__profile_approve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/profile/changes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Differences between backend-ot (as last read) and the approved profile */
        get: operations["get_pending_changes_api_v1_sites__site_id__profile_changes_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/profile/sync": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Read the site from backend-ot now and list the pending changes */
        post: operations["sync_site_profile_api_v1_sites__site_id__profile_sync_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sites/{site_id}/profile/versions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Every approved version, newest first */
        get: operations["list_site_profile_versions_api_v1_sites__site_id__profile_versions_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/tools": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Tool specs Claude can call (mirrors MCP list_tools; for debugging) */
        get: operations["list_tools_api_v1_tools_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Every account, by email */
        get: operations["list_users_api_v1_users_get"];
        put?: never;
        /** Add an account */
        post: operations["create_user_api_v1_users_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users/{user_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Change an account's name, role, or disabled state */
        patch: operations["update_user_api_v1_users__user_id__patch"];
        trace?: never;
    };
    "/api/v1/users/{user_id}/mfa": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** Reset an account's two-factor sign-in (a lost phone); ends its sessions */
        delete: operations["reset_mfa_api_v1_users__user_id__mfa_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users/{user_id}/password": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Set an account's password (ends its sessions) */
        put: operations["reset_password_api_v1_users__user_id__password_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users/{user_id}/sites": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Set which sites an account works on (every site, or a list) */
        put: operations["set_site_access_api_v1_users__user_id__sites_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/utility-rates": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Rates in effect now near a location or of one utility
         * @description Exactly one of `location` and `utility`. Only summaries: fetch one rate for its charges.
         */
        get: operations["search_utility_rates_api_v1_utility_rates_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/utility-rates/{label}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One rate with every charge, normalized */
        get: operations["get_utility_rate_api_v1_utility_rates__label__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/utility-rates/{label}/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Is this rate still current: ended, superseded, or edited since a copy was taken
         * @description A rate the database no longer has answers `found: false` (not 404), so a saved copy can
         *     show it as withdrawn.
         */
        get: operations["get_utility_rate_status_api_v1_utility_rates__label__status_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** ApproveChangesRequest */
        ApproveChangesRequest: {
            /**
             * Change Ids
             * @description The pending changes to approve (their change_id). Omit to approve them all.
             */
            change_ids?: string[] | null;
            /**
             * Fetched At
             * @description The fetched_at of the pending changes you reviewed. When backend-ot was read again since, nothing is approved (409): review the changes again.
             */
            fetched_at?: string | null;
        };
        /** ArrayIntervalResponse */
        ArrayIntervalResponse: {
            /**
             * Array Id
             * @description backend-ot device id of the PV array
             */
            array_id: number;
            /** Pv Ac Kw */
            pv_ac_kw: number;
        };
        /** AskRequest */
        AskRequest: {
            /**
             * Conversation Id
             * @description Continue an earlier conversation; omit to start a new one.
             */
            conversation_id?: string | null;
            /** Question */
            question: string;
        };
        /** AskResponse */
        AskResponse: {
            /** Answer */
            answer: string;
            /** Conversation Id */
            conversation_id: string;
            /**
             * Created At
             * Format: date-time
             * @description When it was asked (UTC).
             */
            created_at: string;
            /** Iterations */
            iterations: number;
            /** Model */
            model: string | null;
            /**
             * Stop Reason
             * @description end_turn (normal), max_tokens, refusal, max_iterations or timeout.
             */
            stop_reason: string;
            /** Tool Calls */
            tool_calls: components["schemas"]["ToolCallResponse"][];
            /**
             * Turn Id
             * @description This answer's id: for feedback on it.
             */
            turn_id: number;
            usage: components["schemas"]["UsageResponse"];
        };
        /**
         * AuditEvent
         * @description One audit event in the standard shape every service serves (the same as backend-ot's):
         *     here, a login, logout or account change from the auth event log.
         */
        AuditEvent: {
            /**
             * Action
             * @description What happened (login, login_failed, user_updated, ...).
             */
            action: string;
            /**
             * Actor
             * @description The token subject of who did it; null when nobody was logged in.
             */
            actor: string | null;
            /**
             * Actor Roles
             * @description The actor's roles when it happened; empty when unknown or no actor.
             */
            actor_roles: string[];
            /**
             * Client Ip
             * @description The client's address; null when unknown.
             */
            client_ip: string | null;
            /**
             * Detail
             * @description Short facts about it; never secrets.
             */
            detail: string;
            /**
             * Id
             * @description Increasing per service; pass it as `before` for the next, older page.
             */
            id: number;
            /**
             * Occurred At
             * Format: date-time
             * @description When it happened (UTC).
             */
            occurred_at: string;
            /**
             * Outcome
             * @description ok, refused (e.g. a failed login) or error.
             * @enum {string}
             */
            outcome: "ok" | "refused" | "error";
            /**
             * Site Id
             * @description The site it concerns; null when none.
             */
            site_id: number | null;
            /**
             * Source
             * @description The service that recorded it.
             */
            source: string;
            /**
             * Target
             * @description The kind of thing it was done to; empty when none.
             */
            target: string;
            /**
             * Target Params
             * @description Which one it was done to (e.g. user_id); empty when no target.
             */
            target_params: {
                [key: string]: string;
            };
        };
        /**
         * AuditEventsPage
         * @description A page of audit events, newest first.
         */
        AuditEventsPage: {
            /**
             * Events
             * @description Newest first.
             */
            events: components["schemas"]["AuditEvent"][];
            /**
             * Next Before
             * @description Pass as `before` for the next, older page; null on the last page.
             */
            next_before: number | null;
        };
        /**
         * ChangeKind
         * @enum {string}
         */
        ChangeKind: "added" | "removed" | "changed";
        /**
         * ChangeTarget
         * @enum {string}
         */
        ChangeTarget: "site" | "device" | "point" | "topology" | "function";
        /** ConversationRenameRequest */
        ConversationRenameRequest: {
            /**
             * Title
             * @description The new name; runs of whitespace become one space.
             */
            title: string;
        };
        /** ConversationResponse */
        ConversationResponse: {
            /** Conversation Id */
            conversation_id: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Site Id */
            site_id: number;
            /** Title */
            title: string;
            /** Turns */
            turns: components["schemas"]["TurnResponse"][];
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** ConversationSummaryResponse */
        ConversationSummaryResponse: {
            /** Conversation Id */
            conversation_id: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Site Id */
            site_id: number;
            /**
             * Title
             * @description The first question, shortened, unless the user renamed it.
             */
            title: string;
            /**
             * Turns
             * @description How many questions it holds.
             */
            turns: number;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * DemandCharges
         * @description Time-of-use demand charges: per period, the month's highest demand in its hours.
         */
        DemandCharges: {
            /** Periods */
            periods: components["schemas"]["RateTier"][][];
            schedule: components["schemas"]["TouSchedule"];
            /**
             * Unit
             * @description kW, kVA, hp (daily variants exist)
             */
            unit?: string | null;
            /**
             * Window Minutes
             * @description The interval demand is averaged over (often 15)
             */
            window_minutes?: number | null;
        };
        /** Device */
        Device: {
            /** Description */
            description?: string | null;
            /** Device Id */
            device_id: number;
            /** Model */
            model?: string | null;
            /** Name */
            name: string;
            /** Type */
            type: string;
            /** Vendor */
            vendor?: string | null;
        };
        /** DeviceFacts */
        DeviceFacts: {
            /** Author */
            author?: string | null;
            /** Device Id */
            device_id: number;
            /** Notes */
            notes?: string | null;
            /**
             * Ratings
             * @default []
             */
            ratings: components["schemas"]["DeviceRating"][];
            /** Site Id */
            site_id: number;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** DeviceFactsRequest */
        DeviceFactsRequest: {
            /**
             * Draft Revision
             * @description The draft revision you loaded (0 = there was no draft). When someone saved since, nothing changes (409): reload. Omit to skip the check.
             */
            draft_revision?: number | null;
            /** Notes */
            notes?: string | null;
            /** Ratings */
            ratings?: components["schemas"]["DeviceRating"][];
        };
        /**
         * DeviceRating
         * @description One rating of a device, e.g. BESS energy capacity 80 MWh.
         */
        DeviceRating: {
            /** Name */
            name: string;
            /** Unit */
            unit: string;
            /** Value */
            value: number;
        };
        /** DocumentCreatedResponse */
        DocumentCreatedResponse: {
            /**
             * Changes
             * @description What publishing the draft would change.
             */
            changes: components["schemas"]["KnowledgeChange"][];
            /** @description The draft, or the published knowledge. */
            content: components["schemas"]["SiteKnowledge"];
            /** Document Id */
            document_id: string;
            /**
             * Draft Revision
             * @description 0 = no draft: the content is the published one.
             */
            draft_revision: number;
            /** Draft Updated At */
            draft_updated_at: string | null;
            /** Draft Updated By */
            draft_updated_by: string | null;
            /** Published At */
            published_at: string | null;
            /** Published By */
            published_by: string | null;
            /** Published Version */
            published_version: number | null;
            /** Site Id */
            site_id: number;
        };
        /** DocumentRequest */
        DocumentRequest: {
            /**
             * Body
             * @description Pasted text (Markdown).
             */
            body: string;
            /** Device Id */
            device_id?: number | null;
            /**
             * Draft Revision
             * @description The draft revision you loaded (0 = there was no draft). When someone saved since, nothing changes (409): reload. Omit to skip the check.
             */
            draft_revision?: number | null;
            kind: components["schemas"]["KnowledgeKind"];
            /** Point Names */
            point_names?: string[];
            /** Title */
            title: string;
        };
        /** EnergyCharges */
        EnergyCharges: {
            /**
             * Fuel Adjustments Monthly
             * @description 12 values, $/kWh added in each month
             */
            fuel_adjustments_monthly?: number[] | null;
            /**
             * Periods
             * @description Per period, its tiers ($/kWh)
             */
            periods: components["schemas"]["RateTier"][][];
            schedule: components["schemas"]["TouSchedule"];
        };
        /** ErrorResponse */
        ErrorResponse: {
            /** Code */
            code?: string | null;
            /** Detail */
            detail: string;
            /** Request Id */
            request_id?: string | null;
        };
        /** FeedbackRequest */
        FeedbackRequest: {
            /** Comment */
            comment?: string | null;
            /**
             * Rating
             * @description null clears the feedback.
             */
            rating: ("up" | "down") | null;
        };
        /** FixedCharge */
        FixedCharge: {
            /**
             * Amount
             * @description $ per interval
             */
            amount: number;
            /**
             * Per
             * @enum {string}
             */
            per: "day" | "month" | "year";
        };
        /**
         * FlatDemandCharges
         * @description The month's highest demand at any time, priced by the period its month uses.
         */
        FlatDemandCharges: {
            /**
             * Months
             * @description 12 period indices, January first
             */
            months: number[];
            /** Periods */
            periods: components["schemas"]["RateTier"][][];
            /** Unit */
            unit?: string | null;
        };
        /** ForecastHealthResponse */
        ForecastHealthResponse: {
            /** Active Provider */
            active_provider: string;
            /** Enabled */
            enabled: boolean;
            /** Fallback Providers */
            fallback_providers: string[];
            /** Sites */
            sites: components["schemas"]["SiteForecastHealthResponse"][];
        };
        /** ForecastIntervalResponse */
        ForecastIntervalResponse: {
            /**
             * Arrays
             * @description AC power per PV device; empty when the source predicts the site total only
             */
            arrays: components["schemas"]["ArrayIntervalResponse"][];
            /** Cloud Cover Pct */
            cloud_cover_pct: number | null;
            /**
             * Ghi
             * @description Global horizontal irradiance
             */
            ghi: number | null;
            /**
             * Interval End
             * Format: date-time
             */
            interval_end: string;
            /**
             * Interval Start
             * Format: date-time
             */
            interval_start: string;
            /**
             * Pv Ac Kw
             * @description Site AC power: the sum of its arrays
             */
            pv_ac_kw: number;
            /** Temp Air C */
            temp_air_c: number | null;
            /** Wind Speed Ms */
            wind_speed_ms: number | null;
        };
        /**
         * GuideSeverity
         * @enum {string}
         */
        GuideSeverity: "fault" | "warning" | "info";
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /** HealthResponse */
        HealthResponse: {
            /** Ok */
            ok: boolean;
        };
        JsonValue: unknown;
        /**
         * KnowledgeChange
         * @description One draft item that differs from the published knowledge. item_key:
         *     `point:<device_id>:<point name>`, `document:<document_id>`, `device:<device_id>` or
         *     `prompt:<prompt_id>`.
         */
        KnowledgeChange: {
            /** Item Key */
            item_key: string;
            item_kind: components["schemas"]["KnowledgeItemKind"];
            /**
             * Kind
             * @enum {string}
             */
            kind: "added" | "removed" | "changed";
            /** Summary */
            summary: string;
        };
        /**
         * KnowledgeCoverage
         * @description What the site's knowledge covers: the onboarding to-do list (on the draft when there is
         *     one, otherwise on the published knowledge).
         */
        KnowledgeCoverage: {
            /** Devices */
            devices: number;
            /** Devices With Facts */
            devices_with_facts: number;
            /** Discrete Points */
            discrete_points: number;
            /** Discrete With Guide */
            discrete_with_guide: number;
            /** Documents By Kind */
            documents_by_kind: {
                [key: string]: number;
            };
            /** Guides */
            guides: number;
            /** Missing Guides */
            missing_guides: components["schemas"]["MissingGuide"][];
            /** Orphaned */
            orphaned: string[];
            /** Points */
            points: number;
            /** Site Id */
            site_id: number;
        };
        /** KnowledgeDocument */
        KnowledgeDocument: {
            /** Author */
            author?: string | null;
            /** Body */
            body: string;
            /** Device Id */
            device_id?: number | null;
            /** Document Id */
            document_id?: string;
            kind: components["schemas"]["KnowledgeKind"];
            /**
             * Point Names
             * @default []
             */
            point_names: string[];
            /** Site Id */
            site_id: number;
            /** Title */
            title: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * KnowledgeItemKind
         * @enum {string}
         */
        KnowledgeItemKind: "point_guide" | "document" | "device_facts" | "site_prompt";
        /**
         * KnowledgeKind
         * @enum {string}
         */
        KnowledgeKind: "manual" | "im_script" | "procedure" | "experience_note";
        /**
         * KnowledgeStateResponse
         * @description The site's knowledge for an admin: what is published, and the draft (the next publish).
         */
        KnowledgeStateResponse: {
            /**
             * Changes
             * @description What publishing the draft would change.
             */
            changes: components["schemas"]["KnowledgeChange"][];
            /** @description The draft, or the published knowledge. */
            content: components["schemas"]["SiteKnowledge"];
            /**
             * Draft Revision
             * @description 0 = no draft: the content is the published one.
             */
            draft_revision: number;
            /** Draft Updated At */
            draft_updated_at: string | null;
            /** Draft Updated By */
            draft_updated_by: string | null;
            /** Published At */
            published_at: string | null;
            /** Published By */
            published_by: string | null;
            /** Published Version */
            published_version: number | null;
            /** Site Id */
            site_id: number;
        };
        /**
         * KnowledgeVersion
         * @description One publish: what the AI uses, from published_at until the next version.
         */
        KnowledgeVersion: {
            /**
             * Change Ids
             * @default []
             */
            change_ids: string[];
            content: components["schemas"]["SiteKnowledge"];
            /**
             * Published At
             * Format: date-time
             */
            published_at: string;
            /** Published By */
            published_by: string;
            /** Restored From */
            restored_from?: number | null;
            /** Site Id */
            site_id: number;
            /** Version */
            version: number;
        };
        /** KnowledgeVersionSummary */
        KnowledgeVersionSummary: {
            /** Change Ids */
            change_ids: string[];
            /** Device Facts */
            device_facts: number;
            /** Documents */
            documents: number;
            /** Point Guides */
            point_guides: number;
            /**
             * Published At
             * Format: date-time
             */
            published_at: string;
            /** Published By */
            published_by: string;
            /** Restored From */
            restored_from: number | null;
            /** Site Prompts */
            site_prompts: number;
            /** Version */
            version: number;
        };
        /**
         * LimitCondition
         * @enum {string}
         */
        LimitCondition: "above" | "below";
        /**
         * LimitGuide
         * @description A limit on an analog point, e.g. cabinet temperature above 60 degC = derating.
         */
        LimitGuide: {
            /**
             * Checks
             * @default []
             */
            checks: string[];
            condition: components["schemas"]["LimitCondition"];
            /** Message */
            message: string;
            /**
             * Probable Causes
             * @default []
             */
            probable_causes: string[];
            severity: components["schemas"]["GuideSeverity"];
            /** Value */
            value: number;
        };
        /** LoadForecastIntervalResponse */
        LoadForecastIntervalResponse: {
            /**
             * Days Used
             * @description How many past days were averaged
             */
            days_used: number;
            /**
             * Interval End
             * Format: date-time
             */
            interval_end: string;
            /**
             * Interval Start
             * Format: date-time
             */
            interval_start: string;
            /**
             * Load Kw
             * @description Mean site load over the interval
             */
            load_kw: number;
        };
        /** LoadForecastResponse */
        LoadForecastResponse: {
            /**
             * Interval Convention
             * @default mean over [interval_start, interval_end); times UTC
             */
            interval_convention: string;
            /** Intervals */
            intervals: components["schemas"]["LoadForecastIntervalResponse"][];
            /**
             * Issued At
             * Format: date-time
             */
            issued_at: string;
            /**
             * Method
             * @description similar_day: mean of the same slot on recent like days
             */
            method: string;
            /** Resolution Minutes */
            resolution_minutes: number;
            /** Site Id */
            site_id: number;
            /** Units */
            units?: {
                [key: string]: string;
            };
        };
        /** LoadRefreshResponse */
        LoadRefreshResponse: {
            /**
             * Finished At
             * Format: date-time
             */
            finished_at: string;
            /** Sites */
            sites: components["schemas"]["SiteLoadRefreshResponse"][];
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
        };
        /** LoadSourceRequest */
        LoadSourceRequest: {
            /**
             * Device Id
             * @description backend-ot device id
             */
            device_id: number;
            /**
             * Point Id
             * @description A native or virtual power point (W, kW or MW) of it
             */
            point_id: number;
        };
        /** LoadSourceResponse */
        LoadSourceResponse: {
            /** Device Id */
            device_id: number;
            /** Point Id */
            point_id: number;
            /** Site Id */
            site_id: number;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Updated By */
            updated_by: string;
        };
        /** LoginRequest */
        LoginRequest: {
            /**
             * Code
             * @description The authenticator app's 6-digit code, once two-factor sign-in is set up (a login without it answers 401 with code mfa_required).
             */
            code?: string | null;
            /**
             * Email
             * @description Case-insensitive.
             */
            email: string;
            /** Password */
            password: string;
        };
        /**
         * MeResponse
         * @description The logged-in user.
         */
        MeResponse: {
            /**
             * All Sites
             * @description Works on every site.
             * @default false
             */
            all_sites: boolean;
            /** Display Name */
            display_name: string;
            /** Email */
            email: string;
            /** Id */
            id: number;
            /**
             * Mfa Enabled
             * @description Two-factor sign-in is set up.
             * @default false
             */
            mfa_enabled: boolean;
            /**
             * Mfa Setup Required
             * @description The role needs two-factor sign-in and it isn't set up: until it is, only setting it up (and logging out) works.
             * @default false
             */
            mfa_setup_required: boolean;
            /**
             * Role
             * @enum {string}
             */
            role: "super_admin" | "site_admin" | "engineer";
            /**
             * Site Ids
             * @description Else, these sites only.
             */
            site_ids?: number[];
        };
        /**
         * MissingGuide
         * @description An approved status, alarm or fault-code point with no guide (in the draft or published).
         */
        MissingGuide: {
            /** Device Id */
            device_id: number;
            /** Point Class */
            point_class?: string | null;
            /** Point Name */
            point_name: string;
            /** Qualified Name */
            qualified_name: string;
            /**
             * Reason
             * @enum {string}
             */
            reason: "alarm" | "states" | "bits";
        };
        /** NormalRange */
        NormalRange: {
            /** Max */
            max?: number | null;
            /** Min */
            min?: number | null;
            /** Note */
            note?: string | null;
        };
        /** Note */
        Note: {
            /** Content */
            content: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Id */
            id: number;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** NoteCreateRequest */
        NoteCreateRequest: {
            /** Content */
            content: string;
            /**
             * Created At
             * @description Only to keep the dates of a note imported from the browser.
             */
            created_at?: string | null;
            /**
             * Updated At
             * @description As created_at.
             */
            updated_at?: string | null;
        };
        /** NoteUpdateRequest */
        NoteUpdateRequest: {
            /** Content */
            content: string;
        };
        /** PasswordChangeRequest */
        PasswordChangeRequest: {
            /** Current Password */
            current_password: string;
            /** New Password */
            new_password: string;
        };
        /** PasswordResetRequest */
        PasswordResetRequest: {
            /** Password */
            password: string;
        };
        /** PendingChanges */
        PendingChanges: {
            /** Approved Version */
            approved_version: number | null;
            /** Changes */
            changes: components["schemas"]["ProfileChange"][];
            /**
             * Fetched At
             * Format: date-time
             */
            fetched_at: string;
            /** Site Id */
            site_id: number;
        };
        /**
         * PointClass
         * @enum {string}
         */
        PointClass: "ANALOG" | "BINARY" | "ALARM" | "CONTROL";
        /**
         * PointGuide
         * @description Engineer-written guide for one point of one site device.
         */
        PointGuide: {
            /** Author */
            author?: string | null;
            /** Device Id */
            device_id: number;
            /**
             * Limits
             * @default []
             */
            limits: components["schemas"]["LimitGuide"][];
            /** Meaning */
            meaning: string;
            normal_range?: components["schemas"]["NormalRange"] | null;
            /** Point Name */
            point_name: string;
            /**
             * Related Points
             * @default []
             */
            related_points: string[];
            /** Site Id */
            site_id: number;
            /**
             * States
             * @default []
             */
            states: components["schemas"]["StateGuide"][];
            /** Unit Note */
            unit_note?: string | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** PointGuideRequest */
        PointGuideRequest: {
            /**
             * Draft Revision
             * @description The draft revision you loaded (0 = there was no draft). When someone saved since, nothing changes (409): reload. Omit to skip the check.
             */
            draft_revision?: number | null;
            /** Limits */
            limits?: components["schemas"]["LimitGuide"][];
            /** Meaning */
            meaning: string;
            normal_range?: components["schemas"]["NormalRange"] | null;
            /** Related Points */
            related_points?: string[];
            /** States */
            states?: components["schemas"]["StateGuide"][];
            /** Unit Note */
            unit_note?: string | null;
        };
        /**
         * PointInfo
         * @description One data point (tag) in a site's catalog. `name` is unique within a site.
         */
        PointInfo: {
            /** Bit Labels */
            bit_labels?: {
                [key: string]: string;
            };
            /**
             * Data Type
             * @default float32
             */
            data_type: string;
            /** Description */
            description?: string | null;
            /** Device Id */
            device_id: number;
            /** Device Name */
            device_name: string;
            /** Enum Labels */
            enum_labels?: {
                [key: string]: string;
            };
            /** Equipment */
            equipment: string;
            /** Name */
            name: string;
            point_class?: components["schemas"]["PointClass"] | null;
            /** Severity */
            severity?: string | null;
            /** Unit */
            unit?: string | null;
        };
        /** Preference */
        Preference: {
            /** Key */
            key: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            value: components["schemas"]["JsonValue"];
        };
        /** PreferenceRequest */
        PreferenceRequest: {
            /** @description Any JSON value, at most 64 KiB serialized. */
            value: components["schemas"]["JsonValue"];
        };
        /**
         * ProfileChange
         * @description One difference between the approved profile and backend-ot's current catalog.
         *
         *     change_id is stable for the same difference: `site`, `topology`, `device:<device_id>`,
         *     `point:<device_id>:<point name in its device>`, `function:<name>`. A device added or removed
         *     carries its points (they are not listed separately).
         */
        ProfileChange: {
            /** Change Id */
            change_id: string;
            /** Device Id */
            device_id?: number | null;
            /**
             * Fields
             * @default []
             */
            fields: string[];
            /** Function Name */
            function_name?: string | null;
            kind: components["schemas"]["ChangeKind"];
            /** Point Name */
            point_name?: string | null;
            /** Summary */
            summary: string;
            target: components["schemas"]["ChangeTarget"];
        };
        /**
         * ProfileVersion
         * @description One approved version of a site's profile. The highest version is the one the AI uses.
         */
        ProfileVersion: {
            /**
             * Approved At
             * Format: date-time
             */
            approved_at: string;
            /** Approved By */
            approved_by: string;
            catalog: components["schemas"]["SiteCatalog"];
            /**
             * Change Ids
             * @default []
             */
            change_ids: string[];
            /** Site Id */
            site_id: number;
            /** Version */
            version: number;
        };
        /** ProfileVersionSummary */
        ProfileVersionSummary: {
            /**
             * Approved At
             * Format: date-time
             */
            approved_at: string;
            /** Approved By */
            approved_by: string;
            /** Change Ids */
            change_ids: string[];
            /** Devices */
            devices: number;
            /**
             * Functions
             * @default 0
             */
            functions: number;
            /** Points */
            points: number;
            /** Site Id */
            site_id: number;
            /** Version */
            version: number;
        };
        /**
         * PromptPointLink
         * @description A point a site prompt is about: the site device and the point's name on it.
         */
        PromptPointLink: {
            /** Device Id */
            device_id: number;
            /** Point Name */
            point_name: string;
        };
        /** PublishRequest */
        PublishRequest: {
            /**
             * Draft Revision
             * @description The draft revision you loaded (0 = there was no draft). When someone saved since, nothing changes (409): reload. Omit to skip the check.
             */
            draft_revision?: number | null;
        };
        /** PvForecastResponse */
        PvForecastResponse: {
            /**
             * Fallback Used
             * @description A fallback produced it: the primary source failed
             */
            fallback_used: boolean;
            /**
             * Interval Convention
             * @default mean over [interval_start, interval_end); times UTC
             */
            interval_convention: string;
            /** Intervals */
            intervals: components["schemas"]["ForecastIntervalResponse"][];
            /**
             * Issued At
             * Format: date-time
             */
            issued_at: string;
            /**
             * Provider
             * @description The source that produced this forecast
             */
            provider: string;
            /** Resolution Minutes */
            resolution_minutes: number;
            /** Site Id */
            site_id: number;
            /**
             * Source Kind
             * @description weather_model (weather + PV model) or pv_power
             */
            source_kind: string;
            /** Units */
            units?: {
                [key: string]: string;
            };
        };
        /** RateTier */
        RateTier: {
            /**
             * Adjustment
             * @description Added to `rate` (riders, fuel), $
             * @default 0
             */
            adjustment: number;
            /**
             * Max Units
             * @description This tier applies up to this many units; None: no limit
             */
            max_units?: number | null;
            /**
             * Rate
             * @description Price per unit before adjustments, $
             */
            rate: number;
            /**
             * Sell
             * @description Price paid for export, $ per unit
             */
            sell?: number | null;
            /**
             * Unit
             * @description As URDB gives it, e.g. kWh, kW
             */
            unit?: string | null;
        };
        /** ReadinessResponse */
        ReadinessResponse: {
            /**
             * Database
             * @description Whether its own Postgres answers.
             * @enum {string}
             */
            database: "ok" | "unavailable";
            /** Ok */
            ok: boolean;
        };
        /** RefreshResponse */
        RefreshResponse: {
            /**
             * Finished At
             * Format: date-time
             */
            finished_at: string;
            /** Sites */
            sites: components["schemas"]["SiteRefreshResponse"][];
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
        };
        /** RevertRequest */
        RevertRequest: {
            /**
             * Draft Revision
             * @description The draft revision you loaded (0 = there was no draft). When someone saved since, nothing changes (409): reload. Omit to skip the check.
             */
            draft_revision?: number | null;
            /**
             * Item Keys
             * @description The draft changes to put back.
             */
            item_keys: string[];
        };
        /** SavedTrend */
        SavedTrend: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Id */
            id: number;
            /** Name */
            name: string;
            /**
             * Points
             * @description Historian selection ids, as web-plusdas builds them.
             */
            points?: string[];
            /**
             * Position
             * @description The user's order, 0 first.
             */
            position: number;
            /**
             * Scale
             * @description null: the default (per unit).
             */
            scale?: ("per-unit" | "per-point" | "shared") | null;
            /**
             * Styles
             * @description By selection id; null or a missing entry: the defaults.
             */
            styles?: {
                [key: string]: components["schemas"]["SeriesStyle"];
            } | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * SeriesStyle
         * @description What the user changed in how one selection is drawn; a missing field uses the default.
         */
        SeriesStyle: {
            /** Color */
            color?: string | null;
            /** Dash */
            dash?: ("solid" | "dashed" | "dotted") | null;
            /** Width */
            width?: number | null;
        };
        /**
         * SessionResponse
         * @description One of your logged-in browsers.
         */
        SessionResponse: {
            /** Client Ip */
            client_ip: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Current
             * @description The session making this request.
             */
            current: boolean;
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /**
             * Last Seen At
             * Format: date-time
             */
            last_seen_at: string;
            /** Session Id */
            session_id: string;
            /** User Agent */
            user_agent: string;
        };
        /** SessionsEndedResponse */
        SessionsEndedResponse: {
            /** Ended */
            ended: number;
        };
        /** Site */
        Site: {
            /** Capacity Kw */
            capacity_kw?: number | null;
            /** Description */
            description?: string | null;
            /** Latitude */
            latitude?: number | null;
            /** Longitude */
            longitude?: number | null;
            /** Name */
            name: string;
            /** Site Id */
            site_id: number;
            /**
             * Timezone
             * @default UTC
             */
            timezone: string;
        };
        /** SiteAccessRequest */
        SiteAccessRequest: {
            /**
             * All Sites
             * @description Every site, now and future.
             */
            all_sites: boolean;
            /**
             * Site Ids
             * @description Without all_sites: the only sites it works on.
             */
            site_ids?: number[];
        };
        /**
         * SiteCatalog
         * @description A site's facts at one moment: what was fetched from backend-ot, or what was approved.
         */
        SiteCatalog: {
            /**
             * Devices
             * @default []
             */
            devices: components["schemas"]["Device"][];
            /**
             * Functions
             * @default []
             */
            functions: components["schemas"]["SiteFunction"][];
            /**
             * Points
             * @default []
             */
            points: components["schemas"]["PointInfo"][];
            site: components["schemas"]["Site"];
            /**
             * @default {
             *       "connections": [],
             *       "nodes": []
             *     }
             */
            topology: components["schemas"]["Topology"];
        };
        /** SiteForecastHealthResponse */
        SiteForecastHealthResponse: {
            /** Fallback In Use */
            fallback_in_use: boolean;
            /** Last Attempt At */
            last_attempt_at: string | null;
            /** Last Error */
            last_error: string | null;
            /** Last Provider */
            last_provider: string | null;
            /** Last Success At */
            last_success_at: string | null;
            /** Site Id */
            site_id: number;
            /** Stale */
            stale: boolean;
        };
        /**
         * SiteFunction
         * @description A calculation backend-ot runs for a site (e.g. a BESS's round-trip efficiency). kind
         *     `device` runs for one device; device_types limits which (empty: any device).
         */
        SiteFunction: {
            /**
             * Device Types
             * @default []
             */
            device_types: string[];
            /**
             * Kind
             * @enum {string}
             */
            kind: "common" | "site" | "device";
            /** Name */
            name: string;
            /**
             * Output
             * @default scalar
             * @enum {string}
             */
            output: "scalar" | "series";
            /**
             * Parameters
             * @default []
             */
            parameters: components["schemas"]["SiteFunctionParameter"][];
            /** Summary */
            summary: string;
        };
        /**
         * SiteFunctionParameter
         * @description A query parameter a function takes besides the time window.
         */
        SiteFunctionParameter: {
            /** Default */
            default?: number | string | boolean | null;
            /** Description */
            description?: string | null;
            /** Maximum */
            maximum?: number | null;
            /** Minimum */
            minimum?: number | null;
            /** Name */
            name: string;
            /**
             * Required
             * @default false
             */
            required: boolean;
            /** Type */
            type: string;
        };
        /** SiteFunctionTestRunRequest */
        SiteFunctionTestRunRequest: {
            /**
             * Device Id
             * @description Device functions only: the approved device to run it for
             */
            device_id?: number | null;
            /**
             * End
             * Format: date-time
             * @description End of the window, ISO 8601 with a UTC offset
             */
            end: string;
            /**
             * Parameters
             * @description Extra parameters the function declares; omit for their defaults
             */
            parameters?: {
                [key: string]: number | string | boolean;
            };
            /**
             * Resolution
             * @description Series functions: the first reading of each 15-minute interval, or every reading
             * @default 15min
             * @enum {string}
             */
            resolution: "15min" | "raw";
            /**
             * Start
             * Format: date-time
             * @description Start of the window, ISO 8601 with a UTC offset
             */
            start: string;
        };
        /**
         * SiteFunctionTestRunResponse
         * @description What the AI's run_site_function tool would return for the same request.
         */
        SiteFunctionTestRunResponse: {
            /**
             * Backend Ot Result
             * @description backend-ot's untouched result (every reading, real timestamps), to check `result` against; never sent to the AI
             */
            backend_ot_result: {
                [key: string]: components["schemas"]["JsonValue"];
            };
            /** Device Id */
            device_id?: number | null;
            /**
             * End
             * Format: date-time
             */
            end: string;
            /** Function */
            function: string;
            /**
             * Result
             * @description Exactly what the AI gets
             */
            result: {
                [key: string]: components["schemas"]["JsonValue"];
            };
            /**
             * Start
             * Format: date-time
             */
            start: string;
        };
        /**
         * SiteKnowledge
         * @description Everything engineers wrote for one site. Point guides name the point within its device
         *     (`point_name` without the `DEVICE.` prefix), so a device rename doesn't orphan them.
         */
        SiteKnowledge: {
            /**
             * Device Facts
             * @default []
             */
            device_facts: components["schemas"]["DeviceFacts"][];
            /**
             * Documents
             * @default []
             */
            documents: components["schemas"]["KnowledgeDocument"][];
            /**
             * Point Guides
             * @default []
             */
            point_guides: components["schemas"]["PointGuide"][];
            /**
             * Site Prompts
             * @default []
             */
            site_prompts: components["schemas"]["SitePrompt"][];
        };
        /** SiteLoadRefreshResponse */
        SiteLoadRefreshResponse: {
            /** Error */
            error: string | null;
            /** Intervals */
            intervals: number;
            /** Ok */
            ok: boolean;
            /** Site Id */
            site_id: number;
        };
        /**
         * SiteProfileStatus
         * @description One site as the admin sees it: onboarded or not, and how many changes wait.
         */
        SiteProfileStatus: {
            /** Approved At */
            approved_at?: string | null;
            /** Approved Version */
            approved_version?: number | null;
            /** Fetched At */
            fetched_at?: string | null;
            /** Name */
            name: string;
            /**
             * Pending Changes
             * @default 0
             */
            pending_changes: number;
            /** Site Id */
            site_id: number;
        };
        /**
         * SitePrompt
         * @description One part of the site's general information for the AI (overview, how the site runs, ...),
         *     written by an admin as several named texts instead of one long prompt. Kept in `position`
         *     order (the order they were added); the AI reads them all, first, in its site context.
         */
        SitePrompt: {
            /** Author */
            author?: string | null;
            /**
             * @default {
             *       "devices": [],
             *       "documents": [],
             *       "functions": [],
             *       "points": []
             *     }
             */
            links: components["schemas"]["SitePromptLinks"];
            /** Name */
            name: string;
            /** Position */
            position: number;
            /** Prompt Id */
            prompt_id?: string;
            /** Site Id */
            site_id: number;
            /** Text */
            text: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** SitePromptCreatedResponse */
        SitePromptCreatedResponse: {
            /**
             * Changes
             * @description What publishing the draft would change.
             */
            changes: components["schemas"]["KnowledgeChange"][];
            /** @description The draft, or the published knowledge. */
            content: components["schemas"]["SiteKnowledge"];
            /**
             * Draft Revision
             * @description 0 = no draft: the content is the published one.
             */
            draft_revision: number;
            /** Draft Updated At */
            draft_updated_at: string | null;
            /** Draft Updated By */
            draft_updated_by: string | null;
            /** Prompt Id */
            prompt_id: string;
            /** Published At */
            published_at: string | null;
            /** Published By */
            published_by: string | null;
            /** Published Version */
            published_version: number | null;
            /** Site Id */
            site_id: number;
        };
        /**
         * SitePromptLinks
         * @description What a site prompt is about, all optional: approved points (and so their guides), site
         *     functions (by name), documents (by id) and device ratings (by device). Kept sorted and
         *     without repeats so an unchanged prompt never shows as an edit.
         */
        SitePromptLinks: {
            /**
             * Devices
             * @default []
             */
            devices: number[];
            /**
             * Documents
             * @default []
             */
            documents: string[];
            /**
             * Functions
             * @default []
             */
            functions: string[];
            /**
             * Points
             * @default []
             */
            points: components["schemas"]["PromptPointLink"][];
        };
        /** SitePromptRequest */
        SitePromptRequest: {
            /**
             * Draft Revision
             * @description The draft revision you loaded (0 = there was no draft). When someone saved since, nothing changes (409): reload. Omit to skip the check.
             */
            draft_revision?: number | null;
            /** @description Optional: the approved points, site functions, documents and device ratings this prompt is about, so the AI connects them. */
            links?: components["schemas"]["SitePromptLinks"];
            /**
             * Name
             * @description e.g. 'Overview', 'Startup'.
             */
            name: string;
            /**
             * Text
             * @description The information for the AI (Markdown).
             */
            text: string;
        };
        /** SiteRefreshResponse */
        SiteRefreshResponse: {
            /** Error */
            error: string | null;
            /** Fallback Used */
            fallback_used: boolean;
            /** Intervals */
            intervals: number;
            /** Ok */
            ok: boolean;
            /** Provider */
            provider: string | null;
            /** Site Id */
            site_id: number;
        };
        /** SiteResponse */
        SiteResponse: {
            /** Capacity Kw */
            capacity_kw: number | null;
            /** Description */
            description: string | null;
            /** Name */
            name: string;
            /** Site Id */
            site_id: number;
            /** Timezone */
            timezone: string;
        };
        /**
         * StateGuide
         * @description What one enum value, bit or vendor fault code means, and what to do about it.
         */
        StateGuide: {
            /**
             * Checks
             * @default []
             */
            checks: string[];
            /** Code */
            code: number;
            kind: components["schemas"]["StateKind"];
            /** Label */
            label: string;
            /** Meaning */
            meaning?: string | null;
            /** Message */
            message: string;
            /**
             * Probable Causes
             * @default []
             */
            probable_causes: string[];
            /**
             * Related Points
             * @default []
             */
            related_points: string[];
            /** Safety Note */
            safety_note?: string | null;
            severity: components["schemas"]["GuideSeverity"];
        };
        /**
         * StateKind
         * @enum {string}
         */
        StateKind: "enum_value" | "bit" | "fault_code";
        /** ToolCallResponse */
        ToolCallResponse: {
            /** Args */
            args: {
                [key: string]: components["schemas"]["JsonValue"];
            };
            /** Duration Ms */
            duration_ms: number;
            /** Is Error */
            is_error: boolean;
            /** Name */
            name: string;
            /**
             * Summary
             * @description The start of the tool result, for display and debugging.
             */
            summary: string;
        };
        /** ToolSpecResponse */
        ToolSpecResponse: {
            /** Description */
            description: string;
            /** Input Schema */
            input_schema: {
                [key: string]: components["schemas"]["JsonValue"];
            };
            /** Name */
            name: string;
        };
        /**
         * Topology
         * @description The single-line diagram, condensed: what is connected to what.
         */
        Topology: {
            /**
             * Connections
             * @default []
             */
            connections: components["schemas"]["TopologyConnection"][];
            /**
             * Nodes
             * @default []
             */
            nodes: components["schemas"]["TopologyNode"][];
        };
        /** TopologyConnection */
        TopologyConnection: {
            /** From Id */
            from_id: string;
            /** To Id */
            to_id: string;
        };
        /** TopologyNode */
        TopologyNode: {
            /** Device Id */
            device_id?: number | null;
            /** Name */
            name: string;
            /** Node Id */
            node_id: string;
            /** Type */
            type: string;
        };
        /** TotpCodeRequest */
        TotpCodeRequest: {
            /**
             * Code
             * @description The authenticator app's code.
             */
            code: string;
        };
        /**
         * TotpSetupResponse
         * @description A second factor being set up: add it to an authenticator app, then confirm a code.
         */
        TotpSetupResponse: {
            /**
             * Secret
             * @description To type into the app (base32).
             */
            secret: string;
            /**
             * Uri
             * @description The otpauth:// URI (what a QR code holds).
             */
            uri: string;
        };
        /** TouSchedule */
        TouSchedule: {
            /**
             * Weekday
             * @description 12 months x 24 hours of period indices
             */
            weekday: number[][];
            /**
             * Weekend
             * @description 12 months x 24 hours of period indices
             */
            weekend: number[][];
        };
        /** TrendDefinition */
        TrendDefinition: {
            /** Name */
            name: string;
            /**
             * Points
             * @description Historian selection ids, as web-plusdas builds them.
             */
            points?: string[];
            /**
             * Scale
             * @description null: the default (per unit).
             */
            scale?: ("per-unit" | "per-point" | "shared") | null;
            /**
             * Styles
             * @description By selection id; null or a missing entry: the defaults.
             */
            styles?: {
                [key: string]: components["schemas"]["SeriesStyle"];
            } | null;
        };
        /** TrendOrderRequest */
        TrendOrderRequest: {
            /**
             * Trend Ids
             * @description Every one of your trend ids, in the new order.
             */
            trend_ids: number[];
        };
        /**
         * TurnResponse
         * @description One question and its answer in a saved conversation.
         */
        TurnResponse: {
            /** Answer */
            answer: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Duration Ms */
            duration_ms: number;
            /** Feedback */
            feedback: ("up" | "down") | null;
            /** Feedback At */
            feedback_at: string | null;
            /** Feedback Comment */
            feedback_comment: string | null;
            /** Model */
            model: string | null;
            /**
             * Position
             * @description 0 for the conversation's first question.
             */
            position: number;
            /** Question */
            question: string;
            /**
             * Site Local Time
             * @description The site's local time when asked (ISO 8601 with its offset).
             */
            site_local_time: string;
            /** Stop Reason */
            stop_reason: string;
            /**
             * Tool Calls
             * @description What the AI read to answer (tools and their arguments; not the values).
             */
            tool_calls: components["schemas"]["ToolCallResponse"][];
            /** Turn Id */
            turn_id: number;
            usage: components["schemas"]["UsageResponse"];
        };
        /** UsageResponse */
        UsageResponse: {
            /** Cache Creation Input Tokens */
            cache_creation_input_tokens: number;
            /** Cache Read Input Tokens */
            cache_read_input_tokens: number;
            /** Input Tokens */
            input_tokens: number;
            /** Output Tokens */
            output_tokens: number;
        };
        /** UserCreateRequest */
        UserCreateRequest: {
            /**
             * All Sites
             * @description Every site (super admins always are).
             * @default false
             */
            all_sites: boolean;
            /** Display Name */
            display_name: string;
            /**
             * Email
             * @description The sign-in name; stored lower-case (name@domain.tld)
             */
            email: string;
            /** Password */
            password: string;
            /**
             * Role
             * @enum {string}
             */
            role: "super_admin" | "site_admin" | "engineer";
            /**
             * Site Ids
             * @description The sites it works on.
             */
            site_ids?: number[];
        };
        /**
         * UserResponse
         * @description An account, as a super admin sees it (never its password or second-factor secret).
         */
        UserResponse: {
            /**
             * All Sites
             * @default false
             */
            all_sites: boolean;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Disabled */
            disabled: boolean;
            /** Display Name */
            display_name: string;
            /** Email */
            email: string;
            /** Id */
            id: number;
            /** Last Login At */
            last_login_at: string | null;
            /**
             * Mfa Enabled
             * @default false
             */
            mfa_enabled: boolean;
            /**
             * Role
             * @enum {string}
             */
            role: "super_admin" | "site_admin" | "engineer";
            /** Site Ids */
            site_ids?: number[];
        };
        /**
         * UserUpdateRequest
         * @description Only the fields given change.
         */
        UserUpdateRequest: {
            /**
             * Disabled
             * @description true also ends the user's sessions.
             */
            disabled?: boolean | null;
            /** Display Name */
            display_name?: string | null;
            /**
             * Role
             * @description A change also ends the user's sessions.
             */
            role?: ("super_admin" | "site_admin" | "engineer") | null;
        };
        /** UtilityRate */
        UtilityRate: {
            /**
             * Approved
             * @description Verified by a URDB reviewer
             */
            approved?: boolean | null;
            /**
             * Comments
             * @description The reviewers' notes
             */
            comments?: string[];
            demand?: components["schemas"]["DemandCharges"] | null;
            /** Description */
            description?: string | null;
            /**
             * End Date
             * @description When it ended, if it has
             */
            end_date?: string | null;
            energy?: components["schemas"]["EnergyCharges"] | null;
            /**
             * Fetched At
             * Format: date-time
             */
            fetched_at: string;
            fixed_charge?: components["schemas"]["FixedCharge"] | null;
            flat_demand?: components["schemas"]["FlatDemandCharges"] | null;
            /**
             * Is Default
             * @description The utility's most common rate for its sector
             */
            is_default?: boolean | null;
            /**
             * Label
             * @description The rate's id in the rate database
             */
            label: string;
            minimum_charge?: components["schemas"]["FixedCharge"] | null;
            /** Name */
            name: string;
            /**
             * Net Metering
             * @description URDB's dgrules: Net Metering, Net Billing ..., Buy All Sell All
             */
            net_metering?: string | null;
            /**
             * Peak Kw Max
             * @description Eligibility: highest demand, kW
             */
            peak_kw_max?: number | null;
            /**
             * Peak Kw Min
             * @description Eligibility: lowest demand, kW
             */
            peak_kw_min?: number | null;
            /**
             * Problems
             * @description Parts of the rate that were malformed and dropped
             */
            problems?: string[];
            /**
             * Revised At
             * @description The rate's latest edit in the rate database
             */
            revised_at?: string | null;
            /** Sector */
            sector?: string | null;
            /** Service Type */
            service_type?: string | null;
            /**
             * Source Url
             * @description The utility's tariff document
             */
            source_url?: string | null;
            /**
             * Start Date
             * @description When it took effect
             */
            start_date?: string | null;
            /**
             * Supersedes
             * @description Label of the rate this replaced
             */
            supersedes?: string | null;
            /**
             * Unsupported
             * @description Charges the rate has that this model leaves out (URDB field names)
             */
            unsupported?: string[];
            /**
             * Uri
             * @description The rate's page on OpenEI
             */
            uri?: string | null;
            /** Utility */
            utility: string;
            /**
             * Utility Eia Id
             * @description The utility's EIA id
             */
            utility_eia_id?: number | null;
            /** Voltage Category */
            voltage_category?: string | null;
        };
        /** UtilityRateSearch */
        UtilityRateSearch: {
            /** Items */
            items: components["schemas"]["UtilityRateSummary"][];
            /**
             * Truncated
             * @description More rates matched than one page holds: narrow it
             */
            truncated: boolean;
        };
        /**
         * UtilityRateStatus
         * @description Whether a saved copy of a rate is still current.
         */
        UtilityRateStatus: {
            /**
             * Checked At
             * Format: date-time
             */
            checked_at: string;
            /** End Date */
            end_date?: string | null;
            /**
             * Ended
             * @description Its end date has passed
             */
            ended: boolean;
            /**
             * Found
             * @description False: the rate is no longer in the rate database
             */
            found: boolean;
            /** Label */
            label: string;
            /**
             * Revised At
             * @description Its latest edit (compare with the copy's)
             */
            revised_at?: string | null;
            /**
             * Superseded By
             * @description Rates in effect now that name this one as the rate they replace
             */
            superseded_by?: components["schemas"]["UtilityRateSummary"][];
        };
        /** UtilityRateSummary */
        UtilityRateSummary: {
            /**
             * Approved
             * @description Verified by a URDB reviewer
             */
            approved?: boolean | null;
            /** Description */
            description?: string | null;
            /**
             * End Date
             * @description When it ended, if it has
             */
            end_date?: string | null;
            /**
             * Is Default
             * @description The utility's most common rate for its sector
             */
            is_default?: boolean | null;
            /**
             * Label
             * @description The rate's id in the rate database
             */
            label: string;
            /** Name */
            name: string;
            /**
             * Peak Kw Max
             * @description Eligibility: highest demand, kW
             */
            peak_kw_max?: number | null;
            /**
             * Peak Kw Min
             * @description Eligibility: lowest demand, kW
             */
            peak_kw_min?: number | null;
            /** Sector */
            sector?: string | null;
            /** Service Type */
            service_type?: string | null;
            /**
             * Start Date
             * @description When it took effect
             */
            start_date?: string | null;
            /**
             * Uri
             * @description The rate's page on OpenEI
             */
            uri?: string | null;
            /** Utility */
            utility: string;
            /**
             * Utility Eia Id
             * @description The utility's EIA id
             */
            utility_eia_id?: number | null;
            /** Voltage Category */
            voltage_category?: string | null;
        };
        /** ValidationError */
        ValidationError: {
            /** Context */
            ctx?: Record<string, never>;
            /** Input */
            input?: unknown;
            /** Location */
            loc: (string | number)[];
            /** Message */
            msg: string;
            /** Error Type */
            type: string;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    jwks_api__well_known_jwks_json_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    };
                };
            };
        };
    };
    discovery_api__well_known_openid_configuration_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    };
                };
            };
        };
    };
    healthz_api_healthz_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HealthResponse"];
                };
            };
        };
    };
    readyz_api_readyz_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReadinessResponse"];
                };
            };
            /** @description The database is unreachable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReadinessResponse"];
                };
            };
        };
    };
    list_audit_events_api_v1_audit_events_get: {
        parameters: {
            query?: {
                /** @description Only events older than this id (paging). */
                before?: number | null;
                limit?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AuditEventsPage"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a super admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    introspect_api_v1_auth_introspect_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MeResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Two-factor sign-in must be set up first */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    login_api_v1_auth_login_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LoginRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MeResponse"];
                };
            };
            /** @description Wrong email or password, or a wrong code; code `mfa_required`: the password was right, send it again with the authenticator code */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Too many attempts for this account or from this address (Retry-After says when to try again) */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    logout_api_v1_auth_logout_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    list_conversations_api_v1_conversations_get: {
        parameters: {
            query?: {
                /** @description Only this site's conversations */
                site_id?: number | null;
            };
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConversationSummaryResponse"][];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_conversation_api_v1_conversations__conversation_id__get: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConversationResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such conversation of yours */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_conversation_api_v1_conversations__conversation_id__delete: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such conversation of yours */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    rename_conversation_api_v1_conversations__conversation_id__patch: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ConversationRenameRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConversationSummaryResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such conversation of yours */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    set_feedback_api_v1_conversations__conversation_id__turns__turn_id__feedback_put: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path: {
                conversation_id: string;
                turn_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["FeedbackRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TurnResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such conversation of yours */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    forecast_health_api_v1_forecast_health_get: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ForecastHealthResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    refresh_forecast_api_v1_forecast_refresh_post: {
        parameters: {
            query?: {
                /** @description One site; omit for every forecastable site */
                site_id?: number | null;
            };
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RefreshResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    refresh_load_forecast_api_v1_load_forecast_refresh_post: {
        parameters: {
            query?: {
                /** @description One site; omit for every site with a source */
                site_id?: number | null;
            };
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoadRefreshResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    me_api_v1_me_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MeResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    confirm_mfa_setup_api_v1_me_mfa_confirm_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TotpCodeRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MeResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Wrong code, or no setup started */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    disable_mfa_api_v1_me_mfa_disable_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TotpCodeRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role requires it */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    start_mfa_setup_api_v1_me_mfa_setup_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TotpSetupResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Already set up */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_notes_api_v1_me_notes_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Note"][];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_note_api_v1_me_notes_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["NoteCreateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Note"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid, or over a per-user limit */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    update_note_api_v1_me_notes__note_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                note_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["NoteUpdateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Note"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not one of yours */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_note_api_v1_me_notes__note_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                note_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not one of yours */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    change_password_api_v1_me_password_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PasswordChangeRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The current password is wrong */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_preferences_api_v1_me_preferences_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Preference"][];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_preference_api_v1_me_preferences__key__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                key: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Preference"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not one of yours */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    put_preference_api_v1_me_preferences__key__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                key: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PreferenceRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Preference"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid, or over a per-user limit */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_preference_api_v1_me_preferences__key__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                key: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not one of yours */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_sessions_api_v1_me_sessions_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SessionResponse"][];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    end_other_sessions_api_v1_me_sessions_delete: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SessionsEndedResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    end_session_api_v1_me_sessions__session_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                session_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not one of your sessions */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_trends_api_v1_me_trends_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SavedTrend"][];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_trend_api_v1_me_trends_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TrendDefinition"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SavedTrend"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid, or over a per-user limit */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    reorder_trends_api_v1_me_trends_order_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TrendOrderRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SavedTrend"][];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid, or over a per-user limit */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    update_trend_api_v1_me_trends__trend_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                trend_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TrendDefinition"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SavedTrend"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not one of yours */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_trend_api_v1_me_trends__trend_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                trend_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not one of yours */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_site_profiles_api_v1_site_profiles_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteProfileStatus"][];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    sync_all_site_profiles_api_v1_site_profiles_sync_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteProfileStatus"][];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description backend-ot unreachable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_sites_api_v1_sites_get: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteResponse"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    ask_api_v1_sites__site_id__ask_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AskRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AskResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Hourly question limit reached, or your previous question is still being answered (Retry-After: seconds until it may be asked again) */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_forecast_series_api_v1_sites__site_id__forecast_series_get: {
        parameters: {
            query: {
                /** @description ISO 8601 with offset */
                start: string;
                /** @description ISO 8601 with offset; may be in the future */
                end: string;
            };
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PvForecastResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No forecast stored for the window */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    test_run_site_function_api_v1_sites__site_id__functions__name__test_run_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                name: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SiteFunctionTestRunRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteFunctionTestRunResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such approved function or device */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Bad window or parameters, or backend-ot refused it */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description backend-ot unreachable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_knowledge_api_v1_sites__site_id__knowledge_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeStateResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_coverage_api_v1_sites__site_id__knowledge_coverage_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeCoverage"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    put_device_facts_api_v1_sites__site_id__knowledge_device_facts__device_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DeviceFactsRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeStateResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The draft changed since draft_revision */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an approved point/device, or a secret */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_device_facts_api_v1_sites__site_id__knowledge_device_facts__device_id__delete: {
        parameters: {
            query?: {
                /** @description The draft revision you loaded (0 = no draft). */
                draft_revision?: number | null;
            };
            header?: never;
            path: {
                site_id: number;
                device_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeStateResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The draft changed since draft_revision */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an approved point/device, or a secret */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_document_api_v1_sites__site_id__knowledge_documents_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DocumentRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DocumentCreatedResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The draft changed since draft_revision */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an approved point/device, or a secret */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    update_document_api_v1_sites__site_id__knowledge_documents__document_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                document_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DocumentRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeStateResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The draft changed since draft_revision */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an approved point/device, or a secret */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_document_api_v1_sites__site_id__knowledge_documents__document_id__delete: {
        parameters: {
            query?: {
                /** @description The draft revision you loaded (0 = no draft). */
                draft_revision?: number | null;
            };
            header?: never;
            path: {
                site_id: number;
                document_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeStateResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The draft changed since draft_revision */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an approved point/device, or a secret */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    discard_draft_api_v1_sites__site_id__knowledge_draft_delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeStateResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    revert_draft_items_api_v1_sites__site_id__knowledge_draft_revert_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RevertRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeStateResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The draft changed since draft_revision */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an approved point/device, or a secret */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    put_point_guide_api_v1_sites__site_id__knowledge_point_guides__device_id___point_name__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
                point_name: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PointGuideRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeStateResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The draft changed since draft_revision */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an approved point/device, or a secret */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_point_guide_api_v1_sites__site_id__knowledge_point_guides__device_id___point_name__delete: {
        parameters: {
            query?: {
                /** @description The draft revision you loaded (0 = no draft). */
                draft_revision?: number | null;
            };
            header?: never;
            path: {
                site_id: number;
                device_id: number;
                point_name: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeStateResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The draft changed since draft_revision */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an approved point/device, or a secret */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    publish_api_v1_sites__site_id__knowledge_publish_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PublishRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeVersion"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The draft changed since draft_revision */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Nothing to publish */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_site_prompt_api_v1_sites__site_id__knowledge_site_prompts_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SitePromptRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SitePromptCreatedResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The draft changed since draft_revision */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an approved point/device, or a secret */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    update_site_prompt_api_v1_sites__site_id__knowledge_site_prompts__prompt_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                prompt_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SitePromptRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeStateResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The draft changed since draft_revision */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an approved point/device, or a secret */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_site_prompt_api_v1_sites__site_id__knowledge_site_prompts__prompt_id__delete: {
        parameters: {
            query?: {
                /** @description The draft revision you loaded (0 = no draft). */
                draft_revision?: number | null;
            };
            header?: never;
            path: {
                site_id: number;
                prompt_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeStateResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The draft changed since draft_revision */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an approved point/device, or a secret */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_versions_api_v1_sites__site_id__knowledge_versions_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeVersionSummary"][];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_versions_api_v1_sites__site_id__knowledge_versions_delete: {
        parameters: {
            query: {
                /** @description Repeat for each version. */
                version: number[];
            };
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeVersionSummary"][];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description One of them is the version the AI uses */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_version_api_v1_sites__site_id__knowledge_versions__version__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                version: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeVersion"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    restore_version_api_v1_sites__site_id__knowledge_versions__version__restore_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                version: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KnowledgeVersion"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not onboarded, or no such item */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description There is a draft: publish or discard it */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description That version is already in use */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_load_forecast_series_api_v1_sites__site_id__load_forecast_series_get: {
        parameters: {
            query: {
                /** @description ISO 8601 with offset */
                start: string;
                /** @description ISO 8601 with offset; may be in the future */
                end: string;
            };
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoadForecastResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No load forecast stored for the window */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_load_source_api_v1_sites__site_id__load_forecast_source_get: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoadSourceResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No source chosen */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    put_load_source_api_v1_sites__site_id__load_forecast_source_put: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LoadSourceRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoadSourceResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such point on that device */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a power point (W, kW or MW) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_load_source_api_v1_sites__site_id__load_forecast_source_delete: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_site_profile_api_v1_sites__site_id__profile_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ProfileVersion"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not synced or not onboarded yet */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    approve_site_profile_changes_api_v1_sites__site_id__profile_approve_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ApproveChangesRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ProfileVersion"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not synced or not onboarded yet */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description backend-ot was read again since */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unknown change id, or nothing to approve */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_pending_changes_api_v1_sites__site_id__profile_changes_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PendingChanges"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not synced or not onboarded yet */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    sync_site_profile_api_v1_sites__site_id__profile_sync_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PendingChanges"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not synced or not onboarded yet */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description backend-ot unreachable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_site_profile_versions_api_v1_sites__site_id__profile_versions_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ProfileVersionSummary"][];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not synced or not onboarded yet */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_tools_api_v1_tools_get: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ToolSpecResponse"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_users_api_v1_users_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UserResponse"][];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a super admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_user_api_v1_users_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UserCreateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UserResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a super admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The email is taken */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_user_api_v1_users__user_id__patch: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                user_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UserUpdateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UserResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a super admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such user */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description e.g. demoting or disabling yourself */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    reset_mfa_api_v1_users__user_id__mfa_delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                user_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a super admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such user */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    reset_password_api_v1_users__user_id__password_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                user_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PasswordResetRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a super admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such user */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    set_site_access_api_v1_users__user_id__sites_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                user_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SiteAccessRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UserResponse"];
                };
            };
            /** @description Not logged in */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a super admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such user */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    search_utility_rates_api_v1_utility_rates_get: {
        parameters: {
            query?: {
                /** @description A US ZIP code or street address */
                location?: string | null;
                /** @description A utility's name as the rate database spells it */
                utility?: string | null;
                sector?: "Commercial" | "Industrial" | "Residential" | "Lighting";
                /** @description Utilities within this distance of the location */
                radius_miles?: number;
            };
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UtilityRateSearch"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not set up, or URDB is down */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_utility_rate_api_v1_utility_rates__label__get: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path: {
                /** @description The rate's id in the rate database */
                label: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UtilityRate"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Not set up, or URDB is down */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_utility_rate_status_api_v1_utility_rates__label__status_get: {
        parameters: {
            query?: never;
            header?: {
                /** @description Dev auth only: user id. */
                "x-user-id"?: string | null;
                /** @description Dev auth only: comma-separated roles. */
                "x-roles"?: string | null;
                /** @description Dev auth only: comma-separated site ids the user may access. */
                "x-site-ids"?: string | null;
            };
            path: {
                /** @description The rate's id in the rate database */
                label: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UtilityRateStatus"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Not set up, or URDB is down */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
}
