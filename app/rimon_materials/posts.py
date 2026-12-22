# posts.py - MODULE 7: alumni / teacher posts, job circulars, internships (lite).

import customtkinter as ctk

from app.core import session
from app.core.config import POST_TYPES
from app.core.db_connection import execute, fetch_all, fetch_one, insert
from app.core.ui_helpers import (COLORS, ask_form, confirm, fill_table, fmt, handle_errors,
                        make_filter_bar, make_table, make_toolbar, selected_id,
                        show_error, show_info)


def validate_post(data):
    if len(data["title"]) < 3:
        return "Title must be at least 3 characters."
    return None


class PostsPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.user = session.get_user()
        make_toolbar(self, "Alumni, Teachers & Jobs", [
            ("New Post", self.add_post, "primary"),
            ("View", self.view_post, "success"),
            ("Edit", self.edit_post, "gray"),
            ("Delete", self.delete_post, "danger"),
            ("Refresh", self.load_data, "gray"),
        ])
        self.search_entry, self.type_menu = make_filter_bar(
            self, ["All"] + POST_TYPES, self.load_data, True, "Search posts...")
        frame, self.tree = make_table(self, ["Type", "Title", "Posted by", "Contact", "Date"],
                                      [120, 300, 140, 180, 120])
        frame.pack(fill="both", expand=True, padx=20, pady=10)
        self.load_data()

    @handle_errors
    def load_data(self):
        like = f"%{self.search_entry.get().strip()}%"
        sql = ("SELECT p.*, u.full_name AS author FROM posts p JOIN users u ON u.id = p.author_id "
               "WHERE (p.title LIKE %s OR p.body LIKE %s)")
        params = [like, like]
        if self.type_menu.get() != "All":
            sql += " AND p.post_type = %s"
            params.append(self.type_menu.get())
        sql += " ORDER BY p.created_at DESC"
        rows = fetch_all(sql, tuple(params))
        fill_table(self.tree, [
            (r["id"], (r["post_type"], r["title"], r["author"], r["contact"], fmt(r["created_at"])[:10]))
            for r in rows])

    def post_fields(self):
        return [
            ("post_type", "Post type", "choice", POST_TYPES),
            ("title", "Title", "text", None),
            ("body", "Details", "textbox", None),
            ("contact", "Contact information (email / phone)", "text", None),
        ]

    @handle_errors
    def add_post(self):
        data = ask_form(self, "New Post", self.post_fields(), validate=validate_post)
        if data is None:
            return
        insert("INSERT INTO posts (author_id, post_type, title, body, contact) VALUES (%s, %s, %s, %s, %s)",
               (self.user["id"], data["post_type"], data["title"], data["body"], data["contact"]))
        self.load_data()

    @handle_errors
    def view_post(self):
        post_id = selected_id(self.tree)
        if post_id is None:
            return
        row = fetch_one("SELECT p.*, u.full_name AS author FROM posts p "
                        "JOIN users u ON u.id = p.author_id WHERE p.id = %s", (post_id,))
        show_info(f"{row['post_type']}: {row['title']}\nBy: {row['author']}\n\n"
                  f"{row['body']}\n\nContact: {row['contact']}")

    @handle_errors
    def edit_post(self):
        post_id = selected_id(self.tree)
        if post_id is None:
            return
        row = fetch_one("SELECT * FROM posts WHERE id = %s AND author_id = %s", (post_id, self.user["id"]))
        if row is None:
            show_error("You can only edit your own posts.")
            return
        initial = {"post_type": row["post_type"], "title": row["title"],
                   "body": row["body"], "contact": row["contact"]}
        data = ask_form(self, "Edit Post", self.post_fields(), initial, validate_post)
        if data is None:
            return
        execute("UPDATE posts SET post_type=%s, title=%s, body=%s, contact=%s WHERE id=%s AND author_id=%s",
                (data["post_type"], data["title"], data["body"], data["contact"], post_id, self.user["id"]))
        self.load_data()

    @handle_errors
    def delete_post(self):
        post_id = selected_id(self.tree)
        if post_id is None:
            return
        if confirm("Delete this post?"):
            changed = execute("DELETE FROM posts WHERE id = %s AND (author_id = %s OR %s = 1)",
                              (post_id, self.user["id"], 1 if session.is_admin() else 0))
            if changed == 0:
                show_error("You can only delete your own posts.")
            self.load_data()
