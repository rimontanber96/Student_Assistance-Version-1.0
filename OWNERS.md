# Team ownership

Each member owns one folder under `app/`. Shared code lives in `app/core/`
(change it only after telling the team - everyone depends on it).

| Member | Folder | Files | DB tables |
|---|---|---|---|
| **Fahim** - Users & Admin | `app/fahim_user/` | `auth.py`, `login_screen.py`, `user_profile.py`, `admin.py` | `users` (+ admin review of `material_reports`) |
| **Esha** - Academic | `app/esha_academic/` | `courses.py` (courses, attendance), `cgpa.py` (SGPA / CGPA) | `courses` |
| **Alif** - Assignments | `app/alif_assignments/` | `assignments.py`, `exams.py`, `notifications.py` (deadline reminders) | `assignments`, `exams` |
| **Ysouf** - Planner | `app/ysouf_planner/` | `planner.py` (to-do, daily/weekly plan) | `tasks` |
| **Aonty** - Study Group | `app/aonty_studygroup/` | `groups.py` | `study_groups`, `group_members`, `group_requests` |
| **Rimon** - Study Material + Alumni/Teacher posts | `app/rimon_materials/` | `materials.py`, `posts.py` | `materials`, `material_likes`, `material_saves`, `material_comments`, `material_reports`, `posts` |
| **Shared** | `app/core/` | `config.py`, `db_connection.py`, `ui_helpers.py`, `session.py`, `email_utils.py`, `main_app.py` (sidebar), `dashboard.py` | - |

Other folders: `db/` (setup.sql, migrations, server_user.sql), `tools/` (create_admin, init_database, test_connection), `main.py` (entry point).

## Adding a new page
1. Create your page class in your own folder.
2. Add one line to `PAGES` in `app/core/main_app.py`.
