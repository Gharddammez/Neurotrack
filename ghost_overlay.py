import cv2
import numpy as np
import threading
import time
from collections import deque

class GhostOverlay:
    """
    Visual overlay showing ghost line of your best run
    Draws directly on screen (transparent overlay window)
    """
    
    def __init__(self, screen_width=1920, screen_height=1080):
        self.width = screen_width
        self.height = screen_height
        self.ghost_path = []
        self.current_position = (0, 0)
        self.enabled = False
        self.overlay_window = None
        self.opacity = 0.6
        
    def start(self, ghost_data):
        """Start ghost overlay with recorded path data"""
        self.ghost_path = ghost_data.get('path_points', [])
        self.enabled = True
        
        # Start overlay thread
        self.overlay_thread = threading.Thread(target=self._draw_overlay)
        self.overlay_thread.daemon = True
        self.overlay_thread.start()
    
    def update_position(self, x, y):
        """Update current vehicle position"""
        self.current_position = (x, y)
    
    def _draw_overlay(self):
        """Main overlay drawing loop"""
        # Create transparent window
        cv2.namedWindow("Ghost Overlay", cv2.WINDOW_NORMAL)
        cv2.setWindowProperty("Ghost Overlay", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        
        # Make window transparent (Windows only - requires additional setup)
        # For cross-platform, we'll use a simpler approach
        
        overlay = np.zeros((self.height, self.width, 4), dtype=np.uint8)
        
        while self.enabled:
            # Clear overlay
            overlay.fill(0)
            
            # Draw ghost path
            if len(self.ghost_path) > 1:
                points = np.array(self.ghost_path, dtype=np.int32)
                cv2.polylines(overlay, [points], False, (0, 255, 0, int(255 * self.opacity)), 3)
            
            # Draw current position marker
            cv2.circle(overlay, self.current_position, 10, (0, 0, 255, 255), -1)
            
            # Display overlay
            cv2.imshow("Ghost Overlay", overlay)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
            
            time.sleep(1/60)  # 60 FPS
        
        cv2.destroyWindow("Ghost Overlay")
    
    def stop(self):
        """Stop ghost overlay"""
        self.enabled = False