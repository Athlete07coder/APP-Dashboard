import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import random
from datetime import datetime, timedelta

# Import Matplotlib libraries for embedding in Tkinter
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates

class MusicDashboardApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Music App Dashboard")
        self.root.geometry("1400x900")
        self.root.configure(bg="#7ca6e5")

        # Use a more modern theme
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TFrame', background='#7ca6e5')
        style.configure('TLabel', background='7ca6e5', font=('Helvetica', 11))
        style.configure('Header.TLabel', font=('Helvetica', 18, 'bold'))
        style.configure('KPI.TFrame', background='#7ca6e5', relief='solid', borderwidth=1)
        style.configure('Title.TLabel', background='#7ca6e5', font=('Helvetica', 12, 'bold'), foreground='#555555')
        style.configure('Value.TLabel', background='#7ca6e5', font=('Helvetica', 32, 'bold'))
        style.configure('Control.TFrame', background='#7ca6e5', relief='solid', borderwidth=1)
        style.configure('Control.TLabel', background='#7ca6e5', font=('Helvetica', 14, 'bold'))
        style.configure('TButton', font=('Helvetica', 11), padding=8, background='#007bff', foreground='#ffffff')
        style.map('TButton', background=[('active', '#0056b3')])
        
        # New styles for the popular songs list
        style.configure('Popular.TLabel', background='#7ca6e5', font=('Helvetica', 11))
        style.configure('PopularSong.TLabel', background='#7ca6e5', font=('Helvetica', 11, 'bold'))
        style.configure('TLabelframe', background='#7ca6e5')
        style.configure('TLabelframe.Label', background='#7ca6e5', font=('Helvetica', 12, 'bold'))

        # Database setup
        self.db_conn = self.setup_database()
        
        # --- Create Main Layout ---
        
        # 1. Top Frame for KPIs
        kpi_frame = ttk.Frame(self.root, style='TFrame', padding=10)
        kpi_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)
        
        # Configure grid columns to be of equal weight
        kpi_frame.grid_columnconfigure(0, weight=1)
        kpi_frame.grid_columnconfigure(1, weight=1)
        kpi_frame.grid_columnconfigure(2, weight=1)
        kpi_frame.grid_columnconfigure(3, weight=1)

        # 2. Main content frame (to hold controls and charts)
        main_frame = ttk.Frame(self.root, style='TFrame')
        main_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # 3. Control Panel (Left)
        control_panel_container = ttk.Frame(main_frame, style='Control.TFrame', width=300) # Made it slightly wider
        control_panel_container.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        control_panel_container.pack_propagate(False) # Don't let the frame shrink

        # 4. Chart Area (Right)
        self.chart_container = ttk.Frame(main_frame, style='TFrame')
        self.chart_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self.chart_container.grid_rowconfigure(0, weight=1)
        self.chart_container.grid_rowconfigure(1, weight=1)
        self.chart_container.grid_columnconfigure(0, weight=1)
        self.chart_container.grid_columnconfigure(1, weight=1)

        # --- Variables to hold data ---
        self.total_users_var = tk.StringVar(value="--")
        self.active_listeners_var = tk.StringVar(value="--")
        self.server_load_var = tk.StringVar(value="--")
        self.new_signups_var = tk.StringVar(value="--")
        
        # Variables for popular songs
        self.popular_song_vars = [tk.StringVar(value="--") for _ in range(5)]
        
        # --- Populate Widgets ---
        
        # 1. Populate KPIs
        self.create_kpi_box(kpi_frame, "Total Users", self.total_users_var).grid(row=0, column=0, padx=5, sticky='nsew')
        self.create_kpi_box(kpi_frame, "Active Listeners (24h)", self.active_listeners_var).grid(row=0, column=1, padx=5, sticky='nsew')
        self.create_kpi_box(kpi_frame, "Server Load", self.server_load_var).grid(row=0, column=2, padx=5, sticky='nsew')
        self.create_kpi_box(kpi_frame, "New Signups (24h)", self.new_signups_var).grid(row=0, column=3, padx=5, sticky='nsew')

        # 2. Populate Control Panel
        ttk.Label(control_panel_container, text="Control Panel", style='Control.TLabel').pack(pady=(15, 20))
        ttk.Button(control_panel_container, text="Refresh Data", command=self.refresh_all_data).pack(fill=tk.X, padx=20, pady=8)
        ttk.Button(control_panel_container, text="Settings", command=self.show_settings).pack(fill=tk.X, padx=20, pady=8)
        ttk.Button(control_panel_container, text="Menu", command=self.show_menu).pack(fill=tk.X, padx=20, pady=8)

        # --- NEW: Popular Songs Section ---
        ttk.Separator(control_panel_container, orient='horizontal').pack(fill=tk.X, padx=20, pady=15)
        
        pop_frame = ttk.LabelFrame(control_panel_container, text="🏆 Popular Songs", padding=10)
        pop_frame.pack(fill=tk.X, padx=20, pady=(0, 15))
        pop_frame.columnconfigure(1, weight=1)

        for i in range(5):
            # Rank label (1., 2., etc.)
            rank_label = ttk.Label(pop_frame, text=f"{i+1}.", style='Popular.TLabel')
            rank_label.grid(row=i, column=0, sticky='w', pady=4, padx=(5, 0))
            
            # Song label (bound to variable)
            song_label = ttk.Label(pop_frame, textvariable=self.popular_song_vars[i], style='PopularSong.TLabel', anchor='w', wraplength=200)
            song_label.grid(row=i, column=1, sticky='ew', pady=4, padx=(5, 5))

        # 3. Create Charts
        self.create_charts()

        # Initial data load
        self.refresh_all_data()

    def create_kpi_box(self, parent, title, data_var):
        frame = ttk.Frame(parent, style='KPI.TFrame', padding=20)
        title_label = ttk.Label(frame, text=title, style='Title.TLabel')
        title_label.pack(side=tk.TOP, anchor='nw')
        value_label = ttk.Label(frame, textvariable=data_var, style='Value.TLabel')
        value_label.pack(side=tk.TOP, anchor='center', pady=(10, 0), expand=True)
        return frame

    def setup_database(self):
        conn = sqlite3.connect(':memory:')
        cursor = conn.cursor()

        # --- NEW: Create songs table ---
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS songs (
            song_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            artist TEXT
        )''')

        # --- MODIFIED: Add song_id to activity_log ---
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS activity_log (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            song_id INTEGER, 
            timestamp TEXT,
            listen_duration_minutes INTEGER,
            FOREIGN KEY (song_id) REFERENCES songs (song_id)
        )''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            signup_date TEXT
        )''')

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS server_metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            cpu_load_percent REAL
        )''')

        # --- Simulate data ---
        today = datetime.now()
        
        # 1. Simulate Songs
        sample_songs = [
            ("For A Reason", "Karan Aujlea"), ("Gallan 4", "Talwiinder"),
            ("Boyfriend", "Karan Aujla"), ("295", "Sidhu Moosewala"),
            ("Shivers", "Ed Sheeran"), ("Dope Shope", "YO YO Honey Singh"),
            ("For a reason", "Karan Aujla"), ("Boyfriend", "Karan Aujla"),
            ("desires", "AP Dhillon"), ("Insane", "AP Dhillon,Gurinder Gill"),
            ("Smells Like Teen Spirit", "Nirvana"), ("Apna Banale", "Arijit Singh"),
            ("Haseen","Talwiinder"), ("Pal Pal ", "Talwiinder"),
            ("At Peace", "Karan Aujla")
        ]
        song_ids = []
        for title, artist in sample_songs:
            cursor.execute("INSERT INTO songs (title, artist) VALUES (?, ?)", (title, artist))
            song_ids.append(cursor.lastrowid)

        # 2. Simulate Users
        user_ids = []
        for i in range(1500):
            signup_dt = today - timedelta(days=random.randint(0, 365))
            cursor.execute("INSERT INTO users (signup_date) VALUES (?)", (signup_dt.strftime('%Y-%m-%d'),))
            user_ids.append(cursor.lastrowid)

        # 3. Simulate Activity Log
        for i in range(7):
            day = today - timedelta(days=i)
            for _ in range(random.randint(300, 800)):
                user = random.choice(user_ids)
                song = random.choice(song_ids) # Assign a random song
                timestamp = day.replace(
                    hour=random.randint(0, 23), 
                    minute=random.randint(0, 59)
                ).strftime('%Y-%m-%d %H:%M:%S')
                duration = random.randint(3, 60)
                # --- MODIFIED: Insert song_id ---
                cursor.execute(
                    "INSERT INTO activity_log (user_id, song_id, timestamp, listen_duration_minutes) VALUES (?, ?, ?, ?)",
                    (user, song, timestamp, duration)
                )

        # 4. Simulate Server Metrics
        for i in range(7 * 24):
            timestamp = (today - timedelta(hours=i)).strftime('%Y-%m-%d %H:%M:%S')
            load = random.uniform(20.0, 85.0)
            cursor.execute("INSERT INTO server_metrics (timestamp, cpu_load_percent) VALUES (?, ?)", (timestamp, load))

        conn.commit()
        return conn

    def fetch_kpi_data(self):
        cursor = self.db_conn.cursor()
        
        # 1. Total Users
        cursor.execute("SELECT COUNT(user_id) FROM users")
        total_users = cursor.fetchone()[0]

        # 2. Active Listeners (last 24h)
        cutoff_24h = (datetime.now() - timedelta(hours=24)).strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute("SELECT COUNT(DISTINCT user_id) FROM activity_log WHERE timestamp >= ?", (cutoff_24h,))
        active_listeners = cursor.fetchone()[0]

        # 3. Server Load (latest)
        cursor.execute("SELECT cpu_load_percent FROM server_metrics ORDER BY timestamp DESC LIMIT 1")
        server_load_res = cursor.fetchone()
        server_load = server_load_res[0] if server_load_res else 0.0

        # 4. New Signups (last 24h)
        cutoff_24h_date = (datetime.now() - timedelta(hours=24)).strftime('%Y-%m-%d')
        cursor.execute("SELECT COUNT(user_id) FROM users WHERE signup_date >= ?", (cutoff_24h_date,))
        new_signups = cursor.fetchone()[0]
        
        return {
            "total_users": total_users,
            "active_listeners": active_listeners,
            "server_load": server_load,
            "new_signups": new_signups
        }

    # --- NEW: Function to fetch top 5 songs ---
    def fetch_popular_songs(self):
        """Fetches the top 5 most played songs."""
        cursor = self.db_conn.cursor()
        
        # This query joins activity_log with songs,
        # counts the plays for each song,
        # groups them, orders by play count, and takes the top 5.
        query = """
            SELECT 
                s.title, 
                s.artist, 
                COUNT(al.log_id) as play_count
            FROM activity_log al
            JOIN songs s ON al.song_id = s.song_id
            GROUP BY s.song_id, s.title, s.artist
            ORDER BY play_count DESC
            LIMIT 5
        """
        cursor.execute(query)
        return cursor.fetchall()

    def fetch_chart_data(self):
        cursor = self.db_conn.cursor()
        cutoff_7d = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S')
        cutoff_7d_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')

        # Chart 1: Average Listening Time
        cursor.execute("""
            SELECT date(timestamp) as day, AVG(listen_duration_minutes)
            FROM activity_log WHERE timestamp >= ?
            GROUP BY day ORDER BY day
        """, (cutoff_7d,))
        avg_time_data = cursor.fetchall()

        # Chart 2: Active Users
        cursor.execute("""
            SELECT date(timestamp) as day, COUNT(DISTINCT user_id)
            FROM activity_log WHERE timestamp >= ?
            GROUP BY day ORDER BY day
        """, (cutoff_7d,))
        active_user_data = cursor.fetchall()
        
        # Chart 3: New Signups
        cursor.execute("""
            SELECT signup_date as day, COUNT(user_id)
            FROM users WHERE signup_date >= ?
            GROUP BY day ORDER BY day
        """, (cutoff_7d_date,))
        new_signup_data = cursor.fetchall()
        
        return avg_time_data, active_user_data, new_signup_data

    def create_charts(self):
        chart_bg = '#ffffff'
        
        # Chart 1: Average Listening Time
        self.fig1 = Figure(figsize=(5, 4), dpi=100, facecolor=chart_bg)
        self.ax1 = self.fig1.add_subplot(111)
        self.canvas1 = FigureCanvasTkAgg(self.fig1, master=self.chart_container)
        self.canvas1.get_tk_widget().config(highlightbackground='#cccccc', highlightthickness=1)
        self.canvas1.get_tk_widget().grid(row=0, column=0, padx=5, pady=5, sticky='nsew')

        # Chart 2: Active Users
        self.fig2 = Figure(figsize=(5, 4), dpi=100, facecolor=chart_bg)
        self.ax2 = self.fig2.add_subplot(111)
        self.canvas2 = FigureCanvasTkAgg(self.fig2, master=self.chart_container)
        self.canvas2.get_tk_widget().config(highlightbackground='#cccccc', highlightthickness=1)
        self.canvas2.get_tk_widget().grid(row=0, column=1, padx=5, pady=5, sticky='nsew')
        
        # Chart 3: New Signups
        self.fig3 = Figure(figsize=(10, 4), dpi=100, facecolor=chart_bg)
        self.ax3 = self.fig3.add_subplot(111)
        self.canvas3 = FigureCanvasTkAgg(self.fig3, master=self.chart_container)
        self.canvas3.get_tk_widget().config(highlightbackground='#cccccc', highlightthickness=1)
        self.canvas3.get_tk_widget().grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky='nsew')

    def refresh_all_data(self):
        
        # 1. Update KPIs
        try:
            kpi_data = self.fetch_kpi_data()
            self.total_users_var.set(f"{kpi_data['total_users']:,}")
            self.active_listeners_var.set(f"{kpi_data['active_listeners']:,}")
            self.server_load_var.set(f"{kpi_data['server_load']:.1f}%")
            self.new_signups_var.set(f"{kpi_data['new_signups']:,}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to fetch KPI data: {e}")

        # 2. Update Charts
        try:
            avg_time, active_users, new_signups = self.fetch_chart_data()
            formatter = mdates.DateFormatter('%m-%d')
            
            # --- Update Chart 1 (Avg. Time) ---
            self.ax1.clear()
            if avg_time:
                dates1 = [datetime.strptime(d[0], '%Y-%m-%d') for d in avg_time]
                values1 = [d[1] for d in avg_time]
                self.ax1.plot(dates1, values1, marker='o', linestyle='-', color='#007bff')
            self.ax1.set_title("Average Listening Time (Last 7 Days)")
            self.ax1.set_ylabel("Minutes")
            self.ax1.xaxis.set_major_formatter(formatter)
            self.ax1.grid(True, linestyle='--', alpha=0.6)
            self.fig1.tight_layout(pad=2.0)
            self.fig1.autofmt_xdate()
            self.canvas1.draw()

            # --- Update Chart 2 (Active Users) ---
            self.ax2.clear()
            if active_users:
                dates2 = [datetime.strptime(d[0], '%Y-%m-%d') for d in active_users]
                values2 = [d[1] for d in active_users]
                self.ax2.bar(dates2, values2, color='#28a745', width=0.6)
            self.ax2.set_title("Active Users (Last 7 Days)")
            self.ax2.set_ylabel("Unique Users")
            self.ax2.xaxis.set_major_formatter(formatter)
            self.ax2.grid(True, linestyle='--', alpha=0.6, axis='y')
            self.fig2.tight_layout(pad=2.0)
            self.fig2.autofmt_xdate()
            self.canvas2.draw()
            
            # --- Update Chart 3 (New Signups) ---
            self.ax3.clear()
            if new_signups:
                dates3 = [datetime.strptime(d[0], '%Y-%m-%d') for d in new_signups]
                values3 = [d[1] for d in new_signups]
                self.ax3.plot(dates3, values3, marker='x', linestyle='--', color='#dc3545')
                self.ax3.fill_between(dates3, values3, color='#dc3545', alpha=0.1)
            self.ax3.set_title("New Signups (Last 7 Days)")
            self.ax3.set_ylabel("New Users")
            self.ax3.xaxis.set_major_formatter(formatter)
            self.ax3.grid(True, linestyle='--', alpha=0.6)
            self.fig3.tight_layout(pad=2.0)
            self.fig3.autofmt_xdate()
            self.canvas3.draw()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update charts: {e}")

        # --- NEW: 3. Update Popular Songs ---
        try:
            popular_songs = self.fetch_popular_songs()
            for i in range(5):
                if i < len(popular_songs):
                    title, artist, plays = popular_songs[i]
                    # Format the string to show in the label
                    song_text = f"{title} - {artist} ({plays} plays)"
                    self.popular_song_vars[i].set(song_text)
                else:
                    self.popular_song_vars[i].set("--") # Clear if fewer than 5 songs
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update popular songs: {e}")

    # --- Control Panel Button Callbacks ---

    def show_settings(self):
        messagebox.showinfo("Settings", "Settings panel would open here.")

    def show_menu(self):
        messagebox.showinfo("Menu", "Main application menu would open here.")

    def on_closing(self):
        if self.db_conn:
            self.db_conn.close()
        self.root.destroy()

# --- Main execution ---
if __name__ == "__main__":
    root = tk.Tk()
    app = MusicDashboardApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()