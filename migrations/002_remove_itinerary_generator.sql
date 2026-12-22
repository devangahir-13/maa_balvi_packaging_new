-- Run this ONLY if you imported an earlier version of database.sql and want to remove the old
-- Itinerary Generator tables from your existing database (phpMyAdmin -> SQL tab).
-- New installs created from the current database.sql do not have these tables.
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS travel_preferences;
DROP TABLE IF EXISTS itinerary_activities;
DROP TABLE IF EXISTS itinerary_days;
DROP TABLE IF EXISTS itineraries;
DROP TABLE IF EXISTS restaurants;
DROP TABLE IF EXISTS hotels;
DROP TABLE IF EXISTS attractions;
DROP TABLE IF EXISTS destinations;
DELETE FROM website_settings WHERE setting_key = 'itinerary_promo';
DELETE FROM faqs WHERE question IN ('How does the Itinerary Generator work?', 'Are the travel prices in the itinerary exact?');
SET FOREIGN_KEY_CHECKS = 1;
