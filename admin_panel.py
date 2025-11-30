# admin_panel.py
import customtkinter as ctk
from tkinter import ttk, messagebox
import pandas as pd

# Assume HISTORY_FILE and check_admin_login are imported from transport_core
from transport_core import HISTORY_FILE, check_admin_login
from manage import ManageFares 

class AdminPanel:
    def __init__(self, app):
        self.app = app
        self.df = None
        self.current_df = None
        self.sort_direction = {}
        
        # Initialize filter variables early
        self.search_entry = None
        self.transport_var = None
        self.from_var = None
        self.to_var = None
        # Initialize treeview
        self.tree = None 

    # -------------------- ADMIN LOGIN (Unchanged) --------------------
    def admin_login_screen(self):
        main_frame = self.app.main_frame
        for widget in main_frame.winfo_children():
            widget.destroy()

        card = ctk.CTkFrame(main_frame, corner_radius=15, fg_color=None)
        card.pack(pady=60, padx=40, expand=False)

        ctk.CTkLabel(card, text="🔐 Admin Login", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(20, 10))

        ctk.CTkLabel(card, text="Username:", anchor="w").pack(fill="x", padx=30, pady=(10,0))
        username_entry = ctk.CTkEntry(card)
        username_entry.pack(fill="x", padx=30, pady=5)

        ctk.CTkLabel(card, text="Password:", anchor="w").pack(fill="x", padx=30, pady=(10,0))
        password_entry = ctk.CTkEntry(card, show="*")
        password_entry.pack(fill="x", padx=30, pady=5)

        def login():
            if check_admin_login(username_entry.get(), password_entry.get()):
                self.admin_panel()
            else:
                messagebox.showerror("Error", "Invalid username or password.")

        ctk.CTkButton(
            card, text="Login", command=login, fg_color="#2ECC71", hover_color="#27AE60"
        ).pack(pady=15, padx=30, fill="x")

    # -------------------- DATA LOADING FUNCTION (NEW) --------------------
    def load_and_display_history(self):
        """Loads data from CSV, applies filters, and populates the Treeview."""
        try:
            # Reload data from CSV, ensuring 'N/A' (from transport_core) is treated as data
            self.df = pd.read_csv(HISTORY_FILE, keep_default_na=False).fillna("") 
            self.current_df = self.df.copy()
            # Reset sorting state upon fresh load
            self.sort_direction = {}
            
            # If the UI elements for filters exist, refresh them and apply filters
            if self.tree:
                self.populate_table(self.df)
                self.refresh_filter_options()
                
            return True
        except FileNotFoundError:
            self.df = pd.DataFrame()
            if self.tree:
                self.populate_table(self.df) # Clear table if file is missing
            return False

    def refresh_filter_options(self):
        """Re-populates the filter dropdown menus with the latest data."""
        if self.df.empty:
            return

        # List of columns to refresh options for
        filter_cols = {"Transport": self.transport_var, "From": self.from_var, "To": self.to_var}
        
        for col, var in filter_cols.items():
            if var:
                new_vals = ["All"] + sorted(self.df[col].astype(str).unique())
                # Update the option menu's list of values
                menu = var.menu
                menu.delete(0, "end")
                for val in new_vals:
                    # The command parameter must call the trace_add function indirectly
                    menu.add_command(label=val, command=lambda v=val, v_var=var: v_var.set(v))


    # -------------------- ADMIN PANEL --------------------
    def admin_panel(self):
        main_frame = self.app.main_frame
        for widget in main_frame.winfo_children():
            widget.destroy()

        # -------------------- TITLE --------------------
        title_frame = ctk.CTkFrame(main_frame, corner_radius=10, fg_color=None)
        title_frame.pack(fill="x", padx=20, pady=(15,10))
        ctk.CTkLabel(title_frame, text="📊 Admin Panel - User History",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(padx=10, pady=10)

        # Initial load before checking if empty
        self.load_and_display_history() 

        if self.df.empty:
            ctk.CTkLabel(main_frame, text="User history is empty.", font=ctk.CTkFont(size=14)).pack(pady=20)
            return

        # -------------------- FILTER & SEARCH --------------------
        filter_frame = ctk.CTkFrame(main_frame, corner_radius=10, fg_color=None)
        filter_frame.pack(pady=10, padx=20, fill="x")
        
        def create_option_menu(label_text, col, row, column):
            ctk.CTkLabel(filter_frame, text=label_text, font=ctk.CTkFont(size=12)).grid(row=row, column=column, padx=5, pady=5, sticky="w")
            vals = ["All"] + sorted(self.df[col].astype(str).unique())
            var = ctk.StringVar(value="All")
            var.trace_add("write", self.apply_filters)
            menu = ctk.CTkOptionMenu(filter_frame, variable=var, values=vals, width=140)
            menu.grid(row=row, column=column + 1, padx=5, pady=5)
            return var

        ctk.CTkLabel(filter_frame, text="Search:", font=ctk.CTkFont(size=12)).grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.search_entry = ctk.CTkEntry(filter_frame, width=250, placeholder_text="Search by name, origin, destination...")
        self.search_entry.grid(row=0, column=1, padx=5, pady=5)
        self.search_entry.bind("<KeyRelease>", self.apply_filters)

        self.transport_var = create_option_menu("Transport:", "Transport", 0, 2)
        self.from_var = create_option_menu("From:", "From", 1, 0)
        self.to_var = create_option_menu("To:", "To", 1, 2)

        # -------------------- TABLE FRAME --------------------
        table_card = ctk.CTkFrame(main_frame, corner_radius=10, fg_color="#F4F4F4")
        table_card.pack(fill="both", expand=True, padx=20, pady=10)

        # Add vertical scrollbar
        tree_scroll = ctk.CTkScrollbar(table_card, orientation="vertical")
        tree_scroll.pack(side="right", fill="y")

        # -------------------- Treeview --------------------
        self.tree = ttk.Treeview(
            table_card,
            columns=list(self.df.columns),
            show="headings",
            height=15, 
            yscrollcommand=tree_scroll.set,
            selectmode="extended"
        )
        self.tree.pack(fill="both", expand=True, padx=5, pady=5)
        tree_scroll.configure(command=self.tree.yview)

        style = ttk.Style()
        style.configure("Treeview.Heading", font=("Arial", 12, "bold"))
        style.configure("Treeview", rowheight=25)

        for col in self.df.columns:
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_by_column(c))
            self.tree.column(col, width=100, anchor="center")

        # Populate table using the data loaded by load_and_display_history()
        self.populate_table(self.df)

        # -------------------- BUTTONS --------------------
        button_frame = ctk.CTkFrame(main_frame, corner_radius=10, fg_color=None)
        button_frame.pack(pady=10, padx=20, fill="x")

        # NEW REFRESH BUTTON
        ctk.CTkButton(
            button_frame,
            text="🔁 Refresh History",
            command=self.load_and_display_history, # Calls the method to reload data
            fg_color="#1ABC9C", 
            hover_color="#16A085",
            width=180
        ).pack(side="left", padx=10, pady=5)

        ctk.CTkButton(
            button_frame,
            text="🗑️ Delete Selected Entry",
            command=self.delete_selected,
            fg_color="#E74C3C",
            hover_color="#C0392B",
            width=180
        ).pack(side="left", padx=10, pady=5)
        ctk.CTkButton(
            button_frame,
            text="🛣️ Manage Fares",
            command=lambda: ManageFares(self.app),
            fg_color="#3498DB",
            hover_color="#2980B9",
            width=180
        ).pack(side="left", padx=10, pady=5)
        ctk.CTkButton(
            button_frame,
            text="🚪 Logout",
            command=self.admin_login_screen,
            fg_color="#F39C12",
            hover_color="#D35400",
            width=180
        ).pack(side="right", padx=10, pady=5)


    # -------------------- POPULATE TABLE (Unchanged) --------------------
    def populate_table(self, df):
        self.current_df = df.copy()
        for row in self.tree.get_children():
            self.tree.delete(row)
        for i, (_, row) in enumerate(df.iterrows()):
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=list(row), tags=(tag,))

        self.tree.tag_configure("evenrow", background="#FFFFFF")
        self.tree.tag_configure("oddrow", background="#E8E8E8")

    # -------------------- FILTER FUNCTION (Unchanged) --------------------
    def apply_filters(self, *args):
        filtered_df = self.df.copy()
        query = self.search_entry.get().lower().strip()

        if query:
            filtered_df = filtered_df[filtered_df.apply(lambda row: query in row.astype(str).str.lower().to_string(), axis=1)]
        
        filters = {
            "Transport": self.transport_var.get(),
            "From": self.from_var.get(),
            "To": self.to_var.get()
        }
        
        for col, val in filters.items():
            if val != "All":
                filtered_df = filtered_df[filtered_df[col] == val]

        self.populate_table(filtered_df)

    # -------------------- SORTING (Unchanged) --------------------
    def sort_by_column(self, column):
        if column not in self.sort_direction:
            self.sort_direction[column] = True
        asc = self.sort_direction[column]
        
        sorted_df = self.current_df.sort_values(by=column, ascending=asc, na_position="last")
        self.populate_table(sorted_df)
        
        for col in self.df.columns:
            text = col
            if col == column:
                text += " ↑" if asc else " ↓"
            self.tree.heading(col, text=text, command=lambda c=col: self.sort_by_column(c))
            
        self.sort_direction[column] = not asc

    # -------------------- DELETE SELECTED ENTRIES (Unchanged) --------------------
    def delete_selected(self):
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("Warning", "No entries selected.")
            return
        
        confirm = messagebox.askyesno(
            "Confirm Delete", 
            f"Are you sure you want to delete {len(selected_items)} selected entr{'y' if len(selected_items)==1 else 'ies'}?"
        )
        if not confirm:
            return
        
        timestamps_to_delete = [self.tree.item(item)["values"][-1] for item in selected_items]
        self.df = self.df[~self.df["Timestamp"].isin(timestamps_to_delete)]
        
        self.df.to_csv(HISTORY_FILE, index=False)
        
        self.apply_filters()
        messagebox.showinfo("Deleted", f"{len(selected_items)} entries have been deleted.")