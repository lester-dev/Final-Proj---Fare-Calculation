# admin_app.py

import customtkinter as ctk
from admin_panel import AdminPanel
from transport_core import TransportationManager


class AdminApp:
    def __init__(self, root):
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("green")

        self.root = root
        self.root.title("🚀 Mabini Smart Transportation System - Admin")
        self.root.geometry("800x650")

        self.main_frame = ctk.CTkFrame(root)
        self.main_frame.pack(fill="both", expand=True)

        self.manager = TransportationManager()

        # Admin panel object
        self.admin_panel = AdminPanel(self)

        # Show admin login immediately
        self.admin_panel.admin_login_screen()


# -------------------- RUN ADMIN APP --------------------
if __name__ == "__main__":
    root = ctk.CTk()
    app = AdminApp(root)
    root.mainloop()
