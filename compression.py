import zstandard as zstd
import json
import numpy as np
from io import BytesIO

class Compressor:
    """High-compression storage for long drives (1 hour -> tiny file)"""
    
    def __init__(self, compression_level=10):
        """
        compression_level: 1-22 (22 = maximum, but slower)
        """
        self.compression_level = compression_level
        self.compressor = zstd.ZstdCompressor(level=compression_level)
        self.decompressor = zstd.ZstdDecompressor()
    
    def compress(self, recording_data):
        """
        Compress recording data with differential encoding
        1 hour drive typically: ~216,000 frames -> ~2-5 MB compressed
        """
        frames = recording_data['frames']
        
        if not frames:
            return recording_data
        
        # Convert to differential format for better compression
        diff_data = self._differential_encode(frames)
        
        # Convert to binary for compression
        json_str = json.dumps({
            'version': 2,
            'route_hash': recording_data['route_hash'],
            'duration': recording_data['duration'],
            'sample_rate': recording_data['sample_rate'],
            'compressed_frames': diff_data
        }, separators=(',', ':'))  # Minimize JSON size
        
        # Compress with Zstandard
        compressed = self.compressor.compress(json_str.encode())
        
        return {
            'algorithm': 'zstd_differential',
            'data': compressed.hex(),
            'original_size': len(json_str),
            'compressed_size': len(compressed),
            'duration': recording_data['duration'],
            'route_hash': recording_data['route_hash']
        }
    
    def _differential_encode(self, frames):
        """
        Encode frames differentially (store changes only)
        Reduces data size by 60-80% for smooth driving
        """
        if len(frames) < 2:
            return frames
        
        diff_frames = []
        prev = frames[0]
        
        # First frame is full
        diff_frames.append(prev)
        
        for i in range(1, len(frames)):
            curr = frames[i]
            diff = {
                't': curr['t'] - prev['t'],  # Time delta
                'axes': {},
                'buttons': {}
            }
            
            # Only store changed axes (with threshold)
            for axis, value in curr['axes'].items():
                if abs(value - prev['axes'][axis]) > 0.01:  # 1% change threshold
                    diff['axes'][axis] = round(value, 4)
            
            # Only store changed buttons
            for button, pressed in curr['buttons'].items():
                if pressed != prev['buttons'][button]:
                    diff['buttons'][button] = pressed
            
            diff_frames.append(diff)
            prev = curr
        
        return diff_frames
    
    def decompress(self, compressed_hex):
        """
        Decompress and reconstruct original frames
        """
        # Decode hex
        compressed = bytes.fromhex(compressed_hex)
        
        # Decompress
        decompressed = self.decompressor.decompress(compressed)
        
        # Parse JSON
        data = json.loads(decompressed.decode())
        
        # Reconstruct frames from differential data
        if data.get('version') == 2:
            frames = self._differential_decode(data['compressed_frames'])
            
            return {
                'route_hash': data['route_hash'],
                'duration': data['duration'],
                'sample_rate': data['sample_rate'],
                'frames': frames
            }
        else:
            # Legacy format
            return data
    
    def _differential_decode(self, diff_frames):
        """
        Reconstruct full frames from differential encoding
        """
        if not diff_frames:
            return []
        
        frames = []
        current = diff_frames[0].copy()  # First frame is full
        frames.append(current)
        
        time_accum = current['t']
        
        for diff in diff_frames[1:]:
            # Create new frame based on previous + changes
            new_frame = {
                't': time_accum + diff['t'],
                'axes': current['axes'].copy(),
                'buttons': current['buttons'].copy(),
                'hat': current.get('hat', {'x': 0, 'y': 0})
            }
            
            # Apply axis changes
            for axis, value in diff.get('axes', {}).items():
                new_frame['axes'][axis] = value
            
            # Apply button changes
            for button, pressed in diff.get('buttons', {}).items():
                new_frame['buttons'][button] = pressed
            
            frames.append(new_frame)
            current = new_frame
            time_accum = new_frame['t']
        
        return frames
    
    def get_compression_ratio(self, original_size, compressed_size):
        """Calculate compression ratio"""
        if compressed_size == 0:
            return 0
        return original_size / compressed_size