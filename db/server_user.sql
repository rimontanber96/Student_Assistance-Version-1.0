-- deploy/server_user.sql
-- Run this on the CENTRAL database server (as root), AFTER setup.sql.
-- It creates a database user for the app that can read and change data
-- but can NOT drop or alter tables.
--
-- 1) Change the password.
-- 2) Change '%' to your campus network range if you can, for example '10.10.%'
--    ('%' means "from any computer" - only use it behind a firewall or VPN).

CREATE USER IF NOT EXISTS 'student_app'@'%' IDENTIFIED BY 'CHANGE_THIS_STRONG_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE ON student_assistance.* TO 'student_app'@'%';
FLUSH PRIVILEGES;
