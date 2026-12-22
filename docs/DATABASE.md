# Database dictionary (`maa_balvi_packaging`)
| Table | Purpose | Key relations |
|---|---|---|
| roles | admin / customer | referenced by users (RESTRICT) |
| users | accounts (hashed passwords, active flag) | role_id → roles |
| password_resets | hashed reset tokens (1 h, single use) | user_id → users (CASCADE) |
| categories | machine categories | — |
| products | machines (code, specs, price or quote-only, availability) | category_id → categories (RESTRICT) |
| product_images | image paths, primary flag | product_id → products (CASCADE) |
| product_specifications | extra name/value specs | product_id (CASCADE) |
| services | service catalogue | — |
| enquiries | quotation / service enquiries, status | user_id, service_id (SET NULL) |
| enquiry_items | machines + quantities per enquiry | enquiry_id (CASCADE), product_id (SET NULL) |
| enquiry_messages | internal notes and replies | enquiry_id (CASCADE) |
| quotations / quotation_items | quotations with GST, status, validity | enquiry_id (CASCADE) |
| gallery | images and video links by category | — |
| testimonials | customer testimonials | — |
| contact_messages | contact form inbox | — |
| notifications | in-app notifications | user_id (CASCADE) |
| website_settings | editable content & settings (key/value) | — |
| activity_logs | audit trail | user_id (SET NULL) |
| team_members, faqs, industries, announcements | admin-editable content | — |

Money columns are `DECIMAL`; images are stored as paths; all tables are InnoDB/utf8mb4.
