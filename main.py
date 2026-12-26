
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import date, datetime, timedelta
from tkcalendar import DateEntry
from plyer import notification

# DATABASE

conn = sqlite3.connect("todo.db")
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    due_date TEXT,
    status TEXT DEFAULT 'Pending',
    priority TEXT DEFAULT 'Medium',
    reminder INTEGER DEFAULT 1,
    completed_at TEXT
)
""")

# Upgrade old database without deleting existing tasks

cursor.execute("PRAGMA table_info(tasks)")
columns = [row["name"] for row in cursor.fetchall()]

if "priority" not in columns:
    cursor.execute(
        "ALTER TABLE tasks ADD COLUMN priority TEXT DEFAULT 'Medium'"
    )

if "reminder" not in columns:
    cursor.execute(
        "ALTER TABLE tasks ADD COLUMN reminder INTEGER DEFAULT 1"
    )

if "completed_at" not in columns:
    cursor.execute(
        "ALTER TABLE tasks ADD COLUMN completed_at TEXT"
    )

conn.commit()

# APPLICATION SETTINGS

root = tk.Tk()
root.title("My Daily Planner")
root.geometry("1320x900")
root.minsize(1050, 760)

dark_mode = False
selected_task_id = None
selected_task_status = None
notified_tasks = set()

priority_order = """
CASE priority
    WHEN 'High' THEN 1
    WHEN 'Medium' THEN 2
    WHEN 'Low' THEN 3
    ELSE 4
END
"""

# Pastel colour palette

themes = {
    "light": {
        "bg": "#F4F1FA", "panel": "#FFFFFF", "text": "#29243A",
        "muted": "#817A96", "header": "#E8DFFF", "entry": "#FBFAFF",
        "border": "#E5DDF2", "tree": "#FFFFFF", "row_alt": "#F7F4FC",
        "selected": "#DED0FF", "accent": "#8B6CE0", "accent_dark": "#7052C8",
        "mint": "#DDF5EA", "peach": "#FFEBD9", "pink": "#FBE1EC",
        "blue": "#E2EDFF", "track": "#EAE5F2", "shadow": "#E8E1F0"
    },
    "dark": {
        "bg": "#171625", "panel": "#242238", "text": "#F4F0FF",
        "muted": "#B4ADC9", "header": "#302945", "entry": "#302D45",
        "border": "#403954", "tree": "#242238", "row_alt": "#2A2740",
        "selected": "#51416F", "accent": "#B59AFF", "accent_dark": "#9B7DEB",
        "mint": "#29483F", "peach": "#4A3A31", "pink": "#4B3342",
        "blue": "#303E58", "track": "#39344D", "shadow": "#12111D"
    }
}


def current_theme():
    return themes["dark" if dark_mode else "light"]

# DATABASE HELPERS

def get_task(task_id):
    cursor.execute(
        "SELECT * FROM tasks WHERE id = ?",
        (task_id,)
    )
    return cursor.fetchone()


def resequence_remaining_ids():
    """
    Renumber pending tasks for display purposes.

    Internal SQLite IDs remain unchanged to prevent
    accidentally updating the wrong task.
    """
    pass

#  MAIN WINDOW DESIGN — modern soft-gradient inspired UI

header = tk.Frame(root, bg="#E8DFFF", height=112)
header.pack(fill="x")
header.pack_propagate(False)
header_left = tk.Frame(header, bg="#E8DFFF")
header_left.pack(side="left", padx=34, pady=17)

heading = tk.Label(header_left, text="✦  My Day, My Pace.",
    font=("Segoe UI", 27, "bold"), bg="#E8DFFF", fg="#302744")
heading.pack(anchor="w")
subtitle = tk.Label(header_left, text="A little progress adds up. Make today count ✿",
    font=("Segoe UI", 10), bg="#E8DFFF", fg="#756B8D")
subtitle.pack(anchor="w", pady=(2, 0))

theme_button = tk.Button(header, text="☾  Dark mode", command=lambda: toggle_theme(),
    font=("Segoe UI", 10, "bold"), bg="#FFFFFF", fg="#514568",
    relief="flat", bd=0, cursor="hand2", padx=20, pady=11,
    activebackground="#DCCFFF", activeforeground="#302744")
theme_button.pack(side="right", padx=32, pady=25)

#  DASHBOARD STATISTICS + VISUAL PROGRESS

stats_frame = tk.Frame(root, bg="#F4F1FA")
stats_frame.pack(fill="x", padx=28, pady=(18, 10))

def create_stat_card(parent, title, color):
    card = tk.Frame(parent, bg=color, padx=22, pady=15,
        highlightthickness=1, highlightbackground="#E5DDF2")
    tk.Label(card, text=title, font=("Segoe UI", 9, "bold"),
        bg=color, fg="#81758F").pack(anchor="w")
    number = tk.Label(card, text="0", font=("Segoe UI", 27, "bold"),
        bg=color, fg="#302744")
    number.pack(anchor="w", pady=(3, 0))
    return card, number

total_card, total_number = create_stat_card(stats_frame, "✦  ALL TASKS", "#E9E1FA")
pending_card, pending_number = create_stat_card(stats_frame, "◷  TO DO", "#FFF0DF")
completed_card, completed_number = create_stat_card(stats_frame, "✓  DONE", "#DDF3E8")
for card in (total_card, pending_card, completed_card):
    card.pack(side="left", fill="x", expand=True, padx=7)

# TASK ENTRY FORM

form_frame = tk.LabelFrame(
    root,
    text="  ✦  TASK STUDIO  ·  add / edit  ",
    font=("Segoe UI", 11, "bold"),
    bg="#FFFFFF",
    fg="#756687",
    padx=22,
    pady=17,
    relief="flat",
    highlightthickness=1,
    highlightbackground="#EAE2F2"
)

form_frame.pack(fill="x", padx=25, pady=8)

# Title
tk.Label(
    form_frame,
    text="Task Title",
    font=("Segoe UI", 10, "bold"),
    bg="#FFFFFF",
    fg="#51475F"
).grid(row=0, column=0, sticky="w", pady=6)

title_entry = tk.Entry(
    form_frame,
    font=("Segoe UI", 11),
    width=42,
    relief="flat",
    bd=0,
    bg="#FFFCFF",
    fg="#51475F",
    insertbackground="#51475F",
    highlightthickness=1,
    highlightbackground="#DCCCF2",
    highlightcolor="#A98BCB"
)
title_entry.grid(row=0, column=1, padx=12, pady=6, ipady=11, sticky="ew")

# Description
tk.Label(
    form_frame,
    text="Description",
    font=("Segoe UI", 10, "bold"),
    bg="#FFFFFF",
    fg="#51475F"
).grid(row=1, column=0, sticky="w", pady=6)

description_entry = tk.Entry(
    form_frame,
    font=("Segoe UI", 11),
    width=42,
    relief="flat",
    bd=0,
    bg="#FFFCFF",
    fg="#51475F",
    insertbackground="#51475F",
    highlightthickness=1,
    highlightbackground="#DCCCF2",
    highlightcolor="#A98BCB"
)
description_entry.grid(row=1, column=1, padx=12, pady=6, ipady=11, sticky="ew")

# Due date
tk.Label(
    form_frame,
    text="Due Date",
    font=("Segoe UI", 10, "bold"),
    bg="#FFFFFF",
    fg="#51475F"
).grid(row=0, column=2, sticky="w", padx=15, pady=6)

date_entry = DateEntry(
    form_frame,
    width=27,
    date_pattern="yyyy-mm-dd",
    background="#BDA9D9",
    foreground="white",
    borderwidth=0
)
date_entry.grid(row=0, column=3, padx=10, pady=6)

# Priority
tk.Label(
    form_frame,
    text="Priority",
    font=("Segoe UI", 10, "bold"),
    bg="#FFFFFF",
    fg="#51475F"
).grid(row=1, column=2, sticky="w", padx=15, pady=6)

priority_box = ttk.Combobox(
    form_frame,
    values=["High", "Medium", "Low"],
    state="readonly",
    width=25
)
priority_box.set("Medium")
priority_box.grid(row=1, column=3, padx=10, pady=6)

# Reminder
reminder_var = tk.BooleanVar(value=True)

reminder_check = tk.Checkbutton(
    form_frame,
    text="Enable reminders",
    variable=reminder_var,
    bg="#FFFFFF",
    fg="#51475F",
    activebackground="#FFFFFF",
    font=("Segoe UI", 10)
)
reminder_check.grid(
    row=2,
    column=1,
    sticky="w",
    padx=12,
    pady=6
)

chart_panel = tk.Frame(
    form_frame, bg="#FBF9FF", padx=12, pady=9,
    highlightthickness=1, highlightbackground="#E5DDF2"
)
chart_panel.grid(row=0, column=4, rowspan=4, sticky="nsew", padx=(22, 4), pady=2)
tk.Label(
    chart_panel, text="✦ TASK MIX", font=("Segoe UI", 10, "bold"),
    bg="#FBF9FF", fg="#51475F"
).pack(anchor="w")
pie_canvas = tk.Canvas(
    chart_panel, width=150, height=135, bg="#FBF9FF",
    highlightthickness=0, bd=0
)
pie_canvas.pack(side="left", padx=(0, 8), pady=2)
chart_legend = tk.Frame(chart_panel, bg="#FBF9FF")
chart_legend.pack(side="left", fill="y", expand=True)
legend_items = {}
for key, label, colour in (
    ("completed", "Completed", "#8CCFB0"),
    ("high", "High priority", "#F2A5BD"),
    ("other", "Other remaining", "#A995E8")
):
    line = tk.Frame(chart_legend, bg="#FBF9FF")
    line.pack(anchor="w", pady=5, fill="x")
    tk.Label(line, text="●", font=("Segoe UI", 12, "bold"),
             bg="#FBF9FF", fg=colour).pack(side="left")
    value = tk.Label(line, text=f" {label}: 0", font=("Segoe UI", 9),
                     bg="#FBF9FF", fg="#51475F")
    value.pack(side="left", anchor="w")
    legend_items[key] = value
form_frame.columnconfigure(1, weight=1)
form_frame.columnconfigure(4, weight=0, minsize=330)

# BUTTON STYLING

def _mix_color(a, b, amount):
    a = a.lstrip("#"); b = b.lstrip("#")
    av = tuple(int(a[i:i+2], 16) for i in (0, 2, 4))
    bv = tuple(int(b[i:i+2], 16) for i in (0, 2, 4))
    return "#" + "".join(f"{round(x + (y-x)*amount):02x}" for x, y in zip(av, bv))


def make_button(parent, text, command, color, width=13):
    button = tk.Button(parent, text=text, command=command,
        bg=color, fg="#443B58", activebackground=color,
        activeforeground="#302744", relief="flat", bd=0,
        cursor="hand2", font=("Segoe UI", 9, "bold"),
        width=width, pady=10, padx=8, highlightthickness=1,
        highlightbackground="#E6DDF1")
    button._base_color = color
    button._hover_job = None

    def animate(target, step=0):
        if not button.winfo_exists():
            return
        start_color = button.cget("bg")
        if step >= 5:
            button.configure(bg=target, activebackground=target)
            return
        button.configure(bg=_mix_color(start_color, target, 0.48), activebackground=target)
        button.after(16, lambda: animate(target, step + 1))

    def on_enter(_event):
        animate("#D8C9FA")
        button.configure(highlightbackground="#B49AEF", pady=11)

    def on_leave(_event):
        animate(button._base_color)
        button.configure(highlightbackground="#E6DDF1", pady=10)

    button.bind("<Enter>", on_enter)
    button.bind("<Leave>", on_leave)
    return button


button_frame = tk.Frame(
    form_frame,
    bg="#FFFFFF"
)
button_frame.grid(
    row=3,
    column=0,
    columnspan=4,
    pady=14
)

add_button = make_button(
    button_frame, "＋ Add Task",
    lambda: add_task(), "#D9EFE3"
)

update_button = make_button(
    button_frame, "✎ Update Task",
    lambda: update_task(), "#E9DDF8"
)

complete_button = make_button(
    button_frame, "✓ Mark Completed",
    lambda: complete_task(), "#FFF0D5"
)

pending_button = make_button(
    button_frame, "↶ Mark Pending",
    lambda: mark_pending(), "#DCE9F8"
)

delete_button = make_button(
    button_frame, "✕ Delete Task",
    lambda: delete_task(), "#F8DDE5"
)

clear_button = make_button(
    button_frame, "Clear",
    lambda: clear_fields(), "#ECE8F2"
)

buttons = [
    add_button,
    update_button,
    complete_button,
    pending_button,
    delete_button,
    clear_button
]

for button in buttons:
    button.pack(side="left", padx=5)

update_button.config(state="disabled")
pending_button.config(state="disabled")

# 8. TASK NAVIGATION + SEARCH TOOLBAR

search_frame = tk.Frame(root, bg="#F8F5FC")
search_frame.pack(fill="x", padx=25, pady=(5, 3))

active_section = 0

task_pages = tk.Frame(root, bg="#F8F5FC")
task_pages.pack(fill="both", expand=True, padx=25, pady=(0, 8))
task_pages.rowconfigure(0, weight=1)
task_pages.columnconfigure(0, weight=1)
remaining_tab = tk.Frame(task_pages, bg="#FFFFFF")
completed_tab = tk.Frame(task_pages, bg="#FFFFFF")
for page in (remaining_tab, completed_tab):
    page.grid(row=0, column=0, sticky="nsew")

search_label = tk.Label(
    search_frame, text="⌕  SEARCH", font=("Segoe UI", 9, "bold"),
    bg="#F8F5FC", fg="#51475F"
)
search_entry = tk.Entry(
    search_frame, font=("Segoe UI", 10), width=24, relief="flat",
    bg="#FFFFFF", fg="#51475F", insertbackground="#51475F",
    highlightthickness=1, highlightbackground="#E5DDF2",
    highlightcolor="#A98BCB"
)
search_entry.bind("<KeyRelease>", lambda event: refresh_tables())

remaining_tab_button = tk.Button(
    search_frame, text="◷  TO DO", command=lambda: show_task_section(0),
    font=("Segoe UI", 10, "bold"), relief="flat", bd=0,
    cursor="hand2", padx=20, pady=10
)
completed_tab_button = tk.Button(
    search_frame, text="✦  COMPLETED", command=lambda: show_task_section(1),
    font=("Segoe UI", 10, "bold"), relief="flat", bd=0,
    cursor="hand2", padx=20, pady=10
)

# Left side: section tabs. Right side: compact search field.
remaining_tab_button.pack(side="left", padx=(0, 5))
completed_tab_button.pack(side="left", padx=5)
search_entry.pack(side="right", padx=(8, 0), ipady=7)
search_label.pack(side="right", padx=(12, 4))


def show_task_section(index):
    """Display the selected task list and update the active tab style."""
    global active_section
    active_section = 1 if index == 1 else 0
    (completed_tab if active_section else remaining_tab).tkraise()
    update_section_tab_appearance()


def update_section_tab_appearance():
    """Highlight the active task section using the current pastel theme."""
    theme = current_theme()
    inactive_bg = theme["header"] if dark_mode else "#E9DDF8"
    inactive_fg = theme["muted"] if dark_mode else "#51475F"
    active_bg = theme["selected"] if dark_mode else "#D9EFE3"
    active_fg = theme["text"] if dark_mode else "#285E46"

    for index, button in enumerate((remaining_tab_button, completed_tab_button)):
        selected = index == active_section
        button.configure(
            bg=active_bg if selected else inactive_bg,
            fg=active_fg if selected else inactive_fg,
            activebackground=active_bg if selected else inactive_bg,
            activeforeground=active_fg if selected else inactive_fg,
            font=("Segoe UI", 11 if selected else 9, "bold"),
            padx=24 if selected else 18,
            pady=12 if selected else 9,
            highlightthickness=1,
            highlightbackground=theme["border"] if dark_mode else "#E5DDF2"
        )

# TABLE CREATION

# ttk styling for the task tables.
style = ttk.Style()
style.theme_use("clam")

remaining_columns = (
    "ID", "Title", "Description",
    "Due Date", "Priority", "Status"
)

completed_columns = (
    "ID", "Title", "Description",
    "Completed On", "Priority", "Status"
)

def create_table(parent, table_columns):

    wrapper = tk.Frame(parent, bg="#FFFFFF", padx=12, pady=12)
    wrapper.pack(fill="both", expand=True)
    wrapper.rowconfigure(0, weight=1)
    wrapper.columnconfigure(0, weight=1)

    table = ttk.Treeview(
        wrapper, columns=table_columns, show="headings",
        selectmode="browse", yscrollcommand=lambda *args: y_scroll.set(*args),
        xscrollcommand=lambda *args: x_scroll.set(*args)
    )

    widths = {
        "ID": 65, "Title": 230, "Description": 320,
        "Due Date": 120, "Completed On": 170,
        "Priority": 95, "Status": 110
    }
    for col in table_columns:
        table.heading(col, text=col)
        table.column(
            col, width=widths[col],
            minwidth=55 if col == "ID" else 90,
            anchor="center", stretch=True
        )

    y_scroll = ttk.Scrollbar(wrapper, orient="vertical", command=table.yview)
    x_scroll = ttk.Scrollbar(wrapper, orient="horizontal", command=table.xview)
    table.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

    table.grid(row=0, column=0, sticky="nsew")
    y_scroll.grid(row=0, column=1, sticky="ns")
    x_scroll.grid(row=1, column=0, sticky="ew")

    # Mouse wheel support makes long task lists easier to browse.
    def wheel(event):
        table.yview_scroll(int(-1 * (event.delta / 120)), "units")
        return "break"
    table.bind("<MouseWheel>", wheel)
    table.bind("<Button-4>", lambda event: table.yview_scroll(-1, "units"))
    table.bind("<Button-5>", lambda event: table.yview_scroll(1, "units"))
    return table


remaining_table = create_table(
    remaining_tab, remaining_columns
)

completed_table = create_table(
    completed_tab, completed_columns
)

# Priority row colours
for table in [remaining_table, completed_table]:

    table.tag_configure(
        "High",
        background="#FCE3E8",
        foreground="#A54E67"
    )

    table.tag_configure(
        "Medium",
        background="#FFF1D6",
        foreground="#98752D"
    )

    table.tag_configure(
        "Low",
        background="#DFF2E7",
        foreground="#39765A"
    )

    table.tag_configure(
        "Alternate",
        background="#F8F5FC"
    )

# REFRESH REMAINING TASKS

def refresh_remaining():

    for item in remaining_table.get_children():
        remaining_table.delete(item)

    search = search_entry.get().strip()

    cursor.execute(f"""
        SELECT * FROM tasks
        WHERE status = 'Pending'
        AND (title LIKE ? OR description LIKE ?)
        ORDER BY {priority_order}, due_date ASC, id ASC
    """, (f"%{search}%", f"%{search}%"))

    rows = cursor.fetchall()

    for display_id, row in enumerate(rows, start=1):

        remaining_table.insert(
            "",
            tk.END,
            iid=str(row["id"]),
            values=(
                display_id,
                row["title"],
                row["description"] or "",
                row["due_date"] or "",
                row["priority"],
                "Pending"
            ),
            tags=(
                row["priority"],
                "Alternate" if display_id % 2 == 0 else ""
            )
        )

# REFRESH COMPLETED TASKS

def refresh_completed():

    for item in completed_table.get_children():
        completed_table.delete(item)

    search = search_entry.get().strip()

    cursor.execute("""
        SELECT * FROM tasks
        WHERE status = 'Completed'
        AND (title LIKE ? OR description LIKE ?)
        ORDER BY completed_at DESC, id DESC
    """, (f"%{search}%", f"%{search}%"))

    rows = cursor.fetchall()

    for display_id, row in enumerate(rows, start=1):

        completed_date = row["completed_at"]

        if completed_date:
            try:
                completed_date = datetime.fromisoformat(
                    completed_date
                ).strftime("%Y-%m-%d %I:%M %p")
            except ValueError:
                pass
        else:
            completed_date = "Previously completed"

        completed_table.insert(
            "",
            tk.END,
            iid=str(row["id"]),
            values=(
                display_id,
                row["title"],
                row["description"] or "",
                completed_date,
                row["priority"],
                "Completed"
            ),
            tags=(
                row["priority"],
                "Alternate" if display_id % 2 == 0 else ""
            )
        )

# UPDATE DASHBOARD

def draw_task_pie(completed, high_priority, remaining_other):
    """Draw a live pie chart for completed, high-priority and other remaining tasks."""
    pie_canvas.delete("all")
    values = [max(0, completed), max(0, high_priority), max(0, remaining_other)]
    colours = ["#8CCFB0", "#F2A5BD", "#A995E8"]
    keys = ["completed", "high", "other"]
    labels = ["Completed", "High priority", "Other remaining"]
    for key, label, value in zip(keys, labels, values):
        legend_items[key].configure(text=f" {label}: {value}")

    total = sum(values)
    if total == 0:
        pie_canvas.create_oval(22, 12, 128, 118, fill=current_theme()["track"], outline="")
        pie_canvas.create_text(75, 65, text="No tasks", fill=current_theme()["muted"],
                               font=("Segoe UI", 9, "bold"))
        return

    angle = 90
    for value, colour in zip(values, colours):
        if value == 0:
            continue
        extent = 360 * value / total
        pie_canvas.create_arc(22, 12, 128, 118, start=angle, extent=extent,
                              fill=colour, outline=current_theme()["panel"], width=2, style=tk.PIESLICE)
        angle += extent
    pie_canvas.create_oval(55, 45, 95, 85, fill=current_theme()["panel"], outline=current_theme()["panel"])
    pie_canvas.create_text(75, 65, text=str(total), fill=current_theme()["text"],
                           font=("Segoe UI", 11, "bold"))


def update_statistics():
    cursor.execute("SELECT COUNT(*) FROM tasks")
    total = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM tasks WHERE status = 'Pending'")
    pending = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM tasks WHERE status = 'Completed'")
    completed = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM tasks WHERE status = 'Pending' AND priority = 'High'")
    high_priority = cursor.fetchone()[0]

    total_number.config(text=str(total))
    pending_number.config(text=str(pending))
    completed_number.config(text=str(completed))
    draw_task_pie(completed, high_priority, pending - high_priority)


def refresh_tables():

    refresh_remaining()
    refresh_completed()
    update_statistics()

# CLEAR FORM FIELDS

def clear_fields():

    global selected_task_id, selected_task_status

    selected_task_id = None
    selected_task_status = None

    title_entry.delete(0, tk.END)
    description_entry.delete(0, tk.END)

    date_entry.set_date(date.today())
    priority_box.set("Medium")
    reminder_var.set(True)

    add_button.config(state="normal")
    update_button.config(state="disabled")
    complete_button.config(state="normal")
    pending_button.config(state="disabled")

# ADD TASK

def add_task():

    title = title_entry.get().strip()
    description = description_entry.get().strip()

    due_date = date_entry.get_date().strftime("%Y-%m-%d")

    priority = priority_box.get()
    reminder = 1 if reminder_var.get() else 0

    if not title:
        messagebox.showwarning(
            "Missing Information",
            "Please enter a task title."
        )
        return

    cursor.execute("""
        INSERT INTO tasks
        (title, description, due_date, status, priority, reminder)
        VALUES (?, ?, ?, 'Pending', ?, ?)
    """, (
        title,
        description,
        due_date,
        priority,
        reminder
    ))

    conn.commit()

    clear_fields()
    refresh_tables()

    messagebox.showinfo(
        "Success",
        "Your task has been added successfully!"
    )

# SELECT TASK

def get_active_table():

    return completed_table if active_section == 1 else remaining_table


def select_task(event=None):

    global selected_task_id, selected_task_status

    table = get_active_table()
    selected = table.selection()

    if not selected:
        return

    # Treeview iid stores the stable internal database ID
    selected_task_id = int(selected[0])

    task = get_task(selected_task_id)

    if not task:
        return

    selected_task_status = task["status"]

    title_entry.delete(0, tk.END)
    description_entry.delete(0, tk.END)

    title_entry.insert(0, task["title"])
    description_entry.insert(0, task["description"] or "")

    if task["due_date"]:
        try:
            date_entry.set_date(
                datetime.strptime(
                    task["due_date"], "%Y-%m-%d"
                ).date()
            )
        except ValueError:
            date_entry.set_date(date.today())
    else:
        date_entry.set_date(date.today())

    priority_box.set(task["priority"] or "Medium")
    reminder_var.set(bool(task["reminder"]))

    add_button.config(state="disabled")
    update_button.config(state="normal")

    if task["status"] == "Pending":
        complete_button.config(state="normal")
        pending_button.config(state="disabled")
    else:
        complete_button.config(state="disabled")
        pending_button.config(state="normal")


remaining_table.bind(
    "<<TreeviewSelect>>",
    select_task
)

completed_table.bind(
    "<<TreeviewSelect>>",
    select_task
)

# UPDATE TASK

def update_task():

    global selected_task_id

    if selected_task_id is None:
        messagebox.showwarning(
            "Select Task",
            "Please select a task to update."
        )
        return

    title = title_entry.get().strip()
    description = description_entry.get().strip()

    due_date = date_entry.get_date().strftime("%Y-%m-%d")
    priority = priority_box.get()
    reminder = 1 if reminder_var.get() else 0

    if not title:
        messagebox.showwarning(
            "Missing Information",
            "Task title cannot be empty."
        )
        return

    if priority not in ["High", "Medium", "Low"]:
        return

    # Editing a completed task returns it to Pending
    cursor.execute("""
        UPDATE tasks
        SET title = ?,
            description = ?,
            due_date = ?,
            priority = ?,
            reminder = ?,
            status = 'Pending',
            completed_at = NULL
        WHERE id = ?
    """, (
        title,
        description,
        due_date,
        priority,
        reminder,
        selected_task_id
    ))

    conn.commit()

    notified_tasks.discard(selected_task_id)

    clear_fields()
    refresh_tables()

    show_task_section(0)

    messagebox.showinfo(
        "Task Updated",
        "Task updated and moved to Remaining Tasks."
    )

# COMPLETE TASK

def complete_task():

    global selected_task_id

    if selected_task_id is None:
        messagebox.showwarning(
            "Select Task",
            "Select a remaining task first."
        )
        return

    task = get_task(selected_task_id)

    if not task or task["status"] != "Pending":
        return

    cursor.execute("""
        UPDATE tasks
        SET status = 'Completed',
            completed_at = ?
        WHERE id = ?
    """, (
        datetime.now().isoformat(timespec="seconds"),
        selected_task_id
    ))

    conn.commit()

    notified_tasks.discard(selected_task_id)

    clear_fields()
    refresh_tables()

    show_task_section(1)

    messagebox.showinfo(
        "Well Done!",
        "Task moved to Completed Tasks."
    )

# RESTORE COMPLETED TASK

def mark_pending():

    global selected_task_id

    if selected_task_id is None:
        messagebox.showwarning(
            "Select Task",
            "Select a completed task first."
        )
        return

    task = get_task(selected_task_id)

    if not task or task["status"] != "Completed":
        return

    cursor.execute("""
        UPDATE tasks
        SET status = 'Pending',
            completed_at = NULL
        WHERE id = ?
    """, (selected_task_id,))

    conn.commit()

    notified_tasks.discard(selected_task_id)

    clear_fields()
    refresh_tables()

    show_task_section(0)

    messagebox.showinfo(
        "Task Restored",
        "Task returned to Remaining Tasks according to priority."
    )

# DELETE TASK

def delete_task():

    global selected_task_id

    if selected_task_id is None:
        messagebox.showwarning(
            "Select Task",
            "Please select a task to delete."
        )
        return

    confirm = messagebox.askyesno(
        "Confirm Delete",
        "Are you sure you want to permanently delete this task?"
    )

    if not confirm:
        return

    task_id = selected_task_id

    cursor.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )

    conn.commit()

    notified_tasks.discard(task_id)

    clear_fields()
    refresh_tables()

    messagebox.showinfo(
        "Deleted",
        "Task deleted successfully."
    )

# REMINDERS

def check_reminders():

    today = date.today()

    cursor.execute("""
        SELECT id, title, due_date
        FROM tasks
        WHERE status = 'Pending'
        AND reminder = 1
        AND due_date IS NOT NULL
        AND due_date != ''
    """)

    rows = cursor.fetchall()

    for task in rows:

        task_id = task["id"]

        if task_id in notified_tasks:
            continue

        try:
            deadline = datetime.strptime(
                task["due_date"], "%Y-%m-%d"
            ).date()
        except ValueError:
            continue

        if deadline <= today + timedelta(days=1):

            if deadline < today:
                message = f"Overdue: {task['title']}"
            elif deadline == today:
                message = f"Due today: {task['title']}"
            else:
                message = f"Due tomorrow: {task['title']}"

            try:
                notification.notify(
                    title="My Daily Planner",
                    message=message,
                    app_name="To-Do List",
                    timeout=10
                )

                notified_tasks.add(task_id)

            except Exception as error:
                print("Notification error:", error)

    root.after(60000, check_reminders)

#DARK MODE

def toggle_theme():

    global dark_mode

    dark_mode = not dark_mode
    apply_theme()



def apply_theme():
    theme = current_theme()

    # Main surfaces
    root.configure(bg=theme["bg"])
    header.configure(bg=theme["header"])
    header_left.configure(bg=theme["header"])
    heading.configure(bg=theme["header"], fg=theme["text"])
    subtitle.configure(bg=theme["header"], fg=theme["muted"])
    form_frame.configure(
        bg=theme["panel"], fg=theme["text"],
        highlightbackground=theme["border"]
    )
    button_frame.configure(bg=theme["panel"])
    search_frame.configure(bg=theme["bg"])
    search_label.configure(bg=theme["bg"], fg=theme["text"])
    chart_panel.configure(bg=theme["panel"], highlightbackground=theme["border"])
    pie_canvas.configure(bg=theme["panel"])
    chart_legend.configure(bg=theme["panel"])
    for child in chart_panel.winfo_children():
        if isinstance(child, tk.Label):
            child.configure(bg=theme["panel"], fg=theme["text"])
        elif isinstance(child, tk.Frame):
            child.configure(bg=theme["panel"])
            for label in child.winfo_children():
                if isinstance(label, tk.Label):
                    label.configure(bg=theme["panel"], fg=theme["text"] if label.cget("text").strip().startswith(("Completed", "High", "Remaining")) else label.cget("fg"))

    for entry in (title_entry, description_entry, search_entry):
        entry.configure(
            bg=theme["entry"],
            fg=theme["text"],
            insertbackground=theme["text"],
            highlightbackground=theme["border"],
            highlightcolor=theme["header"]
        )

    for child in form_frame.winfo_children():
        if isinstance(child, DateEntry):
            continue
        if isinstance(child, tk.Label):
            child.configure(bg=theme["panel"], fg=theme["text"])
        elif isinstance(child, tk.Checkbutton):
            child.configure(
                bg=theme["panel"], fg=theme["text"],
                activebackground=theme["panel"],
                activeforeground=theme["text"],
                selectcolor=theme["entry"]
            )
        elif isinstance(child, tk.Frame):
            child.configure(bg=theme["panel"])

    button_colours = {
        add_button: ("#D9EFE3", "#285E46"),
        update_button: ("#E9DDF8", "#51475F"),
        complete_button: ("#FFF0D5", "#80601E"),
        pending_button: ("#DCE9F8", "#365B83"),
        delete_button: ("#F8DDE5", "#91465E"),
        clear_button: ("#ECE8F2", "#51475F")
    }
    for button, (light_bg, light_fg) in button_colours.items():
        if dark_mode:
            button.configure(
                bg=theme["header"], fg=theme["text"],
                activebackground=theme["selected"],
                activeforeground=theme["text"]
            )
        else:
            button.configure(
                bg=light_bg, fg=light_fg,
                activebackground=light_bg,
                activeforeground=light_fg
            )

    theme_button.configure(
        text="☀ Light Mode" if dark_mode else "☾ Dark Mode",
        bg=theme["panel"], fg=theme["text"],
        activebackground=theme["selected"],
        activeforeground=theme["text"]
    )

    stats_frame.configure(bg=theme["bg"])
    for card, number, light_card in (
        (total_card, total_number, "#E9DDF8"),
        (pending_card, pending_number, "#FFF0D5"),
        (completed_card, completed_number, "#D9EFE3")
    ):
        card_bg = theme["panel"] if dark_mode else light_card
        card.configure(bg=card_bg, highlightbackground=theme["border"])
        for label in card.winfo_children():
            if isinstance(label, tk.Label):
                label.configure(
                    bg=card_bg,
                    fg=theme["text"] if dark_mode else "#51475F"
                )

    update_section_tab_appearance()

    style.configure(
        "Treeview",
        background=theme["tree"],
        foreground=theme["text"],
        fieldbackground=theme["tree"],
        rowheight=40,
        font=("Segoe UI", 10)
    )
    style.configure(
        "Treeview.Heading",
        background=theme["header"],
        foreground=theme["text"],
        font=("Segoe UI", 10, "bold")
    )
    style.map(
        "Treeview",
        background=[("selected", theme["selected"])],
        foreground=[("selected", theme["text"])]
    )
    style.configure(
        "TCombobox",
        fieldbackground=theme["entry"],
        background=theme["header"],
        foreground=theme["text"]
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", theme["entry"])],
        foreground=[("readonly", theme["text"])]
    )

    update_section_tab_appearance()
    try:
        update_statistics()
    except (NameError, tk.TclError):
        pass

# CLOSE APPLICATION

def close_application():

    conn.commit()
    conn.close()
    root.destroy()


root.protocol(
    "WM_DELETE_WINDOW",
    close_application
)

# START APPLICATION

apply_theme()
show_task_section(0)
refresh_tables()
check_reminders()

root.mainloop()
