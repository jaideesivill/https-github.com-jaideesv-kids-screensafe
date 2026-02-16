import time
from datetime import datetime
import winsound  # sound
import win32gui  # Get active window
import win32process  # Get PID of active window
import psutil  # Get app/process name
import tkinter as tk
from tkinter import messagebox
from database import cursor, conn, db_lock
import threading

# ALARM SETTINGS
ALARM_HOUR = 0
ALARM_MINUTE = 0
ALARM_SET = False

# TRACKING
TOTAL_SECONDS = 0
TRACKING = True
CURRENT_DATE = datetime.now().date()

# CURRENT USER (set when login)
CURRENT_USER = None

# GET ACTIVE APPLICATION OR WEBSITE
def get_active_app_or_website():
    hwnd = win32gui.GetForegroundWindow()
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    process_name = psutil.Process(pid).name().lower()
    window_title = win32gui.GetWindowText(hwnd)

    # Check if it's a browser
    if "chrome" in process_name or "msedge" in process_name or "firefox" in process_name:
        # Usually format: "Page Title - Browser Name"
        if "-" in window_title:
            site_name = window_title.split(" - ")[0]
            return f"{process_name} ({site_name})"
        else:
            return f"{process_name} ({window_title})"
    else:
        return process_name

# FULLSCREEN ALARM WINDOW
def show_fullscreen_alarm(root):
    global CURRENT_USER

    alarm_win = tk.Toplevel(root)
    alarm_win.attributes("-fullscreen", True)
    alarm_win.attributes("-topmost", True)
    alarm_win.grab_set()
    alarm_win.focus_force()
    alarm_win.configure(bg="#FF5C5C")
    alarm_win.protocol("WM_DELETE_WINDOW", lambda: None)

    alarm_active = True

    # BEEP LOOP
    def beep_loop():
        while alarm_active:
            winsound.Beep(1000, 700)
            time.sleep(0.2)

    threading.Thread(target=beep_loop, daemon=True).start()

    tk.Label(
        alarm_win,
        text="TIME IS UP!",
        font=("Comic Sans MS", 48, "bold"),
        bg="#FF5C5C",
        fg="white"
    ).place(relx=0.5, rely=0.25, anchor="center")

    tk.Label(
        alarm_win,
        text="Enter Parent Password to Stop Alarm",
        font=("Comic Sans MS", 20, "bold"),
        bg="#FF5C5C",
        fg="white"
    ).place(relx=0.5, rely=0.45, anchor="center")

    pwd_entry = tk.Entry(
        alarm_win,
        show="*",
        font=("Comic Sans MS", 20),
        width=15
    )
    pwd_entry.place(relx=0.5, rely=0.55, anchor="center")

    # STOP ALARM
    def stop_alarm():
        nonlocal alarm_active
        pwd = pwd_entry.get()

        with db_lock:
            cursor.execute(
                "SELECT * FROM users WHERE username=? AND password=?",
                (CURRENT_USER, pwd)
            )

            if cursor.fetchone():
                alarm_active = False
                if alarm_win.winfo_exists():
                    alarm_win.destroy()
            else:
                pwd_entry.delete(0, tk.END)
                messagebox.showerror("Wrong", "Incorrect password!", parent=alarm_win)

    # MUTE ALARM
    def mute_alarm():
        nonlocal alarm_active
        alarm_active = False

    tk.Button(
        alarm_win,
        text="Stop Alarm",
        font=("Comic Sans MS", 18, "bold"),
        bg="#7AE582",
        fg="white",
        width=12,
        command=stop_alarm
    ).place(relx=0.5, rely=0.68, anchor="center")

    tk.Button(
        alarm_win,
        text="Mute",
        font=("Comic Sans MS", 18, "bold"),
        bg="#FFA45B",
        fg="white",
        width=12,
        command=mute_alarm
    ).place(relx=0.5, rely=0.78, anchor="center")

# AUTO TRACKER LOOP
def auto_tracker(root):
    global TOTAL_SECONDS, TRACKING, CURRENT_DATE, ALARM_SET

    last_app = None
    start_time = time.time()

    while TRACKING:
        try:
            app = get_active_app_or_website()
        except Exception:
            time.sleep(1)
            continue

        now = datetime.now()
        today = now.date()

        # RESET DAILY
        if today != CURRENT_DATE:
            TOTAL_SECONDS = 0
            CURRENT_DATE = today

        # ALARM CHECK
        if ALARM_SET:
            if now.hour == ALARM_HOUR and now.minute == ALARM_MINUTE:
                root.after(0, lambda: show_fullscreen_alarm(root))
                ALARM_SET = False

        # APP / WEBSITE TRACKING
        if app != last_app:
            if last_app:
                duration = int(time.time() - start_time)
                TOTAL_SECONDS += duration

                with db_lock:
                    cursor.execute(
                        """
                        INSERT INTO usage (app_name, seconds, date)
                        VALUES (?, ?, ?)
                        """,
                        (last_app, duration, today.strftime("%Y-%m-%d"))
                    )
                    conn.commit()

            last_app = app
            start_time = time.time()

        time.sleep(1)

# START TRACKER THREAD
def start_tracker(root):
    t = threading.Thread(target=auto_tracker, args=(root,), daemon=True)
    t.start()