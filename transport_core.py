# transport_core.py
import mysql.connector
import pandas as pd
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
import toml
import os

# -------------------- LOAD SECRETS --------------------
secrets = toml.load("secrets.toml")
ADMIN_USER = secrets["admin"]["username"]
ADMIN_PASS = secrets["admin"]["password"]

SENDER_EMAIL = secrets["gmail"]["sender_email"]
APP_PASSWORD = secrets["gmail"]["app_password"]
DISPLAY_NAME = secrets["gmail"]["display_name"]

HISTORY_FILE = "user_history.csv"

# -------------------- LOAD MYSQL SECRETS --------------------
MYSQL_HOST = secrets["mysql"]["host"]
MYSQL_USER = secrets["mysql"]["user"]
MYSQL_PASS = secrets["mysql"]["password"]
MYSQL_DB   = secrets["mysql"]["database"]

# -------------------- DATABASE CONNECTION --------------------
def get_db_connection():
    """Establishes and returns a connection to the MySQL database."""
    return mysql.connector.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASS,
        database=MYSQL_DB
    )

# -------------------- TRANSPORTATION CLASSES (OOP) --------------------
class Transportation:
    def __init__(self, from_place, to_place, travel_message, base_cost):
        self.from_place = from_place
        self.to_place = to_place
        self.travel_message = travel_message
        self.base_cost = base_cost
        self.transport_type = "Generic"

    def calculate_total_fare(self, passengers: int) -> float:
        return self.base_cost * passengers

class Jeepney(Transportation):
    def __init__(self, from_place, to_place, travel_message, base_cost):
        super().__init__(from_place, to_place, travel_message, base_cost)
        self.transport_type = "Jeepney"

class Tricycle(Transportation):
    def __init__(self, from_place, to_place, travel_message, base_cost):
        super().__init__(from_place, to_place, travel_message, base_cost)
        self.transport_type = "Tricycle"

class CombinedTransport(Transportation):
    def __init__(self, from_place, to_place, travel_message, base_costs):
        """base_costs: list of two numbers [jeepney_fare, tricycle_fare]"""
        super().__init__(from_place, to_place, travel_message, sum(base_costs))
        self.base_costs = base_costs
        self.transport_type = "Jeepney + Tricycle"

    def calculate_total_fare(self, passengers):
        return int(sum(self.base_costs) * passengers)

    def get_route_info(self):
        return f"Jeepney ₱{self.base_costs[0]} to Bayan + Tricycle ₱{self.base_costs[1]} to {self.to_place}."

# -------------------- MANAGER CLASS (Loads and saves from DB) --------------------
class TransportationManager:
    def __init__(self):
        # CORRECTED: Use internal private variable
        self._transportation_data = {} 
        self._load_routes_from_db()

    def _load_routes_from_db(self):
        """FETCHES all routes from the 'routes' database table."""
        # CORRECTED: Use internal private variable
        self._transportation_data = {} 
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM routes")
            routes = cursor.fetchall()
        
            for route in routes:
                origin = route['origin']
                dest = route['destination']
                message = route['message']
                base_fare = float(route['base_fare'])
                transport_type = route['transport_type']

                # CORRECTED: Use internal private variable
                if origin not in self._transportation_data:
                    self._transportation_data[origin] = {}
                
                # Instantiate the correct OOP class based on transport_type
                if transport_type == "Jeepney + Tricycle":
                    costs = [float(route['jeep_fare']), float(route['trike_fare'])]
                    trans = CombinedTransport(origin, dest, message, costs)
                elif transport_type == "Jeepney":
                    trans = Jeepney(origin, dest, message, base_fare)
                elif transport_type == "Tricycle":
                    trans = Tricycle(origin, dest, message, base_fare)
                else:
                    trans = Transportation(origin, dest, message, base_fare)

                # CORRECTED: Use internal private variable
                self._transportation_data[origin][dest] = trans
                
        except Exception as e:
            print(f"Database Load Error: {e}")
        finally:
            if conn: conn.close()
        
        self._generate_reverse_routes() 

    def _generate_reverse_routes(self):
        """Automatically adds the return trip if not present."""
        # CORRECTED: Use internal private variable
        existing_routes = [(start, end, trans) for start, dests in self._transportation_data.items() for end, trans in dests.items()]
        
        for start, end, trans in existing_routes:
            # CORRECTED: Use internal private variable
            if end not in self._transportation_data: self._transportation_data[end] = {}
            
            # CORRECTED: Use internal private variable
            if start not in self._transportation_data[end]:
                cost_arg = trans.base_costs if isinstance(trans, CombinedTransport) else trans.base_cost
                # CORRECTED: Use internal private variable
                self._transportation_data[end][start] = trans.__class__(end, start, trans.travel_message, cost_arg)


    def update_fare(self, from_place, to_place, new_fare):
        """Updates the fare in-memory and PERSISTS the change to the MySQL database."""
        # CORRECTED: Use internal private variable
        if from_place not in self._transportation_data or to_place not in self._transportation_data[from_place]:
            return False

        # CORRECTED: Use internal private variable
        trans = self._transportation_data[from_place][to_place]
        # CORRECTED: Use internal private variable
        reverse_trans = self._transportation_data[to_place][from_place]

        # 1. Update In-Memory Objects (No change here, as objects are already referenced)
        if isinstance(trans, CombinedTransport) and isinstance(new_fare, list) and len(new_fare) == 2:
            trans.base_costs = new_fare
            trans.base_cost = sum(new_fare)
            trans.travel_message = trans.get_route_info()
        elif isinstance(trans, (Jeepney, Tricycle)) and isinstance(new_fare, (int, float)):
            trans.base_cost = new_fare
            trans.travel_message = f"{trans.transport_type} ₱{new_fare} direct ride."
        else:
            return False

        reverse_trans.base_cost = trans.base_cost
        if isinstance(reverse_trans, CombinedTransport):
            reverse_trans.base_costs = trans.base_costs
            reverse_trans.travel_message = reverse_trans.get_route_info()
        else:
            reverse_trans.travel_message = f"{reverse_trans.transport_type} ₱{reverse_trans.base_cost} direct ride."

        # 2. Persist to Database (No change)
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            def db_update(t):
                if isinstance(t, CombinedTransport):
                    jeep_fare = t.base_costs[0]
                    trike_fare = t.base_costs[1]
                else:
                    jeep_fare = t.base_cost
                    trike_fare = None
                    
                sql_update = """
                    UPDATE routes SET message=%s, base_fare=%s, jeep_fare=%s, trike_fare=%s
                    WHERE origin=%s AND destination=%s
                """
                cursor.execute(sql_update, (t.travel_message, t.base_cost, jeep_fare, trike_fare, t.from_place, t.to_place))

            db_update(trans)
            db_update(reverse_trans) 
            
            conn.commit()
            return True
        except Exception as e:
            print("Database Update Error:", e)
            return False
        finally:
            if conn: conn.close()


    def get_transportation_cost(self, from_place, to_place):
        # CORRECTED: Use internal private variable
        return self._transportation_data.get(from_place, {}).get(to_place)

    @property
    def transportation_data(self):
        """Provides read-only access to the transportation data dictionary."""
        # CORRECTED: Return the internal private variable
        return self._transportation_data

# -------------------- OTHER FUNCTIONS (Unchanged) --------------------
# ... (save_history, send_receipt, check_admin_login remain unchanged)

def save_history(name, trans, passengers, total, email=None):
    # ... (Logic remains the same)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    email_to_store = email.strip() if email and email.strip() else None
    email_for_csv = email.strip() if email and email.strip() else "N/A"

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT id, email FROM users WHERE name=%s", (name,))
        user = cursor.fetchone()

        if user:
            user_id = user[0]
            existing_email = user[1]
            if email_to_store and (existing_email is None or existing_email.strip() == ""):
                cursor.execute("UPDATE users SET email=%s WHERE id=%s", (email_to_store, user_id))
                conn.commit()
        else:
            cursor.execute("INSERT INTO users (name, email) VALUES (%s, %s)", (name, email_to_store))
            conn.commit()
            user_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO transport_history 
            (user_id, origin, destination, transport_type, passengers, fare_per_person, total_fare, timestamp)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (user_id, trans.from_place, trans.to_place, trans.transport_type, passengers, trans.base_cost, total, timestamp))
        conn.commit()

    except Exception as e:
        print("Database error:", e)

    finally:
        if conn: conn.close()

    entry = {
        "Name": name, "From": trans.from_place, "To": trans.to_place,
        "Transport": trans.transport_type, "Passengers": passengers,
        "Total Fare": total, "Email": email_for_csv, "Timestamp": timestamp
    }
    df = pd.DataFrame([entry])
    df.to_csv(HISTORY_FILE, mode='a', header=not os.path.exists(HISTORY_FILE), index=False)


def send_receipt(to_email, name, trans, passengers, total):
    body = f"""
    <html>
    <body>
        <p>Hello {name},</p>
        <p>Thank you for using the <b>Mabini Smart Transportation System</b>!<br>
        Here are your trip details:</p>
        <ul>
            <li><b>From:</b> {trans.from_place}</li>
            <li><b>To:</b> {trans.to_place}</li>
            <li><b>Transport Type:</b> {trans.transport_type}</li>
            <li><b>Passengers:</b> {passengers}</li>
            <li><b>Fare per person:</b> ₱{trans.base_cost:.2f}</li>
            <li><b>Route Info:</b> {trans.travel_message}</li>
        </ul>
        <p style="font-size:24px; font-weight:bold; color:#00A300;">💵 Total Fare: ₱{total:.2f}</p>
        <p>Safe travels!</p>
    </body>
    </html>
    """

    msg = MIMEText(body, "html")
    msg["Subject"] = "Your Fare Receipt"
    msg["From"] = f"{DISPLAY_NAME} <{SENDER_EMAIL}>"
    msg["To"] = to_email

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SENDER_EMAIL, APP_PASSWORD)
            server.sendmail(SENDER_EMAIL, to_email, msg.as_string())
        return True
    except Exception as e:
        print("Email sending error:", e)
        return False

def check_admin_login(username, password):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM admins WHERE username=%s AND password=%s", (username, password))
        admin = cursor.fetchone()
        cursor.close()
        conn.close()
        return admin is not None
    except Exception as e:
        print(f"Admin check error: {e}")
        return False