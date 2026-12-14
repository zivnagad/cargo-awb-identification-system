-- ==========================================================
-- Unidentified AWB management system – database schema
-- Works with MySQL 8+ and MariaDB 10.6+
-- ==========================================================

SET NAMES utf8mb4;

CREATE DATABASE IF NOT EXISTS awb_system
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE awb_system;

-- 1) System users (import cargo station agents and managers)
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  employee_id VARCHAR(20) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  full_name VARCHAR(100) NOT NULL,
  role ENUM('agent', 'manager') NOT NULL DEFAULT 'agent',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2) Air waybills (AWB) whose customer has not been identified yet
CREATE TABLE IF NOT EXISTS unidentified_awb (
  id INT AUTO_INCREMENT PRIMARY KEY,
  awb_number VARCHAR(20) NOT NULL UNIQUE,      -- format: 123-12345678
  packages INT NULL,
  weight DECIMAL(10,2) NULL,
  flight_number VARCHAR(20) NULL,
  arrival_date DATE NOT NULL,
  customer_email VARCHAR(120) NULL,
  customer_phone VARCHAR(30) NULL,
  status ENUM('בטיפול', '45+ יום', 'טופל') NOT NULL DEFAULT 'בטיפול',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3) Message templates
--    audience 'customer' (Hebrew) – used when the AWB has contact details
--    audience 'airline'  (English) – used when it doesn't, to ask the airline for them
CREATE TABLE IF NOT EXISTS message_templates (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  audience ENUM('customer', 'airline') NOT NULL,
  language ENUM('he', 'en') NOT NULL,
  channel ENUM('Email', 'WhatsApp', 'Any') NOT NULL DEFAULT 'Any',
  subject VARCHAR(200) NULL,
  body TEXT NOT NULL,                           -- placeholders: {awb_number}, {arrival_date}
  is_active TINYINT(1) NOT NULL DEFAULT 1
);

-- 4) Log of every message sent for an AWB
CREATE TABLE IF NOT EXISTS message_log (
  id INT AUTO_INCREMENT PRIMARY KEY,
  awb_id INT NOT NULL,
  employee_id VARCHAR(20) NOT NULL,
  template_id INT NULL,
  audience ENUM('customer', 'airline') NOT NULL,
  channel ENUM('Email', 'WhatsApp') NOT NULL,
  recipient VARCHAR(120) NOT NULL,
  subject VARCHAR(200) NULL,
  body TEXT NOT NULL,
  message_status VARCHAR(30) NOT NULL DEFAULT 'נשלח',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_log_awb FOREIGN KEY (awb_id) REFERENCES unidentified_awb(id) ON DELETE CASCADE,
  CONSTRAINT fk_log_user FOREIGN KEY (employee_id) REFERENCES users(employee_id),
  CONSTRAINT fk_log_template FOREIGN KEY (template_id) REFERENCES message_templates(id) ON DELETE SET NULL
);
