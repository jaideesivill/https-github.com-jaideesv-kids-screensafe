import tkinter as tk
from tkinter import messagebox
from database import cursor

class LoginWindow:
    def __init__(self, root, open_main):
        self.root = root
        self.open_main = open_main

        self.root.title("Kids' ScreenSafe Login")
        self.root.geometry("400x420")
        self.root.configure(bg="#FFF7E1")
        self.root.resizable(False, False)

        header = tk.Frame(root, bg="#7EC8E3", height=100)
        header.pack(fill="x")

        tk.Label(header, text="🧒 Kids' ScreenSafe 🐾",
                 fg="white", bg="#7EC8E3",
                 font=("Comic Sans MS", 22, "bold")).pack(pady=30)

        tk.Label(root, text="Username", bg="#FFF7E1",
                 font=("Comic Sans MS", 12)).pack(pady=(10, 5))

        self.username = tk.Entry(root, font=("Comic Sans MS", 12))
        self.username.pack(padx=40, fill="x")

        tk.Label(root, text="Password", bg="#FFF7E1",
                 font=("Comic Sans MS", 12)).pack(pady=(10, 5))

        self.password = tk.Entry(root, show="*", font=("Comic Sans MS", 12))
        self.password.pack(padx=40, fill="x")

        tk.Button(root, text="Login ✅",
                  bg="#7AE582", fg="white",
                  font=("Comic Sans MS", 14, "bold"),
                  command=self.login).pack(pady=15, fill="x", padx=80)

    # LOGIN FUNCTION
    def login(self):
        username = self.username.get()
        password = self.password.get()

        cursor.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        )

        if cursor.fetchone():
            self.root.destroy()
            self.open_main(username)  # Pass logged-in user
        else:
            messagebox.showerror("Error", "Invalid credentials!")

def login_window(open_main):
    root = tk.Tk()
    LoginWindow(root, open_main)
    root.mainloop()