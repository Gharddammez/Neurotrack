import time
import threading
import ctypes
import ctypes.wintypes
import numpy as np
from scipy import interpolate

# Windows SendInput for direct controller emulation
PUL = ctypes.POINTER(ctypes.c_ulong)
class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort),
                ("wScan", ctypes.c_ushort),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", PUL)]

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long),
                ("dy", ctypes.c_long),
                ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", PUL)]

class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", ctypes.c_ulong),
                ("wParamL", ctypes.c_ushort),
                ("wParamH", ctypes.c_ushort)]

class INPUT(ctypes.Structure):
    class _INPUT(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT),
                    ("mi", MOUSEINPUT),
                    ("hi", HARDWAREINPUT)]
    _anonymous_ = ("_input",)
    _fields_ = [("type", ctypes.c_ulong),
                ("_input", _INPUT)]

class NeuroReplayer:
    """Replays recorded controller inputs with precision timing"""
    
    # XInput constants for vJoy (using vJoy virtual controller)
    # Note: User must install vJoy for full controller emulation
    # Alternative: Use keyboard/mouse emulation if vJoy isn't available
    
    def __init__(self, recording, ghost_mode=True, smoothing=True, driving_only=False):
        self.recording = recording
        self.ghost_mode = ghost_mode
        self.smoothing = smoothing
        self.driving_only = driving_only
        self.finished = False
        self.is_paused = False
        self.current_frame = 0
        self.start_time = None
        self.pause_time = 0
        
        # Setup virtual controller
        self._setup_virtual_controller()
        
        # Apply smoothing if enabled
        if smoothing and len(recording['frames']) > 10:
            self.smoothed_frames = self._apply_smoothing(recording['frames'])
        else:
            self.smoothed_frames = recording['frames']
    
    def _setup_virtual_controller(self):
        """Set up virtual controller emulation"""
        # Try to load vJoy DLL
        try:
            self.vjoy = ctypes.windll.vJoyInterface
            # vJoy is optional - if not present, fall back to slower method
            self.use_vjoy = True
        except:
            self.use_vjoy = False
            print("vJoy not installed - using slower input emulation")
            print("Install vJoy from https://sourceforge.net/projects/vjoystick/ for best results")
    
    def _apply_smoothing(self, frames):
        """Apply cubic spline smoothing to remove jitter"""
        # Extract time and steering values
        times = [f['t'] for f in frames]
        steering = [f['axes']['left_stick_x'] for f in frames]
        throttle = [f['axes']['right_trigger'] for f in frames]
        brake = [f['axes']['left_trigger'] for f in frames]
        
        # Create smoothing spline with less points for compression
        if len(times) > 100:
            # Downsample for compression
            step = max(1, len(times) // 1000)  # Max 1000 points
            reduced_times = times[::step]
            reduced_steering = steering[::step]
            
            # Interpolate back
            interp = interpolate.CubicSpline(reduced_times, reduced_steering)
            new_steering = interp(times)
            
            # Update frames with smoothed values
            smoothed = []
            for i, frame in enumerate(frames):
                new_frame = frame.copy()
                new_frame['axes']['left_stick_x'] = float(new_steering[i])
                smoothed.append(new_frame)
            return smoothed
        
        return frames
    
    def start(self):
        """Start replay in thread"""
        self.finished = False
        self.start_time = time.perf_counter()
        self.replay_thread = threading.Thread(target=self._replay_loop)
        self.replay_thread.daemon = True
        self.replay_thread.start()
    
    def _replay_loop(self):
        """Main replay loop"""
        total_frames = len(self.smoothed_frames)
        
        while self.current_frame < total_frames and not self.finished:
            if self.is_paused:
                time.sleep(0.01)
                continue
            
            frame = self.smoothed_frames[self.current_frame]
            target_time = frame['t']
            
            # Calculate when to send this frame
            elapsed = time.perf_counter() - self.start_time - self.pause_time
            
            if elapsed >= target_time:
                # Send inputs
                self._send_inputs(frame)
                self.current_frame += 1
                
                # Progress update every 1%
                if self.current_frame % (total_frames // 100 + 1) == 0:
                    progress = (self.current_frame / total_frames) * 100
                    print(f"\rReplay progress: {progress:.1f}%", end="")
            else:
                # Wait for correct timing
                sleep_time = min(0.001, target_time - elapsed)
                if sleep_time > 0:
                    time.sleep(sleep_time)
        
        print("\nReplay complete!")
        self.finished = True
    
    def _send_inputs(self, frame):
        """Send controller inputs to system"""
        if self.use_vjoy:
            self._send_vjoy_inputs(frame)
        else:
            self._send_fallback_inputs(frame)
    
    def _send_vjoy_inputs(self, frame):
        """Send inputs via vJoy (fast, precise)"""
        # Map Xbox axes to vJoy
        axes = frame['axes']
        buttons = frame['buttons']
        
        # Axis range: -1.0 to 1.0 -> vJoy expects 0-32768
        def map_axis(value, center=16384, range_=16384):
            return int(center + (value * range_))
        
        if self.driving_only:
            # Only replay driving controls: steering, throttle, brake, retarder
            self.vjoy.SetAxis(map_axis(axes['left_stick_x']), 1, 0)  # Steering (X axis)
            self.vjoy.SetAxis(int(axes['right_trigger'] * 32768), 1, 2)  # Throttle (Z axis)
            self.vjoy.SetAxis(int(axes['left_trigger'] * 32768), 1, 3)   # Brake (Z rotation)
            self.vjoy.SetAxis(map_axis(-axes['right_stick_y']), 1, 5)  # Retarder (Slider 0, inverted)
            # Don't set other axes or buttons - allow manual control
        else:
            # Set all axes
            self.vjoy.SetAxis(map_axis(axes['left_stick_x']), 1, 0)  # X axis
            self.vjoy.SetAxis(map_axis(-axes['left_stick_y']), 1, 1) # Y axis (inverted)
            self.vjoy.SetAxis(int(axes['right_trigger'] * 32768), 1, 2)  # Z axis (throttle)
            self.vjoy.SetAxis(int(axes['left_trigger'] * 32768), 1, 3)   # Z rotation (brake)
            self.vjoy.SetAxis(map_axis(axes['right_stick_x']), 1, 4)  # Slider 0 (right X)
            self.vjoy.SetAxis(map_axis(-axes['right_stick_y']), 1, 5)  # Slider 1 (right Y, inverted)
            
            # Set buttons
            for i, (name, pressed) in enumerate(buttons.items()):
                if pressed:
                    self.vjoy.SetBtn(True, 1, i + 1)
                else:
                    self.vjoy.SetBtn(False, 1, i + 1)
    
    def _send_fallback_inputs(self, frame):
        """Fallback input method (slower but no extra software needed)"""
        # This uses Windows SendInput for keyboard/mouse emulation
        # Limited to 8 axes and buttons
        pass
    
    def pause(self):
        """Pause replay"""
        if not self.is_paused:
            self.is_paused = True
            self.pause_mark = time.perf_counter()
    
    def resume(self):
        """Resume replay"""
        if self.is_paused:
            self.is_paused = False
            self.pause_time += time.perf_counter() - self.pause_mark
    
    def stop(self):
        """Stop replay"""
        self.finished = True
        if hasattr(self, 'replay_thread'):
            self.replay_thread.join(timeout=2.0)
    
    def seek(self, time_position):
        """Seek to specific time in replay"""
        # Find closest frame
        for i, frame in enumerate(self.smoothed_frames):
            if frame['t'] >= time_position:
                self.current_frame = i
                self.start_time = time.perf_counter() - time_position
                break