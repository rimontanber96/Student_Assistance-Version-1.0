# groups.py - MODULE 6: private study groups.
#
# Rules:
#  - You only see groups you belong to (other groups are completely hidden).
#  - The owner (creator) adds members by Student ID.
#  - Anyone who knows a group's code can send a join request.
#  - The owner approves or rejects every request.

import secrets

import customtkinter as ctk
from mysql.connector import IntegrityError

from app.core import session
from app.core.db_connection import execute, fetch_all, fetch_one, run_transaction
from app.core.ui_helpers import (COLORS, ScrollFrame, ask_form, confirm, fill_table, handle_errors, make_action_bar,
                        make_button, make_table, make_toolbar, selected_id, show_error, show_info)

# Letters and numbers without confusing ones (no O/0, I/1)
CODE_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def new_group_code():
    return "".join(secrets.choice(CODE_LETTERS) for _ in range(6))


def is_owner(user_id, group_id):
    row = fetch_one("SELECT created_by FROM study_groups WHERE id = %s", (group_id,))
    return row is not None and row["created_by"] == user_id


def is_member(user_id, group_id):
    row = fetch_one("SELECT 1 AS yes FROM group_members WHERE group_id = %s AND user_id = %s",
                    (group_id, user_id))
    return row is not None


class PopupList(ctk.CTkToplevel):
    """A small window with a scrollable list of rows (used for members and requests)."""

    def __init__(self, parent, title):
        super().__init__(parent)
        self.title(title)
        self.geometry("600x520")
        self.lift()
        self.after(150, self.grab_set)
        self.list_frame = ScrollFrame(self, fg_color="white")
        self.list_frame.pack(fill="both", expand=True, padx=14, pady=14)

    def clear(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()

    def add_row(self, title, subtitle, buttons=()):
        box = ctk.CTkFrame(self.list_frame, fg_color="#F3F4F6", corner_radius=10)
        box.pack(fill="x", pady=4, padx=4)
        text_box = ctk.CTkFrame(box, fg_color="transparent")
        text_box.pack(side="left", fill="x", expand=True, padx=10, pady=6)
        ctk.CTkLabel(text_box, text=title, anchor="w",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(fill="x")
        ctk.CTkLabel(text_box, text=subtitle, anchor="w", text_color=COLORS["muted"]).pack(fill="x")
        for text, command, color in buttons:
            make_button(box, text, command, color, width=80).pack(side="right", padx=4, pady=8)

    def show_empty(self, text):
        ctk.CTkLabel(self.list_frame, text=text, text_color=COLORS["muted"]).pack(pady=30)


class MembersWindow(PopupList):
    def __init__(self, parent, user, group_id):
        super().__init__(parent, "Group Members")
        self.user = user
        self.group_id = group_id
        self.load()

    @handle_errors
    def load(self):
        self.clear()
        rows = fetch_all(
            "SELECT u.id, u.full_name, u.student_id, u.department, u.intake, g.created_by "
            "FROM group_members gm JOIN users u ON u.id = gm.user_id "
            "JOIN study_groups g ON g.id = gm.group_id WHERE gm.group_id = %s "
            "ORDER BY u.full_name", (self.group_id,))
        viewer_is_owner = any(r["created_by"] == self.user["id"] for r in rows)
        for r in rows:
            role = "Owner" if r["id"] == r["created_by"] else "Member"
            subtitle = f"{role}  •  ID {r['student_id'] or '-'}  •  {r['department'] or '-'}  •  Intake {r['intake'] or '-'}"
            buttons = []
            if viewer_is_owner and r["id"] != self.user["id"]:
                buttons.append(("Remove", lambda uid=r["id"]: self.remove(uid), "danger"))
            self.add_row(r["full_name"], subtitle, buttons)

    @handle_errors
    def remove(self, member_id):
        if confirm("Remove this member from the group?"):
            # The SQL itself checks that the person clicking is the owner.
            execute("DELETE gm FROM group_members gm JOIN study_groups g ON g.id = gm.group_id "
                    "WHERE gm.group_id = %s AND gm.user_id = %s AND g.created_by = %s "
                    "AND gm.user_id <> g.created_by", (self.group_id, member_id, self.user["id"]))
            self.load()


class RequestsWindow(PopupList):
    def __init__(self, parent, user, group_id):
        super().__init__(parent, "Join Requests")
        self.user = user
        self.group_id = group_id
        self.load()

    @handle_errors
    def load(self):
        self.clear()
        rows = fetch_all(
            "SELECT u.id, u.full_name, u.student_id, u.department, u.intake FROM group_requests gr "
            "JOIN users u ON u.id = gr.user_id WHERE gr.group_id = %s ORDER BY gr.created_at",
            (self.group_id,))
        if not rows:
            self.show_empty("No pending requests.")
        for r in rows:
            subtitle = f"ID {r['student_id'] or '-'}  •  {r['department'] or '-'}  •  Intake {r['intake'] or '-'}"
            self.add_row(r["full_name"], subtitle, [
                ("Reject", lambda uid=r["id"]: self.reject(uid), "danger"),
                ("Approve", lambda uid=r["id"]: self.approve(uid), "success"),
            ])

    @handle_errors
    def approve(self, requester_id):
        if not is_owner(self.user["id"], self.group_id):
            show_error("Only the group owner can approve requests.")
            return
        run_transaction([
            ("INSERT IGNORE INTO group_members (group_id, user_id) VALUES (%s, %s)", (self.group_id, requester_id)),
            ("DELETE FROM group_requests WHERE group_id = %s AND user_id = %s", (self.group_id, requester_id)),
        ])
        self.load()

    @handle_errors
    def reject(self, requester_id):
        execute("DELETE gr FROM group_requests gr JOIN study_groups g ON g.id = gr.group_id "
                "WHERE gr.group_id = %s AND gr.user_id = %s AND g.created_by = %s",
                (self.group_id, requester_id, self.user["id"]))
        self.load()


class GroupsPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.user = session.get_user()
        make_toolbar(self, "My Study Groups", [
            ("Create Group", self.create_group, "primary"),
            ("Join by Code", self.join_by_code, "success"),
            ("Refresh", self.load_data, "gray"),
        ])
        ctk.CTkLabel(self, text="Groups are private: you only see groups you belong to. "
                                "To join another group, ask a member for its code.",
                     text_color=COLORS["muted"], anchor="w").pack(fill="x", padx=24)
        make_action_bar(self, "Selected group:", [
            ("Members", self.show_members, "gray"),
            ("Add Member", self.add_member, "gray"),
            ("Requests", self.show_requests, "gray"),
            ("Announce", self.announce, "gray"),
            ("Leave", self.leave_group, "gray"),
            ("Delete", self.delete_group, "danger"),
        ])
        frame, self.tree = make_table(
            self, ["Group", "Code", "My role", "Members", "Requests", "Description", "Announcement"],
            [160, 80, 80, 75, 80, 200, 260])
        frame.pack(fill="both", expand=True, padx=20, pady=(4, 10))
        self.tree.tag_configure("pending", foreground="#B45309")   # amber = needs your attention
        self.load_data()

    @handle_errors
    def load_data(self):
        rows = fetch_all(
            "SELECT g.id, g.name, g.group_code, g.description, g.announcement, g.created_by, "
            "(SELECT COUNT(*) FROM group_members gm2 WHERE gm2.group_id = g.id) AS members, "
            "(SELECT COUNT(*) FROM group_requests gr WHERE gr.group_id = g.id) AS requests "
            "FROM study_groups g JOIN group_members me ON me.group_id = g.id AND me.user_id = %s "
            "ORDER BY g.name", (self.user["id"],))
        table_rows = []
        for r in rows:
            owner = r["created_by"] == self.user["id"]
            requests = r["requests"] if owner else ""
            table_rows.append((r["id"], (r["name"], r["group_code"], "Owner" if owner else "Member",
                                         r["members"], requests, r["description"], r["announcement"] or ""),
                               "pending" if owner and r["requests"] else ""))
        fill_table(self.tree, table_rows)

    def pick_group(self, owner_only=False):
        """Return the selected group id (checking membership / ownership), or None."""
        row_id = selected_id(self.tree)
        if row_id is None:
            return None
        group_id = int(row_id)
        if not is_member(self.user["id"], group_id):
            show_error("You are not a member of this group.")
            self.load_data()
            return None
        if owner_only and not is_owner(self.user["id"], group_id):
            show_error("Only the group owner can do this.")
            return None
        return group_id

    # ---------- create / join ----------
    @handle_errors
    def create_group(self):
        def check(data):
            return None if len(data["name"]) >= 3 else "Group name must be at least 3 characters."
        data = ask_form(self, "Create Study Group",
                        [("name", "Group name", "text", None),
                         ("description", "Description (optional)", "text", None)], validate=check)
        if data is None:
            return
        code = None
        for _ in range(5):                       # try again in the very rare case of a duplicate code
            attempt = new_group_code()
            try:
                # One transaction: create the group AND add the creator as a member.
                run_transaction([
                    ("INSERT INTO study_groups (name, group_code, description, created_by) VALUES (%s, %s, %s, %s)",
                     (data["name"], attempt, data["description"], self.user["id"])),
                    ("INSERT INTO group_members (group_id, user_id) VALUES (LAST_INSERT_ID(), %s)",
                     (self.user["id"],)),
                ])
                code = attempt
                break
            except IntegrityError:
                continue
        if code is None:
            show_error("Could not create the group. Please try again.")
            return
        self.load_data()
        show_info(f"Group created!\n\nGroup code: {code}\n\nShare this code with friends. "
                  "They can send a join request, and you approve it.")

    @handle_errors
    def join_by_code(self):
        data = ask_form(self, "Join a Group",
                        [("code", "Group code (6 characters)", "text", None)],
                        validate=lambda d: None if d["code"] else "Please enter the group code.")
        if data is None:
            return
        group = fetch_one("SELECT id FROM study_groups WHERE group_code = %s", (data["code"].upper(),))
        if group is None:
            show_error("No group found with this code.")
            return
        if is_member(self.user["id"], group["id"]):
            show_info("You are already a member of this group.")
            return
        added = execute("INSERT IGNORE INTO group_requests (group_id, user_id) VALUES (%s, %s)",
                        (group["id"], self.user["id"]))
        if added:
            show_info("Request sent. The group owner must approve it.")
        else:
            show_info("You already sent a request. Please wait for the owner.")

    # ---------- owner actions ----------
    @handle_errors
    def add_member(self):
        group_id = self.pick_group(owner_only=True)
        if group_id is None:
            return
        data = ask_form(self, "Add Member",
                        [("student_id", "Student ID of the new member", "text", None)],
                        validate=lambda d: None if d["student_id"] else "Please enter a Student ID.")
        if data is None:
            return
        student = fetch_one("SELECT id, full_name, is_active FROM users WHERE student_id = %s",
                            (data["student_id"].upper(),))
        if student is None or not student["is_active"]:
            show_error("No active student found with this Student ID.")
            return
        if is_member(student["id"], group_id):
            show_info(f"{student['full_name']} is already in this group.")
            return
        run_transaction([
            ("INSERT IGNORE INTO group_members (group_id, user_id) VALUES (%s, %s)", (group_id, student["id"])),
            ("DELETE FROM group_requests WHERE group_id = %s AND user_id = %s", (group_id, student["id"])),
        ])
        self.load_data()
        show_info(f"{student['full_name']} was added to the group.")

    @handle_errors
    def show_requests(self):
        group_id = self.pick_group(owner_only=True)
        if group_id is None:
            return
        window = RequestsWindow(self, self.user, group_id)
        self.wait_window(window)
        self.load_data()

    @handle_errors
    def announce(self):
        group_id = self.pick_group(owner_only=True)
        if group_id is None:
            return
        data = ask_form(self, "Group Announcement", [("text", "Announcement", "textbox", None)])
        if data is None:
            return
        execute("UPDATE study_groups SET announcement = %s WHERE id = %s AND created_by = %s",
                (data["text"], group_id, self.user["id"]))
        self.load_data()

    @handle_errors
    def delete_group(self):
        group_id = self.pick_group(owner_only=True)
        if group_id is None:
            return
        if confirm("Delete this group for everyone?"):
            execute("DELETE FROM study_groups WHERE id = %s AND created_by = %s", (group_id, self.user["id"]))
            self.load_data()

    # ---------- member actions ----------
    @handle_errors
    def show_members(self):
        group_id = self.pick_group()
        if group_id is None:
            return
        window = MembersWindow(self, self.user, group_id)
        self.wait_window(window)
        self.load_data()

    @handle_errors
    def leave_group(self):
        group_id = self.pick_group()
        if group_id is None:
            return
        if is_owner(self.user["id"], group_id):
            show_error("The owner cannot leave. Delete the group instead.")
            return
        if confirm("Leave this group?"):
            execute("DELETE FROM group_members WHERE group_id = %s AND user_id = %s",
                    (group_id, self.user["id"]))
            self.load_data()
