import tkinter as tk
from tkinter import messagebox, filedialog
import mysql.connector
import os

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas as pdf_canvas
    from reportlab.lib.units import cm
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False


# ---------------- DATABASE ----------------
def connect_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        port=3306,
        password="Yashu@123",
        database="career_gps"
    )


def setup_database():
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        port=3306,
        password="Yashu@123"
    )
    cursor = db.cursor(buffered=True)

    cursor.execute("CREATE DATABASE IF NOT EXISTS career_gps")
    cursor.execute("USE career_gps")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS roles (
            role_id INT AUTO_INCREMENT PRIMARY KEY,
            role_name VARCHAR(100) UNIQUE,
            required_skills TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100),
            email VARCHAR(100),
            cgpa DECIMAL(4,2),
            year_of_study INT,
            department VARCHAR(100),
            skills TEXT,
            target_role VARCHAR(100),
            readiness_score INT DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Extra resume/profile columns are added safely even if the old table already exists.
    cursor.execute("SHOW COLUMNS FROM students")
    existing_columns = [col[0] for col in cursor.fetchall()]
    extra_columns = {
        "linkedin": "VARCHAR(200)",
        "github": "VARCHAR(200)",
        "portfolio": "VARCHAR(200)",
        "languages_known": "TEXT",
        "certifications": "TEXT",
        "achievements": "TEXT",
        "projects": "TEXT",
        "experience": "TEXT"
    }
    for col_name, col_type in extra_columns.items():
        if col_name not in existing_columns:
            cursor.execute(f"ALTER TABLE students ADD COLUMN {col_name} {col_type}")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            app_id INT AUTO_INCREMENT PRIMARY KEY,
            email VARCHAR(100),
            company_name VARCHAR(100),
            role_name VARCHAR(100),
            job_description TEXT,
            applied_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status VARCHAR(50) DEFAULT 'Applied'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS roadmap_tasks (
            task_id INT AUTO_INCREMENT PRIMARY KEY,
            email VARCHAR(100),
            target_role VARCHAR(100),
            month_no INT,
            skill_name VARCHAR(100),
            task_text VARCHAR(255),
            is_completed TINYINT DEFAULT 0,
            UNIQUE KEY unique_task (email, target_role, month_no, skill_name, task_text)
        )
    """)

    roles = [
        ("AI Engineer", "Python, SQL, Machine Learning, Deep Learning, Pandas, NumPy, GitHub"),
        ("Web Developer", "HTML, CSS, JavaScript, Bootstrap, Flask, SQL, GitHub"),
        ("Data Analyst", "Python, SQL, Excel, Pandas, Power BI, Statistics, GitHub"),
        ("Frontend Developer", "HTML, CSS, JavaScript, Bootstrap, React, GitHub"),
        ("Backend Developer", "Python, Flask, SQL, API, GitHub"),
        ("UI UX Designer", "Figma, Wireframing, Prototyping, User Research, Canva, Portfolio"),
        ("Cybersecurity Analyst", "Networking, Linux, Python, Ethical Hacking, Cybersecurity Basics"),
        ("Cloud Engineer", "AWS, Linux, Networking, Docker, Kubernetes, Python"),
        ("Mobile App Developer", "Flutter, Dart, Firebase, API, UI Design, GitHub"),
        ("Content Writer", "SEO, Research, Writing, Editing, WordPress, Communication")
    ]

    cursor.executemany(
        "INSERT IGNORE INTO roles(role_name, required_skills) VALUES(%s,%s)",
        roles
    )

    db.commit()
    cursor.close()
    db.close()


setup_database()

# ---------------- SUNSET THEME COLORS ----------------
SIDEBAR = "#321B2F"        # deep plum
SIDEBAR_HOVER = "#512B46"  # warm hover plum
BG = "#FFF3E8"             # soft sunset cream
CARD = "#FFFFFF"
TEXT = "#321B2F"
MUTED = "#8A6F75"
BLUE = "#FF7E5F"           # primary sunset orange
LIGHT_BLUE = "#FFE1D6"
PURPLE = "#8B5CF6"
PINK = "#E85D75"
GREEN = "#16A34A"
LIGHT_GREEN = "#DCFCE7"
ORANGE = "#F97316"
RED = "#DC2626"
YELLOW = "#FBBF24"
CYAN = "#F59E0B"
BORDER = "#F4C9B8"
WHITE = "#FFFFFF"
FONT = "Consolas"

student_data = {}
missing_skills = []
readiness_score = 0
active_menu = None
menu_buttons = []

# ---------------- APP ----------------
app = tk.Tk()
app.title("AI Career GPS")
app.geometry("1280x780")
app.minsize(1100, 680)
app.configure(bg=BG)

# ---------------- LAYOUT ----------------
sidebar = tk.Frame(app, bg=SIDEBAR, width=245)
sidebar.pack(side="left", fill="y")
sidebar.pack_propagate(False)

main = tk.Frame(app, bg=BG)
main.pack(side="right", fill="both", expand=True)

# ---------------- COMMON UI ----------------
def clear_main():
    for widget in main.winfo_children():
        widget.destroy()


def label(parent, text, size=14, color=TEXT, bg=BG, bold=False):
    return tk.Label(
        parent,
        text=text,
        font=(FONT, size, "bold" if bold else "normal"),
        fg=color,
        bg=bg,
        justify="left"
    )


def button(parent, text, command, bg=BLUE, fg=WHITE, width=18):
    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=bg,
        activeforeground=fg,
        bd=0,
        relief="flat",
        font=(FONT, 11, "bold"),
        width=width,
        height=2,
        cursor="hand2"
    )


def card_frame(parent, padx=24, pady=20):
    return tk.Frame(parent, bg=CARD, padx=padx, pady=pady, highlightbackground=BORDER, highlightthickness=1)


def stat_card(parent, title, value, color, subtitle=""):
    card = card_frame(parent, 20, 16)
    card.pack(side="left", padx=10, pady=10, fill="both", expand=True)
    label(card, title, 11, MUTED, CARD, True).pack(anchor="w")
    label(card, value, 24, color, CARD, True).pack(anchor="w", pady=(6, 0))
    if subtitle:
        label(card, subtitle, 10, MUTED, CARD).pack(anchor="w", pady=(4, 0))


def page_title(title_text, subtitle_text=""):
    label(main, title_text, 28, TEXT, BG, True).pack(anchor="w", padx=32, pady=(28, 3))
    if subtitle_text:
        label(main, subtitle_text, 13, MUTED, BG).pack(anchor="w", padx=34, pady=(0, 12))


def create_scroll_frame(parent):
    container = tk.Frame(parent, bg=BG)
    container.pack(fill="both", expand=True, padx=22, pady=8)

    canvas = tk.Canvas(container, bg=BG, highlightthickness=0)
    scrollbar = tk.Scrollbar(container, orient="vertical", command=canvas.yview)
    scroll_frame = tk.Frame(canvas, bg=BG)

    scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    return scroll_frame


def input_field(parent, text):
    label(parent, text, 12, TEXT, CARD, True).pack(anchor="w", padx=25, pady=(12, 5))
    entry = tk.Entry(parent, font=(FONT, 12), width=58, bd=0, relief="flat", highlightbackground=BORDER, highlightthickness=1)
    entry.pack(anchor="w", padx=25, ipady=9)
    return entry


def draw_progress(canvas, percent, color=BLUE, width=520, height=14):
    canvas.delete("all")
    canvas.create_rectangle(0, 0, width, height, fill="#E5E7EB", outline="#E5E7EB")
    fill_width = int(width * percent / 100)
    if fill_width > 0:
        canvas.create_rectangle(0, 0, fill_width, height, fill=color, outline=color)


def normalize_skill(skill):
    return skill.strip().lower()


def get_skill_list(skills_text):
    return [s.strip() for s in (skills_text or "").split(",") if s.strip()]


def count_lines(text):
    return len([line for line in (text or "").splitlines() if line.strip()])


def safe_value(value):
    return value if value is not None else ""


def calculate_profile_strength(data):
    important_fields = [
        "name", "email", "cgpa", "year", "dept", "skills", "target_role",
        "linkedin", "github", "portfolio", "languages_known",
        "certifications", "achievements", "projects", "experience"
    ]
    filled = sum(1 for field in important_fields if str(data.get(field, "")).strip())
    return int((filled / len(important_fields)) * 100)


def get_strength_color(percent):
    if percent >= 75:
        return GREEN
    if percent >= 45:
        return ORANGE
    return RED


def load_latest_profile():
    global student_data
    try:
        db = connect_db()
        cursor = db.cursor(buffered=True)
        cursor.execute("""
            SELECT name, email, cgpa, year_of_study, department, skills, target_role, readiness_score,
                   linkedin, github, portfolio, languages_known, certifications, achievements, projects, experience
            FROM students
            ORDER BY student_id DESC
            LIMIT 1
        """)
        row = cursor.fetchone()
        cursor.close()
        db.close()

        if row:
            student_data = {
                "name": safe_value(row[0]),
                "email": safe_value(row[1]),
                "cgpa": str(row[2]) if row[2] is not None else "",
                "year": str(row[3]) if row[3] is not None else "",
                "dept": safe_value(row[4]),
                "skills": safe_value(row[5]),
                "target_role": safe_value(row[6]),
                "readiness_score": int(row[7] or 0),
                "linkedin": safe_value(row[8]),
                "github": safe_value(row[9]),
                "portfolio": safe_value(row[10]),
                "languages_known": safe_value(row[11]),
                "certifications": safe_value(row[12]),
                "achievements": safe_value(row[13]),
                "projects": safe_value(row[14]),
                "experience": safe_value(row[15])
            }
            return True
    except Exception as e:
        messagebox.showerror("Database Error", str(e))
    return False

def update_student_skills(new_skills):
    global student_data
    if not student_data:
        return
    try:
        db = connect_db()
        cursor = db.cursor(buffered=True)
        cursor.execute("""
            UPDATE students
            SET skills=%s
            WHERE email=%s
            ORDER BY student_id DESC
            LIMIT 1
        """, (new_skills, student_data["email"]))
        db.commit()
        cursor.close()
        db.close()
        student_data["skills"] = new_skills
    except Exception as e:
        messagebox.showerror("Database Error", str(e))


def add_skill_to_profile(skill):
    current = get_skill_list(student_data.get("skills", ""))
    current_lower = [normalize_skill(s) for s in current]
    if normalize_skill(skill) not in current_lower:
        current.append(skill)
        update_student_skills(", ".join(current))
        return True
    return False

# ---------------- DASHBOARD ----------------
def show_dashboard():
    clear_main()
    load_latest_profile()
    page_title("Welcome to your Career Dashboard ✨", "Your profile, skills, roadmap, resume details and applications in one clean place.")

    skills_count = len(get_skill_list(student_data.get("skills", ""))) if student_data else 0
    cert_count = count_lines(student_data.get("certifications", "")) if student_data else 0
    achieve_count = count_lines(student_data.get("achievements", "")) if student_data else 0
    project_count = count_lines(student_data.get("projects", "")) if student_data else 0
    profile_strength = calculate_profile_strength(student_data) if student_data else 0

    cards = tk.Frame(main, bg=BG)
    cards.pack(fill="x", padx=22, pady=10)
    stat_card(cards, "Profile Strength", f"{profile_strength}%", get_strength_color(profile_strength), "Resume readiness")
    stat_card(cards, "Skills Added", str(skills_count), PURPLE, "Profile skills")
    stat_card(cards, "Projects", str(project_count), BLUE, "Resume projects")
    stat_card(cards, "Target Role", student_data.get("target_role", "Not Set"), GREEN, "Career goal")

    cards2 = tk.Frame(main, bg=BG)
    cards2.pack(fill="x", padx=22, pady=(0, 10))
    stat_card(cards2, "Certifications", str(cert_count), ORANGE, "Resume value")
    stat_card(cards2, "Achievements", str(achieve_count), PINK, "Awards / wins")
    stat_card(cards2, "Readiness Score", f"{student_data.get('readiness_score', readiness_score)}%", BLUE, "Based on target role")
    stat_card(cards2, "Missing Skills", str(len(missing_skills)), RED, "After analysis")

    box = card_frame(main, 28, 24)
    box.pack(fill="x", padx=32, pady=20)
    label(box, "How to use this app?", 20, TEXT, CARD, True).pack(anchor="w")
    text = """1. Fill Profile with resume details like GitHub, LinkedIn, certifications, achievements and projects.
2. Run Skill Analysis to find missing skills.
3. Open Roadmap, tick completed tasks and watch your progress grow.
4. Completed roadmap skills will be added automatically to your profile.
5. Apply to role-based internships. Once applied, the button becomes disabled."""
    label(box, text, 13, "#334155", CARD).pack(anchor="w", pady=(10, 0))


# ---------------- PROFILE ----------------
def show_profile():
    clear_main()
    page_title("Student Profile 👩‍🎓", "Add all resume details here so applications become easier.")

    page = create_scroll_frame(main)
    form = card_frame(page, 5, 20)
    form.pack(anchor="w", padx=10, pady=10, fill="x")

    strength_card = tk.Frame(form, bg=CARD)
    strength_card.pack(fill="x", padx=25, pady=(0, 15))
    strength_text = label(strength_card, "Profile Strength: 0%", 14, BLUE, CARD, True)
    strength_text.pack(anchor="w")
    strength_canvas = tk.Canvas(strength_card, width=780, height=16, bg=CARD, highlightthickness=0)
    strength_canvas.pack(anchor="w", pady=(8, 2))

    top = tk.Frame(form, bg=CARD)
    top.pack(anchor="w", padx=25, pady=(0, 10))
    load_email = tk.Entry(top, font=(FONT, 12), width=38, bd=0, highlightbackground=BORDER, highlightthickness=1)
    load_email.pack(side="left", ipady=9, padx=(0, 10))
    load_email.insert(0, "Enter email to load profile")

    label(form, "Basic Details", 17, BLUE, CARD, True).pack(anchor="w", padx=25, pady=(12, 5))
    name_entry = input_field(form, "Name")
    email_entry = input_field(form, "Email")
    cgpa_entry = input_field(form, "CGPA")
    year_entry = input_field(form, "Year of Study")
    dept_entry = input_field(form, "Department")
    skills_entry = input_field(form, "Your Skills  (Example: Python, SQL, GitHub)")

    label(form, "Target Role", 12, TEXT, CARD, True).pack(anchor="w", padx=25, pady=(12, 5))
    role_var = tk.StringVar(value="AI Engineer")
    roles = [
        "AI Engineer", "Web Developer", "Data Analyst", "Frontend Developer", "Backend Developer",
        "UI UX Designer", "Cybersecurity Analyst", "Cloud Engineer", "Mobile App Developer", "Content Writer"
    ]
    role_menu = tk.OptionMenu(form, role_var, *roles)
    role_menu.config(width=50, font=(FONT, 11), bg=WHITE, fg=TEXT, bd=0, highlightbackground=BORDER, highlightthickness=1)
    role_menu.pack(anchor="w", padx=25, ipady=3)

    label(form, "Resume Links", 17, BLUE, CARD, True).pack(anchor="w", padx=25, pady=(25, 5))
    linkedin_entry = input_field(form, "LinkedIn URL")
    github_entry = input_field(form, "GitHub URL")
    portfolio_entry = input_field(form, "Portfolio / Website URL")
    languages_entry = input_field(form, "Languages Known  (Example: English, Tamil, Hindi)")

    label(form, "Certifications", 12, TEXT, CARD, True).pack(anchor="w", padx=25, pady=(18, 5))
    certifications_box = tk.Text(form, width=78, height=5, font=(FONT, 12), bd=0, highlightbackground=BORDER, highlightthickness=1)
    certifications_box.pack(anchor="w", padx=25)

    label(form, "Achievements", 12, TEXT, CARD, True).pack(anchor="w", padx=25, pady=(18, 5))
    achievements_box = tk.Text(form, width=78, height=5, font=(FONT, 12), bd=0, highlightbackground=BORDER, highlightthickness=1)
    achievements_box.pack(anchor="w", padx=25)

    label(form, "Projects", 12, TEXT, CARD, True).pack(anchor="w", padx=25, pady=(18, 5))
    projects_box = tk.Text(form, width=78, height=6, font=(FONT, 12), bd=0, highlightbackground=BORDER, highlightthickness=1)
    projects_box.pack(anchor="w", padx=25)

    label(form, "Internship / Work Experience", 12, TEXT, CARD, True).pack(anchor="w", padx=25, pady=(18, 5))
    experience_box = tk.Text(form, width=78, height=6, font=(FONT, 12), bd=0, highlightbackground=BORDER, highlightthickness=1)
    experience_box.pack(anchor="w", padx=25)

    all_entries = [name_entry, email_entry, cgpa_entry, year_entry, dept_entry, skills_entry, linkedin_entry, github_entry, portfolio_entry, languages_entry]

    def get_form_data():
        return {
            "name": name_entry.get().strip(),
            "email": email_entry.get().strip(),
            "cgpa": cgpa_entry.get().strip(),
            "year": year_entry.get().strip(),
            "dept": dept_entry.get().strip(),
            "skills": skills_entry.get().strip(),
            "target_role": role_var.get(),
            "linkedin": linkedin_entry.get().strip(),
            "github": github_entry.get().strip(),
            "portfolio": portfolio_entry.get().strip(),
            "languages_known": languages_entry.get().strip(),
            "certifications": certifications_box.get("1.0", "end").strip(),
            "achievements": achievements_box.get("1.0", "end").strip(),
            "projects": projects_box.get("1.0", "end").strip(),
            "experience": experience_box.get("1.0", "end").strip()
        }

    def update_strength_preview(event=None):
        percent = calculate_profile_strength(get_form_data())
        strength_text.config(text=f"Profile Strength: {percent}%", fg=get_strength_color(percent))
        draw_progress(strength_canvas, percent, get_strength_color(percent), 780, 16)

    for e in all_entries:
        e.bind("<KeyRelease>", update_strength_preview)
    for box in [certifications_box, achievements_box, projects_box, experience_box]:
        box.bind("<KeyRelease>", update_strength_preview)

    def clear_entries():
        global student_data
        student_data = {}
        for e in all_entries + [load_email]:
            e.delete(0, "end")
        for box in [certifications_box, achievements_box, projects_box, experience_box]:
            box.delete("1.0", "end")
        role_var.set("AI Engineer")
        update_strength_preview()

    def fill_form(data):
        clear_entries()
        name_entry.insert(0, data.get("name", ""))
        email_entry.insert(0, data.get("email", ""))
        cgpa_entry.insert(0, data.get("cgpa", ""))
        year_entry.insert(0, data.get("year", ""))
        dept_entry.insert(0, data.get("dept", ""))
        skills_entry.insert(0, data.get("skills", ""))
        role_var.set(data.get("target_role", "AI Engineer"))
        linkedin_entry.insert(0, data.get("linkedin", ""))
        github_entry.insert(0, data.get("github", ""))
        portfolio_entry.insert(0, data.get("portfolio", ""))
        languages_entry.insert(0, data.get("languages_known", ""))
        certifications_box.insert("1.0", data.get("certifications", ""))
        achievements_box.insert("1.0", data.get("achievements", ""))
        projects_box.insert("1.0", data.get("projects", ""))
        experience_box.insert("1.0", data.get("experience", ""))
        update_strength_preview()

    def load_profile_by_email():
        global student_data
        email_value = load_email.get().strip()
        if email_value == "" or email_value == "Enter email to load profile":
            messagebox.showerror("Error", "Enter email to load profile")
            return
        try:
            db = connect_db()
            cursor = db.cursor(buffered=True)
            cursor.execute("""
                SELECT name, email, cgpa, year_of_study, department, skills, target_role, readiness_score,
                       linkedin, github, portfolio, languages_known, certifications, achievements, projects, experience
                FROM students
                WHERE email=%s
                ORDER BY student_id DESC
                LIMIT 1
            """, (email_value,))
            row = cursor.fetchone()
            cursor.close()
            db.close()
            if not row:
                messagebox.showerror("Not Found", "No profile found with this email")
                return
            student_data = {
                "name": safe_value(row[0]), "email": safe_value(row[1]), "cgpa": str(row[2]) if row[2] is not None else "",
                "year": str(row[3]) if row[3] is not None else "", "dept": safe_value(row[4]),
                "skills": safe_value(row[5]), "target_role": safe_value(row[6]), "readiness_score": int(row[7] or 0),
                "linkedin": safe_value(row[8]), "github": safe_value(row[9]), "portfolio": safe_value(row[10]),
                "languages_known": safe_value(row[11]), "certifications": safe_value(row[12]),
                "achievements": safe_value(row[13]), "projects": safe_value(row[14]), "experience": safe_value(row[15])
            }
            fill_form(student_data)
            messagebox.showinfo("Loaded", "Profile loaded successfully!")
        except Exception as e:
            messagebox.showerror("Database Error", str(e))

    def save_profile():
        global student_data
        data = get_form_data()
        if not data["name"] or not data["email"] or not data["cgpa"] or not data["year"] or not data["dept"] or not data["skills"]:
            messagebox.showerror("Error", "Please fill all basic details")
            return
        try:
            db = connect_db()
            cursor = db.cursor(buffered=True)
            cursor.execute("""
                INSERT INTO students
                (name, email, cgpa, year_of_study, department, skills, target_role, readiness_score,
                 linkedin, github, portfolio, languages_known, certifications, achievements, projects, experience)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                data["name"], data["email"], data["cgpa"], data["year"], data["dept"], data["skills"], data["target_role"], 0,
                data["linkedin"], data["github"], data["portfolio"], data["languages_known"],
                data["certifications"], data["achievements"], data["projects"], data["experience"]
            ))
            db.commit()
            cursor.close()
            db.close()
            student_data = data
            student_data["readiness_score"] = 0
            messagebox.showinfo("Success", "Profile saved successfully! Internships will now update based on your selected role.")
            show_analysis()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))

    button(top, "Load", load_profile_by_email, PURPLE, WHITE, 10).pack(side="left", padx=5)
    button(top, "New Profile", clear_entries, MUTED, WHITE, 13).pack(side="left", padx=5)
    button(form, "Save Profile & Analyze 🚀", save_profile, BLUE, WHITE, 30).pack(anchor="w", padx=25, pady=25)
    update_strength_preview()


# ---------------- ANALYSIS ----------------
def show_analysis():
    clear_main()
    global missing_skills, readiness_score
    page_title("Skill Gap Analysis 🧠", "See what you already know and what you still need to learn.")

    if not student_data:
        if not load_latest_profile():
            label(main, "Please create your profile first.", 16, PINK, BG, True).pack(padx=30, pady=20)
            return

    try:
        db = connect_db()
        cursor = db.cursor(buffered=True)
        cursor.execute("SELECT required_skills FROM roles WHERE role_name=%s", (student_data["target_role"],))
        data = cursor.fetchone()
        cursor.close()
        db.close()
        if not data:
            messagebox.showerror("Error", "Target role not found.")
            return
    except Exception as e:
        messagebox.showerror("Database Error", str(e))
        return

    required = [s.strip() for s in data[0].split(",")]
    user_skills = [normalize_skill(s) for s in get_skill_list(student_data["skills"])]
    matched = [skill for skill in required if normalize_skill(skill) in user_skills]
    missing_skills = [skill for skill in required if normalize_skill(skill) not in user_skills]
    readiness_score = int((len(matched) / len(required)) * 100)

    cards = tk.Frame(main, bg=BG)
    cards.pack(fill="x", padx=22)
    stat_card(cards, "Readiness", f"{readiness_score}%", BLUE)
    stat_card(cards, "Matched Skills", str(len(matched)), GREEN)
    stat_card(cards, "Missing Skills", str(len(missing_skills)), PINK)

    try:
        db = connect_db()
        cursor = db.cursor(buffered=True)
        cursor.execute("UPDATE students SET readiness_score=%s WHERE email=%s ORDER BY student_id DESC LIMIT 1", (readiness_score, student_data["email"]))
        db.commit()
        cursor.close()
        db.close()
    except Exception:
        pass

    page = create_scroll_frame(main)
    box = card_frame(page, 28, 24)
    box.pack(fill="x", padx=10, pady=10)
    label(box, f"Target Role: {student_data['target_role']}", 20, TEXT, CARD, True).pack(anchor="w", pady=(0, 18))

    for skill in required:
        row = tk.Frame(box, bg=CARD)
        row.pack(fill="x", pady=9)
        has_skill = normalize_skill(skill) in user_skills
        color = GREEN if has_skill else PINK
        percent = 100 if has_skill else 0
        status = "Completed" if has_skill else "Missing"

        skill_lbl = label(row, skill, 12, TEXT, CARD, True)
        skill_lbl.pack(side="left", padx=(0, 18))
        skill_lbl.config(width=18, anchor="w")

        canvas = tk.Canvas(row, width=520, height=14, bg=CARD, highlightthickness=0)
        canvas.pack(side="left", padx=8)
        draw_progress(canvas, percent, color, 520, 14)

        status_lbl = label(row, status, 12, color, CARD, True)
        status_lbl.pack(side="left", padx=14)
        status_lbl.config(width=12, anchor="w")

# ---------------- ROADMAP ----------------
def show_roadmap():
    clear_main()
    page_title("Personalized Roadmap 🗺", "Tick each task. When a skill roadmap is fully completed, that skill is added to your profile automatically.")

    global missing_skills
    if not student_data:
        if not load_latest_profile():
            label(main, "Please create your profile first.", 16, PINK, BG, True).pack(padx=30, pady=20)
            return

    if not missing_skills:
        show_analysis()
        return

    roadmap_skills = missing_skills[:3]
    while len(roadmap_skills) < 3:
        roadmap_skills.append("Mini Project + Resume")

    all_task_keys = []
    progress_canvas = None
    progress_text = None
    checklist_vars = {}

    top = card_frame(main, 24, 18)
    top.pack(fill="x", padx=32, pady=(4, 12))

    label(top, "Roadmap Progress", 15, TEXT, CARD, True).pack(anchor="w")
    progress_row = tk.Frame(top, bg=CARD)
    progress_row.pack(fill="x", pady=(12, 4))
    progress_canvas = tk.Canvas(progress_row, width=760, height=18, bg=CARD, highlightthickness=0)
    progress_canvas.pack(side="left")
    progress_text = label(progress_row, "0% completed", 13, BLUE, CARD, True)
    progress_text.pack(side="left", padx=18)

    page = create_scroll_frame(main)
    container = tk.Frame(page, bg=BG)
    container.pack(fill="both", expand=True)
    container.grid_columnconfigure(0, weight=1)
    container.grid_columnconfigure(1, weight=1)
    container.grid_columnconfigure(2, weight=1)

    def task_list_for_skill(skill):
        return [
            f"Learn {skill} basics",
            f"Practice 5 {skill} examples",
            f"Build one {skill} mini project",
            "Add project to GitHub",
            "Update resume with this skill"
        ]

    def ensure_tasks_in_db():
        try:
            db = connect_db()
            cursor = db.cursor(buffered=True)
            for month_no, skill in enumerate(roadmap_skills, start=1):
                for task_text in task_list_for_skill(skill):
                    cursor.execute("""
                        INSERT IGNORE INTO roadmap_tasks
                        (email, target_role, month_no, skill_name, task_text, is_completed)
                        VALUES (%s,%s,%s,%s,%s,%s)
                    """, (student_data["email"], student_data["target_role"], month_no, skill, task_text, 0))
            db.commit()
            cursor.close()
            db.close()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))

    def load_task_states():
        states = {}
        try:
            db = connect_db()
            cursor = db.cursor(buffered=True)
            cursor.execute("""
                SELECT month_no, skill_name, task_text, is_completed
                FROM roadmap_tasks
                WHERE email=%s AND target_role=%s
            """, (student_data["email"], student_data["target_role"]))
            for month_no, skill, task_text, done in cursor.fetchall():
                states[(month_no, skill, task_text)] = bool(done)
            cursor.close()
            db.close()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        return states

    def save_task_state(month_no, skill, task_text, value):
        try:
            db = connect_db()
            cursor = db.cursor(buffered=True)
            cursor.execute("""
                UPDATE roadmap_tasks
                SET is_completed=%s
                WHERE email=%s AND target_role=%s AND month_no=%s AND skill_name=%s AND task_text=%s
            """, (1 if value else 0, student_data["email"], student_data["target_role"], month_no, skill, task_text))
            db.commit()
            cursor.close()
            db.close()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))

    def update_completion_ui():
        total = len(all_task_keys)
        completed = sum(1 for key in all_task_keys if checklist_vars[key].get())
        percent = int((completed / total) * 100) if total else 0
        draw_progress(progress_canvas, percent, GREEN if percent == 100 else BLUE, 760, 18)
        progress_text.config(text=f"{percent}% completed  •  {completed}/{total} tasks")

    def check_skill_completed(month_no, skill):
        skill_keys = [key for key in all_task_keys if key[0] == month_no and key[1] == skill]
        if skill_keys and all(checklist_vars[key].get() for key in skill_keys):
            if skill != "Mini Project + Resume":
                added = add_skill_to_profile(skill)
                if added:
                    messagebox.showinfo("Skill Added 🎉", f"{skill} is fully completed and added to your Skills!")

    def on_check(month_no, skill, task_text):
        key = (month_no, skill, task_text)
        save_task_state(month_no, skill, task_text, checklist_vars[key].get())
        check_skill_completed(month_no, skill)
        update_completion_ui()

    ensure_tasks_in_db()
    states = load_task_states()

    for index, skill in enumerate(roadmap_skills):
        month_no = index + 1
        card = card_frame(container, 24, 22)
        card.grid(row=0, column=index, padx=10, pady=10, sticky="nsew")

        label(card, f"Month {month_no}", 22, BLUE, CARD, True).pack(anchor="w")
        label(card, f"Focus: {skill}", 11, MUTED, CARD, True).pack(anchor="w", pady=(2, 16))

        for task_text in task_list_for_skill(skill):
            key = (month_no, skill, task_text)
            all_task_keys.append(key)
            checklist_vars[key] = tk.BooleanVar(value=states.get(key, False))

            row = tk.Frame(card, bg=CARD)
            row.pack(fill="x", pady=8)
            cb = tk.Checkbutton(
                row,
                text=task_text,
                variable=checklist_vars[key],
                command=lambda m=month_no, s=skill, t=task_text: on_check(m, s, t),
                bg=CARD,
                fg=TEXT,
                activebackground=CARD,
                activeforeground=TEXT,
                selectcolor=WHITE,
                font=(FONT, 11),
                anchor="w",
                justify="left",
                wraplength=260,
                cursor="hand2"
            )
            cb.pack(anchor="w")

    update_completion_ui()

# ---------------- JOBS ----------------
def show_internships():
    clear_main()

    # Always reload latest profile so jobs change immediately after profile update
    if not load_latest_profile():
        page_title("Job Applications 💼", "Create your profile first to get role-based internships.")
        label(main, "Please create profile first.", 16, PINK, BG, True).pack(padx=30, pady=20)
        return

    target = student_data.get("target_role", "AI Engineer")
    page_title("Role Based Internships 💼", f"Showing jobs for your selected domain: {target}")

    jobs_by_role = {
        "AI Engineer": [
            ("NeuroNest AI", "AI Engineer Intern", ["Python", "SQL", "Machine Learning"], "12000", "Chennai", "Build and test ML models, clean datasets, prepare notebooks, and support AI prototype development."),
            ("VisionCraft Labs", "Computer Vision Intern", ["Python", "OpenCV", "Machine Learning"], "10000", "Remote", "Work on image processing, object detection basics, dataset labeling, and model evaluation."),
            ("PromptWorks", "GenAI Project Intern", ["Python", "GitHub", "API"], "15000", "Bangalore", "Create small AI tools, connect APIs, write prompts, and document project outputs clearly."),
        ],
        "Web Developer": [
            ("CodeCraft", "Web Developer Intern", ["HTML", "CSS", "JavaScript", "Flask"], "10000", "Chennai", "Create responsive pages, connect Flask routes, manage forms, and work with SQL database features."),
            ("StackSprint", "Full Stack Intern", ["HTML", "CSS", "JavaScript", "SQL"], "12000", "Remote", "Build frontend screens, backend routes, CRUD pages, and simple dashboards."),
            ("LaunchWeb", "Junior Web Intern", ["Bootstrap", "JavaScript", "GitHub"], "8000", "Coimbatore", "Improve UI components, fix website bugs, and push clean code to GitHub."),
        ],
        "Data Analyst": [
            ("DataSpark", "Data Analyst Intern", ["Python", "SQL", "Excel"], "12000", "Bangalore", "Analyze datasets, create SQL reports, clean Excel sheets, and present business insights."),
            ("MetricMinds", "BI Analyst Intern", ["Power BI", "Excel", "Statistics"], "10000", "Remote", "Create dashboards, charts, KPI reports, and weekly insight summaries."),
            ("InsightLoop", "Python Data Intern", ["Python", "Pandas", "NumPy"], "11000", "Chennai", "Clean CSV files, perform analysis with Pandas, and generate simple data visualizations."),
        ],
        "Frontend Developer": [
            ("PixelWorks", "Frontend Developer Intern", ["HTML", "CSS", "JavaScript"], "9000", "Remote", "Build clean responsive pages, improve layouts, and add interactive JavaScript components."),
            ("Reactify", "React UI Intern", ["React", "JavaScript", "GitHub"], "14000", "Chennai", "Create reusable React components, fix UI bugs, and maintain GitHub workflow."),
            ("Design2Code", "UI Frontend Intern", ["Bootstrap", "CSS", "HTML"], "8000", "Bangalore", "Convert designs into pages, improve spacing, colors, and mobile responsiveness."),
        ],
        "Backend Developer": [
            ("ServerStack", "Backend Developer Intern", ["Python", "Flask", "SQL"], "12000", "Hyderabad", "Create backend APIs, manage database operations, write Flask routes, and test server-side features."),
            ("APIForge", "Python API Intern", ["Python", "API", "GitHub"], "11000", "Remote", "Build REST APIs, test endpoints, handle JSON data, and document API usage."),
            ("DataBridge", "Database Intern", ["SQL", "Python", "Flask"], "10000", "Chennai", "Write SQL queries, connect database tables, and support backend CRUD operations."),
        ],
        "UI UX Designer": [
            ("FigmaFlow", "UI UX Designer Intern", ["Figma", "Wireframing", "Prototyping"], "8000", "Remote", "Design app screens, create wireframes, build clickable prototypes, and improve user flows."),
            ("UserFirst Studio", "Product Design Intern", ["User Research", "Figma", "Portfolio"], "10000", "Chennai", "Research users, create personas, design mockups, and prepare portfolio case studies."),
            ("CanvaCraft", "Visual Design Intern", ["Canva", "Figma", "Prototyping"], "7000", "Remote", "Create social posters, UI mockups, and simple brand design assets."),
        ],
        "Cybersecurity Analyst": [
            ("SecureNet", "Cybersecurity Analyst Intern", ["Networking", "Linux", "Cybersecurity Basics"], "12000", "Chennai", "Monitor basic security issues, document vulnerabilities, and learn safe testing workflows."),
            ("EthicHack Labs", "Security Research Intern", ["Python", "Linux", "Ethical Hacking"], "10000", "Remote", "Study common vulnerabilities, write reports, and practice ethical security labs."),
            ("ShieldOps", "SOC Intern", ["Networking", "Linux", "Python"], "13000", "Bangalore", "Support log review, alert documentation, and basic threat analysis tasks."),
        ],
        "Cloud Engineer": [
            ("CloudNest", "Cloud Engineer Intern", ["AWS", "Linux", "Networking"], "15000", "Remote", "Deploy simple cloud apps, configure Linux servers, and understand cloud networking basics."),
            ("DeployX", "DevOps Intern", ["Docker", "Kubernetes", "Linux"], "14000", "Chennai", "Learn containers, write deployment notes, and support CI/CD practice tasks."),
            ("SkyScale", "AWS Intern", ["AWS", "Python", "Docker"], "13000", "Bangalore", "Create small AWS workflows, automate tasks with Python, and document deployment steps."),
        ],
        "Mobile App Developer": [
            ("AppOrbit", "Flutter Intern", ["Flutter", "Dart", "Firebase"], "10000", "Remote", "Build app screens, connect Firebase, and test simple mobile app features."),
            ("PocketApps", "Mobile UI Intern", ["Flutter", "UI Design", "API"], "9000", "Chennai", "Create mobile layouts, connect APIs, and improve app usability."),
            ("FireBasey", "App Backend Intern", ["Firebase", "API", "GitHub"], "11000", "Bangalore", "Manage Firebase collections, authentication basics, and app data workflows."),
        ],
        "Content Writer": [
            ("WriteWise", "SEO Content Writer Intern", ["SEO", "Research", "Writing"], "8000", "Remote", "Write SEO blogs, research topics, edit drafts, and prepare simple content calendars."),
            ("EduContent Hub", "Education Writer Intern", ["Writing", "Editing", "Communication"], "7000", "Chennai", "Create student-friendly articles, proofread content, and simplify technical topics."),
            ("BlogBridge", "WordPress Content Intern", ["WordPress", "SEO", "Research"], "9000", "Remote", "Upload articles, format content, add headings, and optimize posts for search."),
        ],
    }

    jobs = jobs_by_role.get(target, jobs_by_role["AI Engineer"])
    user_skills = [normalize_skill(s) for s in get_skill_list(student_data.get("skills", ""))]

    summary = card_frame(main, 24, 16)
    summary.pack(fill="x", padx=32, pady=(0, 10))
    label(summary, f"Selected Domain: {target}", 16, BLUE, CARD, True).pack(anchor="w")
    label(summary, "These openings are filtered from your profile target role. Change Target Role in Profile → Save → come back here.", 11, MUTED, CARD).pack(anchor="w", pady=(4, 0))

    page = create_scroll_frame(main)

    def is_already_applied(company, role):
        try:
            db = connect_db()
            cursor = db.cursor(buffered=True)
            cursor.execute("""
                SELECT app_id, applied_date FROM applications
                WHERE email=%s AND company_name=%s AND role_name=%s
                ORDER BY app_id DESC
                LIMIT 1
            """, (student_data["email"], company, role))
            row = cursor.fetchone()
            cursor.close()
            db.close()
            return row
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return None

    def apply_job(company, role, desc, apply_btn, status_lbl):
        already = is_already_applied(company, role)
        if already:
            apply_btn.config(text="Applied", state="disabled", bg=MUTED, activebackground=MUTED)
            status_lbl.config(text=f"Status: Already Applied | Applied On: {already[1]}", fg=GREEN)
            messagebox.showinfo("Already Applied", "You have already applied for this internship.")
            return
        try:
            db = connect_db()
            cursor = db.cursor(buffered=True)
            cursor.execute("""
                INSERT INTO applications
                (email, company_name, role_name, job_description, status)
                VALUES (%s,%s,%s,%s,%s)
            """, (student_data["email"], company, role, desc, "Applied"))
            db.commit()
            cursor.close()
            db.close()
            apply_btn.config(text="Applied", state="disabled", bg=MUTED, activebackground=MUTED)
            status_lbl.config(text="Status: Applied Successfully ✅", fg=GREEN)
            messagebox.showinfo("Applied", f"Applied successfully for {role} at {company}!")
        except Exception as e:
            messagebox.showerror("Database Error", str(e))

    palette = [BLUE, PURPLE, CYAN, GREEN, ORANGE]

    for idx, (company, role, skills, stipend, location, desc) in enumerate(jobs):
        match = sum(1 for s in skills if normalize_skill(s) in user_skills)
        percent = int((match / len(skills)) * 100)
        accent = palette[idx % len(palette)]
        card = card_frame(page, 28, 22)
        card.pack(fill="x", padx=10, pady=12)

        top = tk.Frame(card, bg=CARD)
        top.pack(fill="x")
        label(top, company, 21, TEXT, CARD, True).pack(side="left", anchor="w")
        badge = tk.Label(top, text=f" {percent}% MATCH ", font=(FONT, 11, "bold"), fg=WHITE, bg=accent, padx=8, pady=4)
        badge.pack(side="right")

        label(card, f"{role}  |  ₹{stipend}  |  {location}", 12, MUTED, CARD, True).pack(anchor="w", pady=(7, 12))

        canvas = tk.Canvas(card, height=16, bg=CARD, highlightthickness=0)
        canvas.pack(fill="x", pady=(2, 8))
        draw_progress(canvas, percent, accent, 820, 16)

        skills_line = "  •  ".join(skills)
        label(card, f"Required Skills: {skills_line}", 12, BLUE, CARD, True).pack(anchor="w", pady=(4, 8))
        label(card, "Job Description", 13, TEXT, CARD, True).pack(anchor="w")
        label(card, desc, 12, "#334155", CARD).pack(anchor="w", pady=(3, 14))

        bottom = tk.Frame(card, bg=CARD)
        bottom.pack(fill="x")
        status_label = label(bottom, "Status: Not Applied", 11, MUTED, CARD, True)
        already = is_already_applied(company, role)
        if already:
            apply_btn = button(bottom, "Applied", lambda: None, MUTED, WHITE, 14)
            apply_btn.config(state="disabled")
            status_label.config(text=f"Status: Already Applied | Applied On: {already[1]}", fg=GREEN)
        else:
            apply_btn = button(bottom, "Apply Now", lambda: None, accent, WHITE, 14)
            apply_btn.config(command=lambda c=company, r=role, d=desc, b=apply_btn, sl=status_label: apply_job(c, r, d, b, sl))
        apply_btn.pack(side="left")
        status_label.pack(side="left", padx=16)
        label(bottom, f"Missing: {', '.join([s for s in skills if normalize_skill(s) not in user_skills]) or 'None'}", 11, MUTED, CARD, True).pack(side="left", padx=16)

# ---------------- APPLICATIONS ----------------
def show_applications():
    clear_main()
    page_title("My Job Applications 📄", "Track all jobs you applied for.")

    if not student_data:
        if not load_latest_profile():
            label(main, "Please create profile first.", 16, PINK, BG, True).pack(padx=30, pady=20)
            return

    try:
        db = connect_db()
        cursor = db.cursor(buffered=True)
        cursor.execute("""
            SELECT company_name, role_name, job_description, applied_date, status
            FROM applications
            WHERE email=%s
            ORDER BY app_id DESC
        """, (student_data["email"],))
        rows = cursor.fetchall()
        cursor.close()
        db.close()
    except Exception as e:
        messagebox.showerror("Database Error", str(e))
        return

    page = create_scroll_frame(main)
    if not rows:
        label(page, "No applications yet. Go to Internships and click Apply Now.", 16, PINK, BG, True).pack(pady=30)
        return

    for company, role, desc, date, status in rows:
        card = card_frame(page, 25, 20)
        card.pack(fill="x", padx=10, pady=12)
        label(card, f"{role} - {company}", 19, TEXT, CARD, True).pack(anchor="w")
        label(card, f"Status: {status} | Applied on: {date}", 12, GREEN, CARD, True).pack(anchor="w", pady=(5, 10))
        label(card, desc, 12, "#334155", CARD).pack(anchor="w")

# ---------------- RED FLAGS ----------------
def show_red_flags():
    clear_main()
    page_title("Job Red Flag Detector 🚩", "Paste a job description to check suspicious words.")
    page = create_scroll_frame(main)
    card = card_frame(page, 25, 25)
    card.pack(fill="x", padx=10, pady=10)
    label(card, "Paste Job Description:", 13, TEXT, CARD, True).pack(anchor="w")

    jd_box = tk.Text(card, width=92, height=8, font=(FONT, 12), bd=0, highlightbackground=BORDER, highlightthickness=1)
    jd_box.pack(anchor="w", pady=10)
    result_box = tk.Text(card, width=92, height=10, font=(FONT, 12), bd=0, highlightbackground=BORDER, highlightthickness=1)
    result_box.pack(anchor="w", pady=10)
    result_box.insert("end", "Result will appear here after checking.\n")

    red_flags = {
        "registration fee": "Asking money before job is a serious red flag.",
        "processing fee": "Jobs should not ask processing fees.",
        "training fee": "A real company usually trains employees without charging.",
        "deposit": "Deposit-based jobs are risky.",
        "investment": "Job offers asking investment are unsafe.",
        "unpaid": "Unpaid work can be risky if workload is high.",
        "certificate only": "Certificate-only internships may not give real experience.",
        "whatsapp only": "Only WhatsApp communication looks unprofessional.",
        "urgent joining": "Forcing urgent joining without interview is suspicious.",
        "guaranteed placement": "Placement guarantee for money is usually unsafe."
    }

    def check():
        text = jd_box.get("1.0", "end").lower()
        result_box.delete("1.0", "end")
        found = [(keyword, meaning) for keyword, meaning in red_flags.items() if keyword in text]
        if not found:
            result_box.insert("end", "✅ Risk Level: LOW\n\nNo major red flags found. Still verify company website, LinkedIn, HR email, stipend and offer letter.")
        elif len(found) <= 2:
            result_box.insert("end", "⚠️ Risk Level: MEDIUM\n\n")
            for k, m in found:
                result_box.insert("end", f"🚩 {k.title()}\n{m}\n\n")
        else:
            result_box.insert("end", "🚨 Risk Level: HIGH\n\n")
            for k, m in found:
                result_box.insert("end", f"🚩 {k.title()}\n{m}\n\n")

    def clear():
        jd_box.delete("1.0", "end")
        result_box.delete("1.0", "end")
        result_box.insert("end", "Result will appear here after checking.\n")

    row = tk.Frame(card, bg=CARD)
    row.pack(anchor="w", pady=10)
    button(row, "Check Red Flags", check, RED, WHITE, 16).pack(side="left", padx=(0, 10))
    button(row, "Clear", clear, MUTED, WHITE, 10).pack(side="left")


# ---------------- RESUME ANALYZER + PDF GENERATOR + CAREER PREDICTOR ----------------
def get_required_skills_for_role(role_name):
    try:
        db = connect_db()
        cursor = db.cursor(buffered=True)
        cursor.execute("SELECT required_skills FROM roles WHERE role_name=%s", (role_name,))
        row = cursor.fetchone()
        cursor.close()
        db.close()
        if row:
            return get_skill_list(row[0])
    except Exception as e:
        messagebox.showerror("Database Error", str(e))
    return []


def get_all_roles_with_skills():
    try:
        db = connect_db()
        cursor = db.cursor(buffered=True)
        cursor.execute("SELECT role_name, required_skills FROM roles ORDER BY role_name")
        rows = cursor.fetchall()
        cursor.close()
        db.close()
        return [(role, get_skill_list(skills)) for role, skills in rows]
    except Exception as e:
        messagebox.showerror("Database Error", str(e))
    return []


def calculate_resume_analyzer(data):
    score = 0
    suggestions = []

    skills_count = len(get_skill_list(data.get("skills", "")))
    projects_count = count_lines(data.get("projects", ""))
    certs_count = count_lines(data.get("certifications", ""))
    achievements_count = count_lines(data.get("achievements", ""))
    experience_count = count_lines(data.get("experience", ""))

    if skills_count >= 6:
        score += 20
    elif skills_count >= 3:
        score += 12
        suggestions.append("Add more role-related skills. Try to keep at least 6 strong skills.")
    else:
        score += 5
        suggestions.append("Add technical skills like Python, SQL, GitHub, ML, Excel, React, etc.")

    if projects_count >= 3:
        score += 20
    elif projects_count >= 1:
        score += 12
        suggestions.append("Add 2-3 projects with short descriptions and tech stack.")
    else:
        suggestions.append("Add at least one good project. Projects are very important for internships.")

    if certs_count >= 3:
        score += 15
    elif certs_count >= 1:
        score += 9
        suggestions.append("Add more certifications from platforms like Coursera, Google, IBM, NPTEL or Udemy.")
    else:
        suggestions.append("Add certifications to improve resume value.")

    if achievements_count >= 2:
        score += 15
    elif achievements_count >= 1:
        score += 8
        suggestions.append("Add more achievements like hackathons, contests, awards or leadership work.")
    else:
        suggestions.append("Add achievements, hackathons, events or college activities.")

    if experience_count >= 1:
        score += 20
    else:
        suggestions.append("Add internship, freelance, volunteering or content/project experience.")

    if data.get("github", "").strip():
        score += 5
    else:
        suggestions.append("Add GitHub link because recruiters use it to check your work.")

    if data.get("linkedin", "").strip():
        score += 5
    else:
        suggestions.append("Add LinkedIn link to make your profile more professional.")

    return min(score, 100), suggestions


def predict_career_readiness(data):
    user_skills = [normalize_skill(s) for s in get_skill_list(data.get("skills", ""))]
    predictions = []
    for role_name, required in get_all_roles_with_skills():
        if not required:
            continue
        matched = [skill for skill in required if normalize_skill(skill) in user_skills]
        missing = [skill for skill in required if normalize_skill(skill) not in user_skills]
        percent = int((len(matched) / len(required)) * 100)
        if percent >= 80:
            level = "Highly Ready"
        elif percent >= 55:
            level = "Almost Ready"
        elif percent >= 30:
            level = "Beginner Ready"
        else:
            level = "Needs Preparation"
        predictions.append((percent, role_name, level, matched, missing))
    predictions.sort(reverse=True, key=lambda x: x[0])
    return predictions


def split_text_items(text):
    items = []
    for line in (text or "").splitlines():
        clean = line.strip(" -•\t")
        if clean:
            items.append(clean)
    return items


def draw_pdf_wrapped_text(c, text, x, y, max_width, font_name="Times-Roman", font_size=9, line_gap=11):
    c.setFont(font_name, font_size)
    words = str(text).replace("\n", " ").split()
    line = ""
    for word in words:
        test = (line + " " + word).strip()
        if c.stringWidth(test, font_name, font_size) <= max_width:
            line = test
        else:
            if line:
                c.drawString(x, y, line)
                y -= line_gap
            line = word
    if line:
        c.drawString(x, y, line)
        y -= line_gap
    return y


def generate_classic_resume_pdf(data, path):
    if not REPORTLAB_AVAILABLE:
        raise RuntimeError("ReportLab is not installed. Install it using: pip install reportlab")

    c = pdf_canvas.Canvas(path, pagesize=A4)
    width, height = A4
    margin = 1.45 * cm
    y = height - 1.15 * cm

    name = data.get("name", "Student Name") or "Student Name"
    target = data.get("target_role", "Career Role") or "Career Role"
    email = data.get("email", "")
    phone_line = f"{email}"
    links = " | ".join([v for v in [data.get("linkedin", ""), data.get("github", ""), data.get("portfolio", "")] if v])

    def new_page_if_needed(required_space=90):
        nonlocal y
        if y < required_space:
            c.showPage()
            y = height - 1.3 * cm

    def section(title):
        nonlocal y
        new_page_if_needed(70)
        y -= 8
        c.setLineWidth(0.6)
        c.line(margin, y, width - margin, y)
        y -= 15
        c.setFont("Times-Bold", 8)
        c.drawString(margin, y, title.upper())
        y -= 12

    def bullet_list(items, x, max_width, max_items=6):
        nonlocal y
        c.setFont("Times-Roman", 9)
        for item in items[:max_items]:
            new_page_if_needed(55)
            c.drawString(x, y, "-")
            y = draw_pdf_wrapped_text(c, item, x + 12, y, max_width - 12, "Times-Roman", 9, 11)
        if len(items) > max_items:
            c.drawString(x, y, f"- +{len(items) - max_items} more")
            y -= 11

    # Header - inspired by the clean classic resume reference image
    c.setFont("Times-Bold", 13)
    c.drawCentredString(width / 2, y, f"{name}, {target}")
    y -= 12
    c.setFont("Times-Roman", 8)
    c.drawCentredString(width / 2, y, phone_line)
    y -= 10
    if links:
        c.drawCentredString(width / 2, y, links[:120])
        y -= 10

    section("Profile")
    profile = f"B.Tech student focused on {target}. Skilled in {data.get('skills', 'core technical skills')}. Looking for internship opportunities where I can apply projects, learning and problem-solving skills."
    y = draw_pdf_wrapped_text(c, profile, margin + 95, y + 12, width - margin * 2 - 95, "Times-Roman", 9, 11)

    section("Education")
    c.setFont("Times-Bold", 9)
    c.drawString(margin + 95, y + 11, data.get("department", data.get("dept", "Department")) or "Department")
    c.setFont("Times-Roman", 9)
    y -= 1
    c.drawString(margin + 95, y, f"Year: {data.get('year', '')}    CGPA: {data.get('cgpa', '')}")
    y -= 15

    section("Experience")
    exp_items = split_text_items(data.get("experience", ""))
    if exp_items:
        bullet_list(exp_items, margin + 95, width - margin * 2 - 95, 5)
    else:
        y = draw_pdf_wrapped_text(c, "Add internship, freelance, volunteering or project experience here.", margin + 95, y + 6, width - margin * 2 - 95)

    section("Projects")
    project_items = split_text_items(data.get("projects", ""))
    if project_items:
        bullet_list(project_items, margin + 95, width - margin * 2 - 95, 6)
    else:
        y = draw_pdf_wrapped_text(c, "Add 2-3 academic or personal projects with tools used and outcome.", margin + 95, y + 6, width - margin * 2 - 95)

    section("Skills")
    skills = get_skill_list(data.get("skills", ""))
    c.setFont("Times-Roman", 9)
    y = draw_pdf_wrapped_text(c, ", ".join(skills) if skills else "Add technical and soft skills here.", margin + 95, y + 8, width - margin * 2 - 95)

    section("Certifications")
    cert_items = split_text_items(data.get("certifications", ""))
    if cert_items:
        bullet_list(cert_items, margin + 95, width - margin * 2 - 95, 5)
    else:
        y = draw_pdf_wrapped_text(c, "Add certifications here.", margin + 95, y + 6, width - margin * 2 - 95)

    section("Achievements")
    ach_items = split_text_items(data.get("achievements", ""))
    if ach_items:
        bullet_list(ach_items, margin + 95, width - margin * 2 - 95, 5)
    else:
        y = draw_pdf_wrapped_text(c, "Add hackathons, competitions, awards or leadership activities here.", margin + 95, y + 6, width - margin * 2 - 95)

    section("Languages")
    y = draw_pdf_wrapped_text(c, data.get("languages_known", "English") or "English", margin + 95, y + 8, width - margin * 2 - 95)

    c.save()


def show_resume_tools():
    clear_main()
    page_title("Resume Analyzer + Career Predictor 📄", "Analyze resume strength, predict best-fit roles, and download a classic ATS resume PDF.")

    if not load_latest_profile():
        label(main, "Please create and save your profile first.", 16, PINK, BG, True).pack(padx=30, pady=20)
        return

    resume_score, suggestions = calculate_resume_analyzer(student_data)
    predictions = predict_career_readiness(student_data)

    cards = tk.Frame(main, bg=BG)
    cards.pack(fill="x", padx=22, pady=(4, 8))
    stat_card(cards, "Resume Score", f"{resume_score}%", get_strength_color(resume_score), "Based on resume sections")
    best_role = predictions[0][1] if predictions else "Not enough data"
    best_percent = predictions[0][0] if predictions else 0
    stat_card(cards, "Best Fit Role", best_role, BLUE, f"{best_percent}% skill match")
    stat_card(cards, "Target Role", student_data.get("target_role", "Not Set"), GREEN, "Chosen in profile")

    page = create_scroll_frame(main)

    # Resume Analyzer
    analyzer = card_frame(page, 26, 22)
    analyzer.pack(fill="x", padx=10, pady=10)
    label(analyzer, "1. Resume Analyzer", 18, TEXT, CARD, True).pack(anchor="w")
    canvas = tk.Canvas(analyzer, width=760, height=18, bg=CARD, highlightthickness=0)
    canvas.pack(anchor="w", pady=(12, 8))
    draw_progress(canvas, resume_score, get_strength_color(resume_score), 760, 18)
    label(analyzer, f"Your resume strength is {resume_score}%", 13, get_strength_color(resume_score), CARD, True).pack(anchor="w", pady=(0, 8))

    if suggestions:
        label(analyzer, "Suggestions to improve:", 13, TEXT, CARD, True).pack(anchor="w", pady=(4, 4))
        for s in suggestions:
            label(analyzer, f"- {s}", 11, MUTED, CARD).pack(anchor="w", pady=2)
    else:
        label(analyzer, "Great! Your profile has the main resume sections filled.", 12, GREEN, CARD, True).pack(anchor="w")

    # Career Predictor
    predictor = card_frame(page, 26, 22)
    predictor.pack(fill="x", padx=10, pady=10)
    label(predictor, "2. Career Readiness Predictor", 18, TEXT, CARD, True).pack(anchor="w")
    label(predictor, "Best roles are ranked using your current skills.", 11, MUTED, CARD).pack(anchor="w", pady=(2, 10))

    for percent, role_name, level, matched, missing in predictions[:5]:
        row = tk.Frame(predictor, bg=CARD)
        row.pack(fill="x", pady=8)
        left = tk.Frame(row, bg=CARD, width=220)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        label(left, role_name, 12, TEXT, CARD, True).pack(anchor="w")
        label(left, level, 10, BLUE if percent >= 55 else ORANGE, CARD, True).pack(anchor="w")
        bar = tk.Canvas(row, width=420, height=14, bg=CARD, highlightthickness=0)
        bar.pack(side="left", padx=12)
        draw_progress(bar, percent, get_strength_color(percent), 420, 14)
        label(row, f"{percent}%", 12, get_strength_color(percent), CARD, True).pack(side="left", padx=10)
        missing_text = ", ".join(missing[:3]) if missing else "None"
        label(row, f"Missing: {missing_text}", 10, MUTED, CARD).pack(side="left", padx=10)

    # PDF Resume Generator
    generator = card_frame(page, 26, 22)
    generator.pack(fill="x", padx=10, pady=10)
    label(generator, "3. Classic Resume PDF Generator", 18, TEXT, CARD, True).pack(anchor="w")
    label(generator, "Downloads a clean black-and-white resume similar to your reference image.", 11, MUTED, CARD).pack(anchor="w", pady=(2, 14))

    def download_resume():
        default_name = (student_data.get("name", "resume") or "resume").replace(" ", "_") + "_classic_resume.pdf"
        save_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[("PDF files", "*.pdf")]
        )
        if not save_path:
            return
        try:
            generate_classic_resume_pdf(student_data, save_path)
            messagebox.showinfo("Resume Downloaded", f"Resume saved successfully:\n{save_path}")
        except Exception as e:
            messagebox.showerror("PDF Error", str(e))

    button(generator, "Download Resume PDF", download_resume, BLUE, WHITE, 24).pack(anchor="w")
    if not REPORTLAB_AVAILABLE:
        label(generator, "Install ReportLab first: pip install reportlab", 11, RED, CARD, True).pack(anchor="w", pady=(12, 0))


# ---------------- SIDEBAR ----------------
def set_active(btn):
    for b in menu_buttons:
        b.config(bg=SIDEBAR)
    btn.config(bg=SIDEBAR_HOVER)


def add_menu(text, command):
    btn = tk.Button(
        sidebar,
        text=text,
        command=lambda: (set_active(btn), command()),
        bg=SIDEBAR,
        fg=WHITE,
        activebackground=SIDEBAR_HOVER,
        activeforeground=WHITE,
        bd=0,
        font=(FONT, 12, "bold"),
        anchor="w",
        padx=24,
        pady=14,
        cursor="hand2"
    )
    btn.pack(fill="x", pady=2)
    menu_buttons.append(btn)
    return btn


label(sidebar, "🚀 CareerGPS", 25, WHITE, SIDEBAR, True).pack(pady=(32, 6))
label(sidebar, "Resume + Career Assistant", 12, "#FFD6C9", SIDEBAR).pack(pady=(0, 24))

add_menu("🏠  Dashboard", show_dashboard)
add_menu("👩‍🎓  Profile", show_profile)
add_menu("🧠  Skill Analysis", show_analysis)
add_menu("🗺  Roadmap", show_roadmap)
add_menu("💼  Internships", show_internships)
add_menu("📄  Applications", show_applications)
add_menu("📝  Resume Tools", show_resume_tools)
add_menu("🚩  Job Red Flags", show_red_flags)

show_dashboard()
app.mainloop()
