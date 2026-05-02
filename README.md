# NeuroTrack Simulator

A sophisticated Xbox 360 controller recording and replay system for truck driving games. Records precise controller inputs and replays them with manual override capability for non-driving controls.

## 🚀 Features

### Core Functionality
- **Precise Input Recording**: Captures all Xbox 360 controller inputs at 40Hz with sub-millisecond timing
- **Smart Replay System**: Replays only driving controls (steering, throttle, brake, retarder) while allowing manual control of lights, blinkers, camera, and other functions
- **Game Detection**: Automatically detects which game is running using window titles and hybrid analysis
- **Route Management**: Organizes recordings by game and route with automatic similarity detection
- **Ultra Compression**: ZSTD compression reduces 1-hour recordings to tiny file sizes (balanced level 10 for performance)

### Advanced Features
- **Manual Override During Replay**: Control lights, signals, camera while driving controls are automated
- **Route Matching**: Automatically detects when you're on a previously recorded route
- **Smooth Playback**: Cubic spline smoothing removes jitter and provides cinematic replay
- **Resource Optimized**: Low CPU/GPU usage with efficient threading and compression
- **Windows Standalone EXE**: Single executable with no external dependencies

### User Interface
- **Modern Dark UI**: Gaming-grade dashboard with Netflix-style route library
- **Real-time Status**: Live recording/playback indicators
- **Route Comparison**: Visual feedback when routes match existing recordings
- **Game Selector**: Choose which game to record/playback for

## 📋 Requirements

- **OS**: Windows 10/11
- **Controller**: Xbox 360 compatible controller
- **Software**: vJoy driver (automatically handled)
- **Python**: 3.8+ (for development only)

## 🛠️ Installation

### Option 1: Standalone EXE (Recommended)
1. Download `NeuroTrack.exe` from releases
2. Run the executable (admin rights required for vJoy)
3. Install vJoy driver when prompted

### Option 2: From Source
```bash
git clone https://github.com/Gharddammez/NeuroTrack-Simulator.git
cd NeuroTrack-Simulator
pip install -r requirements.txt
python neurotrack.py
```

## 🎮 Usage

### Recording a Route
1. Launch NeuroTrack
2. Select your game from the dropdown
3. Click "🔴 START RECORDING"
4. Drive your route normally
5. Click "⏹️ STOP" when finished
6. The system will detect if this matches an existing route

### Replaying a Route
1. Select a route from the library
2. Click "▶️ REPLAY ROUTE"
3. **Driving controls are automated** - you can manually control:
   - Lights and blinkers
   - Camera angles
   - Horn and other buttons
   - Any non-driving functions

### Manual Override
During replay, you maintain full control over all non-driving inputs while the system handles steering, throttle, braking, and retarder automatically.

## 🏗️ Project Structure

```
NeuroTrack-Simulator/
├── neurotrack.py          # Main application controller
├── recorder.py            # High-precision input recording (40Hz)
├── replay.py              # Smart replay with manual override
├── route_manager.py       # Game-aware route storage & detection
├── compression.py         # ZSTD ultra-compression engine
├── dashboard.py           # Modern Tkinter GUI
├── setup.py               # PyInstaller build script
├── requirements.txt       # Python dependencies
├── icon.ico               # Application icon
└── README.md              # This documentation
```

## ⚙️ Configuration

The app includes sensible defaults but can be customized:

- **Recording Rate**: 40Hz for optimal performance vs precision balance
- **Compression Level**: ZSTD level 10 (fast compression, good ratio)
- **Smoothing**: Enabled by default for jitter-free replay
- **Game Detection**: Hybrid window title + manual confirmation

## 🔧 Building from Source

### Prerequisites
```bash
pip install pyinstaller
```

### Build Standalone EXE
```bash
python setup.py pyinstaller
```

This creates `dist/NeuroTrack.exe` with all dependencies bundled.

## 🎯 Technical Details

### Input Handling
- **Recording**: Captures all controller axes and buttons
- **Replay**: Selectively replays only driving axes, preserves manual button control
- **Timing**: Frame-perfect timing with performance counter precision

### Compression
- **Algorithm**: ZSTD with differential encoding
- **Ratio**: 90%+ size reduction for long recordings
- **Performance**: Fast enough for real-time operation

### Game Detection
- **Method**: Window title analysis + user confirmation
- **Purpose**: Organizes routes by game for better management

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

MIT License - Free for personal and commercial use

## 🐛 Troubleshooting

### Common Issues
- **Controller not detected**: Ensure Xbox 360 controller is connected
- **vJoy not working**: Run as administrator, install vJoy driver
- **Game not detected**: Check window title, try manual game selection

### Performance
- **Low CPU usage**: Optimized threading and compression
- **Memory efficient**: Streams data, no large memory buffers
- **Fast startup**: Under 2 seconds to launch

## 📈 Changelog

### Version 1.0.0 (Latest)
- ✅ Complete Xbox 360 controller recording/replay system
- ✅ Manual override during replay (driving controls automated, others manual)
- ✅ Game detection and route organization
- ✅ Ultra-compression with ZSTD
- ✅ Modern dark UI with route library
- ✅ Standalone Windows EXE build
- ✅ Resource optimized (40Hz sampling, balanced compression)
- ✅ Route matching with user feedback
- ✅ Smooth replay with jitter removal

---

**Built with Python 3.8+, PyGame, NumPy, and modern compression techniques.**

## Installation

### Prerequisites
- Python 3.8 or higher
- Windows OS

### From Source
```bash
git clone https://github.com/yourusername/NeuroTrack.git
cd NeuroTrack-Simulator
pip install -r requirements.txt
python neurotrack.py
```

### From Installer
Download the latest `.exe` file from the releases page and run it.

## Usage

### Recording a Route
1. Launch NeuroTrack
2. Click "Start Recording"
3. Perform the desired input sequence
4. Click "Stop Recording"
5. Enter a name for the route

### Playing a Route
1. Select a route from the list
2. Click "Play Route"
3. The recorded inputs will be replayed

### Blending Routes
```python
from blender import RouteBlender

blender = RouteBlender()
blender.blend_routes(['route1', 'route2'], 'blended_route', method='optimal')
```

### Compression
```python
from compression import CompressionEngine

# Compress a recording
CompressionEngine.compress_recording(events, 'output.compressed')

# Decompress a recording
events = CompressionEngine.decompress_recording('output.compressed')
```

## Project Structure

```
NeuroTrack-Simulator/
├── neurotrack.py          # Main application
├── recorder.py            # Input recording engine
├── replay.py              # Input replay engine
├── route_manager.py       # Route detection/storage
├── ghost_overlay.py       # Visual overlay system
├── dashboard.py           # GUI interface
├── blender.py             # Multi-run blending engine
├── compression.py         # Ultra compression system
├── updater.py             # Auto-updater
├── requirements.txt       # Python dependencies
├── setup.py               # Windows installer script
├── icon.ico               # Application icon
├── README.md              # This file
└── data/
    ├── routes/            # Stored route files
    ├── recordings/        # Raw input recordings
    ├── blended/           # Blended "best" runs
    └── temp/              # Temporary files
```

## Configuration

Edit the configuration settings in the relevant modules:

- `recorder.py`: Recording parameters
- `replay.py`: Playback settings
- `ghost_overlay.py`: Visual preferences
- `updater.py`: Update server URL

## Development

### Running Tests
```bash
python -m pytest tests/
```

### Building Executable
```bash
pyinstaller --onefile --noconsole --icon=icon.ico neurotrack.py
```

## License

MIT License - See LICENSE file for details

## Contributing

Contributions are welcome! Please submit pull requests with detailed descriptions.

## Support

For issues, questions, or suggestions, please open an issue on GitHub.

## Changelog

### Version 1.0.0
- Initial release
- Basic recording and playback
- Route management
- GUI dashboard
