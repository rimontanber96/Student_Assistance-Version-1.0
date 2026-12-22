-- setup.sql : creates the database and all tables.
-- Run:  mysql -u root -p < setup.sql

CREATE DATABASE IF NOT EXISTS student_assistance
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE student_assistance;

-- MODULE 1: users
CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    full_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(120) NOT NULL UNIQUE,
    student_id    VARCHAR(20) NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          ENUM('student','admin') NOT NULL DEFAULT 'student',
    section       VARCHAR(20) NOT NULL DEFAULT '',
    department    VARCHAR(50) NOT NULL DEFAULT '',
    intake        VARCHAR(20) NOT NULL DEFAULT '',
    is_active     TINYINT(1) NOT NULL DEFAULT 1,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- MODULE 2: courses (attendance counters live inside the course row)
CREATE TABLE IF NOT EXISTS courses (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    user_id           INT NOT NULL,
    course_code       VARCHAR(20) NOT NULL,
    course_name       VARCHAR(100) NOT NULL,
    credit            DECIMAL(3,1) NOT NULL,
    semester          VARCHAR(30) NOT NULL,
    grade             VARCHAR(3) NULL,
    total_classes     INT NOT NULL DEFAULT 0,
    attended_classes  INT NOT NULL DEFAULT 0,
    UNIQUE KEY uq_course (user_id, course_code, semester),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- MODULE 3: assignments and exams
CREATE TABLE IF NOT EXISTS assignments (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT NOT NULL,
    course_id   INT NULL,
    title       VARCHAR(150) NOT NULL,
    description TEXT,
    due_date    DATE NOT NULL,
    status      ENUM('Pending','In Progress','Done') NOT NULL DEFAULT 'Pending',
    INDEX idx_assign_user_due (user_id, due_date),
    FOREIGN KEY (user_id)   REFERENCES users(id)   ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS exams (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    course_id  INT NOT NULL,
    exam_type  VARCHAR(30) NOT NULL,
    exam_date  DATE NOT NULL,
    room       VARCHAR(50) NOT NULL DEFAULT '',
    INDEX idx_exam_user_date (user_id, exam_date),
    FOREIGN KEY (user_id)   REFERENCES users(id)   ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

-- MODULE 4: study materials (file is stored inside MySQL as LONGBLOB)
CREATE TABLE IF NOT EXISTS materials (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    owner_id    INT NOT NULL,
    title       VARCHAR(150) NOT NULL,
    category    VARCHAR(30) NOT NULL,
    course_code VARCHAR(20) NOT NULL DEFAULT 'GENERAL',
    description TEXT,
    file_name   VARCHAR(255) NOT NULL,
    file_data   LONGBLOB NOT NULL,
    visibility  ENUM('private','section','intake','department','university') NOT NULL DEFAULT 'private',
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_material_visibility (visibility, uploaded_at),
    INDEX idx_material_course (course_code),
    FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
);

-- MODULE 4 (extra): likes, saves, comments, reports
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

-- MODULE 5: to-do list
CREATE TABLE IF NOT EXISTS tasks (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    user_id   INT NOT NULL,
    title     VARCHAR(150) NOT NULL,
    priority  ENUM('Low','Medium','High') NOT NULL DEFAULT 'Medium',
    due_date  DATE NULL,
    is_done   TINYINT(1) NOT NULL DEFAULT 0,
    INDEX idx_task_user_due (user_id, due_date),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- MODULE 6: study groups
CREATE TABLE IF NOT EXISTS study_groups (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    group_code   VARCHAR(8) NOT NULL UNIQUE,
    description  VARCHAR(255) NOT NULL DEFAULT '',
    announcement TEXT,
    created_by   INT NOT NULL,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS group_members (
    group_id INT NOT NULL,
    user_id  INT NOT NULL,
    PRIMARY KEY (group_id, user_id),
    FOREIGN KEY (group_id) REFERENCES study_groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id)  REFERENCES users(id)        ON DELETE CASCADE
);

-- MODULE 6 (extra): join requests
CREATE TABLE IF NOT EXISTS group_requests (
    group_id   INT NOT NULL,
    user_id    INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (group_id, user_id),
    FOREIGN KEY (group_id) REFERENCES study_groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id)  REFERENCES users(id)        ON DELETE CASCADE
);

-- MODULE 7: alumni / teacher posts, jobs, internships
CREATE TABLE IF NOT EXISTS posts (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    author_id  INT NOT NULL,
    post_type  VARCHAR(30) NOT NULL,
    title      VARCHAR(150) NOT NULL,
    body       TEXT,
    contact    VARCHAR(150) NOT NULL DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_post_type (post_type, created_at),
    FOREIGN KEY (author_id) REFERENCES users(id) ON DELETE CASCADE
);
