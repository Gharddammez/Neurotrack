import numpy as np
from scipy import signal, interpolate
import json
import hashlib

class RunBlender:
    """Combines multiple runs to create the 'best' route"""
    
    def __init__(self):
        self.runs = {}  # route_hash -> list of runs
    
    def add_run(self, route_id, recording_data):
        """Add a run to the blender"""
        route_hash = recording_data['route_hash']
        if route_hash not in self.runs:
            self.runs[route_hash] = []
        
        # Calculate run quality score
        quality_score = self._calculate_quality_score(recording_data)
        
        self.runs[route_hash].append({
            'id': route_id,
            'hash': route_hash,
            'duration': recording_data['duration'],
            'frames': recording_data['frames'],
            'quality_score': quality_score
        })
        
        # Keep only last 10 runs per route
        self.runs[route_hash] = sorted(self.runs[route_hash], 
                                       key=lambda x: x['quality_score'], 
                                       reverse=True)[:10]
    
    def _calculate_quality_score(self, recording):
        """Calculate quality score for a run (higher = better)"""
        frames = recording['frames']
        
        if len(frames) < 10:
            return 0
        
        # Extract metrics
        steering = [abs(f['axes']['left_stick_x']) for f in frames]
        throttle = [f['axes']['right_trigger'] for f in frames]
        
        # Score components:
        # 1. Smoother steering = higher score
        steering_jerk = np.mean(np.abs(np.diff(steering)))
        smoothness_score = 1.0 / (1.0 + steering_jerk * 10)
        
        # 2. Consistent throttle = higher score
        throttle_variance = np.var(throttle)
        consistency_score = 1.0 / (1.0 + throttle_variance * 5)
        
        # 3. No excessive steering = higher score
        steering_mean = np.mean(steering)
        efficiency_score = 1.0 - min(1.0, steering_mean * 2)
        
        # Combined score (0-100)
        total_score = (smoothness_score * 0.4 + 
                      consistency_score * 0.3 + 
                      efficiency_score * 0.3) * 100
        
        return round(total_score, 2)
    
    def create_best_run(self, runs):
        """
        Blend multiple runs to create the best possible run
        Selects best segment from each run
        """
        if len(runs) < 2:
            return runs[0] if runs else None
        
        # Align all runs (they should be similar routes)
        aligned_frames = self._align_runs(runs)
        
        # For each time segment, pick the best frame
        blended_frames = []
        
        # Determine number of time segments
        min_duration = min(r['duration'] for r in runs)
        num_segments = int(min_duration * 10)  # 0.1 second resolution
        
        for seg in range(num_segments):
            segment_time = seg / 10.0
            
            # Get best frame for this time segment
            best_frame = None
            best_score = -1
            
            for run in runs:
                # Find closest frame
                frame = self._get_frame_at_time(run['frames'], segment_time)
                if frame:
                    # Score this frame
                    score = self._score_frame(frame)
                    if score > best_score:
                        best_score = score
                        best_frame = frame
            
            if best_frame:
                blended_frames.append(best_frame)
        
        # Generate blended run data
        blended_hash = self._generate_blended_hash(runs)
        
        return {
            'hash': blended_hash,
            'name': f"BEST_{runs[0]['hash'][:8]}",
            'duration': min_duration,
            'frames': blended_frames,
            'source_runs': [r['id'] for r in runs],
            'quality_score': np.mean([r['quality_score'] for r in runs]),
            'algorithm': 'segment_blend'
        }
    
    def _align_runs(self, runs):
        """Align runs by time (simple approach - assumes same route)"""
        # For complex alignment, would use DTW (Dynamic Time Warping)
        # For now, just assume all runs are already time-aligned
        return runs
    
    def _get_frame_at_time(self, frames, target_time):
        """Get closest frame to target time"""
        if not frames:
            return None
        
        # Binary search for closest frame
        low, high = 0, len(frames) - 1
        while low <= high:
            mid = (low + high) // 2
            if frames[mid]['t'] < target_time:
                low = mid + 1
            elif frames[mid]['t'] > target_time:
                high = mid - 1
            else:
                return frames[mid]
        
        # Return closest
        if low >= len(frames):
            return frames[-1]
        if high < 0:
            return frames[0]
        
        if abs(frames[low]['t'] - target_time) < abs(frames[high]['t'] - target_time):
            return frames[low]
        return frames[high]
    
    def _score_frame(self, frame):
        """Score individual frame quality"""
        axes = frame['axes']
        
        # Ideal: smooth steering, no abrupt changes
        steering = abs(axes['left_stick_x'])
        
        # Lower steering changes = better
        return 100 - (steering * 50)
    
    def _generate_blended_hash(self, runs):
        """Generate unique hash for blended run"""
        combined = ''.join([r['id'] for r in runs])
        return hashlib.md5(combined.encode()).hexdigest()[:16]
    
    def get_runs_for_current_route(self):
        """Get runs for the currently active route"""
        # Returns all runs for auto-blending
        all_runs = []
        for route_hash, runs in self.runs.items():
            all_runs.extend(runs)
        return all_runs