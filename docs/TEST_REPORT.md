# Test report

Executed: 2026-12-20 · Python 3.12 · Flask 3.1 · database: temporary SQLite built from `database.sql`

**Result: Ran 85 tests in 10.267s — OK (skipped=1)**

> Honest notes
> * `pytest` was not installed in the build sandbox (no network), so the suite was executed with `python -m unittest discover -s tests -t . -v`. The tests are plain `unittest.TestCase` classes, which `pytest` discovers and runs unchanged.
> * No MySQL server was available in the build sandbox. The SQL is written to be portable and the schema is shared with the SQLite test loader, but **the MySQL path itself (PyMySQL + XAMPP) has not been executed by the author**. `tests/test_database.py::MySQLConnectivity` runs against a real server when you set `TEST_MYSQL=1`.

## How to run
```
pytest -v
python -m unittest discover -s tests -t . -v
set TEST_MYSQL=1 && pytest tests/test_database.py -v     (optional, needs MySQL running + .env)
```

## Coverage
| Area | Test(s) |
|---|---|
| Registration, login, invalid login, throttling, roles | `AuthenticationBlackBox.*`, `SecurityGreyBox.*` |
| Admin access / customer restrictions | `test_04_admin_access`, `test_05_*` |
| Product listing, search, details | `CatalogueBlackBox.*` |
| Enquiry submission, status updates, attachments, quotations | `EnquiryBlackBox.*`, `EnquiryGreyBox.*` |
| Contact form | `test_contact_form_submission` |
| Admin CRUD (categories, products, gallery, settings, users, messages) | `AdminCrudGreyBox.*` |
| Database connectivity, schema, constraints | `test_database.py` |
| Navigation integrity (all links / url_for endpoints) | `test_links.py` |
| Header, hero slider, removed features (incl. Itinerary Generator) | `Round2Changes.*` |
| Utilities, DB layer, quotation maths | `test_whitebox.py` |
| Photos: every image path exists on disk and is shown by the right page; real company details | `test_photos.py` |

## Sample output
```
test_01_registration ... ok
test_01b_registration_validation ... ok
test_01c_duplicate_email_prevented ... ok
test_02_login_customer_and_logout ... ok
test_03_invalid_login ... ok
test_03b_login_throttling ... ok
test_03c_open_redirect_blocked ... ok
test_04_admin_access ... ok
test_05_customer_cannot_access_admin ... ok
test_05b_anonymous_redirected_from_admin_and_dashboard ... ok
test_06_forgot_password_does_not_leak_accounts ... ok
test_category_filter_sort_and_pagination ... ok
test_global_search_page_and_static_pages ... ok
test_product_details ... ok
test_product_listing ... ok
test_product_search ... ok
test_change_password_flow ... ok
test_customer_cannot_view_other_enquiry ... ok
test_customer_dashboard_content ... ok
test_09_enquiry_submission ... ok
test_10_status_update_by_admin ... ok
test_attachment_validation ... ok
test_contact_form_submission ... ok
test_customer_cannot_change_status ... ok
test_enquiry_success_page_requires_session ... ok
test_enquiry_validation ... ok
test_error_pages ... ok
test_admin_dashboard_new_data ... ok
test_admin_itinerary_statistics_removed ... ok
test_enquiry_list_feature_is_gone_but_quotation_form_remains ... ok
test_header_is_identical_everywhere_and_responsive ... ok
test_home_hero_is_auto_rotating_slider ... ok
test_home_new_sections_and_removed_section ... ok
test_itinerary_generator_and_trip_plans_are_completely_removed ... ok
test_products_page_has_no_search_and_filter_panel ... ok
test_15_connectivity_endpoint ... ok
test_all_required_tables_exist ... ok
test_demo_accounts_exist_with_roles ... ok
test_seed_data_volumes ... ok
test_travel_tables_no_longer_exist ... ok
test_unique_and_foreign_key_constraints ... ok
test_mysql_connection ... skipped 'set TEST_MYSQL=1 to test a real MySQL server'
test_admin_charts_data ... ok
test_category_crud_and_integrity_protection ... ok
test_gallery_validation_and_settings_update ... ok
test_product_create_with_specs_image_and_duplicate_code ... ok
test_user_toggle_and_message_reply ... ok
test_attachment_stored_privately_and_admin_only ... ok
test_enquiry_rows_created_with_unique_code ... ok
test_internal_notes_never_visible_to_customer ... ok
test_logged_in_enquiry_linked_and_notifies_user ... ok
test_quotation_workflow ... ok
test_status_change_creates_notification_and_email ... ok
test_admin_cannot_deactivate_self ... ok
test_csrf_enforced_and_token_present_in_pages ... ok
test_deactivated_user_blocked_and_session_dropped ... ok
test_password_reset_token_lifecycle ... ok
test_passwords_stored_as_hashes ... ok
test_session_cookie_flags ... ok
test_sql_injection_attempts_are_harmless ... ok
test_xss_is_escaped_in_output ... ok
test_admin_area_links ... ok
test_customer_area_links ... ok
test_public_site_links ... ok
test_all_extended_and_included_templates_exist ... ok
test_all_url_for_endpoints_exist ... ok
test_every_template_is_used_by_a_route_or_extends_chain ... ok
test_every_gallery_item_has_a_photo_file ... ok
test_every_product_has_a_real_photo_file ... ok
test_pages_show_the_photos ... ok
test_real_company_details_are_seeded ... ok
test_site_photos_logo_and_favicon_exist ... ok
test_identifier_guard_blocks_sql_injection_in_helpers ... ok
test_parameter_binding_neutralises_injection ... ok
test_schema_converter ... ok
test_discount_cannot_exceed_subtotal ... ok
test_totals_with_discount_and_tax ... ok
test_email_and_phone_validation ... ok
test_indian_currency_format ... ok
test_pagination_bounds ... ok
test_password_rules ... ok
test_safe_next ... ok
test_slugify_clean_and_dates ... ok
test_upload_magic_bytes ... ok
test_video_embed_only_for_trusted_hosts ... ok

Ran 85 tests in 10.267s
OK (skipped=1)
```
