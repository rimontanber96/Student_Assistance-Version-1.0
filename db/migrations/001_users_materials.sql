-- migrations/001_users_materials.sql
-- Upgrade 1: department + intake for users, course code + sharing levels for
-- materials, and new tables for likes, saves, comments and reports.
-- Run this ONCE on a database that was created with the Lite setup.sql.
-- (Fresh installs do not need it: setup.sql already contains these changes.)

USE student_assistance;

ALTER TABLE users
    ADD COLUMN department VARCHAR(50) NOT NULL DEFAULT '' AFTER section,
    ADD COLUMN intake     VARCHAR(20) NOT NULL DEFAULT '' AFTER department;

ALTER TABLE materials
    ADD COLUMN course_code VARCHAR(20) NOT NULL DEFAULT 'GENERAL' AFTER category,
    MODIFY COLUMN visibility
        ENUM('private','section','intake','department','university') NOT NULL DEFAULT 'private',
    ADD INDEX idx_material_course (course_code);

CREATE TABLE IF NOT EXISTS material_likes (
    material_id INT NOT NULL,
    user_id     INT NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (material_id, user_id),
    FOREIGN KEY (material_id) REFERENCES materials(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id)     REFERENCES users(id)     ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS material_saves (
    material_id INT NOT NULL,
    user_id     INT NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (material_id, user_id),
    FOREIGN KEY (material_id) REFERENCES materials(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id)     REFERENCES users(id)     ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS material_comments (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    material_id INT NOT NULL,
    user_id     INT NOT NULL,
    body        VARCHAR(500) NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_comment_material (material_id, created_at),
    FOREIGN KEY (material_id) REFERENCES materials(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id)     REFERENCES users(id)     ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS material_reports (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    material_id INT NOT NULL,
    reporter_id INT NOT NULL,
    reason      VARCHAR(40) NOT NULL,
    details     TEXT,
    status      ENUM('open','resolved') NOT NULL DEFAULT 'open',
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_one_report_per_user (material_id, reporter_id),
    FOREIGN KEY (material_id) REFERENCES materials(id) ON DELETE CASCADE,
    FOREIGN KEY (reporter_id) REFERENCES users(id)     ON DELETE CASCADE
);
