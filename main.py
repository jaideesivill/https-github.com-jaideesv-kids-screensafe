import tkinter as tk
import threading
from datetime import datetime, timedelta
from tkinter import messagebox
from database import initialize_db, cursor, conn, db_lock
import tracker
from login_signup import login_window

class ParentalMonitoringSystem:
    def __init__(self, root, username):
        self.root = root
        self.current_user = username
        tracker.CURRENT_USER = username

        self.root.title("Kids' ScreenSafe")
        self.root.geometry("520x700")
        self.root.configure(bg="#FFF7E1")  # pastel background
        self.root.protocol("WM_DELETE_WINDOW", self.ask_password_to_exit)

        # HEADER
        header = tk.Frame(root, bg="#7EC8E3", height=100)
        header.pack(fill="x")
        tk.Label(header, text="🧒 Kids' ScreenSafe 🐾", fg="white", bg="#7EC8E3",
                 font=("Comic Sans MS", 22, "bold")).pack(pady=10)

        # Live clock
        self.clock_label = tk.Label(header, text="00:00:00", fg="white", bg="#7EC8E3",
                                    font=("Comic Sans MS", 16, "bold"))
        self.clock_label.pack()
        self.update_live_clock()

        # MAIN CARD
        main_card = tk.Frame(root, bg="white", bd=2, relief="raised")
        main_card.pack(padx=20, pady=20, fill="both", expand=True)

        self.time_label = tk.Label(main_card, text="0 minutes",
                                   font=("Comic Sans MS", 30, "bold"), bg="white", fg="#2D3E50")
        self.time_label.pack(pady=20)
        tk.Label(main_card, text="Total Screen Time Today ⏱", bg="white", fg="#2D3E50",
                 font=("Comic Sans MS", 14)).pack()

        # ===== ALARM SET =====
        tk.Label(main_card, text="Set Alarm Time 🕒", font=("Comic Sans MS", 16, "bold"),
                 bg="white", fg="#2D3E50").pack(pady=15)

        clock_frame = tk.Frame(main_card, bg="white")
        clock_frame.pack()

        # Current time for default alarm spinboxes
        now = datetime.now()
        current_hour = now.hour
        current_minute = now.minute
        ampm = "AM"
        if current_hour >= 12:
            ampm = "PM"
        if current_hour > 12:
            current_hour -= 12
        if current_hour == 0:
            current_hour = 12

        self.hour_spin = tk.Spinbox(clock_frame, from_=1, to=12, width=4,
                                    font=("Comic Sans MS", 16, "bold"))
        self.hour_spin.pack(side="left", padx=5)
        self.hour_spin.delete(0, tk.END)
        self.hour_spin.insert(0, current_hour)

        tk.Label(clock_frame, text=":", bg="white", font=("Comic Sans MS", 16)).pack(side="left")

        self.minute_spin = tk.Spinbox(clock_frame, from_=0, to=59, width=4,
                                      font=("Comic Sans MS", 16, "bold"), format="%02.0f")
        self.minute_spin.pack(side="left", padx=5)
        self.minute_spin.delete(0, tk.END)
        self.minute_spin.insert(0, f"{current_minute:02d}")

        self.ampm_var = tk.StringVar(value=ampm)
        tk.OptionMenu(clock_frame, self.ampm_var, "AM", "PM").pack(side="left", padx=8)

        tk.Button(main_card, text="Set Alarm ⏰", bg="#7AE582", fg="white",
                  font=("Comic Sans MS", 14, "bold"), relief="raised",
                  padx=20, pady=10, command=self.set_alarm).pack(pady=12)

        # ===== REPORT BUTTONS =====
        btn_frame = tk.Frame(main_card, bg="white")
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Daily Report 📄", width=14, bg="#779ECB", fg="white",
                  font=("Comic Sans MS", 12, "bold"), relief="raised",
                  command=self.daily_report).grid(row=0, column=0, padx=5, pady=5)

        tk.Button(btn_frame, text="Weekly Report 📄", width=14, bg="#D28EFF", fg="white",
                  font=("Comic Sans MS", 12, "bold"), relief="raised",
                  command=self.weekly_report).grid(row=0, column=1, padx=5, pady=5)

        tk.Button(main_card, text="Exit 🔒", bg="#FF5C5C", fg="white",
                  font=("Comic Sans MS", 12, "bold"), relief="raised",
                  padx=20, pady=8, command=self.exit_system).pack(pady=12)

        # ===== SIGNUP BUTTON =====
        tk.Button(main_card, text="Create New User ➕", bg="#FFA45B", fg="white",
                  font=("Comic Sans MS", 12, "bold"), relief="raised",
                  command=self.signup_window).pack(pady=5)

        self.update_time()
        threading.Thread(target=tracker.auto_tracker, args=(self.root,), daemon=True).start()

    # ===== FUNCTIONS =====
    def update_live_clock(self):
        now = datetime.now().strftime("%I:%M:%S %p")
        self.clock_label.config(text=now)
        self.root.after(1000, self.update_live_clock)

    def update_time(self):
        self.time_label.config(text=f"{tracker.TOTAL_SECONDS // 60} minutes")
        self.root.after(1000, self.update_time)

    def set_alarm(self):
        hour = int(self.hour_spin.get())
        minute = int(self.minute_spin.get())
        ampm = self.ampm_var.get()
        if ampm == "PM" and hour != 12:
            hour += 12
        if ampm == "AM" and hour == 12:
            hour = 0

        tracker.ALARM_HOUR = hour
        tracker.ALARM_MINUTE = minute
        tracker.ALARM_SET = True
        messagebox.showinfo("Alarm", "🎉 Alarm successfully set!")

    def daily_report(self):
        today = datetime.now().strftime("%Y-%m-%d")
        cursor.execute("""
                       SELECT app_name, SUM(seconds) as total_seconds
                       FROM usage
                       WHERE date =?
                       GROUP BY app_name
                       """, (today,))
        self.show_report("Daily Report", cursor.fetchall())

    def weekly_report(self):
        week = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        cursor.execute("""
                       SELECT app_name, SUM(seconds) as total_seconds
                       FROM usage
                       WHERE date >=?
                       GROUP BY app_name
                       """, (week,))
        self.show_report("Weekly Report", cursor.fetchall())

    def show_report(self, title, data):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry("500x550")
        win.configure(bg="#FFF7E1")
        win.resizable(False, False)

        header = tk.Frame(win, bg="#7EC8E3", height=80)
        header.pack(fill="x")
        tk.Label(header, text=title, bg="#7EC8E3", fg="white",
                 font=("Comic Sans MS", 18, "bold")).pack(pady=20)

        card = tk.Frame(win, bg="white", bd=2, relief="raised")
        card.pack(padx=20, pady=20, fill="both", expand=True)

        canvas = tk.Canvas(card, bg="white", highlightthickness=0)
        scrollbar = tk.Scrollbar(card, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg="white")

        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y", padx=4)

        if not data:
            tk.Label(scroll_frame, text="No data available", bg="white", fg="#777",
                     font=("Comic Sans MS", 12, "italic")).pack(pady=30)
            return

        for app, total_seconds in data:
            clean_name = app.replace(".exe", "")
            minutes = total_seconds // 60
            seconds = total_seconds % 60

            row = tk.Frame(scroll_frame, bg="#F7F9FB", bd=1, relief="solid")
            row.pack(fill="x", pady=6, padx=8)

            tk.Label(row, text=clean_name, bg="#F7F9FB", fg="#2D3E50",
                     font=("Comic Sans MS", 12, "bold"), anchor="w").pack(side="left", padx=12, pady=10)

            tk.Label(row, text=f"{minutes} min {seconds} sec", bg="#F7F9FB", fg="#555",
                     font=("Comic Sans MS", 12)).pack(side="right", padx=12)

        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-1 * (e.delta // 120), "units"))

    # ===== EXIT =====
    def exit_system(self):
        self.ask_password_to_exit()

    def ask_password_to_exit(self):
        win = tk.Toplevel(self.root)
        win.title("Parent Verification")
        win.geometry("500x350")
        win.configure(bg="#FFF7E1")
        win.grab_set()
        win.focus_force()
        win.resizable(False, False)

        card = tk.Frame(win, bg="white", bd=2, relief="raised")
        card.pack(padx=20, pady=20, fill="both", expand=True)

        tk.Label(card, text="🔒 Parent Verification Required",
                 font=("Comic Sans MS", 18, "bold"), bg="white", fg="#2D3E50").pack(pady=(20, 10))
        tk.Label(card, text="Enter parent password to exit the app",
                 font=("Comic Sans MS", 12), bg="white", fg="#555").pack(pady=(0, 20))

        pwd = tk.Entry(card, show="*", font=("Comic Sans MS", 18), justify="center", bd=2, relief="solid")
        pwd.pack(ipady=8, padx=40, fill="x")
        pwd.focus()

        btn_frame = tk.Frame(card, bg="white")
        btn_frame.pack(pady=25)

        def check_exit():
            with db_lock:
                cursor.execute("SELECT * FROM users WHERE username=? AND password=?",
                               (self.current_user, pwd.get()))
                if cursor.fetchone():
                    self.root.destroy()
                else:
                    messagebox.showerror("Error", "❌ Wrong password")
                    pwd.delete(0, tk.END)

        tk.Button(btn_frame, text="Exit App 🚪", command=check_exit, bg="#FF5C5C", fg="white",
                  font=("Comic Sans MS", 14, "bold"), width=12).grid(row=0, column=0, padx=10)
        tk.Button(btn_frame, text="Cancel", command=win.destroy, bg="#7EC8E3", fg="white",
                  font=("Comic Sans MS", 14, "bold"), width=12).grid(row=0, column=1, padx=10)

    # ===== SIGNUP WINDOW =====
    def signup_window(self):
        win = tk.Toplevel(self.root)
        win.title("Create New User")
        win.geometry("400x300")
        win.configure(bg="#FFF7E1")
        win.grab_set()
        win.focus_force()
        win.resizable(False, False)

        tk.Label(win, text="Create Account", font=("Comic Sans MS", 16, "bold"),
                 bg="#FFF7E1", fg="#2D3E50").pack(pady=20)

        tk.Label(win, text="Username", bg="#FFF7E1", fg="#2D3E50", font=("Comic Sans MS", 12)).pack()
        user_entry = tk.Entry(win, font=("Comic Sans MS", 12))
        user_entry.pack(pady=5, padx=40, fill="x")

        tk.Label(win, text="Password", bg="#FFF7E1", fg="#2D3E50", font=("Comic Sans MS", 12)).pack()
        pwd_entry = tk.Entry(win, show="*", font=("Comic Sans MS", 12))
        pwd_entry.pack(pady=5, padx=40, fill="x")

        def create_account():
            try:
                with db_lock:
                    cursor.execute("INSERT INTO users VALUES (?, ?)",
                                   (user_entry.get(), pwd_entry.get()))
                    conn.commit()
                messagebox.showinfo("Success", "Account created successfully!")
                win.destroy()
            except:
                messagebox.showerror("Error", "Username already exists!")

        tk.Button(win, text="Create Account 🎉", bg="#FFA45B", fg="white",
                  font=("Comic Sans MS", 14, "bold"), relief="raised",
                  command=create_account).pack(pady=20, fill="x", padx=50)


# ===== START APP =====
def open_main_app(user):
    root = tk.Tk()
    ParentalMonitoringSystem(root, user)
    root.mainloop()

if __name__ == "__main__":
    initialize_db()
    login_window(open_main_app)