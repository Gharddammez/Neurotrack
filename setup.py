"""
PyInstaller build script for NeuroTrack Simulator
Run: python setup.py pyinstaller
"""

from setuptools import setup
import sys

# Install pyinstaller first: pip install pyinstaller

if __name__ == "__main__":
    from PyInstaller.__main__ import run
    
    opts = [
        'neurotrack.py',
        '--name=NeuroTrack',
        '--onefile',
        '--windowed',
        '--icon=icon.ico',
        '--add-data=recorder.py;.',
        '--add-data=replay.py;.',
        '--add-data=route_manager.py;.',
        '--add-data=ghost_overlay.py;.',
        '--add-data=dashboard.py;.',
        '--add-data=blender.py;.',
        '--add-data=compression.py;.',
        '--hidden-import=pygame',
        '--hidden-import=pynput',
        '--hidden-import=numpy',
        '--hidden-import=scipy',
        '--hidden-import=zstandard',
        '--hidden-import=cv2',
        '--hidden-import=PIL',
        '--uac-admin',  # Request admin privileges
        '--version-file=version.txt'
    ]
    
    run(opts)