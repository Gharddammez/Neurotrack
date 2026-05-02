import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from datetime import datetime

class DashboardGUI:
    """Main GUI dashboard for NeuroTrack"""
    
    def __init__(self, app):
        self.app = app
        self.root = tk.Tk()
        self.root.title(f"NeuroTrack Simulator v{app.version}")
        self.root.geometry("1200x800")
        self.root.configure(bg='#1a1a2e')
        
        # Set icon
        try:
            self.root.iconbitmap('icon.ico')
        except:
            pass
        
        self.setup_ui()
        self.update_status_thread = threading.Thread(target=self._update_status, daemon=True)
        self.update_status_thread.start()
    
    def setup_ui(self):
        """Build the GUI interface"""
        # Style
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Dark.TButton', background='#16213e', foreground='white', padding=10)
        style.configure('Success.TButton', background='#0f3460', foreground='white')
        style.configure('Recording.TButton', background='#e94560', foreground='white')
        
        # Main container
        main_frame = tk.Frame(self.root, bg='#1a1a2e')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Header
        header = tk.Label(main_frame, text="NEUROTRACK SIMULATOR", 
                         font=('Arial', 24, 'bold'), bg='#1a1a2e', fg='#e94560')
        header.pack(pady=10)
        
        subtitle = tk.Label(main_frame, text="Ultimate Controller Recording & Replay System",
                           font=('Arial', 10), bg='#1a1a2e', fg='#888')
        subtitle.pack(pady=(0, 20))
        
        # Game selector and control buttons
        game_frame = tk.Frame(main_frame, bg='#1a1a2e')
        game_frame.pack(pady=10)

        tk.Label(game_frame, text="Active Game:", font=('Arial', 10, 'bold'),
                 bg='#1a1a2e', fg='white').pack(side=tk.LEFT, padx=(0, 10))
        self.detected_game_var = tk.StringVar(value=self.app.detect_game())
        self.game_dropdown = ttk.Combobox(game_frame, textvariable=self.detected_game_var,
                                          values=self.app.get_available_games(), state='readonly', width=18)
        self.game_dropdown.pack(side=tk.LEFT)
        tk.Button(game_frame, text="Refresh", command=self.refresh_game,
                  bg='#0f3460', fg='white', padx=10, pady=5).pack(side=tk.LEFT, padx=10)

        control_frame = tk.Frame(main_frame, bg='#1a1a2e')
        control_frame.pack(pady=20)
        
        self.record_btn = tk.Button(control_frame, text="🔴 START RECORDING", 
                                    font=('Arial', 14, 'bold'), bg='#e94560', fg='white',
                                    padx=30, pady=15, command=self.toggle_record)
        self.record_btn.pack(side=tk.LEFT, padx=10)
        
        self.replay_btn = tk.Button(control_frame, text="▶️ REPLAY ROUTE",
                                    font=('Arial', 14, 'bold'), bg='#0f3460', fg='white',
                                    padx=30, pady=15, command=self.show_replay_dialog)
        self.replay_btn.pack(side=tk.LEFT, padx=10)
        
        # Pause button
        self.pause_btn = tk.Button(control_frame, text="⏸️ PAUSE",
                                   font=('Arial', 14, 'bold'), bg='#16213e', fg='white',
                                   padx=30, pady=15, command=self.toggle_pause, state=tk.DISABLED)
        self.pause_btn.pack(side=tk.LEFT, padx=10)
        
        # Stop button
        self.stop_btn = tk.Button(control_frame, text="⬛ STOP",
                                  font=('Arial', 14, 'bold'), bg='#333', fg='white',
                                  padx=30, pady=15, command=self.stop_action, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=10)
        
        # Status display
        status_frame = tk.Frame(main_frame, bg='#16213e', relief=tk.RAISED, bd=2)
        status_frame.pack(fill=tk.X, pady=20)
        
        self.status_label = tk.Label(status_frame, text="Status: IDLE", 
                                     font=('Arial', 12), bg='#16213e', fg='#0f3460')
        self.status_label.pack(side=tk.LEFT, padx=20, pady=10)
        
        self.time_label = tk.Label(status_frame, text="Time: 00:00:00",
                                   font=('Arial', 12), bg='#16213e', fg='#888')
        self.time_label.pack(side=tk.RIGHT, padx=20, pady=10)
        
        # Route library (Netflix style)
        library_frame = tk.LabelFrame(main_frame, text="ROUTE LIBRARY", 
                                      font=('Arial', 12, 'bold'), bg='#1a1a2e', fg='white')
        library_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Create route list with scrollbar
        list_frame = tk.Frame(library_frame, bg='#1a1a2e')
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.route_listbox = tk.Listbox(list_frame, bg='#16213e', fg='white',
                                        font=('Consolas', 10), yscrollcommand=scrollbar.set,
                                        selectmode=tk.SINGLE, height=15)
        self.route_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.route_listbox.yview)
        
        # Refresh route list
        self.routes_cache = []
        self.refresh_route_list()
        
        # Route info panel
        info_frame = tk.Frame(main_frame, bg='#16213e')
        info_frame.pack(fill=tk.X, pady=10)
        
        self.route_info = tk.Label(info_frame, text="Select a route to view details",
                                   font=('Arial', 10), bg='#16213e', fg='#888')
        self.route_info.pack(pady=10)
        
        # Settings button
        settings_btn = tk.Button(main_frame, text="⚙️ SETTINGS",
                                 font=('Arial', 10), bg='#16213e', fg='white',
                                 command=self.show_settings)
        settings_btn.pack(pady=10)
        
        # Bind selection event
        self.route_listbox.bind('<<ListboxSelect>>', self.on_route_select)
    
    def refresh_route_list(self):
        """Refresh the route library display"""
        self.route_listbox.delete(0, tk.END)
        self.routes_cache = self.app.route_manager.get_all_routes()
        
        if not self.routes_cache:
            self.route_listbox.insert(tk.END, "No recorded routes yet. Start recording your first drive!")
            return

        for route in self.routes_cache[:50]:
            duration_mins = route['duration'] / 60
            display = f"[{route['game']}] {route['name'][:20]} - {duration_mins:.1f} min - {route['date'][:10]}"
            self.route_listbox.insert(tk.END, display)
    
    def on_route_select(self, event):
        """Handle route selection"""
        selection = self.route_listbox.curselection()
        if selection:
            route = self.routes_cache[selection[0]]
            route_display = f"{route['name']} ({route['game']}) - {route['duration']:.1f}s"
            self.route_info.config(text=f"Selected: {route_display}")
    
    def toggle_record(self):
        """Start or stop recording"""
        if self.app.current_mode == "idle":
            game_name = self.detected_game_var.get() or 'unknown'
            result = self.app.start_recording(game_name=game_name)
            if result:
                self.record_btn.config(text="🔴 RECORDING...", bg='red')
                self.replay_btn.config(state=tk.DISABLED)
                self.pause_btn.config(state=tk.NORMAL)
                self.stop_btn.config(state=tk.NORMAL)
                self.status_label.config(text=f"Status: RECORDING ({game_name})", fg='red')
            else:
                messagebox.showwarning("Recording", "Unable to start recording. Check controller connection.")
        else:
            self.stop_action()
    
    def show_replay_dialog(self):
        """Show dialog to select route for replay"""
        routes = self.app.route_manager.get_all_routes()
        if not routes:
            messagebox.showinfo("No Routes", "No recorded routes found. Record a drive first!")
            return
        
        # Create selection window
        dialog = tk.Toplevel(self.root)
        dialog.title("Select Route to Replay")
        dialog.geometry("600x400")
        dialog.configure(bg='#1a1a2e')
        
        tk.Label(dialog, text="Available Routes", font=('Arial', 14, 'bold'),
                bg='#1a1a2e', fg='white').pack(pady=10)
        
        listbox = tk.Listbox(dialog, bg='#16213e', fg='white', font=('Consolas', 10))
        listbox.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        for route in routes:
            duration_mins = route['duration'] / 60
            listbox.insert(tk.END, f"{route['name']} - {duration_mins:.1f} min - {route['date']}")
        
        def start_replay():
            selection = listbox.curselection()
            if selection:
                route = routes[selection[0]]
                dialog.destroy()
                self.app.replay_route(route['id'])
                self.record_btn.config(state=tk.DISABLED)
                self.replay_btn.config(state=tk.DISABLED)
                self.pause_btn.config(state=tk.NORMAL)
                self.stop_btn.config(state=tk.NORMAL)
                self.status_label.config(text=f"Status: REPLAYING ({route['game']})", fg='#0f3460')
        
        tk.Button(dialog, text="START REPLAY", command=start_replay,
                 bg='#0f3460', fg='white', padx=20, pady=10).pack(pady=10)
    
    def toggle_pause(self):
        """Pause or resume current operation"""
        if self.app.current_mode in ["recording", "replaying"]:
            if not hasattr(self, '_paused') or not self._paused:
                self.app.pause()
                self._paused = True
                self.pause_btn.config(text="▶️ RESUME", bg='#0f3460')
                self.status_label.config(text=f"Status: {self.app.current_mode.upper()} (PAUSED)", fg='yellow')
            else:
                self.app.resume()
                self._paused = False
                self.pause_btn.config(text="⏸️ PAUSE", bg='#16213e')
                color = 'red' if self.app.current_mode == 'recording' else '#0f3460'
                self.status_label.config(text=f"Status: {self.app.current_mode.upper()}", fg=color)
    
    def stop_action(self):
        """Stop current operation"""
        if self.app.current_mode == "recording":
            result = self.app.stop_recording()
            self.refresh_route_list()
            if result.get('success'):
                if result.get('matched_route_name'):
                    messagebox.showinfo(
                        "Route Saved",
                        f"Recorded route saved and matched an existing route:\n{result['matched_route_name']}"
                    )
                elif result.get('matched_route_id'):
                    messagebox.showinfo(
                        "Route Saved",
                        f"Recorded route saved and matched an existing route (ID: {result['matched_route_id']})."
                    )
                else:
                    messagebox.showinfo("Route Saved", "Recorded route saved as a new route.")
        elif self.app.current_mode == "replaying":
            self.app.replayer.stop()
            self.app.current_mode = "idle"
        
        self.record_btn.config(text="🔴 START RECORDING", bg='#e94560', state=tk.NORMAL)
        self.replay_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.DISABLED, text="⏸️ PAUSE")
        self.stop_btn.config(state=tk.DISABLED)
        self.status_label.config(text="Status: IDLE", fg='#0f3460')
        self._paused = False
    
    def show_settings(self):
        """Show settings dialog"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Settings")
        dialog.geometry("500x400")
        dialog.configure(bg='#1a1a2e')
        
        tk.Label(dialog, text="NeuroTrack Settings", font=('Arial', 14, 'bold'),
                bg='#1a1a2e', fg='white').pack(pady=10)
        
        # Sample rate
        rate_frame = tk.Frame(dialog, bg='#1a1a2e')
        rate_frame.pack(fill=tk.X, padx=20, pady=10)
        tk.Label(rate_frame, text="Recording Rate (Hz):", bg='#1a1a2e', fg='white').pack(side=tk.LEFT)
        rate_var = tk.StringVar(value=str(self.app.settings['sample_rate']))
        rate_entry = tk.Entry(rate_frame, textvariable=rate_var, width=10)
        rate_entry.pack(side=tk.RIGHT)
        
        # Ghost overlay
        ghost_var = tk.BooleanVar(value=self.app.settings['ghost_enabled'])
        tk.Checkbutton(dialog, text="Enable Ghost Overlay", variable=ghost_var,
                      bg='#1a1a2e', fg='white', selectcolor='#1a1a2e').pack(pady=5)
        
        # Auto route detection
        auto_route_var = tk.BooleanVar(value=self.app.settings['auto_detect_route'])
        tk.Checkbutton(dialog, text="Auto Detect Routes", variable=auto_route_var,
                      bg='#1a1a2e', fg='white', selectcolor='#1a1a2e').pack(pady=5)

        auto_game_var = tk.BooleanVar(value=self.app.settings.get('auto_detect_game', True))
        tk.Checkbutton(dialog, text="Auto Detect Game", variable=auto_game_var,
                      bg='#1a1a2e', fg='white', selectcolor='#1a1a2e').pack(pady=5)
        
        # Smoothing
        smooth_var = tk.BooleanVar(value=self.app.settings['smoothing'])
        tk.Checkbutton(dialog, text="Smooth Replay (Remove Jitter)", variable=smooth_var,
                      bg='#1a1a2e', fg='white', selectcolor='#1a1a2e').pack(pady=5)
        
        def save_settings():
            try:
                self.app.settings['sample_rate'] = max(20, int(rate_var.get()))
                self.app.settings['ghost_enabled'] = ghost_var.get()
                self.app.settings['auto_detect_route'] = auto_route_var.get()
                self.app.settings['auto_detect_game'] = auto_game_var.get()
                self.app.settings['smoothing'] = smooth_var.get()
                self.app.save_settings()
                messagebox.showinfo("Settings", "Settings saved!")
                dialog.destroy()
            except ValueError:
                messagebox.showerror("Error", "Invalid sample rate!")
        
        tk.Button(dialog, text="SAVE", command=save_settings,
                 bg='#0f3460', fg='white', padx=20, pady=10).pack(pady=20)
    
    def _update_status(self):
        """Update status display in real-time"""
        last_mode = None
        while True:
            if self.app.current_mode != last_mode:
                last_mode = self.app.current_mode
                if self.app.current_mode == "idle" and hasattr(self, '_paused'):
                    self._paused = False
                    self.pause_btn.config(text="⏸️ PAUSE")
            
            if self.app.current_mode == "recording" and self.app.recorder:
                elapsed = time.perf_counter() - self.app.recorder.start_time - self.app.recorder.total_paused
                hours = int(elapsed // 3600)
                minutes = int((elapsed % 3600) // 60)
                seconds = int(elapsed % 60)
                self.time_label.config(text=f"Time: {hours:02d}:{minutes:02d}:{seconds:02d}")
            
            time.sleep(0.1)
    
    def refresh_game(self):
        """Refresh the active game detection."""
        detected = self.app.detect_game()
        self.detected_game_var.set(detected)
        self.status_label.config(text=f"Status: IDLE ({detected})", fg='#0f3460')

    def run(self):
        """Start the GUI"""
        self.root.mainloop()