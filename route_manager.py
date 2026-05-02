import json
import os
import hashlib
import ctypes
import numpy as np
from pathlib import Path
from datetime import datetime

class RouteManager:
    """Manages route recording, detection, and retrieval"""

    KNOWN_GAMES = {
        'ETS2': ['euro truck simulator 2', 'ets2'],
        'ATS': ['american truck simulator', 'ats'],
        'FH5': ['forza horizon 5', 'fh5'],
        'NFS': ['need for speed', 'nfs']
    }
    
    def __init__(self, data_dir="data/routes"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.route_cache = {}
        self.similarity_threshold = 0.85  # 85% match = same route
        
    @staticmethod
    def _get_active_window_title():
        """Get the current foreground window title on Windows."""
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ""
        length = user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return ""
        buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buffer, length + 1)
        return buffer.value or ""

    def _normalize_game_name(self, title):
        title = title.lower()
        for game, aliases in self.KNOWN_GAMES.items():
            for alias in aliases:
                if alias in title:
                    return game
        return 'unknown'

    def detect_game(self, window_title=None):
        """Detect the active game based on the foreground window title."""
        if not window_title:
            window_title = self._get_active_window_title()
        return self._normalize_game_name(window_title)

    def detect_route(self, recording_preview=None, game=None):
        """Detect whether the current drive matches a saved route."""
        routes = self.get_all_routes(game_filter=game)
        if not routes or not recording_preview:
            return None

        preview = self._normalize_signature(recording_preview)
        for route in routes:
            similarity = self._calculate_similarity(preview, route.get('signature', []))
            if similarity >= self.similarity_threshold:
                return route['id']
        return None

    def _normalize_signature(self, signature):
        return [round(float(v), 4) for v in signature if v is not None]

    def _calculate_similarity(self, sig1, sig2):
        """Calculate similarity between two route signatures."""
        if not sig1 or not sig2:
            return 0

        if len(sig1) != len(sig2):
            # Resample shorter signal to compare with longer one
            shortest, longest = sorted((sig1, sig2), key=len)
            factor = len(longest) / len(shortest)
            sig1 = [shortest[int(i // factor)] for i in range(len(longest))]
            sig2 = longest

        arr1 = np.array(sig1, dtype=float)
        arr2 = np.array(sig2, dtype=float)

        if arr1.size == 0 or arr2.size == 0:
            return 0

        mean1 = arr1.mean()
        mean2 = arr2.mean()
        denom = np.sqrt(((arr1 - mean1) ** 2).sum() * ((arr2 - mean2) ** 2).sum())
        if denom == 0:
            return 0

        correlation = ((arr1 - mean1) * (arr2 - mean2)).sum() / denom
        return float(max(0.0, min(1.0, correlation)))

    def get_all_routes(self, game_filter=None):
        """Get all saved routes, optionally filtered by game."""
        routes = []
        for file in self.data_dir.rglob("*.json"):
            if file.name == "database.json":
                continue
            try:
                with open(file, 'r') as f:
                    route_data = json.load(f)
                game = route_data.get('game', 'unknown')
                if game_filter and game_filter != game:
                    continue
                routes.append({
                    'id': route_data.get('id', file.stem),
                    'name': route_data.get('name', file.stem),
                    'game': game,
                    'signature': route_data.get('signature', []),
                    'duration': route_data.get('duration', 0),
                    'date': route_data.get('date', ''),
                    'compressed': route_data.get('compressed', route_data.get('compressed_data', ''))
                })
            except Exception:
                continue
        return sorted(routes, key=lambda x: x['date'], reverse=True)

    def save_route(self, route_hash, compressed_data, metadata=None):
        """Save a compressed route with metadata."""
        metadata = metadata or {}
        game = metadata.get('game', 'unknown') or 'unknown'
        route_name = metadata.get('route_name', f"Drive_{route_hash[:8]}")
        signature = metadata.get('signature', [])

        route_id = f"{game}_{route_hash}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        route_dir = self.data_dir / game
        route_dir.mkdir(parents=True, exist_ok=True)
        route_file = route_dir / f"{route_id}.json"

        route_data = {
            'id': route_id,
            'hash': route_hash,
            'name': route_name,
            'game': game,
            'signature': signature,
            'date': datetime.now().isoformat(),
            'duration': compressed_data.get('duration', 0),
            'compressed': compressed_data['data'],
            'compression': compressed_data.get('algorithm', 'unknown'),
            'original_size': compressed_data.get('original_size', 0),
            'compressed_size': compressed_data.get('compressed_size', 0)
        }

        with open(route_file, 'w') as f:
            json.dump(route_data, f)

        return route_id

    def load_route(self, route_id):
        """Load a route by ID, searching recursively."""
        route_file = self.data_dir / f"{route_id}.json"
        if not route_file.exists():
            matches = list(self.data_dir.rglob(f"*{route_id}*.json"))
            if not matches:
                return None
            route_file = matches[0]

        with open(route_file, 'r') as f:
            return json.load(f)

    def save_blended_route(self, blended_data):
        """Save a blended run (best segments)"""
        route_id = f"blended_{blended_data['hash']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        route_file = self.data_dir / blended_data.get('game', 'unknown') / f"{route_id}.json"
        route_file.parent.mkdir(parents=True, exist_ok=True)

        with open(route_file, 'w') as f:
            json.dump(blended_data, f)

        return route_id

    def get_route_stats(self, route_id):
        """Get statistics for a route."""
        route = self.load_route(route_id)
        if not route:
            return None

        stats = {
            'total_runs': 1,
            'best_time': route.get('duration', 0),
            'worst_time': route.get('duration', 0),
            'avg_time': route.get('duration', 0),
            'ranking_score': 0
        }

        for file in self.data_dir.rglob(f"*{route.get('hash', '')}*.json"):
            if file.stem != route_id:
                stats['total_runs'] += 1
                # Future: update best/worst/avg based on route variants
        return stats