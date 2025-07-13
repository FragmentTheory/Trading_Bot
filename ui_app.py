import tkinter as tk
from tkinter import ttk
import pandas as pd
from tkinter.scrolledtext import ScrolledText
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import subprocess
import threading
import sys
import socket
import os
import csv

class RoundedScrolledText(tk.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg="#0D1117")

        style = ttk.Style()
        style.theme_use('default')
        style.configure("Vertical.TScrollbar",
                        gripcount=0,
                        background="#60666C",
                        darkcolor="#60666C",
                        lightcolor="#60666C",
                        troughcolor="#161B22",
                        bordercolor="#161B22",
                        arrowcolor="white")

        self.canvas = tk.Canvas(self, bg="#0D1117", highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self._on_scroll, style="Vertical.TScrollbar")
        self.scrollable_frame = tk.Frame(self.canvas, bg="#161B22")

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas_frame = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        self.scrollbar.pack(side="right", fill="y")

        self.text = tk.Text(
            self.scrollable_frame,
            wrap="word",
            bg="#161B22",
            fg="#F0F6FC",
            insertbackground="white",
            relief="flat",
            font=("Fira Code", 12),
            yscrollcommand=self.scrollbar.set
        )
        self.text.pack(fill="both", expand=True)
        self.text.config(state=tk.DISABLED)

        self.bind("<Configure>", self._resize_canvas)
        self.text.bind("<MouseWheel>", self._on_mousewheel)

    def _resize_canvas(self, event):
        self.canvas.itemconfig(self.canvas_frame, width=event.width - 20, height=event.height - 20)

    def _on_scroll(self, *args):
        self.text.yview(*args)

    def _on_mousewheel(self, event):
        self.text.yview_scroll(int(-1 * (event.delta / 120)), "units")
        return "break"

    def insert(self, index, text):
        self.text.config(state=tk.NORMAL)
        self.text.insert(index, text)
        self.text.see(tk.END)
        self.text.config(state=tk.DISABLED)

class BotApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Trading Bot UI")
        self.root.configure(bg="#0D1117")
        self.root.minsize(720, 480)

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True)

        self.terminal_tab = tk.Frame(self.notebook, bg="#0D1117")
        self.notebook.add(self.terminal_tab, text="Terminal")

        self.overview_tab = tk.Frame(self.notebook, bg="#0D1117")
        self.notebook.add(self.overview_tab, text="Overview")

        self.tradelog_tab = tk.Frame(self.notebook, bg="#0D1117")
        self.notebook.add(self.tradelog_tab, text="Trade Log")

        self.setup_terminal_tab()
        self.setup_overview_tab()
        self.setup_tradelog_tab()
        self.check_connection()

    def setup_terminal_tab(self):
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        header_frame = tk.Frame(self.terminal_tab, bg="#0D1117")
        header_frame.pack(fill="x")

        self.header = tk.Label(
            header_frame,
            text="Trading Bot Terminal",
            font=("Helvetica", 18, "bold"),
            fg="#58A6FF",
            bg="#0D1117"
        )
        self.header.pack(side="top", pady=10)

        self.wifi_status = tk.Label(
            header_frame,
            text="Checking internet...",
            font=("Helvetica", 10),
            fg="white",
            bg="#0D1117"
        )
        self.wifi_status.pack(side="right", padx=20)

        self.terminal_frame = RoundedScrolledText(self.terminal_tab)
        self.terminal_frame.pack(fill="both", expand=True, padx=20, pady=10)

        self.button_frame = tk.Frame(self.terminal_tab, bg="#0D1117")
        self.button_frame.pack(pady=10)

        style = ttk.Style()
        style.configure("Start.TButton",
                        padding=6,
                        relief="flat",
                        background="#238636",
                        foreground="#00FF00",
                        font=("Helvetica", 12, "bold"),
                        borderwidth=0)
        style.map("Start.TButton",
                  background=[("!disabled", "#238636"), ("disabled", "#1E4729")],
                  foreground=[("!disabled", "#00FF00")])

        style.configure("Stop.TButton",
                        padding=6,
                        relief="flat",
                        background="#DA3633",
                        foreground="#FF4444",
                        font=("Helvetica", 12, "bold"),
                        borderwidth=0)
        style.map("Stop.TButton",
                  background=[("!disabled", "#DA3633"), ("disabled", "#5E1E1B")],
                  foreground=[("!disabled", "#FF4444"), ("disabled", "#FF8888")])

        self.start_button = ttk.Button(
            self.button_frame,
            text="▶ Start Bot",
            command=self.start_bot,
            style="Start.TButton"
        )
        self.start_button.pack(side="left", padx=10, ipadx=10, ipady=4)

        self.stop_button = ttk.Button(
            self.button_frame,
            text="⏹ Stop Bot",
            command=self.stop_bot,
            style="Stop.TButton"
        )
        self.stop_button.pack(side="left", padx=10, ipadx=10, ipady=4)
        self.stop_button.state(["disabled"])

        self.process = None

    def setup_overview_tab(self):
        tk.Label(self.overview_tab, text="Overview Page Coming Soon...", bg="#0D1117", fg="white", font=("Helvetica", 14)).pack(pady=20)

    def setup_tradelog_tab(self):
        self.tradelog_text = RoundedScrolledText(self.tradelog_tab)
        self.tradelog_text.pack(fill="both", expand=True, padx=20, pady=10)
        self.load_trade_log()
        self.display_trade_chart()

    def load_trade_log(self):
        filepath = os.path.join(os.getcwd(), "trade_log.csv")
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8", errors="replace") as file:
                reader = csv.reader(file)
                for row in reader:
                    self.tradelog_text.insert(tk.END, "\t".join(row) + "\n")
        else:
            self.tradelog_text.insert(tk.END, "No trade log found.")

    # ⬇️ Paste this immediately after the method above
    def display_trade_chart(self):
        filepath = os.path.join(os.getcwd(), "trade_log.csv")
        if os.path.exists(filepath):
            df = pd.read_csv(filepath)
            if 'timestamp' in df.columns and 'notional' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
                df = df.dropna(subset=['timestamp'])
                df['date'] = df['timestamp'].dt.date
                summary = df.groupby('date')['notional'].sum()

                fig, ax = plt.subplots(figsize=(5, 3), dpi=100)
                summary.plot(kind='bar', ax=ax, color='#58A6FF')
                ax.set_title("Trade Volume by Date", color="white")
                ax.set_xlabel("Date", color="white")
                ax.set_ylabel("Notional ($)", color="white")
                ax.tick_params(axis='x', labelrotation=45, labelcolor="white")
                ax.tick_params(axis='y', labelcolor="white")
                fig.patch.set_facecolor("#0D1117")
                ax.set_facecolor("#161B22")

                canvas = FigureCanvasTkAgg(fig, master=self.tradelog_tab)
                canvas.draw()
                canvas.get_tk_widget().pack(pady=10)

    def check_connection(self):
        def check():
            try:
                socket.create_connection(("8.8.8.8", 53), timeout=3)
                self.wifi_status.config(text="🌐 Connected")
            except:
                self.wifi_status.config(text="❌ No Internet")
            self.root.after(10000, self.check_connection)
        threading.Thread(target=check, daemon=True).start()

    def start_bot(self):
        self.log("\n🚀 Starting the bot...\n")
        self.start_button.state(["disabled"])
        self.stop_button.state(["!disabled"])

        def run():
            self.process = subprocess.Popen(
                [sys.executable, "main.py"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                errors="replace"
            )
            self.log("🔧 Bot process launched. Listening for output...\n")
            for line in self.process.stdout:
                self.log(f"📢 {line}")
            self.process.wait()
            self.log("\n✅ Bot process ended.\n")

        threading.Thread(target=run, daemon=True).start()

    def stop_bot(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self.log("\n⛔ Bot was stopped by the user.\n")
        self.start_button.state(["!disabled"])
        self.stop_button.state(["disabled"])

    def log(self, message):
        self.terminal_frame.insert(tk.END, message)

if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("1000x700")
    app = BotApp(root)
    root.mainloop()
