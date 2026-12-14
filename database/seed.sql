-- ==========================================================
-- Sample data: message templates and demo AWBs
-- Run after schema.sql. All data here is fictional.
-- ==========================================================

SET NAMES utf8mb4;
USE awb_system;

INSERT INTO message_templates (name, audience, language, channel, subject, body) VALUES
('הודעה ראשונה ללקוח – מטען ממתין לשחרור', 'customer', 'he', 'Any',
 'מטען ממתין לשחרור – שטר מטען {awb_number}',
 'שלום,\nמטען על שמך הגיע לתחנת מטען היבוא בתאריך {arrival_date} (שטר מטען {awb_number}).\nכדי שנוכל לשחרר אותו, יש להשיב להודעה זו עם שם עמיל המכס המטפל או פרטי החברה.\nתודה,\nצוות תחנת מטען יבוא'),
('תזכורת ללקוח – מטען עדיין לא שוחרר', 'customer', 'he', 'Any',
 'תזכורת: מטען ממתין לשחרור – שטר מטען {awb_number}',
 'שלום,\nזוהי תזכורת: המטען בשטר {awb_number}, שהגיע בתאריך {arrival_date}, עדיין ממתין לשחרור.\nשימו לב שהמשך אחסון עלול לגרור חיובי אחסנה נוספים.\nנשמח לקבל את פרטי עמיל המכס בהקדם.\nצוות תחנת מטען יבוא'),
('Request consignee details from airline', 'airline', 'en', 'Email',
 'Consignee details request – AWB {awb_number}',
 'Dear team,\nAWB {awb_number}, which arrived on {arrival_date}, has no contact details for the consignee.\nCould you please send us the consignee''s phone number and email address so we can arrange the release of the shipment?\nKind regards,\nImport Cargo Station'),
('Follow-up to airline – consignee still unknown', 'airline', 'en', 'Email',
 'Follow-up: consignee details – AWB {awb_number}',
 'Dear team,\nWe are following up on our previous request regarding AWB {awb_number} (arrived {arrival_date}).\nThe shipment is still awaiting release because the consignee could not be identified.\nWe would appreciate the consignee''s contact details at your earliest convenience.\nKind regards,\nImport Cargo Station');

INSERT INTO unidentified_awb (awb_number, packages, weight, flight_number, arrival_date, customer_email, customer_phone, status) VALUES
('071-12345678', 3, 25.50, 'ET404', '2025-11-02', 'customer1@example.com', NULL,        'בטיפול'),
('176-23456789', 1,  4.20, 'EK931', '2025-10-28', NULL,                    '0501234567', 'בטיפול'),
('235-34567890', 6, 81.00, 'TK784', '2025-11-05', NULL,                    NULL,         'בטיפול'),
('020-45678901', 2, 12.75, 'LH686', '2025-09-15', NULL,                    NULL,         '45+ יום'),
('057-56789012', 4, 40.00, 'AF1620','2025-10-01', 'customer2@example.com', NULL,         'טופל');
