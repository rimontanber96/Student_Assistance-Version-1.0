# materials.py - MODULE 4: study materials stored in MySQL (LONGBLOB).
# Files live in the central database, so every authorized user can download them.
# Features: course-code filter, search, sorting, sharing levels, likes, saves,
# comments and reports.

import os
import re
from tkinter import filedialog

import customtkinter as ctk
from mysql.connector import IntegrityError

from app.core import session
from app.core.config import (ALLOWED_FILE_TYPES, MATERIAL_CATEGORIES, MAX_FILE_SIZE_MB,
                    REPORT_REASONS)
from app.core.db_connection import execute, fetch_all, fetch_one, insert
from app.core.ui_helpers import (COLORS, ScrollFrame, ask_form, confirm, fill_table, fmt, handle_errors,
                        make_action_bar, make_button, make_filters, make_table,
                        make_toolbar, selected_id, show_error, show_info)

# What the user sees  <->  what is stored in the database
VISIBILITY_LABELS = {
    "private": "Only me",
    "section": "My section",
    "intake": "My intake",
    "department": "My department",
    "university": "Whole university",
}
LABEL_TO_VISIBILITY = {label: key for key, label in VISIBILITY_LABELS.items()}

VIEW_OPTIONS = ["All materials", "My uploads", "Saved"]
# These ORDER BY pieces are written by us (not typed by the user), so they are safe.
SORT_OPTIONS = {
    "Newest": "m.uploaded_at DESC",
    "Most liked": "likes DESC, m.uploaded_at DESC",
    "Most commented": "comments DESC, m.uploaded_at DESC",
    "Title A-Z": "m.title ASC",
}

# Who may see a material?  (u = the owner of the material)
#  - the owner, always
#  - an admin (but never private files)
#  - everyone, if shared with the whole university
#  - same department / same department+intake / same department+intake+section
VISIBLE_RULE = """(m.owner_id = %s
    OR (%s = 1 AND m.visibility <> 'private')
    OR m.visibility = 'university'
    OR (m.visibility = 'department' AND u.department = %s AND u.department <> '')
    OR (m.visibility = 'intake' AND u.department = %s AND u.intake = %s
        AND u.department <> '' AND u.intake <> '')
    OR (m.visibility = 'section' AND u.department = %s AND u.intake = %s AND u.section = %s
        AND u.department <> '' AND u.intake <> '' AND u.section <> ''))"""


def visible_params(user):
    """The values for the 8 placeholders inside VISIBLE_RULE (same order)."""
    department = user["department"] or ""
    intake = user["intake"] or ""
    section = user["section"] or ""
    is_admin = 1 if user["role"] == "admin" else 0
    return [user["id"], is_admin, department, department, intake, department, intake, section]


def get_visible_materials(user, search="", course="All courses", category="All categories",
                          view="All materials", sort="Newest", limit=None):
    """List the materials this user may see (without the file data)."""
    like = f"%{search}%"
    sql = ("SELECT m.id, m.title, m.course_code, m.category, m.file_name, m.visibility, "
           "m.uploaded_at, u.full_name AS owner, "
           "(SELECT COUNT(*) FROM material_likes l WHERE l.material_id = m.id) AS likes, "
           "(SELECT COUNT(*) FROM material_comments c WHERE c.material_id = m.id) AS comments, "
           "(SELECT COUNT(*) FROM material_likes l2 WHERE l2.material_id = m.id AND l2.user_id = %s) AS liked, "
           "(SELECT COUNT(*) FROM material_saves s WHERE s.material_id = m.id AND s.user_id = %s) AS saved "
           "FROM materials m JOIN users u ON u.id = m.owner_id WHERE " + VISIBLE_RULE +
           " AND (m.title LIKE %s OR m.description LIKE %s OR m.course_code LIKE %s)")
    params = [user["id"], user["id"]] + visible_params(user) + [like, like, like]

    if course.strip() and course != "All courses":      # partial match: "CSE1" finds CSE101, CSE102...
        sql += " AND m.course_code LIKE %s"
        params.append(f"%{course.strip().upper()}%")
    if category != "All categories":
        sql += " AND m.category = %s"
        params.append(category)
    if view == "My uploads":
        sql += " AND m.owner_id = %s"
        params.append(user["id"])
    elif view == "Saved":
        sql += (" AND EXISTS (SELECT 1 FROM material_saves s2 "
                "WHERE s2.material_id = m.id AND s2.user_id = %s)")
        params.append(user["id"])

    sql += " ORDER BY " + SORT_OPTIONS.get(sort, SORT_OPTIONS["Newest"])
    if limit:
        sql += " LIMIT %s"
        params.append(limit)
    return fetch_all(sql, tuple(params))


def user_can_view(user, material_id):
    row = fetch_one("SELECT m.id FROM materials m JOIN users u ON u.id = m.owner_id "
                    "WHERE m.id = %s AND " + VISIBLE_RULE,
                    tuple([material_id] + visible_params(user)))
    return row is not None


def pick_file():
    """Ask the user for a file and return (file_name, bytes) or None."""
    path = filedialog.askopenfilename(
        title="Choose a file", filetypes=[("PDF, DOCX, ZIP", "*.pdf *.docx *.zip")])
    if not path:
        return None
    if not path.lower().endswith(ALLOWED_FILE_TYPES):
        show_error("Only PDF, DOCX and ZIP files are allowed.")
        return None
    if os.path.getsize(path) > MAX_FILE_SIZE_MB * 1024 * 1024:
        show_error(f"File is too large. Maximum size is {MAX_FILE_SIZE_MB} MB.")
        return None
    with open(path, "rb") as file:
        return os.path.basename(path), file.read()


class MaterialsPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.user = session.get_user()

        make_toolbar(self, "Study Materials", [
            ("Upload", self.upload, "primary"),
            ("Download", self.download, "success"),
            ("Refresh", self.load_data, "gray"),
        ])
        self.search_entry, menus = make_filters(
            self, self.load_data,
            {"category": ["All categories"] + MATERIAL_CATEGORIES,
             "view": VIEW_OPTIONS,
             "sort": list(SORT_OPTIONS)},
            "Search title...", entries={"course": "Course code (e.g. CSE101)"})
        self.course_entry = menus["course"]
        self.category_menu = menus["category"]
        self.view_menu = menus["view"]
        self.sort_menu = menus["sort"]

        make_action_bar(self, "Selected material:", [
            ("Like / Unlike", self.toggle_like, "gray"),
            ("Save / Unsave", self.toggle_save, "gray"),
            ("Comments", self.open_comments, "gray"),
            ("Report", self.report, "gray"),
            ("Update", self.update, "gray"),
            ("Delete", self.delete, "danger"),
        ])
        frame, self.tree = make_table(
            self, ["Title", "Course", "Category", "File", "Sharing", "Owner", "Likes", "Comments", "You", "Uploaded"],
            [200, 70, 110, 105, 125, 100, 50, 85, 45, 90])
        frame.pack(fill="both", expand=True, padx=20, pady=(4, 10))
        self.load_data()

    # ---------- loading ----------
    @handle_errors
    def load_data(self):
        rows = get_visible_materials(
            self.user, self.search_entry.get().strip(), self.course_entry.get().strip(),
            self.category_menu.get(), self.view_menu.get(), self.sort_menu.get())
        table_rows = []
        for r in rows:
            marks = ("♥ " if r["liked"] else "") + ("★" if r["saved"] else "")
            table_rows.append((r["id"], (
                r["title"], r["course_code"], r["category"], r["file_name"],
                VISIBILITY_LABELS[r["visibility"]], r["owner"], r["likes"], r["comments"],
                marks.strip(), fmt(r["uploaded_at"])[:10])))
        fill_table(self.tree, table_rows)

    def pick_visible_material(self):
        """Return the selected material id if the user may still see it."""
        row_id = selected_id(self.tree)
        if row_id is None:
            return None
        if not user_can_view(self.user, int(row_id)):
            show_error("This material is no longer available to you.")
            self.load_data()
            return None
        return int(row_id)

    # ---------- upload / update ----------
    def material_fields(self):
        return [
            ("title", "Title", "text", None),
            ("course_code", "Course code (required, e.g. CSE101 or GENERAL)", "text", None),
            ("category", "Category", "choice", MATERIAL_CATEGORIES),
            ("visibility", "Who can see it?", "choice", list(VISIBILITY_LABELS.values())),
            ("description", "Description (optional)", "textbox", None),
        ]

    def check_material(self, data):
        if not data["title"]:
            return "Title is required."
        if not re.fullmatch(r"[A-Za-z0-9_-]{2,20}", data["course_code"]):
            return "Course code: 2-20 letters/numbers, no spaces (example: CSE101)."
        # Section / intake / department sharing needs the matching profile fields.
        needs = {"department": ["department"], "intake": ["department", "intake"],
                 "section": ["department", "intake", "section"]}
        for field in needs.get(LABEL_TO_VISIBILITY[data["visibility"]], []):
            if not self.user[field]:
                return f"Set your {field} in Profile before using '{data['visibility']}' sharing."
        return None

    @handle_errors
    def upload(self):
        picked = pick_file()
        if picked is None:
            return
        file_name, file_bytes = picked
        initial = {"title": os.path.splitext(file_name)[0],
                   "course_code": self.course_entry.get().strip()}
        data = ask_form(self, "Upload Material", self.material_fields(), initial, self.check_material)
        if data is None:
            return
        insert("INSERT INTO materials (owner_id, title, course_code, category, description, file_name, "
               "file_data, visibility) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
               (self.user["id"], data["title"], data["course_code"].upper(), data["category"],
                data["description"], file_name, file_bytes, LABEL_TO_VISIBILITY[data["visibility"]]))
        self.load_data()
        show_info("Uploaded. Authorized users will see it after they refresh.")

    @handle_errors
    def update(self):
        row_id = selected_id(self.tree)
        if row_id is None:
            return
        row = fetch_one("SELECT * FROM materials WHERE id = %s AND owner_id = %s",
                        (row_id, self.user["id"]))
        if row is None:
            show_error("You can only update your own materials.")
            return
        initial = {"title": row["title"], "course_code": row["course_code"],
                   "category": row["category"], "visibility": VISIBILITY_LABELS[row["visibility"]],
                   "description": row["description"]}
        data = ask_form(self, "Update Material", self.material_fields(), initial, self.check_material)
        if data is None:
            return
        picked = pick_file() if confirm("Do you also want to replace the file with a new version?") else None
        values = [data["title"], data["course_code"].upper(), data["category"], data["description"],
                  LABEL_TO_VISIBILITY[data["visibility"]]]
        if picked:
            execute("UPDATE materials SET title=%s, course_code=%s, category=%s, description=%s, "
                    "visibility=%s, file_name=%s, file_data=%s WHERE id=%s AND owner_id=%s",
                    tuple(values + [picked[0], picked[1], row_id, self.user["id"]]))
        else:
            execute("UPDATE materials SET title=%s, course_code=%s, category=%s, description=%s, "
                    "visibility=%s WHERE id=%s AND owner_id=%s",
                    tuple(values + [row_id, self.user["id"]]))
        self.load_data()

    @handle_errors
    def delete(self):
        row_id = selected_id(self.tree)
        if row_id is None:
            return
        if confirm("Delete this material permanently?"):
            changed = execute("DELETE FROM materials WHERE id = %s AND (owner_id = %s OR %s = 1)",
                              (row_id, self.user["id"], 1 if session.is_admin() else 0))
            if changed == 0:
                show_error("You can only delete your own materials.")
            self.load_data()

    # ---------- download ----------
    @handle_errors
    def download(self):
        material_id = self.pick_visible_material()
        if material_id is None:
            return
        row = fetch_one("SELECT file_name, file_data FROM materials WHERE id = %s", (material_id,))
        save_path = filedialog.asksaveasfilename(initialfile=row["file_name"])
        if save_path:
            with open(save_path, "wb") as file:
                file.write(row["file_data"])
            show_info("File saved.")

    # ---------- like / save ----------
    @handle_errors
    def toggle_like(self):
        material_id = self.pick_visible_material()
        if material_id is None:
            return
        # INSERT IGNORE changes 0 rows if this user already liked it -> then we remove the like.
        added = execute("INSERT IGNORE INTO material_likes (material_id, user_id) VALUES (%s, %s)",
                        (material_id, self.user["id"]))
        if added == 0:
            execute("DELETE FROM material_likes WHERE material_id = %s AND user_id = %s",
                    (material_id, self.user["id"]))
        self.load_data()

    @handle_errors
    def toggle_save(self):
        material_id = self.pick_visible_material()
        if material_id is None:
            return
        added = execute("INSERT IGNORE INTO material_saves (material_id, user_id) VALUES (%s, %s)",
                        (material_id, self.user["id"]))
        if added == 0:
            execute("DELETE FROM material_saves WHERE material_id = %s AND user_id = %s",
                    (material_id, self.user["id"]))
        self.load_data()

    # ---------- comments / report ----------
    @handle_errors
    def open_comments(self):
        material_id = self.pick_visible_material()
        if material_id is None:
            return
        title = fetch_one("SELECT title FROM materials WHERE id = %s", (material_id,))["title"]
        window = CommentsWindow(self, self.user, material_id, title)
        self.wait_window(window)
        self.load_data()

    @handle_errors
    def report(self):
        material_id = self.pick_visible_material()
        if material_id is None:
            return
        owner = fetch_one("SELECT owner_id FROM materials WHERE id = %s", (material_id,))
        if owner["owner_id"] == self.user["id"]:
            show_error("You cannot report your own material.")
            return
        data = ask_form(self, "Report Material",
                        [("reason", "Reason", "choice", REPORT_REASONS),
                         ("details", "Details (optional)", "textbox", None)])
        if data is None:
            return
        try:
            insert("INSERT INTO material_reports (material_id, reporter_id, reason, details) "
                   "VALUES (%s, %s, %s, %s)",
                   (material_id, self.user["id"], data["reason"], data["details"]))
        except IntegrityError:
            show_error("You have already reported this material.")
            return
        show_info("Thank you. An admin will review your report.")


class CommentsWindow(ctk.CTkToplevel):
    """A small pop-up window that shows and adds comments for one material."""

    def __init__(self, parent, user, material_id, material_title):
        super().__init__(parent)
        self.user = user
        self.material_id = material_id
        self.title(f"Comments - {material_title}")
        self.geometry("540x520")
        self.lift()
        self.after(150, self.grab_set)

        self.list_frame = ScrollFrame(self, fg_color="white")
        self.list_frame.pack(fill="both", expand=True, padx=14, pady=(14, 8))

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=14, pady=(0, 14))
        self.entry = ctk.CTkEntry(bottom, placeholder_text="Write a comment...")
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry.bind("<Return>", lambda event: self.post_comment())
        make_button(bottom, "Post", self.post_comment, width=80).pack(side="left")
        self.load_comments()

    @handle_errors
    def load_comments(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        rows = fetch_all("SELECT c.id, c.user_id, c.body, c.created_at, u.full_name "
                         "FROM material_comments c JOIN users u ON u.id = c.user_id "
                         "WHERE c.material_id = %s ORDER BY c.created_at", (self.material_id,))
        if not rows:
            ctk.CTkLabel(self.list_frame, text="No comments yet. Be the first!",
                         text_color=COLORS["muted"]).pack(pady=20)
        for r in rows:
            box = ctk.CTkFrame(self.list_frame, fg_color="#F3F4F6", corner_radius=10)
            box.pack(fill="x", pady=4, padx=4)
            ctk.CTkLabel(box, text=f"{r['full_name']}  •  {fmt(r['created_at'])}",
                         text_color=COLORS["muted"], font=ctk.CTkFont(size=11)).pack(anchor="w", padx=10, pady=(6, 0))
            ctk.CTkLabel(box, text=r["body"], wraplength=380, justify="left",
                         anchor="w").pack(side="left", fill="x", expand=True, padx=10, pady=(0, 8))
            if r["user_id"] == self.user["id"] or session.is_admin():
                make_button(box, "Delete", lambda cid=r["id"]: self.delete_comment(cid),
                            "danger", width=60).pack(side="right", padx=8, pady=6)

    @handle_errors
    def post_comment(self):
        body = self.entry.get().strip()
        if not body:
            return
        if len(body) > 500:
            show_error("A comment can have at most 500 characters.")
            return
        if not user_can_view(self.user, self.material_id):
            show_error("This material is no longer available to you.")
            self.destroy()
            return
        insert("INSERT INTO material_comments (material_id, user_id, body) VALUES (%s, %s, %s)",
               (self.material_id, self.user["id"], body))
        self.entry.delete(0, "end")
        self.load_comments()

    @handle_errors
    def delete_comment(self, comment_id):
        execute("DELETE FROM material_comments WHERE id = %s AND (user_id = %s OR %s = 1)",
                (comment_id, self.user["id"], 1 if session.is_admin() else 0))
        self.load_comments()
