import os
import shutil
import sqlite3
import csv
from datetime import date

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog

# Optional: show photos if Pillow is installed
try:
    from PIL import Image, ImageTk
except Exception:
    Image = None
    ImageTk = None

# ---------------- DATABASE SETUP ----------------
DB_PATH = "student_db.db"
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# students table (with photo column)
cursor.execute("""
CREATE TABLE IF NOT EXISTS students (
    student_id TEXT PRIMARY KEY,
    name TEXT,
    email TEXT,
    phone TEXT,
    branch TEXT,
    year TEXT,
    grade TEXT,
    password TEXT,
    photo TEXT
)
""")

# try to add photo column if old DB existed without it
try:
    cursor.execute("ALTER TABLE students ADD COLUMN photo TEXT")
    conn.commit()
except sqlite3.OperationalError:
    pass

# announcements table
cursor.execute("""
CREATE TABLE IF NOT EXISTS announcements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message TEXT
)
""")

# attendance table
cursor.execute("""
CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT,
    date TEXT,
    status TEXT
)
""")

# marks table
cursor.execute("""
CREATE TABLE IF NOT EXISTS marks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT,
    subject_name TEXT,
    is_lab INTEGER,
    credits INTEGER,
    marks INTEGER
)
""")

conn.commit()

# ---------------- APP ROOT ----------------
root = tk.Tk()
root.title("Student Database Management System")
root.geometry("1100x700")
root.config(bg="#1e1e2e")

# ---------------- STYLES ----------------
BG_COLOR = "#1e1e2e"
FRAME_BG = "#2b2b3d"
BTN_COLOR = "#3b82f6"
BTN_HOVER = "#2563eb"
TEXT_COLOR = "#ffffff"
FONT_MAIN = ("Segoe UI", 11)
FONT_TITLE = ("Segoe UI", 18, "bold")


def styled_button(parent, text, cmd):
    """Creates a styled button with smaller size (left menu)."""
    btn = tk.Button(
        parent,
        text=text,
        bg=BTN_COLOR,
        fg="white",
        font=FONT_MAIN,
        width=20,
        height=1,
        bd=0,
        relief="flat",
        activebackground=BTN_HOVER,
        command=cmd,
        cursor="hand2",
    )
    btn.pack(pady=4, anchor="w")
    return btn


def clear_frame(frame):
    for widget in frame.winfo_children():
        widget.destroy()


def switch_frame(new_frame):
    for widget in root.winfo_children():
        widget.pack_forget()
    new_frame.pack(fill="both", expand=True)


# ---------------- HELPER: GRADE CALCULATION ----------------
def marks_to_grade_point(marks_val):
    """Convert marks (0-100) to grade points (0-10)."""
    try:
        m = int(marks_val)
    except Exception:
        return 0
    if m >= 90:
        return 10
    elif m >= 80:
        return 9
    elif m >= 70:
        return 8
    elif m >= 60:
        return 7
    elif m >= 50:
        return 6
    elif m >= 40:
        return 5
    else:
        return 0


def cgpa_to_letter(cgpa):
    """Simple mapping from CGPA to letter grade."""
    if cgpa >= 9:
        return "O"
    elif cgpa >= 8:
        return "A+"
    elif cgpa >= 7:
        return "A"
    elif cgpa >= 6:
        return "B"
    elif cgpa >= 5:
        return "C"
    elif cgpa > 0:
        return "P"
    else:
        return "F"


# ---------------- MAIN MENU ----------------
def main_menu():
    frame = tk.Frame(root, bg=BG_COLOR)
    tk.Label(
        frame,
        text="🎓 STUDENT DATABASE MANAGEMENT SYSTEM",
        bg=BG_COLOR,
        fg=TEXT_COLOR,
        font=FONT_TITLE,
    ).pack(pady=40)

    btn_frame = tk.Frame(frame, bg=BG_COLOR)
    btn_frame.pack(pady=10)

    def _btn(parent, text, cmd):
        b = tk.Button(
            parent,
            text=text,
            bg=BTN_COLOR,
            fg="white",
            font=FONT_MAIN,
            width=25,
            height=2,
            bd=0,
            relief="flat",
            activebackground=BTN_HOVER,
            command=cmd,
            cursor="hand2",
        )
        b.pack(pady=6)
        return b

    _btn(btn_frame, "Login as Admin", admin_login)
    _btn(btn_frame, "Login as Student", student_login)
    _btn(btn_frame, "Exit", root.quit)

    switch_frame(frame)


# ---------------- ADMIN LOGIN ----------------
def admin_login():
    frame = tk.Frame(root, bg=FRAME_BG)
    tk.Label(frame, text="🔐 ADMIN LOGIN", bg=FRAME_BG, fg="white", font=FONT_TITLE).pack(
        pady=20
    )

    tk.Label(frame, text="Username:", bg=FRAME_BG, fg="white", font=FONT_MAIN).pack(pady=4)
    user = tk.Entry(frame, font=FONT_MAIN)
    user.pack()

    tk.Label(frame, text="Password:", bg=FRAME_BG, fg="white", font=FONT_MAIN).pack(pady=4)
    password = tk.Entry(frame, show="*", font=FONT_MAIN)
    password.pack()

    def login_action():
        if user.get() == "admin" and password.get() == "admin123":
            admin_dashboard()
        else:
            messagebox.showerror("Error", "Invalid credentials")

    tk.Button(
        frame,
        text="Login",
        bg=BTN_COLOR,
        fg="white",
        font=FONT_MAIN,
        width=15,
        height=1,
        bd=0,
        relief="flat",
        activebackground=BTN_HOVER,
        command=login_action,
    ).pack(pady=12)

    tk.Button(
        frame,
        text="⬅ Back",
        bg="#4b5563",
        fg="white",
        font=FONT_MAIN,
        width=15,
        height=1,
        bd=0,
        relief="flat",
        command=main_menu,
    ).pack()

    switch_frame(frame)


# ---------------- STUDENT LOGIN ----------------
def student_login():
    frame = tk.Frame(root, bg=FRAME_BG)
    tk.Label(
        frame, text="🎓 STUDENT LOGIN", bg=FRAME_BG, fg="white", font=FONT_TITLE
    ).pack(pady=20)

    tk.Label(frame, text="Student ID:", bg=FRAME_BG, fg="white", font=FONT_MAIN).pack(
        pady=4
    )
    sid = tk.Entry(frame, font=FONT_MAIN)
    sid.pack()

    tk.Label(frame, text="Password:", bg=FRAME_BG, fg="white", font=FONT_MAIN).pack(
        pady=4
    )
    password = tk.Entry(frame, show="*", font=FONT_MAIN)
    password.pack()

    def login_action():
        cursor.execute(
            "SELECT * FROM students WHERE student_id=? AND password=?",
            (sid.get(), password.get()),
        )
        student = cursor.fetchone()
        if student:
            student_dashboard(student)
        else:
            messagebox.showerror("Error", "Invalid ID or Password")

    tk.Button(
        frame,
        text="Login",
        bg=BTN_COLOR,
        fg="white",
        font=FONT_MAIN,
        width=15,
        height=1,
        bd=0,
        relief="flat",
        activebackground=BTN_HOVER,
        command=login_action,
    ).pack(pady=12)

    tk.Button(
        frame,
        text="⬅ Back",
        bg="#4b5563",
        fg="white",
        font=FONT_MAIN,
        width=15,
        height=1,
        bd=0,
        relief="flat",
        command=main_menu,
    ).pack()

    switch_frame(frame)


# ---------------- ADMIN DASHBOARD ----------------
def admin_dashboard():
    frame = tk.Frame(root, bg=BG_COLOR)

    # Header
    top = tk.Frame(frame, bg=BG_COLOR)
    top.pack(fill="x")
    tk.Label(
        top, text="🧑‍💼 ADMIN DASHBOARD", bg=BG_COLOR, fg="white", font=FONT_TITLE
    ).pack(side="left", padx=20, pady=10)
    tk.Button(
        top,
        text="⬅ Logout",
        bg="#ef4444",
        fg="white",
        font=FONT_MAIN,
        width=10,
        bd=0,
        relief="flat",
        command=main_menu,
    ).pack(side="right", padx=20, pady=10)

    # Main layout: left menu, right content
    body = tk.Frame(frame, bg=BG_COLOR)
    body.pack(fill="both", expand=True)

    menu_frame = tk.Frame(body, bg=BG_COLOR)
    menu_frame.pack(side="left", fill="y", padx=10, pady=10)

    content_frame = tk.Frame(body, bg=FRAME_BG)
    content_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)

    def show_home():
        clear_frame(content_frame)
        tk.Label(
            content_frame,
            text="Select an option from the left menu.",
            bg=FRAME_BG,
            fg="white",
            font=FONT_MAIN,
        ).pack(pady=30)

    # ---------- ADMIN FEATURES ----------

    # 1. Add Student (with photo)
    def add_student_ui():
        clear_frame(content_frame)
        tk.Label(
            content_frame, text="Add Student", bg=FRAME_BG, fg="white", font=FONT_TITLE
        ).pack(pady=10)

        form = tk.Frame(content_frame, bg=FRAME_BG)
        form.pack(pady=10)

        fields = ["Student ID", "Name", "Email", "Phone", "Branch", "Year", "Password"]
        entries = {}

        for f in fields:
            row = tk.Frame(form, bg=FRAME_BG)
            row.pack(fill="x", pady=3)
            tk.Label(
                row, text=f + ":", bg=FRAME_BG, fg="white", width=12, anchor="w"
            ).pack(side="left")
            ent = tk.Entry(row, font=FONT_MAIN, width=30)
            ent.pack(side="left")
            entries[f] = ent

        # photo upload
        photo_var = tk.StringVar()
        photo_row = tk.Frame(form, bg=FRAME_BG)
        photo_row.pack(fill="x", pady=3)
        tk.Label(
            photo_row, text="Photo:", bg=FRAME_BG, fg="white", width=12, anchor="w"
        ).pack(side="left")
        photo_label = tk.Label(
            photo_row, text="No file selected", bg=FRAME_BG, fg="#cbd5f5", anchor="w"
        )
        photo_label.pack(side="left", padx=5)

        def choose_photo():
            path = filedialog.askopenfilename(
                title="Select Photo",
                filetypes=[("Image Files", "*.png *.jpg *.jpeg *.gif *.bmp")],
            )
            if path:
                photo_var.set(path)
                photo_label.config(text=os.path.basename(path))

        tk.Button(
            photo_row,
            text="Browse",
            bg="#4b5563",
            fg="white",
            font=("Segoe UI", 9),
            bd=0,
            relief="flat",
            command=choose_photo,
        ).pack(side="left", padx=5)

        def save_student():
            sid = entries["Student ID"].get().strip()
            name = entries["Name"].get().strip()
            email = entries["Email"].get().strip()
            phone = entries["Phone"].get().strip()
            branch = entries["Branch"].get().strip()
            year = entries["Year"].get().strip()
            password = entries["Password"].get().strip()

            if not (sid and name and password):
                messagebox.showerror(
                    "Error", "Student ID, Name and Password are required."
                )
                return

            photo_db_path = None
            if photo_var.get():
                try:
                    os.makedirs("photos", exist_ok=True)
                    ext = os.path.splitext(photo_var.get())[1]
                    dest = os.path.join("photos", sid + ext)
                    shutil.copy2(photo_var.get(), dest)
                    photo_db_path = dest
                except Exception as e:
                    messagebox.showwarning("Photo", f"Could not save photo: {e}")

            try:
                cursor.execute(
                    "INSERT INTO students (student_id, name, email, phone, branch, year, grade, password, photo) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (sid, name, email, phone, branch, year, "", password, photo_db_path),
                )
                conn.commit()
                messagebox.showinfo("Success", "Student Added Successfully!")
                show_home()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Student ID already exists!")

        tk.Button(
            content_frame,
            text="Save Student",
            bg=BTN_COLOR,
            fg="white",
            font=FONT_MAIN,
            width=15,
            bd=0,
            relief="flat",
            command=save_student,
        ).pack(pady=10)
        tk.Button(
            content_frame,
            text="⬅ Back",
            bg="#4b5563",
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=show_home,
        ).pack()

    # 2. View / Search / Paginate Students
    def view_students_ui():
        clear_frame(content_frame)
        tk.Label(
            content_frame, text="Students", bg=FRAME_BG, fg="white", font=FONT_TITLE
        ).pack(pady=5)

        top = tk.Frame(content_frame, bg=FRAME_BG)
        top.pack(fill="x", padx=5, pady=5)

        search_var = tk.StringVar()
        branch_var = tk.StringVar(value="All")
        year_var = tk.StringVar(value="All")

        tk.Label(top, text="Search:", bg=FRAME_BG, fg="white").grid(
            row=0, column=0, padx=3
        )
        tk.Entry(top, textvariable=search_var, width=18).grid(row=0, column=1, padx=3)

        tk.Label(top, text="Branch:", bg=FRAME_BG, fg="white").grid(
            row=0, column=2, padx=3
        )
        branch_cb = ttk.Combobox(top, textvariable=branch_var, width=12, state="readonly")
        cursor.execute(
            "SELECT DISTINCT branch FROM students WHERE branch IS NOT NULL AND branch<>''"
        )
        branches = ["All"] + [r[0] for r in cursor.fetchall()]
        branch_cb["values"] = branches
        branch_cb.grid(row=0, column=3, padx=3)

        tk.Label(top, text="Year:", bg=FRAME_BG, fg="white").grid(
            row=0, column=4, padx=3
        )
        year_cb = ttk.Combobox(top, textvariable=year_var, width=8, state="readonly")
        cursor.execute(
            "SELECT DISTINCT year FROM students WHERE year IS NOT NULL AND year<>''"
        )
        years = ["All"] + [r[0] for r in cursor.fetchall()]
        year_cb["values"] = years
        year_cb.grid(row=0, column=5, padx=3)

        # Treeview
        tree_frame = tk.Frame(content_frame, bg=FRAME_BG)
        tree_frame.pack(fill="both", expand=True, padx=5, pady=5)

        cols = ("ID", "Name", "Email", "Phone", "Branch", "Year", "Grade")
        tree = ttk.Treeview(tree_frame, columns=cols, show="headings")
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=120, anchor="center")
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # Pagination
        page_size = 10
        current_page = 0

        nav = tk.Frame(content_frame, bg=FRAME_BG)
        nav.pack(fill="x", pady=5)
        page_label = tk.Label(nav, text="", bg=FRAME_BG, fg="white")
        page_label.pack(side="left", padx=10)

        def load_page(page=0):
            nonlocal current_page
            current_page = page
            tree.delete(*tree.get_children())

            s = search_var.get().strip()
            b = branch_var.get()
            y = year_var.get()

            sql = "SELECT student_id, name, email, phone, branch, year, grade FROM students WHERE 1=1"
            params = []

            if s:
                sql += " AND (student_id LIKE ? OR name LIKE ?)"
                like = f"%{s}%"
                params.extend([like, like])

            if b and b != "All":
                sql += " AND branch=?"
                params.append(b)

            if y and y != "All":
                sql += " AND year=?"
                params.append(y)

            sql += " ORDER BY student_id LIMIT ? OFFSET ?"
            params.extend([page_size, page * page_size])

            cursor.execute(sql, params)
            rows = cursor.fetchall()
            for r in rows:
                tree.insert("", tk.END, values=r)

            cursor.execute("SELECT COUNT(*) FROM students")
            total = cursor.fetchone()[0]
            if total == 0:
                page_label.config(text="No students found")
            else:
                page_label.config(text=f"Page {current_page + 1}")

        def do_search():
            load_page(0)

        def clear_filters():
            search_var.set("")
            branch_var.set("All")
            year_var.set("All")
            load_page(0)

        tk.Button(
            top,
            text="Search",
            bg=BTN_COLOR,
            fg="white",
            font=("Segoe UI", 9),
            width=10,
            bd=0,
            relief="flat",
            command=do_search,
        ).grid(row=0, column=6, padx=3)
        tk.Button(
            top,
            text="Clear",
            bg="#4b5563",
            fg="white",
            font=("Segoe UI", 9),
            width=8,
            bd=0,
            relief="flat",
            command=clear_filters,
        ).grid(row=0, column=7, padx=3)

        def next_page():
            load_page(current_page + 1)

        def prev_page():
            if current_page > 0:
                load_page(current_page - 1)

        tk.Button(
            nav,
            text="⬅ Prev",
            bg="#4b5563",
            fg="white",
            font=("Segoe UI", 9),
            width=8,
            bd=0,
            relief="flat",
            command=prev_page,
        ).pack(side="right", padx=4)
        tk.Button(
            nav,
            text="Next ➡",
            bg="#4b5563",
            fg="white",
            font=("Segoe UI", 9),
            width=8,
            bd=0,
            relief="flat",
            command=next_page,
        ).pack(side="right", padx=4)

        # double click to show full profile (with photo if available)
        def on_double_click(event):
            item = tree.focus()
            if not item:
                return
            vals = tree.item(item, "values")
            sid = vals[0]
            cursor.execute("SELECT * FROM students WHERE student_id=?", (sid,))
            s = cursor.fetchone()
            if not s:
                return
            info = (
                f"ID: {s[0]}\n"
                f"Name: {s[1]}\n"
                f"Email: {s[2]}\n"
                f"Phone: {s[3]}\n"
                f"Branch: {s[4]}\n"
                f"Year: {s[5]}\n"
                f"Grade: {s[6]}"
            )
            win = tk.Toplevel(root)
            win.title("Student Profile")
            win.config(bg=FRAME_BG)
            tk.Label(
                win, text=info, bg=FRAME_BG, fg="white", font=FONT_MAIN, justify="left"
            ).pack(padx=10, pady=10)
            if len(s) > 8 and s[8] and Image and ImageTk:
                try:
                    img = Image.open(s[8])
                    img = img.resize((150, 150))
                    img_tk = ImageTk.PhotoImage(img)
                    lbl_img = tk.Label(win, image=img_tk, bg=FRAME_BG)
                    lbl_img.image = img_tk
                    lbl_img.pack(pady=5)
                except Exception:
                    pass

        tree.bind("<Double-1>", on_double_click)

        tk.Button(
            content_frame,
            text="⬅ Back",
            bg="#4b5563",
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=show_home,
        ).pack(pady=5)

        load_page(0)

    # 3. Edit Student
    def edit_student_ui():
        clear_frame(content_frame)
        tk.Label(
            content_frame, text="Edit Student", bg=FRAME_BG, fg="white", font=FONT_TITLE
        ).pack(pady=10)

        tk.Label(
            content_frame, text="Enter Student ID:", bg=FRAME_BG, fg="white"
        ).pack()
        sid_entry = tk.Entry(content_frame, font=FONT_MAIN)
        sid_entry.pack(pady=4)

        form_frame = tk.Frame(content_frame, bg=FRAME_BG)
        form_frame.pack(pady=10)

        entries = {}

        def load_student():
            clear_frame(form_frame)
            sid = sid_entry.get().strip()
            cursor.execute("SELECT * FROM students WHERE student_id=?", (sid,))
            s = cursor.fetchone()
            if not s:
                messagebox.showerror("Error", "Student not found!")
                return
            labels = ["Name", "Email", "Phone", "Branch", "Year"]
            values = s[1:6]
            for lbl, val in zip(labels, values):
                row = tk.Frame(form_frame, bg=FRAME_BG)
                row.pack(fill="x", pady=3)
                tk.Label(
                    row,
                    text=lbl + ":",
                    bg=FRAME_BG,
                    fg="white",
                    width=10,
                    anchor="w",
                ).pack(side="left")
                ent = tk.Entry(row, font=FONT_MAIN, width=30)
                ent.insert(0, val)
                ent.pack(side="left")
                entries[lbl] = ent

        def save_changes():
            sid = sid_entry.get().strip()
            if not sid or not entries:
                return
            cursor.execute(
                "UPDATE students SET name=?, email=?, phone=?, branch=?, year=? WHERE student_id=?",
                (
                    entries["Name"].get(),
                    entries["Email"].get(),
                    entries["Phone"].get(),
                    entries["Branch"].get(),
                    entries["Year"].get(),
                    sid,
                ),
            )
            conn.commit()
            messagebox.showinfo("Updated", "Student updated successfully!")
            show_home()

        tk.Button(
            content_frame,
            text="Load Student",
            bg=BTN_COLOR,
            fg="white",
            font=FONT_MAIN,
            width=15,
            bd=0,
            relief="flat",
            command=load_student,
        ).pack(pady=5)
        tk.Button(
            content_frame,
            text="Save Changes",
            bg=BTN_COLOR,
            fg="white",
            font=FONT_MAIN,
            width=15,
            bd=0,
            relief="flat",
            command=save_changes,
        ).pack(pady=5)
        tk.Button(
            content_frame,
            text="⬅ Back",
            bg="#4b5563",
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=show_home,
        ).pack(pady=5)

    # 4. Delete Student
    def delete_student_ui():
        clear_frame(content_frame)
        tk.Label(
            content_frame,
            text="Delete Student",
            bg=FRAME_BG,
            fg="white",
            font=FONT_TITLE,
        ).pack(pady=10)
        tk.Label(
            content_frame,
            text="Enter Student ID to Delete:",
            bg=FRAME_BG,
            fg="white",
        ).pack(pady=4)
        sid_entry = tk.Entry(content_frame, font=FONT_MAIN)
        sid_entry.pack(pady=4)

        def delete_action():
            sid = sid_entry.get().strip()
            if not sid:
                return
            if messagebox.askyesno("Confirm", f"Delete record for {sid}?"):
                cursor.execute("DELETE FROM students WHERE student_id=?", (sid,))
                cursor.execute("DELETE FROM attendance WHERE student_id=?", (sid,))
                cursor.execute("DELETE FROM marks WHERE student_id=?", (sid,))
                conn.commit()
                messagebox.showinfo("Deleted", "Student record deleted!")
                show_home()

        tk.Button(
            content_frame,
            text="Delete",
            bg="#ef4444",
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=delete_action,
        ).pack(pady=8)
        tk.Button(
            content_frame,
            text="⬅ Back",
            bg="#4b5563",
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=show_home,
        ).pack(pady=5)

    # 5. Reset Password
    def reset_password_ui():
        clear_frame(content_frame)
        tk.Label(
            content_frame,
            text="Reset Student Password",
            bg=FRAME_BG,
            fg="white",
            font=FONT_TITLE,
        ).pack(pady=10)
        tk.Label(
            content_frame, text="Enter Student ID:", bg=FRAME_BG, fg="white"
        ).pack(pady=4)
        sid_entry = tk.Entry(content_frame, font=FONT_MAIN)
        sid_entry.pack(pady=4)
        tk.Label(
            content_frame, text="New Password:", bg=FRAME_BG, fg="white"
        ).pack(pady=4)
        pass_entry = tk.Entry(content_frame, font=FONT_MAIN, show="*")
        pass_entry.pack(pady=4)

        def reset_action():
            sid = sid_entry.get().strip()
            new_pass = pass_entry.get().strip()
            if not (sid and new_pass):
                return
            cursor.execute(
                "UPDATE students SET password=? WHERE student_id=?", (new_pass, sid)
            )
            conn.commit()
            messagebox.showinfo("Success", "Password reset successfully!")
            show_home()

        tk.Button(
            content_frame,
            text="Reset",
            bg=BTN_COLOR,
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=reset_action,
        ).pack(pady=8)
        tk.Button(
            content_frame,
            text="⬅ Back",
            bg="#4b5563",
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=show_home,
        ).pack(pady=5)

    # 6. Attendance Module (new style)
    def attendance_ui():
        clear_frame(content_frame)
        tk.Label(
            content_frame, text="Attendance", bg=FRAME_BG, fg="white", font=FONT_TITLE
        ).pack(pady=10)

        top = tk.Frame(content_frame, bg=FRAME_BG)
        top.pack(fill="x", pady=5)
        tk.Label(
            top, text="Date (YYYY-MM-DD):", bg=FRAME_BG, fg="white"
        ).pack(side="left", padx=5)
        date_var = tk.StringVar(value=str(date.today()))
        tk.Entry(top, textvariable=date_var, width=12).pack(side="left")

        tree_frame = tk.Frame(content_frame, bg=FRAME_BG)
        tree_frame.pack(fill="both", expand=True, padx=5, pady=5)

        cols = ("ID", "Name", "Status")
        tree = ttk.Treeview(
            tree_frame, columns=cols, show="headings", selectmode="browse"
        )
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=150, anchor="center")
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        tk.Label(
            content_frame,
            text="(Double-click a row to toggle Present/Absent)",
            bg=FRAME_BG,
            fg="#cbd5f5",
            font=("Segoe UI", 9),
        ).pack(pady=2)

        def load_students_for_date():
            tree.delete(*tree.get_children())
            d = date_var.get().strip()
            cursor.execute("SELECT student_id, name FROM students ORDER BY student_id")
            students = cursor.fetchall()
            cursor.execute(
                "SELECT student_id, status FROM attendance WHERE date=?", (d,)
            )
            att_map = {sid: status for sid, status in cursor.fetchall()}
            for sid, name in students:
                status = att_map.get(sid, "Absent")
                tree.insert("", tk.END, values=(sid, name, status))

        def toggle_status(event):
            item = tree.focus()
            if not item:
                return
            vals = list(tree.item(item, "values"))
            status = vals[2]
            vals[2] = "Present" if status == "Absent" else "Absent"
            tree.item(item, values=vals)

        def mark_all_present():
            for item in tree.get_children():
                vals = list(tree.item(item, "values"))
                vals[2] = "Present"
                tree.item(item, values=vals)

        def save_attendance():
            d = date_var.get().strip()
            if not d:
                messagebox.showerror("Error", "Enter date.")
                return
            cursor.execute("DELETE FROM attendance WHERE date=?", (d,))
            for item in tree.get_children():
                sid, name, status = tree.item(item, "values")
                cursor.execute(
                    "INSERT INTO attendance (student_id, date, status) VALUES (?, ?, ?)",
                    (sid, d, status),
                )
            conn.commit()
            messagebox.showinfo("Saved", "Attendance saved successfully!")

        tree.bind("<Double-1>", toggle_status)

        btn_row = tk.Frame(content_frame, bg=FRAME_BG)
        btn_row.pack(pady=5)
        tk.Button(
            btn_row,
            text="Load Students",
            bg=BTN_COLOR,
            fg="white",
            font=("Segoe UI", 9),
            width=12,
            bd=0,
            relief="flat",
            command=load_students_for_date,
        ).pack(side="left", padx=4)
        tk.Button(
            btn_row,
            text="Mark All Present",
            bg="#4b5563",
            fg="white",
            font=("Segoe UI", 9),
            width=15,
            bd=0,
            relief="flat",
            command=mark_all_present,
        ).pack(side="left", padx=4)
        tk.Button(
            btn_row,
            text="Save Attendance",
            bg=BTN_COLOR,
            fg="white",
            font=("Segoe UI", 9),
            width=15,
            bd=0,
            relief="flat",
            command=save_attendance,
        ).pack(side="left", padx=4)

        tk.Button(
            content_frame,
            text="⬅ Back",
            bg="#4b5563",
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=show_home,
        ).pack(pady=5)

        load_students_for_date()

    # 7. Marks / Grades Module
    def marks_ui():
        clear_frame(content_frame)
        tk.Label(
            content_frame,
            text="Marks & Grades",
            bg=FRAME_BG,
            fg="white",
            font=FONT_TITLE,
        ).pack(pady=10)

        top = tk.Frame(content_frame, bg=FRAME_BG)
        top.pack(pady=5)
        tk.Label(top, text="Student ID:", bg=FRAME_BG, fg="white").pack(
            side="left", padx=5
        )
        sid_entry = tk.Entry(top, font=FONT_MAIN, width=15)
        sid_entry.pack(side="left")

        form_frame = tk.Frame(content_frame, bg=FRAME_BG)
        form_frame.pack(pady=10, fill="x")

        mark_rows = []  # each: {"name":entry, "credits":entry, "marks":entry, "is_lab":bool}

        def build_rows_from_db(sid):
            clear_frame(form_frame)
            mark_rows.clear()
            cursor.execute(
                "SELECT subject_name, is_lab, credits, marks FROM marks WHERE student_id=?",
                (sid,),
            )
            rows = cursor.fetchall()
            if not rows:
                return False
            for idx, (sub_name, is_lab, credits, marks_val) in enumerate(
                rows, start=1
            ):
                row = tk.Frame(form_frame, bg=FRAME_BG)
                row.pack(fill="x", pady=2)
                tk.Label(
                    row,
                    text=f"{'Lab' if is_lab else 'Sub'} {idx}:",
                    bg=FRAME_BG,
                    fg="white",
                    width=10,
                    anchor="w",
                ).pack(side="left")
                name_e = tk.Entry(row, font=FONT_MAIN, width=15)
                name_e.insert(0, sub_name)
                name_e.pack(side="left", padx=2)
                tk.Label(row, text="Credits:", bg=FRAME_BG, fg="white").pack(
                    side="left"
                )
                cred_e = tk.Entry(row, font=FONT_MAIN, width=5)
                cred_e.insert(0, str(credits))
                cred_e.pack(side="left", padx=2)
                tk.Label(row, text="Marks:", bg=FRAME_BG, fg="white").pack(
                    side="left"
                )
                marks_e = tk.Entry(row, font=FONT_MAIN, width=5)
                marks_e.insert(0, str(marks_val))
                marks_e.pack(side="left", padx=2)
                mark_rows.append(
                    {
                        "name": name_e,
                        "credits": cred_e,
                        "marks": marks_e,
                        "is_lab": bool(is_lab),
                    }
                )
            return True

        def build_rows_manual():
            clear_frame(form_frame)
            mark_rows.clear()
            n_sub = simpledialog.askinteger(
                "Subjects",
                "How many theory subjects?",
                minvalue=0,
                maxvalue=10,
                parent=root,
            )
            n_lab = simpledialog.askinteger(
                "Labs",
                "How many labs?",
                minvalue=0,
                maxvalue=10,
                parent=root,
            )
            if n_sub is None and n_lab is None:
                return
            idx = 1
            for i in range(n_sub or 0):
                row = tk.Frame(form_frame, bg=FRAME_BG)
                row.pack(fill="x", pady=2)
                tk.Label(
                    row, text=f"Sub {idx}:", bg=FRAME_BG, fg="white", width=10, anchor="w"
                ).pack(side="left")
                name_e = tk.Entry(row, font=FONT_MAIN, width=15)
                name_e.pack(side="left", padx=2)
                tk.Label(row, text="Credits:", bg=FRAME_BG, fg="white").pack(
                    side="left"
                )
                cred_e = tk.Entry(row, font=FONT_MAIN, width=5)
                cred_e.pack(side="left", padx=2)
                tk.Label(row, text="Marks:", bg=FRAME_BG, fg="white").pack(
                    side="left"
                )
                marks_e = tk.Entry(row, font=FONT_MAIN, width=5)
                marks_e.pack(side="left", padx=2)
                mark_rows.append(
                    {
                        "name": name_e,
                        "credits": cred_e,
                        "marks": marks_e,
                        "is_lab": False,
                    }
                )
                idx += 1
            for i in range(n_lab or 0):
                row = tk.Frame(form_frame, bg=FRAME_BG)
                row.pack(fill="x", pady=2)
                tk.Label(
                    row,
                    text=f"Lab {i+1}:",
                    bg=FRAME_BG,
                    fg="white",
                    width=10,
                    anchor="w",
                ).pack(side="left")
                name_e = tk.Entry(row, font=FONT_MAIN, width=15)
                name_e.pack(side="left", padx=2)
                tk.Label(row, text="Credits:", bg=FRAME_BG, fg="white").pack(
                    side="left"
                )
                cred_e = tk.Entry(row, font=FONT_MAIN, width=5)
                cred_e.pack(side="left", padx=2)
                tk.Label(row, text="Marks:", bg=FRAME_BG, fg="white").pack(
                    side="left"
                )
                marks_e = tk.Entry(row, font=FONT_MAIN, width=5)
                marks_e.pack(side="left", padx=2)
                mark_rows.append(
                    {
                        "name": name_e,
                        "credits": cred_e,
                        "marks": marks_e,
                        "is_lab": True,
                    }
                )

        def load_or_create():
            sid = sid_entry.get().strip()
            if not sid:
                messagebox.showerror("Error", "Enter student ID.")
                return
            cursor.execute("SELECT 1 FROM students WHERE student_id=?", (sid,))
            if not cursor.fetchone():
                messagebox.showerror("Error", "Student not found!")
                return
            if not build_rows_from_db(sid):
                build_rows_manual()

        def save_marks():
            sid = sid_entry.get().strip()
            if not sid:
                return
            total_credits = 0
            total_points = 0
            data_rows = []
            for row in mark_rows:
                name = row["name"].get().strip()
                if not name:
                    continue
                try:
                    credits = int(row["credits"].get())
                    marks_val = int(row["marks"].get())
                except Exception:
                    messagebox.showerror(
                        "Error", "Enter valid numbers for credits and marks."
                    )
                    return
                gp = marks_to_grade_point(marks_val)
                total_credits += credits
                total_points += gp * credits
                data_rows.append(
                    (
                        sid,
                        name,
                        1 if row["is_lab"] else 0,
                        credits,
                        marks_val,
                    )
                )
            cursor.execute("DELETE FROM marks WHERE student_id=?", (sid,))
            for r in data_rows:
                cursor.execute(
                    "INSERT INTO marks (student_id, subject_name, is_lab, credits, marks) "
                    "VALUES (?, ?, ?, ?, ?)",
                    r,
                )
            cgpa = (total_points / total_credits) if total_credits else 0
            letter = cgpa_to_letter(cgpa)
            cursor.execute(
                "UPDATE students SET grade=? WHERE student_id=?", (letter, sid)
            )
            conn.commit()
            messagebox.showinfo(
                "Saved", f"Marks saved.\nCGPA: {cgpa:.2f}\nGrade: {letter}"
            )

        tk.Button(
            top,
            text="Load / New",
            bg=BTN_COLOR,
            fg="white",
            font=("Segoe UI", 9),
            width=10,
            bd=0,
            relief="flat",
            command=load_or_create,
        ).pack(side="left", padx=5)
        tk.Button(
            top,
            text="Save",
            bg=BTN_COLOR,
            fg="white",
            font=("Segoe UI", 9),
            width=10,
            bd=0,
            relief="flat",
            command=save_marks,
        ).pack(side="left", padx=5)

        tk.Button(
            content_frame,
            text="⬅ Back",
            bg="#4b5563",
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=show_home,
        ).pack(pady=5)

    # 8. Announcements
    def announcements_ui():
        clear_frame(content_frame)
        tk.Label(
            content_frame,
            text="Send Announcement",
            bg=FRAME_BG,
            fg="white",
            font=FONT_TITLE,
        ).pack(pady=10)
        text = tk.Text(content_frame, height=5, width=60, font=FONT_MAIN)
        text.pack(pady=5)

        def send_msg():
            msg = text.get("1.0", tk.END).strip()
            if not msg:
                return
            cursor.execute("INSERT INTO announcements (message) VALUES (?)", (msg,))
            conn.commit()
            messagebox.showinfo("Success", "Announcement sent!")
            show_home()

        tk.Button(
            content_frame,
            text="Send",
            bg=BTN_COLOR,
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=send_msg,
        ).pack(pady=5)
        tk.Button(
            content_frame,
            text="⬅ Back",
            bg="#4b5563",
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=show_home,
        ).pack(pady=5)

    # 9. Export Data
    def export_ui():
        clear_frame(content_frame)
        tk.Label(
            content_frame,
            text="Export Students to CSV",
            bg=FRAME_BG,
            fg="white",
            font=FONT_TITLE,
        ).pack(pady=10)

        def do_export():
            file = filedialog.asksaveasfilename(
                defaultextension=".csv", filetypes=[("CSV files", "*.csv")]
            )
            if file:
                cursor.execute(
                    "SELECT student_id, name, email, phone, branch, year, grade, password, photo FROM students"
                )
                rows = cursor.fetchall()
                with open(file, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(
                        [
                            "ID",
                            "Name",
                            "Email",
                            "Phone",
                            "Branch",
                            "Year",
                            "Grade",
                            "Password",
                            "Photo",
                        ]
                    )
                    writer.writerows(rows)
                messagebox.showinfo("Exported", "Data exported successfully!")

        tk.Button(
            content_frame,
            text="Export",
            bg=BTN_COLOR,
            fg="white",
            font=FONT_MAIN,
            width=12,
            bd=0,
            relief="flat",
            command=do_export,
        ).pack(pady=8)
        tk.Button(
            content_frame,
            text="⬅ Back",
            bg="#4b5563",
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=show_home,
        ).pack(pady=5)

    # 10. Reports
    def reports_ui():
        clear_frame(content_frame)
        tk.Label(
            content_frame, text="Reports", bg=FRAME_BG, fg="white", font=FONT_TITLE
        ).pack(pady=10)
        tk.Label(
            content_frame,
            text="Students by Branch & Year:",
            bg=FRAME_BG,
            fg="white",
            font=FONT_MAIN,
        ).pack(pady=5)

        report_frame = tk.Frame(content_frame, bg=FRAME_BG)
        report_frame.pack(pady=5)

        cursor.execute(
            "SELECT branch, year, COUNT(*) FROM students GROUP BY branch, year"
        )
        rows = cursor.fetchall()
        if not rows:
            tk.Label(report_frame, text="No data", bg=FRAME_BG, fg="white").pack()
        else:
            for b, y, c in rows:
                tk.Label(
                    report_frame,
                    text=f"{b} - {y} : {c} students",
                    bg=FRAME_BG,
                    fg="white",
                    font=FONT_MAIN,
                ).pack(anchor="w")

        tk.Button(
            content_frame,
            text="⬅ Back",
            bg="#4b5563",
            fg="white",
            font=FONT_MAIN,
            width=10,
            bd=0,
            relief="flat",
            command=show_home,
        ).pack(pady=5)

    # ---- Left menu buttons -----
    styled_button(menu_frame, "➕ Add Student", add_student_ui)
    styled_button(menu_frame, "👁️ View / Search Students", view_students_ui)
    styled_button(menu_frame, "📝 Edit Student", edit_student_ui)
    styled_button(menu_frame, "❌ Delete Student", delete_student_ui)
    styled_button(menu_frame, "🔄 Reset Password", reset_password_ui)
    styled_button(menu_frame, "📅 Attendance", attendance_ui)
    styled_button(menu_frame, "📚 Marks / Grades", marks_ui)
    styled_button(menu_frame, "📢 Announcements", announcements_ui)
    styled_button(menu_frame, "📁 Export Data", export_ui)
    styled_button(menu_frame, "📊 Reports", reports_ui)

    show_home()
    switch_frame(frame)


# ---------------- STUDENT DASHBOARD ----------------
def student_dashboard(student):
    frame = tk.Frame(root, bg=FRAME_BG)
    sid = student[0]
    tk.Label(
        frame,
        text=f"Welcome {student[1]} 👋",
        bg=FRAME_BG,
        fg="white",
        font=FONT_TITLE,
    ).pack(pady=20)

    btn_frame = tk.Frame(frame, bg=FRAME_BG)
    btn_frame.pack(pady=10)

    def view_profile():
        cursor.execute("SELECT * FROM students WHERE student_id=?", (sid,))
        s = cursor.fetchone()
        if not s:
            return
        info = (
            f"ID: {s[0]}\n"
            f"Name: {s[1]}\n"
            f"Email: {s[2]}\n"
            f"Phone: {s[3]}\n"
            f"Branch: {s[4]}\n"
            f"Year: {s[5]}\n"
            f"Grade: {s[6]}"
        )
        win = tk.Toplevel(root)
        win.title("My Profile")
        win.config(bg=FRAME_BG)
        tk.Label(
            win, text=info, bg=FRAME_BG, fg="white", font=FONT_MAIN, justify="left"
        ).pack(padx=10, pady=10)
        if len(s) > 8 and s[8] and Image and ImageTk:
            try:
                img = Image.open(s[8])
                img = img.resize((150, 150))
                img_tk = ImageTk.PhotoImage(img)
                lbl_img = tk.Label(win, image=img_tk, bg=FRAME_BG)
                lbl_img.image = img_tk
                lbl_img.pack(pady=5)
            except Exception:
                pass

    def update_profile():
        email = simpledialog.askstring("Update", "Enter new Email:", parent=root)
        phone = simpledialog.askstring("Update", "Enter new Phone:", parent=root)
        if email is None and phone is None:
            return
        cursor.execute(
            "UPDATE students SET email=?, phone=? WHERE student_id=?",
            (email or student[2], phone or student[3], sid),
        )
        conn.commit()
        messagebox.showinfo("Updated", "Profile updated successfully!")


    def view_announcements():
        cursor.execute("SELECT message FROM announcements ORDER BY id DESC")
        msgs = cursor.fetchall()
        if not msgs:
            messagebox.showinfo("Announcements", "No announcements yet.")
        else:
            messagebox.showinfo("Announcements", "\n\n".join([m[0] for m in msgs]))

    def view_attendance():
        cursor.execute(
            "SELECT date, status FROM attendance WHERE student_id=? ORDER BY date",
            (sid,),
        )
        rows = cursor.fetchall()
        if not rows:
            messagebox.showinfo("Attendance", "No attendance records.")
            return
        total = len(rows)
        present = sum(1 for _, status in rows if status == "Present")
        percent = (present / total) * 100
        lines = [f"{d} : {s}" for d, s in rows[-20:]]  # last 20 days
        msg = (
            f"Total days: {total}\n"
            f"Present: {present}\n"
            f"Attendance: {percent:.2f}%\n\n"
            "Recent:\n" + "\n".join(lines)
        )
        messagebox.showinfo("Attendance", msg)

    def view_marks():
        cursor.execute(
            "SELECT subject_name, is_lab, credits, marks FROM marks WHERE student_id=?",
            (sid,),
        )
        rows = cursor.fetchall()
        if not rows:
            messagebox.showinfo("Marks", "No marks recorded yet.")
            return
        total_credits = 0
        total_points = 0
        lines = []
        for name, is_lab, credits, marks_val in rows:
            gp = marks_to_grade_point(marks_val)
            total_credits += credits
            total_points += gp * credits
            lines.append(
                f"{name} ({'Lab' if is_lab else 'Sub'}) - Credits: {credits} Marks: {marks_val}"
            )
        cgpa = (total_points / total_credits) if total_credits else 0
        letter = cgpa_to_letter(cgpa)
        msg = "\n".join(lines) + f"\n\nCGPA: {cgpa:.2f}\nGrade: {letter}"
        messagebox.showinfo("Marks & Grades", msg)

    def logout():
        main_menu()

    def sbtn(text, cmd):
        return tk.Button(
            btn_frame,
            text=text,
            bg=BTN_COLOR,
            fg="white",
            font=FONT_MAIN,
            width=22,
            height=1,
            bd=0,
            relief="flat",
            activebackground=BTN_HOVER,
            command=cmd,
            cursor="hand2",
        )

    sbtn("👤 View Profile", view_profile).pack(pady=4)
    sbtn("📝 Update Profile", update_profile).pack(pady=4)
    sbtn("📢 View Announcements", view_announcements).pack(pady=4)
    sbtn("📅 View Attendance", view_attendance).pack(pady=4)
    sbtn("📚 View Marks & Grades", view_marks).pack(pady=4)
    sbtn("⬅ Logout", logout).pack(pady=10)

    switch_frame(frame)

# ---------------- RUN APP ----------------
main_menu()
