-- migrations/002_student_id_groups.sql
-- Upgrade 2: Student ID for every user + private study groups with codes and join requests.
-- Run this ONCE (after 001_users_materials.sql).

USE student_assistance;

-- Student ID: unique, but optional for old accounts (they add it in their profile).
ALTER TABLE users
    ADD COLUMN student_id VARCHAR(20) NULL UNIQUE AFTER email;

-- Groups are private now, so two groups may have the same name.
-- Every group gets a unique code that members can share.
ALTER TABLE study_groups DROP INDEX name;
ALTER TABLE study_groups ADD COLUMN group_code VARCHAR(8) NULL;
UPDATE study_groups SET group_code = UPPER(SUBSTRING(MD5(CONCAT(id, RAND())), 1, 6))
    WHERE group_code IS NULL;
ALTER TABLE study_groups
    MODIFY COLUMN group_code VARCHAR(8) NOT NULL,
    ADD UNIQUE KEY uq_group_code (group_code);

-- A student asks to join a group; the group owner approves or rejects.
CREATE TABLE IF NOT EXISTS group_requests (
    group_id   INT NOT NULL,
    user_id    INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (group_id, user_id),
    FOREIGN KEY (group_id) REFERENCES study_groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id)  REFERENCES users(id)        ON DELETE CASCADE
);
