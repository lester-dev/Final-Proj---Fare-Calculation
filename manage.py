# manage.py
import customtkinter as ctk
from transport_core import TransportationManager, CombinedTransport
from tkinter import messagebox
import tkinter as tk

class ManageFares:
    def __init__(self, app):
        self.app = app
        # The app.manager instance is shared and will be loaded from DB on startup
        self.manager: TransportationManager = app.manager
        
        # Ensure the manager loads the latest data right before setting up the UI
        self.manager._load_routes_from_db() 
        
        self.root = ctk.CTkToplevel()
        self.root.title("Manage Fares")
        self.root.geometry("600x450")
        self.root.grab_set() # Modal window
        self.build_gui()

    def build_gui(self):
        main_frame = ctk.CTkFrame(self.root)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Title
        ctk.CTkLabel(main_frame, text="🛠 Manage Fares", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=10)

        # Route selection
        frame_routes = ctk.CTkFrame(main_frame, fg_color=None)
        frame_routes.pack(pady=10, fill="x", padx=10)

        # Get list of places from the freshly loaded manager data
        places = sorted(self.manager.transportation_data.keys())
        
        ctk.CTkLabel(frame_routes, text="From:").grid(row=0, column=0, padx=5, pady=5)
        self.from_var = ctk.StringVar(value=places[0] if places else "")
        self.from_var.trace_add("write", lambda *args: self.build_fare_inputs())
        from_menu = ctk.CTkOptionMenu(frame_routes, values=places, variable=self.from_var)
        from_menu.grid(row=0, column=1, padx=5, pady=5)

        ctk.CTkLabel(frame_routes, text="To:").grid(row=0, column=2, padx=5, pady=5)
        self.to_var = ctk.StringVar(value=places[1] if len(places) > 1 else places[0] if places else "")
        self.to_var.trace_add("write", lambda *args: self.build_fare_inputs())
        to_menu = ctk.CTkOptionMenu(frame_routes, values=places, variable=self.to_var)
        to_menu.grid(row=0, column=3, padx=5, pady=5)

        # Center the route frame content
        frame_routes.grid_columnconfigure((0, 2), weight=0)
        frame_routes.grid_columnconfigure((1, 3), weight=1)

        # Fare input frame (dynamic)
        self.fare_input_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        self.fare_input_frame.pack(pady=15, fill="x", padx=10)
        
        # Initial call to build inputs
        self.build_fare_inputs()
        
        # Update button
        ctk.CTkButton(
            main_frame,
            text="🔄 Update Fare",
            command=self.submit_fare_update,
            fg_color="#3498DB",
            hover_color="#2980B9",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=20, padx=10, fill="x")

    def build_fare_inputs(self):
        """Dynamically builds input fields based on the selected route type."""
        for widget in self.fare_input_frame.winfo_children():
            widget.destroy()

        from_place = self.from_var.get()
        to_place = self.to_var.get()
        
        if not from_place or not to_place: return

        trans = self.manager.get_transportation_cost(from_place, to_place)

        if not trans:
            ctk.CTkLabel(self.fare_input_frame, text="Invalid route selected or route not in database.").pack(pady=10)
            return

        # Display current fare info
        current_fare_text = f"Route: {from_place} ↔ {to_place} ({trans.transport_type})"
        ctk.CTkLabel(
            self.fare_input_frame,
            text=current_fare_text,
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=(0, 10))

        # Dynamic input fields
        if isinstance(trans, CombinedTransport):
            # Combined Transport (Jeepney + Tricycle)
            jeep_frame = ctk.CTkFrame(self.fare_input_frame, fg_color="transparent")
            jeep_frame.pack(pady=5, fill="x")
            ctk.CTkLabel(jeep_frame, text="Jeepney Fare (₱):", width=120, anchor="w").pack(side="left", padx=5)
            self.jeep_fare_entry = ctk.CTkEntry(jeep_frame, width=150)
            self.jeep_fare_entry.insert(0, str(trans.base_costs[0]))
            self.jeep_fare_entry.pack(side="left", padx=5)

            trike_frame = ctk.CTkFrame(self.fare_input_frame, fg_color="transparent")
            trike_frame.pack(pady=5, fill="x")
            ctk.CTkLabel(trike_frame, text="Tricycle Fare (₱):", width=120, anchor="w").pack(side="left", padx=5)
            self.tricycle_fare_entry = ctk.CTkEntry(trike_frame, width=150)
            self.tricycle_fare_entry.insert(0, str(trans.base_costs[1]))
            self.tricycle_fare_entry.pack(side="left", padx=5)

            ctk.CTkLabel(self.fare_input_frame, text=f"Total Current Fare: ₱{trans.base_cost:.2f}", text_color="#2ECC71").pack(pady=5)
            
        else:
            # Single Transport (Jeepney or Tricycle)
            single_frame = ctk.CTkFrame(self.fare_input_frame, fg_color="transparent")
            single_frame.pack(pady=5, fill="x")
            ctk.CTkLabel(single_frame, text=f"{trans.transport_type} Fare (₱):", width=120, anchor="w").pack(side="left", padx=5)
            self.single_fare_entry = ctk.CTkEntry(single_frame, width=150)
            self.single_fare_entry.insert(0, str(trans.base_cost))
            self.single_fare_entry.pack(side="left", padx=5)

    def submit_fare_update(self):
        from_place = self.from_var.get()
        to_place = self.to_var.get()
        trans = self.manager.get_transportation_cost(from_place, to_place)
        
        if not trans:
            messagebox.showerror("Error", "Invalid route selected.")
            return

        try:
            if isinstance(trans, CombinedTransport):
                jeep = float(self.jeep_fare_entry.get())
                trike = float(self.tricycle_fare_entry.get())
                new_fare = [jeep, trike]
            else:
                new_fare = float(self.single_fare_entry.get())
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numerical fare(s).")
            return

        success = self.manager.update_fare(from_place, to_place, new_fare)
        if success:
            # After successful DB update, reload data from DB to ensure the manager is fresh
            self.manager._load_routes_from_db()
            self.build_fare_inputs()  # Refresh entries with updated values
            self.show_success_popup(from_place, to_place)
        else:
            messagebox.showerror("Error", "Failed to update fare. Database error or invalid data type.")

    def show_success_popup(self, from_place, to_place):
        # ... (Success popup logic remains the same)
        popup = ctk.CTkToplevel(self.root)
        popup.geometry("350x250")
        popup.title("Success")
        popup.grab_set()

        ctk.CTkLabel(popup, text="✅ Fare Updated Successfully!", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=20)
        ctk.CTkLabel(popup, text=f"Route: {from_place} to {to_place}").pack(pady=5)
        ctk.CTkButton(popup, text="OK", command=popup.destroy).pack(pady=10)