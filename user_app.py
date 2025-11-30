# user_app.py

import customtkinter as ctk
from tkinter import messagebox

from transport_core import (
    TransportationManager,
    save_history,
    send_receipt,
)


class UserApp:
    def __init__(self, root):
        # ----- Modern UI Settings -----
        ctk.set_appearance_mode("System")      # Auto Light/Dark
        ctk.set_default_color_theme("green")   # Theme color (blue, dark-blue, green)

        self.root = root
        self.root.title("🚐 Mabini Smart Transportation System - User")
        self.root.geometry("750x620")

        self.manager = TransportationManager()

        self.main_frame = ctk.CTkFrame(root)
        self.main_frame.pack(fill="both", expand=True)
        self.main_frame.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)

        self.start_screen()

    # -------------------- START SCREEN --------------------
    def start_screen(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

        title = ctk.CTkLabel(
            self.main_frame,
            text="🚐 Mabini Smart Transportation System",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title.pack(pady=40)

        start_btn = ctk.CTkButton(
            self.main_frame,
            text="Start",
            font=ctk.CTkFont(size=18),
            fg_color="#2ECC71",
            hover_color="#27AE60",
            command=self.main_interface
        )
        start_btn.pack(pady=15)

    # -------------------- MAIN INTERFACE --------------------
    def main_interface(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

        ctk.CTkLabel(
            self.main_frame,
            text="🚐 Fare Estimator",
            font=ctk.CTkFont(size=24, weight="bold")
        ).pack(pady=15)

        ctk.CTkLabel(
            self.main_frame,
            text="Calculate your transportation fare quickly and easily!",
            font=ctk.CTkFont(size=14)
        ).pack()

        self.manager._load_routes_from_db()

        form = ctk.CTkFrame(self.main_frame)
        form.pack(pady=20, padx=20)

        # Name
        ctk.CTkLabel(form, text="🧑 Name:", anchor="w").grid(row=0, column=0, padx=12, pady=12)
        self.name_entry = ctk.CTkEntry(form, width=220)
        self.name_entry.grid(row=0, column=1, pady=12)

        # Destination Data
        destinations = sorted(self.manager.transportation_data.keys())

        # From
        ctk.CTkLabel(form, text="📍 From:").grid(row=1, column=0, padx=12)
        self.from_var = ctk.StringVar(value=destinations[0])
        ctk.CTkOptionMenu(form, variable=self.from_var, values=destinations).grid(row=1, column=1, pady=12)

        # To
        ctk.CTkLabel(form, text="🎯 To:").grid(row=2, column=0, padx=12)
        self.to_var = ctk.StringVar(value=destinations[0])
        ctk.CTkOptionMenu(form, variable=self.to_var, values=destinations).grid(row=2, column=1, pady=12)

        # Passengers
        ctk.CTkLabel(form, text="🧍 Number of Passengers:").grid(row=3, column=0, padx=12)
        self.passengers_spin = ctk.CTkEntry(form, width=100)
        self.passengers_spin.insert(0, "1")
        self.passengers_spin.grid(row=3, column=1, pady=12)

        # Calculate Button
        ctk.CTkButton(
            self.main_frame,
            text="💰 Calculate Fare",
            fg_color="#3498DB",
            hover_color="#2980B9",
            font=ctk.CTkFont(size=16),
            command=self.calculate_fare
        ).pack(pady=15)

        # Back Button
        ctk.CTkButton(
            self.main_frame,
            text="⬅️ Back",
            command=self.start_screen
        ).pack(pady=5)

    # -------------------- CALCULATE --------------------
    def calculate_fare(self):
        name = self.name_entry.get().strip()
        from_place = self.from_var.get()
        to_place = self.to_var.get()

        try:
            passengers = int(self.passengers_spin.get())
        except ValueError:
            passengers = 1

        if name == "":
            messagebox.showwarning("Warning", "Please enter your name.")
            return

        if from_place == to_place:
            messagebox.showerror("Error", "Origin and destination cannot be the same.")
            return

        trans = self.manager.get_transportation_cost(from_place, to_place)
        if not trans:
            messagebox.showerror("Error", "Invalid route selected.")
            return

        total = trans.calculate_total_fare(passengers)
        self.fare_popup(name, trans, passengers, total)

    # -------------------- FARE POPUP --------------------
    def fare_popup(self, name, trans, passengers, total):
        popup = ctk.CTkToplevel(self.root)
        popup.title("💵 Fare Summary")
        popup.geometry("520x520")
        popup.grab_set()

        ctk.CTkLabel(
            popup,
            text=f"Fare Summary for {name}",
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(pady=10)

        info = (
            f"From: {trans.from_place}\n"
            f"To: {trans.to_place}\n"
            f"Transport: {trans.transport_type}\n"
            f"Passengers: {passengers}\n"
            f"Fare per person: ₱{trans.base_cost:.2f}\n"
            f"Route Info: {trans.travel_message}"
        )

        ctk.CTkLabel(
            popup,
            text=info,
            justify="left",
            font=ctk.CTkFont(size=14)
        ).pack(pady=10)

        ctk.CTkLabel(
            popup,
            text=f"💵 Total: ₱{total:.2f}",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color="#2ECC71"
        ).pack(pady=5)

        ctk.CTkLabel(popup, text="📧 Enter your email:").pack(pady=5)
        email_entry = ctk.CTkEntry(popup, width=260)
        email_entry.pack(pady=5)

        # ---------- SEND RECEIPT ----------
        def send_email():
            email = email_entry.get().strip()
            success = False
            if "@" in email and "." in email:
                success = send_receipt(email, name, trans, passengers, total)
                if success:
                    messagebox.showinfo("Success", f"Receipt sent to {email}!")
                else:
                    messagebox.showerror("Error", "Failed to send email.")

            save_history(name, trans, passengers, total, email=email if email else None)

        # ---------- CLOSE POPUP ----------
        def close_popup():
            email = email_entry.get().strip()
            save_history(name, trans, passengers, total, email=email if email else None)
            popup.destroy()

        ctk.CTkButton(popup, text="📨 Send Receipt", command=send_email).pack(pady=10)
        ctk.CTkButton(popup, text="Close", command=close_popup).pack(pady=5)


# -------------------- RUN USER APP --------------------
if __name__ == "__main__":
    root = ctk.CTk()
    app = UserApp(root)
    root.mainloop()
