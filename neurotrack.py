#!/usr/bin/env python3
"""
NeuroTrack Simulator - Ultimate Edition
Complete controller input recorder/replayer with route memory
No telemetry, no game hooks, 100% legal input automation
"""

import sys
import os
import json
import time
import threading
import queue
from datetime import datetime
from pathlib import Path

# Core modules
from recorder import NeuroRecorder
from replay import NeuroReplayer
from route_manager import RouteManager
from ghost_overlay import GhostOverlay
from dashboard import DashboardGUI
from blender import RunBlender
from compression import Compressor

class NeuroTrack:
    """Main application controller"""
    
    def __init__(self):
        self.version = "4.0.0"
        self.running = True
        self.current_mode = "idle"  # idle, recording, replaying, blending
        self.recorder = None
        self.replayer = None
        self.route_manager = RouteManager()
        self.blender = RunBlender()
        self.compressor = Compressor(compression_level=10)
        
        self.dirs = ['data/routes', 'data/recordings', 'data/blended', 'data/temp']
        for d in self.dirs:
            Path(d).mkdir(parents=True, exist_ok=True)
        
        self.load_route_database()
        
        self.settings = {
            "sample_rate": 40,  # Lower sampling for lighter RAM and CPU usage
            "compression_level": 10,  # Balanced ZSTD compression for performance
            "deadzone": 0.05,
            "smoothing": True,
            "ghost_enabled": True,
            "auto_detect_route": True,
            "auto_detect_game": True,
            "auto_blend": False,
            "save_telemetry": False
        }
        self.load_settings()
        
    def load_route_database(self):
        """Load or create route database"""
        db_path = Path("data/routes/database.json")
        if db_path.exists():
            with open(db_path, 'r') as f:
                self.route_database = json.load(f)
        else:
            self.route_database = {
                "routes": [],
                "stats": {"total_recordings": 0, "total_hours": 0},
                "rankings": {}
            }
            self.save_route_database()
    
    def save_route_database(self):
        """Save route database"""
        db_path = Path("data/routes/database.json")
        with open(db_path, 'w') as f:
            json.dump(self.route_database, f, indent=2)
    
    def load_settings(self):
        """Load settings from disk and merge with defaults."""
        settings_path = Path("data/settings.json")
        if settings_path.exists():
            with open(settings_path, 'r') as f:
                stored = json.load(f)
            self.settings.update(stored)
        if self.settings.get("compression_level") != self.compressor.compression_level:
            self.compressor = Compressor(compression_level=self.settings.get("compression_level", 10))
    
    def save_settings(self):
        """Save current settings to disk."""
        settings_path = Path("data/settings.json")
        with open(settings_path, 'w') as f:
            json.dump(self.settings, f, indent=2)
    
    def detect_game(self):
        """Detect the active game automatically."""
        if not self.settings.get("auto_detect_game", True):
            return 'unknown'
        return self.route_manager.detect_game()
    
    def get_available_games(self):
        """Return a list of known games for manual selection."""
        return list(self.route_manager.KNOWN_GAMES.keys()) + ['unknown']
    
    def start_recording(self, game_name=None, route_name=None):
        """Start recording controller inputs."""
        if self.current_mode != "idle":
            return False
        
        if self.settings.get("auto_detect_game", True):
            auto_game = self.detect_game()
            if auto_game != 'unknown':
                game_name = auto_game
        game_name = game_name or 'unknown'
        
        self.recorder = NeuroRecorder(
            game_name=game_name,
            route_name=route_name,
            sample_rate=self.settings["sample_rate"],
            deadzone=self.settings["deadzone"]
        )
        self.current_mode = "recording"
        self.recorder.start()
        return True
    
    def stop_recording(self):
        """Stop recording and save."""
        if self.current_mode != "recording" or not self.recorder:
            return {'success': False}
        
        recording = self.recorder.stop()
        matched_route_id = None
        matched_route_name = None
        if self.settings.get("auto_detect_route", True):
            matched_route_id = self.route_manager.detect_route(
                recording_preview=recording.get('signature', []),
                game=recording.get('game_name', 'unknown')
            )
            if matched_route_id:
                matched_route = self.route_manager.load_route(matched_route_id)
                if matched_route:
                    matched_route_name = matched_route.get('name')

        metadata = {
            'route_name': recording['route_name'],
            'game': recording['game_name'],
            'signature': recording['signature']
        }
        compressed = self.compressor.compress(recording)
        route_id = self.route_manager.save_route(recording["route_hash"], compressed, metadata)
        
        self.route_database["routes"].append({
            "id": route_id,
            "name": recording["route_name"],
            "game": recording["game_name"],
            "hash": recording["route_hash"],
            "duration": recording["duration"],
            "date": recording["timestamp"],
            "size": compressed.get('compressed_size', 0),
            "matched_route": matched_route_id,
            "matched_route_name": matched_route_name
        })
        self.route_database["stats"]["total_recordings"] += 1
        self.route_database["stats"]["total_hours"] += recording["duration"] / 3600
        self.save_route_database()
        
        if self.settings["auto_blend"]:
            self.blender.add_run(route_id, recording)
            self.try_auto_blend()
        
        self.current_mode = "idle"
        self.recorder = None
        return {
            'success': True,
            'route_id': route_id,
            'matched_route_id': matched_route_id,
            'matched_route_name': matched_route_name,
            'game': recording.get('game_name', 'unknown')
        }
    
    def replay_route(self, route_id):
        """Replay a recorded route"""
        if self.current_mode != "idle":
            return False
        
        route_data = self.route_manager.load_route(route_id)
        if not route_data:
            return False
        
        # Decompress
        recording = self.compressor.decompress(route_data["compressed"])
        
        # Setup replayer
        self.replayer = NeuroReplayer(
            recording=recording,
            ghost_mode=self.settings["ghost_enabled"],
            smoothing=self.settings["smoothing"],
            driving_only=True  # Only replay steering, throttle, brake, retarder
        )
        self.current_mode = "replaying"
        
        # Start replayer
        self.replayer.start()
        return True
    
    def pause(self):
        """Pause recording or replay"""
        if self.current_mode == "recording" and self.recorder:
            self.recorder.pause()
        elif self.current_mode == "replaying" and self.replayer:
            self.replayer.pause()
    
    def resume(self):
        """Resume recording or replay"""
        if self.current_mode == "recording" and self.recorder:
            self.recorder.resume()
        elif self.current_mode == "replaying" and self.replayer:
            self.replayer.resume()
    
    def try_auto_blend(self):
        """Try to create blended best run"""
        runs = self.blender.get_runs_for_current_route()
        if len(runs) >= 3:
            best_run = self.blender.create_best_run(runs)
            if best_run:
                self.route_manager.save_blended_route(best_run)
    
    def get_route_ranking(self, route_hash):
        """Get ranking for a route"""
        return self.route_database["rankings"].get(route_hash, {})
    
    def update_route_ranking(self, route_hash, score):
        """Update ranking for a route"""
        if route_hash not in self.route_database["rankings"]:
            self.route_database["rankings"][route_hash] = []
        self.route_database["rankings"][route_hash].append({
            "score": score,
            "date": datetime.now().isoformat(),
            "version": self.version
        })
        # Keep only top 10
        self.route_database["rankings"][route_hash] = sorted(
            self.route_database["rankings"][route_hash],
            key=lambda x: x["score"],
            reverse=True
        )[:10]
        self.save_route_database()
    
    def run(self):
        """Main application loop with GUI"""
        gui = DashboardGUI(self)
        gui.run()
    
    def shutdown(self):
        """Clean shutdown"""
        self.running = False
        if self.recorder:
            self.stop_recording()
        if self.replayer:
            self.replayer.stop()
        sys.exit(0)


if __name__ == "__main__":
    app = NeuroTrack()
    try:
        app.run()
    except KeyboardInterrupt:
        app.shutdown()
    except Exception as e:
        print(f"Error: {e}")
        input("Press Enter to exit...")