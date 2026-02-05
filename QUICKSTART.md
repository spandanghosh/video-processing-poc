# QUICK START GUIDE

## Setup Instructions

Your video processing POC project is now ready! Follow these steps to get started:

### 1. Activate Virtual Environment

**Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```cmd
venv\Scripts\activate
```

**macOS/Linux:**
```bash
source venv/bin/activate
```

### 2. Verify Installation

```bash
python -c "import cv2, numpy, scenedetect; print('✓ All dependencies installed!')"
```

### 3. Try the Example

Place a video file in the `data/` directory and run:

```bash
python example.py
```

## Project Structure Overview

```
video-processing-poc/
├── src/                    # Main Python package
│   ├── config.py          # Configuration management
│   ├── scene_detector.py  # Scene detection algorithms
│   ├── video_processor.py # Main pipeline orchestrator
│   ├── utils.py          # Utility functions
│   └── __init__.py       # Package initialization
├── data/                  # Input video files (add your videos here)
├── output/               # Processing results (auto-created)
│   ├── scenes/          # Scene metadata (JSON files)
│   └── keyframes/       # Extracted keyframes (images)
├── tests/                # Unit tests
├── config/              # Configuration files
├── example.py           # Example usage script
├── requirements.txt     # Python dependencies
├── README.md           # Full documentation
└── venv/              # Virtual environment (auto-created)
```

## Basic Usage

### Minimal Example

```python
from src.video_processor import VideoProcessor
from src.config import Config

# Create processor with default config
processor = VideoProcessor()

# Process a video
results = processor.process_video("data/my_video.mp4")

# Access detected scenes
for scene in results['scenes']:
    print(f"Scene at {scene['start_time']:.2f}s duration {scene['duration']:.2f}s")
```

### Custom Configuration

```python
from src.config import Config
from src.video_processor import VideoProcessor

config = Config(
    scene_threshold=20.0,      # More sensitive (lower = more scenes)
    min_scene_length=1.0,      # Minimum 1 second per scene
    frame_skip=1,              # Check every frame (slower but accurate)
    extract_keyframes=True
)

processor = VideoProcessor(config)
results = processor.process_video("data/my_video.mp4")
```

## Configuration Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `scene_threshold` | 27.0 | Sensitivity to changes (15-50 range typical) |
| `min_scene_length` | 0.5 | Minimum scene duration (seconds) |
| `frame_skip` | 2 | Process every Nth frame (higher = faster) |
| `extract_keyframes` | True | Extract preview images |
| `output_dir` | `output/` | Results directory |

## Tuning for Your Videos

### Too Few Scenes Detected?
- Lower `scene_threshold` (e.g., 20.0 instead of 27.0)
- Lower `frame_skip` to check more frames

### Too Many False Detections?
- Raise `scene_threshold` (e.g., 35.0)
- Increase `min_scene_length`
- Increase `frame_skip`

### Processing Too Slow?
- Increase `frame_skip` (e.g., 4 or 5)
- Lower image resolution manually
- Process shorter video clips

## What Gets Generated

For each processed video, the following outputs are created:

1. **Metadata** (`output/scenes/{video_name}_scenes.json`):
   - List of detected scenes with timestamps
   - Frame numbers and duration
   - Confidence scores

2. **Keyframes** (`output/keyframes/`):
   - JPEG images of scene boundaries
   - Useful for quick preview/thumbnails

3. **Console Output**:
   - Scene detection progress
   - Statistics and timing

## Next Steps

1. **Test with Sample Video**: Add a video file to `data/` and run `example.py`
2. **Customize Settings**: Adjust `scene_threshold` in `example.py` based on your videos
3. **Integration**: Import modules in your own Python projects
4. **Advanced Use**: Extend `SceneDetector` for custom detection algorithms

## Troubleshooting

**Virtual environment not activating?**
- Make sure you're in the project root directory
- Try the full path: `d:\VIdeo processing poc\venv\Scripts\activate`

**ImportError when running scripts?**
- Ensure virtual environment is activated (you should see `(venv)` in terminal)
- Reinstall requirements: `pip install -r requirements.txt`

**No scenes detected?**
- Check if the video file is valid
- Try lowering `scene_threshold` to 15-20
- Check video format is compatible with OpenCV

## Performance Tips

- **Frame Skip**: Higher values = faster but less accurate
  - Recommended: 2-4 for normal videos, 1-2 for precise detection
- **Resolution**: Larger videos process slower
  - Frame resizing is automatic; see `config.max_frame_height`
- **Batch Processing**: Process multiple small videos faster than one large video

## Further Documentation

See `README.md` for:
- Detailed algorithm explanation
- All configuration options
- Advanced usage examples
- Feature roadmap

---

**Ready to process videos?** Place a video in `data/` and run `python example.py`
