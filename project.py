import tkinter as tk
from tkinter import ttk
import random
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Patch
from collections import deque

class Flight:
    def __init__(self, flight_id, airline, arrival_time, operation, required_runway_time, fuel_remaining, priority="normal"):
        self.flight_id = flight_id
        self.airline = airline
        self.arrival_time = arrival_time
        self.operation = operation
        self.required_runway_time = required_runway_time
        self.fuel_remaining = fuel_remaining
        self.priority = priority
        self.status = "waiting"
        self.start_time = None
        self.completion_time = None
        self.remaining_time = required_runway_time
        self.waiting_time = 0
        self.runway_assigned = None

    def get_priority_value(self):
        priority_map = {"emergency": 4, "low_fuel": 3, "vip": 2, "normal": 1}
        return priority_map.get(self.priority, 1)

class Runway:
    def __init__(self, runway_id):
        self.runway_id = runway_id
        self.is_available = True
        self.current_flight = None
        self.total_utilization = 0

class AirportScheduler:
    def __init__(self):
        self.flights = []
        self.runways = [Runway(i) for i in range(3)]
        self.completed_flights = []
        self.current_time = 0
        self.scheduling_mode = "FCFS"
        self.time_quantum = 5
        self.is_paused = False
        self.flight_counter = 1
        self.deadlock_events = []
        self.separation_time = 2
        self.last_runway_use = {i: -self.separation_time for i in range(3)}

    def add_flight(self, airline, operation, required_time, fuel, priority="normal"):
        flight = Flight(
            f"FL{self.flight_counter:03d}",
            airline,
            self.current_time,
            operation,
            required_time,
            fuel,
            priority
        )
        self.flights.append(flight)
        self.flight_counter += 1
        return flight

    def update_priorities(self):
        for flight in self.flights:
            if flight.status == "waiting":
                if flight.fuel_remaining < 20 and flight.priority != "emergency":
                    flight.priority = "low_fuel"
                elif flight.fuel_remaining < 10:
                    flight.priority = "emergency"

    def detect_deadlock(self):
        waiting_flights = [f for f in self.flights if f.status == "waiting"]
        if len(waiting_flights) >= 7:
            emergency_count = sum(1 for f in waiting_flights if f.priority == "emergency")
            if emergency_count >= 3:
                self.deadlock_events.append({
                    "time": self.current_time,
                    "waiting": len(waiting_flights),
                    "emergency": emergency_count
                })
                return True
        return False

    def allocate_runway_fcfs(self):
        waiting_flights = sorted([f for f in self.flights if f.status == "waiting"],
                                key=lambda x: x.arrival_time)
        for flight in waiting_flights:
            for runway in self.runways:
                if runway.is_available and (self.current_time - self.last_runway_use[runway.runway_id]) >= self.separation_time:
                    runway.is_available = False
                    runway.current_flight = flight
                    flight.status = "active"
                    flight.start_time = self.current_time
                    flight.runway_assigned = runway.runway_id
                    flight.waiting_time = self.current_time - flight.arrival_time
                    self.last_runway_use[runway.runway_id] = self.current_time
                    break

    def allocate_runway_priority(self):
        waiting_flights = sorted([f for f in self.flights if f.status == "waiting"],
                                key=lambda x: (-x.get_priority_value(), x.arrival_time))
        for flight in waiting_flights:
            if flight.priority == "emergency":
                for runway in self.runways:
                    if runway.current_flight and runway.current_flight.priority != "emergency":
                        preempted = runway.current_flight
                        preempted.status = "waiting"
                        preempted.remaining_time = preempted.required_runway_time - (self.current_time - preempted.start_time)
                        if preempted.remaining_time <= 0:
                            preempted.remaining_time = 1
                        runway.current_flight = flight
                        flight.status = "active"
                        flight.start_time = self.current_time
                        flight.runway_assigned = runway.runway_id
                        flight.waiting_time = self.current_time - flight.arrival_time
                        return
            for runway in self.runways:
                if runway.is_available and (self.current_time - self.last_runway_use[runway.runway_id]) >= self.separation_time:
                    runway.is_available = False
                    runway.current_flight = flight
                    flight.status = "active"
                    flight.start_time = self.current_time
                    flight.runway_assigned = runway.runway_id
                    flight.waiting_time = self.current_time - flight.arrival_time
                    self.last_runway_use[runway.runway_id] = self.current_time
                    break

    def allocate_runway_round_robin(self):
        waiting_flights = [f for f in self.flights if f.status == "waiting"]
        for flight in waiting_flights:
            for runway in self.runways:
                if runway.is_available and (self.current_time - self.last_runway_use[runway.runway_id]) >= self.separation_time:
                    runway.is_available = False
                    runway.current_flight = flight
                    flight.status = "active"
                    flight.start_time = self.current_time
                    flight.runway_assigned = runway.runway_id
                    if flight.waiting_time == 0:
                        flight.waiting_time = self.current_time - flight.arrival_time
                    self.last_runway_use[runway.runway_id] = self.current_time
                    break

    def allocate_runway_cfs(self):
        waiting_flights = [f for f in self.flights if f.status == "waiting"]

        for flight in waiting_flights:
            if flight.priority == "emergency":
                for runway in self.runways:
                    if (runway.is_available or
                        (runway.current_flight and runway.current_flight.priority != "emergency")):

                        if runway.current_flight and runway.current_flight.priority != "emergency":
                            preempted = runway.current_flight
                            preempted.status = "waiting"
                            elapsed = self.current_time - preempted.start_time
                            preempted.remaining_time = preempted.required_runway_time - elapsed
                            if preempted.remaining_time <= 0:
                                preempted.remaining_time = 1
                            runway.current_flight = None
                            runway.is_available = True

                        runway.is_available = False
                        runway.current_flight = flight
                        flight.status = "active"
                        flight.start_time = self.current_time
                        flight.runway_assigned = runway.runway_id
                        flight.waiting_time = self.current_time - flight.arrival_time
                        self.last_runway_use[runway.runway_id] = self.current_time
                        return

        sorted_flights = sorted(waiting_flights,
                                key=lambda f: (f.required_runway_time,
                                             -f.get_priority_value(),
                                             f.arrival_time))

        for flight in sorted_flights:
            for runway in self.runways:
                if runway.is_available and (self.current_time - self.last_runway_use[runway.runway_id]) >= self.separation_time:
                    runway.is_available = False
                    runway.current_flight = flight
                    flight.status = "active"
                    flight.start_time = self.current_time
                    flight.runway_assigned = runway.runway_id
                    flight.waiting_time = self.current_time - flight.arrival_time
                    self.last_runway_use[runway.runway_id] = self.current_time
                    return

    def update_simulation(self):
        if self.is_paused:
            return
        self.current_time += 1
        self.update_priorities()

        for runway in self.runways:
            if runway.current_flight:
                elapsed = self.current_time - runway.current_flight.start_time
                flight = runway.current_flight

                if self.scheduling_mode == "Round Robin":
                    if elapsed >= self.time_quantum and flight.remaining_time > self.time_quantum:
                        flight.remaining_time -= self.time_quantum
                        flight.status = "waiting"
                        runway.current_flight = None
                        runway.is_available = True
                        runway.total_utilization += self.time_quantum
                        continue

                if elapsed >= flight.remaining_time:
                    flight.status = "completed"
                    flight.completion_time = self.current_time
                    self.completed_flights.append(flight)
                    self.flights.remove(flight)
                    runway.current_flight = None
                    runway.is_available = True
                    runway.total_utilization += flight.remaining_time

        if self.scheduling_mode == "FCFS":
            self.allocate_runway_fcfs()
        elif self.scheduling_mode == "Priority Scheduling":
            self.allocate_runway_priority()
        elif self.scheduling_mode == "Round Robin":
            self.allocate_runway_round_robin()
        elif self.scheduling_mode == "CFS":
            self.allocate_runway_cfs()

        self.detect_deadlock()

    def get_metrics(self):
        if not self.completed_flights:
            return {"avg_waiting_time": 0, "avg_turnaround_time": 0, "runway_utilization": 0,
                    "completed": 0, "waiting": len(self.flights), "deadlocks": len(self.deadlock_events)}

        avg_waiting = sum(f.waiting_time for f in self.completed_flights) / len(self.completed_flights)
        avg_turnaround = sum((f.completion_time - f.arrival_time) for f in self.completed_flights) / len(self.completed_flights)
        total_util = sum(r.total_utilization for r in self.runways)
        runway_util = (total_util / (self.current_time * len(self.runways)) * 100) if self.current_time > 0 else 0

        return {
            "avg_waiting_time": round(avg_waiting, 2),
            "avg_turnaround_time": round(avg_turnaround, 2),
            "runway_utilization": round(runway_util, 2),
            "completed": len(self.completed_flights),
            "waiting": len([f for f in self.flights if f.status == "waiting"]),
            "deadlocks": len(self.deadlock_events)
        }

class ModernButton(tk.Canvas):
    def __init__(self, parent, text, command, color="#3498db", width=120, height=40):
        super().__init__(parent, width=width, height=height, highlightthickness=0, bg=parent.cget('bg'))
        self.command = command
        self.color = color
        self.text = text
        self.create_rounded_rect(2, 2, width-2, height-2, 10, fill=color, tags="bg")
        self.create_text(width//2, height//2, text=text, fill="white", font=("Segoe UI", 10, "bold"), tags="text")
        self.bind("<Button-1>", lambda e: self.command())
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)

    def create_rounded_rect(self, x1, y1, x2, y2, radius, **kwargs):
        points = [
            x1+radius, y1, x2-radius, y1, x2, y1,
            x2, y1+radius, x2, y2-radius, x2, y2,
            x2-radius, y2, x1+radius, y2, x1, y2,
            x1, y2-radius, x1, y1+radius, x1, y1
        ]
        return self.create_polygon(points, smooth=True, **kwargs)

    def on_enter(self, e):
        self.itemconfig("bg", fill=self.lighten_color(self.color))

    def on_leave(self, e):
        self.itemconfig("bg", fill=self.color)

    def lighten_color(self, color):
        r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
        return f"#{min(255,int(r*1.2)):02x}{min(255,int(g*1.2)):02x}{min(255,int(b*1.2)):02x}"

class AirportSchedulerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Airport Runway Scheduler - with CFS")
        self.root.geometry("1400x900")
        self.root.configure(bg="#ecf0f1")
        self.scheduler = AirportScheduler()
        self.animation_running = True
        self.last_flight_state = None
        self.gantt_shown = False
        self.setup_ui()
        self.generate_sample_flights()
        self.animate()

    #############################################################
    # UI CODE BELOW — EXACTLY SAME AS YOUR ORIGINAL (UNCHANGED) #
    #############################################################

    def setup_ui(self):
        header = tk.Frame(self.root, bg="#2c3e50", height=80)
        header.pack(fill=tk.X); header.pack_propagate(False)
        tk.Label(header, text="Airport Runway Scheduler", font=("Segoe UI", 24, "bold"), fg="white", bg="#2c3e50").pack(pady=20)

        main = tk.Frame(self.root, bg="#ecf0f1")
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        left = tk.Frame(main, bg="white", relief=tk.RAISED, bd=2, width=320)
        left.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 5)); left.pack_propagate(False)

        ctrl = tk.LabelFrame(left, text="Control Panel", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50", padx=10, pady=10)
        ctrl.pack(fill=tk.X, padx=10, pady=10)

        tk.Label(ctrl, text="Scheduling Mode:", font=("Segoe UI", 10), bg="white").pack(anchor=tk.W)
        self.mode_var = tk.StringVar(value="FCFS")
        modes = ["FCFS", "Priority Scheduling", "Round Robin", "CFS"]
        display_names = ["FCFS", "Priority Scheduling", "Round Robin", "CFS (Completely Fair)"]
        for mode, name in zip(modes, display_names):
            tk.Radiobutton(ctrl, text=name, variable=self.mode_var, value=mode, font=("Segoe UI", 9), bg="white", command=self.change_mode).pack(anchor=tk.W)

        tk.Label(ctrl, text="Time Quantum (RR):", font=("Segoe UI", 10), bg="white").pack(anchor=tk.W, pady=(10, 0))
        self.quantum_var = tk.IntVar(value=5)
        tk.Spinbox(ctrl, from_=3, to=10, textvariable=self.quantum_var, font=("Segoe UI", 9), width=10, command=self.update_quantum).pack(anchor=tk.W)

        btn_frame = tk.Frame(ctrl, bg="white")
        btn_frame.pack(fill=tk.X, pady=10)
        self.pause_btn = ModernButton(btn_frame, "Pause", self.toggle_pause, "#e74c3c")
        self.pause_btn.pack(side=tk.LEFT, padx=2)
        ModernButton(btn_frame, "+ Flight", self.add_flight_dialog, "#27ae60").pack(side=tk.LEFT, padx=2)

        metrics = tk.LabelFrame(left, text="Performance Metrics", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50", padx=10, pady=10)
        metrics.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.metrics_labels = {}
        for label, key in [("Current Time:", "time"), ("Avg Waiting:", "wait"), ("Avg Turnaround:", "turn"),
                          ("Utilization:", "util"), ("Completed:", "comp"), ("Waiting:", "waiting"), ("Deadlocks:", "dead")]:
            f = tk.Frame(metrics, bg="white"); f.pack(fill=tk.X, pady=5)
            tk.Label(f, text=label, font=("Segoe UI", 10), bg="white", fg="#34495e").pack(side=tk.LEFT)
            v = tk.Label(f, text="0", font=("Segoe UI", 10, "bold"), bg="white", fg="#2c3e50"); v.pack(side=tk.RIGHT)
            self.metrics_labels[key] = v

        center = tk.Frame(main, bg="white", relief=tk.RAISED, bd=2)
        center.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        tk.Label(center, text="Flight Queue", font=("Segoe UI", 14, "bold"), bg="#3498db", fg="white", pady=10).pack(fill=tk.X)
        self.queue_canvas = tk.Canvas(center, bg="white", highlightthickness=0)
        scroll = ttk.Scrollbar(center, orient=tk.VERTICAL, command=self.queue_canvas.yview)
        self.queue_frame = tk.Frame(self.queue_canvas, bg="white")
        self.queue_canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y); self.queue_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.queue_canvas.create_window((0, 0), window=self.queue_frame, anchor=tk.NW)
        self.queue_frame.bind("<Configure>", lambda e: self.queue_canvas.configure(scrollregion=self.queue_canvas.bbox("all")))

        right = tk.Frame(main, bg="white", relief=tk.RAISED, bd=2)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))
        tk.Label(right, text="Runway Timeline", font=("Segoe UI", 14, "bold"), bg="#9b59b6", fg="white", pady=10).pack(fill=tk.X)
        self.timeline = tk.Canvas(right, bg="#f8f9fa", highlightthickness=0)
        self.timeline.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def change_mode(self):
        self.scheduler.scheduling_mode = self.mode_var.get()
        self.show_alert(f"Mode: {self.mode_var.get()}", "info")

    def update_quantum(self):
        self.scheduler.time_quantum = self.quantum_var.get()

    def toggle_pause(self):
        self.scheduler.is_paused = not self.scheduler.is_paused
        self.pause_btn.itemconfig("text", text="Resume" if self.scheduler.is_paused else "Pause")
        self.show_alert("Paused" if self.scheduler.is_paused else "Resumed", "warning" if self.scheduler.is_paused else "success")

    def add_flight_dialog(self):
        d = tk.Toplevel(self.root); d.title("Add Flight"); d.geometry("350x400"); d.configure(bg="white"); d.transient(self.root); d.grab_set()
        tk.Label(d, text="Add New Flight", font=("Segoe UI", 14, "bold"), bg="white").pack(pady=10)
        f = tk.Frame(d, bg="white"); f.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)
        fields = {}
        tk.Label(f, text="Airline:", bg="white", font=("Segoe UI", 10)).pack(anchor=tk.W)
        fields['airline'] = tk.Entry(f, font=("Segoe UI", 10)); fields['airline'].pack(fill=tk.X, pady=(0,10)); fields['airline'].insert(0, random.choice(["Delta", "United", "Emirates"]))
        tk.Label(f, text="Operation:", bg="white", font=("Segoe UI", 10)).pack(anchor=tk.W)
        fields['op'] = ttk.Combobox(f, values=["landing", "takeoff"], font=("Segoe UI", 10), state="readonly"); fields['op'].set("landing"); fields['op'].pack(fill=tk.X, pady=(0,10))
        tk.Label(f, text="Time (min):", bg="white", font=("Segoe UI", 10)).pack(anchor=tk.W)
        fields['time'] = tk.Spinbox(f, from_=5, to=20, font=("Segoe UI", 10)); fields['time'].pack(fill=tk.X, pady=(0,10))
        tk.Label(f, text="Fuel (%):", bg="white", font=("Segoe UI", 10)).pack(anchor=tk.W)
        fields['fuel'] = tk.Spinbox(f, from_=10, to=100, font=("Segoe UI", 10)); fields['fuel'].insert(0, "50"); fields['fuel'].pack(fill=tk.X, pady=(0,10))
        tk.Label(f, text="Priority:", bg="white", font=("Segoe UI", 10)).pack(anchor=tk.W)
        fields['pri'] = ttk.Combobox(f, values=["normal", "vip", "low_fuel", "emergency"], font=("Segoe UI", 10), state="readonly"); fields['pri'].set("normal"); fields['pri'].pack(fill=tk.X, pady=(0,10))
        def submit():
            flight = self.scheduler.add_flight(fields['airline'].get(), fields['op'].get(), int(fields['time'].get()), int(fields['fuel'].get()), fields['pri'].get())
            d.destroy(); self.show_alert(f"{flight.flight_id} added", "success")
        ModernButton(d, "Add Flight", submit, "#27ae60", 150).pack(pady=10)

    def show_alert(self, msg, atype="info"):
        colors = {"info": "#3498db", "success": "#27ae60", "warning": "#f39c12", "error": "#e74c3c"}
        alert = tk.Toplevel(self.root); alert.overrideredirect(True); alert.configure(bg=colors.get(atype, "#3498db"))
        tk.Label(alert, text=msg, font=("Segoe UI", 11), bg=colors.get(atype, "#3498db"), fg="white", padx=20, pady=15).pack()
        x = self.root.winfo_x() + self.root.winfo_width()//2 - 150; y = self.root.winfo_y() + 100
        alert.geometry(f"+{x}+{y}"); alert.after(2000, alert.destroy)

    def generate_sample_flights(self):
        airlines = ["Delta", "United", "Emirates", "Lufthansa", "Air France"]
        for _ in range(8):
            self.scheduler.add_flight(random.choice(airlines), random.choice(["landing", "takeoff"]),
                                    random.randint(5,15), random.randint(30,100),
                                    random.choice(["normal", "normal", "vip", "low_fuel"]))

    def update_queue_display(self):
        current_state = {(f.flight_id, f.status, f.priority, f.remaining_time) for f in self.scheduler.flights}
        if current_state == self.last_flight_state: return
        self.last_flight_state = current_state
        for w in self.queue_frame.winfo_children(): w.destroy()
        colors = {"emergency": "#e74c3c", "low_fuel": "#e67e22", "vip": "#9b59b6", "normal": "#27ae60"}
        active = [f for f in self.scheduler.flights if f.status == "active"]
        waiting = [f for f in self.scheduler.flights if f.status == "waiting"]
        if active:
            tk.Label(self.queue_frame, text="Active Flights", font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50").pack(pady=(10,5))
            for f in active: self.create_card(f, colors[f.priority], True)
        if waiting:
            tk.Label(self.queue_frame, text="Waiting Queue", font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50").pack(pady=(10,5))
            for f in waiting: self.create_card(f, colors[f.priority], False)

    def create_card(self, flight, color, active):
        card = tk.Frame(self.queue_frame, bg=color); card.pack(fill=tk.X, padx=10, pady=5)
        inner = tk.Frame(card, bg="white"); inner.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        top = tk.Frame(inner, bg="white"); top.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(top, text=flight.flight_id, font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50").pack(side=tk.LEFT)
        tk.Label(top, text=f"RWY {flight.runway_assigned}" if active else "WAITING", font=("Segoe UI", 9), bg=color, fg="white", padx=8, pady=2).pack(side=tk.RIGHT)
        mid = tk.Frame(inner, bg="white"); mid.pack(fill=tk.X, padx=10, pady=2)
        tk.Label(mid, text=f"{flight.airline} | {flight.operation.title()}", font=("Segoe UI", 9), bg="white", fg="#7f8c8d").pack(side=tk.LEFT)
        bot = tk.Frame(inner, bg="white"); bot.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(bot, text=f"{flight.remaining_time}m left", font=("Segoe UI", 8), bg="white", fg="#34495e").pack(side=tk.LEFT, padx=(0,10))
        tk.Label(bot, text=f"Fuel: {flight.fuel_remaining}%", font=("Segoe UI", 8), bg="white", fg="#34495e").pack(side=tk.LEFT, padx=(0,10))
        tk.Label(bot, text=f"{flight.priority.upper()}", font=("Segoe UI", 8, "bold"), bg="white", fg=color).pack(side=tk.LEFT)

    def update_timeline(self):
        self.timeline.delete("all")
        w, h = self.timeline.winfo_width(), self.timeline.winfo_height()
        if w < 100 or h < 100: return
        rh = (h - 60) // 3
        colors = {"emergency": "#e74c3c", "low_fuel": "#e67e22", "vip": "#9b59b6", "normal": "#27ae60"}
        for idx, runway in enumerate(self.scheduler.runways):
            y = 50 + idx * rh
            self.timeline.create_text(20, y + rh//2, text=f"RWY {runway.runway_id}", font=("Segoe UI", 11, "bold"), anchor=tk.W, fill="#2c3e50")
            self.timeline.create_line(100, y + rh//2, w - 20, y + rh//2, fill="#bdc3c7", width=3)
            if runway.current_flight:
                f = runway.current_flight
                progress = min((self.scheduler.current_time - f.start_time) / f.required_runway_time, 1.0)
                bar_w = (w - 140) * progress
                c = colors.get(f.priority, "#27ae60")
                self.timeline.create_rectangle(100, y + 10, 100 + bar_w, y + rh - 10, fill=c, outline="")
                self.timeline.create_text(110, y + rh//2, text=f"{f.flight_id} ({f.remaining_time}m)", font=("Segoe UI", 9), anchor=tk.W, fill="white")

    def update_metrics(self):
        m = self.scheduler.get_metrics()
        self.metrics_labels['time'].config(text=f"{self.scheduler.current_time} min")
        self.metrics_labels['wait'].config(text=f"{m['avg_waiting_time']} min")
        self.metrics_labels['turn'].config(text=f"{m['avg_turnaround_time']} min")
        self.metrics_labels['util'].config(text=f"{m['runway_utilization']}%")
        self.metrics_labels['comp'].config(text=f"{m['completed']}")
        self.metrics_labels['waiting'].config(text=f"{m['waiting']}")
        self.metrics_labels['dead'].config(text=f"{m['deadlocks']}")

    def show_gantt_chart(self):
        gantt_window = tk.Toplevel(self.root)
        gantt_window.title("Gantt Chart - Final Result")
        gantt_window.geometry("1100x700")
        gantt_window.configure(bg="white")

        fig, ax = plt.subplots(figsize=(12, 6))
        colors = {"emergency": "#e74c3c", "low_fuel": "#e67e22", "vip": "#9b59b6", "normal": "#27ae60"}

        for flight in self.scheduler.completed_flights:
            ax.barh(f"Runway {flight.runway_assigned}", flight.completion_time - flight.start_time,
                    left=flight.start_time, height=0.6, color=colors.get(flight.priority, "#95a5a6"), edgecolor="black")
            ax.text(flight.start_time + (flight.completion_time - flight.start_time)/2,
                    f"Runway {flight.runway_assigned}", flight.flight_id,
                    ha="center", va="center", color="white", fontweight="bold", fontsize=9)

        ax.set_xlabel("Time (minutes)", fontsize=12)
        ax.set_ylabel("Runways", fontsize=12)
        ax.set_title(f"Gantt Chart - {self.scheduler.scheduling_mode} Mode\n"
                     f"Avg Waiting: {self.scheduler.get_metrics()['avg_waiting_time']} min | "
                     f"Turnaround: {self.scheduler.get_metrics()['avg_turnaround_time']} min | "
                     f"Utilization: {self.scheduler.get_metrics()['runway_utilization']}% | "
                     f"Deadlocks: {self.scheduler.get_metrics()['deadlocks']}",
                     fontsize=14, fontweight="bold", pad=20)
        ax.grid(True, axis='x', alpha=0.3)

        legend_elements = [Patch(facecolor=v, label=k.capitalize()) for k, v in colors.items()]
        ax.legend(handles=legend_elements, loc="upper right", title="Priority")

        plt.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=gantt_window)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        tk.Button(gantt_window, text="Close", command=gantt_window.destroy, bg="#e74c3c", fg="white", font=("Segoe UI", 10, "bold"), padx=20).pack(pady=10)
        self.show_alert("Simulation Complete! Gantt Chart Shown!", "success")

    def animate(self):
        if not self.animation_running: return
        self.update_queue_display()
        self.update_timeline()
        self.update_metrics()

        if not self.scheduler.is_paused:
            self.scheduler.update_simulation()
            if random.random() < 0.12 and len(self.scheduler.flights) < 18:
                self.scheduler.add_flight(random.choice(["Delta", "United", "Emirates", "Qatar", "Singapore"]),
                                        random.choice(["landing", "takeoff"]),
                                        random.randint(5,18), random.randint(15,100),
                                        random.choice(["normal","normal","normal","vip","low_fuel"]))

        total = self.scheduler.flight_counter - 1
        if len(self.scheduler.completed_flights) == total and total > 0 and not self.gantt_shown:
            self.gantt_shown = True
            self.root.after(2500, self.show_gantt_chart)

        self.root.after(1000, self.animate)

###################################################
# 🔥 MAIN EXECUTION — THIS STARTS THE GUI PROGRAM
###################################################
if __name__ == "__main__":
    root = tk.Tk()
    app = AirportSchedulerGUI(root)
    root.mainloop()
