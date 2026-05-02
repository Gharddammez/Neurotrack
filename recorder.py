import time
import threading
import json
import hashlib
from datetime import datetime
import pygame

class NeuroRecorder:
    """Records Xbox 360 controller inputs with precision"""
    
    # Xbox 360 Controller mapping
    AXIS = {
        'left_stick_x': 0,
        'left_stick_y': 1,
        'right_stick_x': 2,
        'right_stick_y': 3,
        'left_trigger': 4,
        'right_trigger': 5
    }
    
    BUTTONS = {
        'a': 0, 'b': 1, 'x': 2, 'y': 3,
        'lb': 4, 'rb': 5, 'back': 6, 'start': 7,
        'guide': 8, 'left_stick_press': 9, 'right_stick_press': 10
    }
    
    def __init__(self, game_name='unknown', route_name=None, sample_rate=40, deadzone=0.05):
        self.game_name = game_name or 'unknown'
        self.route_name = route_name or f"{self.game_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.sample_rate = sample_rate
        self.deadzone = deadzone
        self.recording = []
        self.is_recording = False
        self.is_paused = False
        self.start_time = None
        self.pause_start = None
        self.total_paused = 0
        
        pygame.init()
        pygame.joystick.init()
        
        if pygame.joystick.get_count() == 0:
            raise Exception("No controller found! Connect your Xbox 360 controller.")
        
        self.controller = pygame.joystick.Joystick(0)
        self.controller.init()
        print(f"Controller connected: {self.controller.get_name()}")
        
    def start(self):
        """Start recording in background thread"""
        self.is_recording = True
        self.start_time = time.perf_counter()
        self.recording = []
        self.record_thread = threading.Thread(target=self._record_loop)
        self.record_thread.daemon = True
        self.record_thread.start()
        
    def _record_loop(self):
        """Main recording loop"""
        frame_time = 1.0 / self.sample_rate
        next_frame = time.perf_counter()
        
        while self.is_recording:
            if self.is_paused:
                time.sleep(0.01)
                continue
            
            current_time = time.perf_counter() - self.start_time - self.total_paused
            
            frame = {
                't': current_time,
                'axes': self._read_axes(),
                'buttons': self._read_buttons(),
                'hat': self._read_hat()
            }
            
            self.recording.append(frame)
            
            next_frame += frame_time
            sleep_time = next_frame - time.perf_counter()
            if sleep_time > 0:
                time.sleep(sleep_time)
    
    def _read_axes(self):
        """Read all analog axes with deadzone"""
        axes = {}
        for name, idx in self.AXIS.items():
            try:
                value = self.controller.get_axis(idx)
                if abs(value) < self.deadzone:
                    value = 0.0
                axes[name] = round(value, 4)
            except Exception:
                axes[name] = 0.0
        return axes
    
    def _read_buttons(self):
        """Read all digital buttons"""
        buttons = {}
        for name, idx in self.BUTTONS.items():
            try:
                buttons[name] = bool(self.controller.get_button(idx))
            except Exception:
                buttons[name] = False
        return buttons
    
    def _read_hat(self):
        """Read D-pad / hat switch"""
        try:
            hat = self.controller.get_hat(0)
            return {'x': hat[0], 'y': hat[1]}
        except Exception:
            return {'x': 0, 'y': 0}
    
    def pause(self):
        """Pause recording"""
        if not self.is_paused:
            self.is_paused = True
            self.pause_start = time.perf_counter()
    
    def resume(self):
        """Resume recording"""
        if self.is_paused:
            self.is_paused = False
            self.total_paused += time.perf_counter() - self.pause_start
            self.pause_start = None
    
    def stop(self):
        """Stop recording and return data"""
        self.is_recording = False
        if self.record_thread:
            self.record_thread.join(timeout=2.0)
        
        duration = time.perf_counter() - self.start_time - self.total_paused
        route_hash = self._generate_route_hash()
        
        return {
            'route_name': self.route_name,
            'route_hash': route_hash,
            'game_name': self.game_name,
            'signature': self._generate_signature(),
            'timestamp': datetime.now().isoformat(),
            'duration': duration,
            'sample_rate': self.sample_rate,
            'framecount': len(self.recording),
            'frames': self.recording,
            'controller': 'xbox_360'
        }
    
    def _generate_route_hash(self):
        """Generate unique hash for route identification"""
        if len(self.recording) < 60:
            samples = [f['axes']['left_stick_x'] for f in self.recording[:30]]
        else:
            samples = [f['axes']['left_stick_x'] for f in self.recording[:60]] + \
                      [f['axes']['left_stick_x'] for f in self.recording[-60:]]
        signature = json.dumps(samples)
        return hashlib.md5(signature.encode()).hexdigest()[:16]
    
    def _generate_signature(self):
        """Create a lightweight route signature for matching."""
        sample_count = min(80, len(self.recording))
        signature = [self.recording[i]['axes']['left_stick_x'] for i in range(sample_count)]
        return [round(value, 4) for value in signature]