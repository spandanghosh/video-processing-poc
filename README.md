# Video Processing POC - Scene Detection

A Python-based video processing pipeline that automatically detects and extracts key moments from video files using intelligent scene change detection.

## Features

- **Automatic Scene Detection**: Identifies scene transitions and cuts in videos using histogram-based analysis
- **Frame Extraction**: Captures keyframes at scene boundaries
- **Efficient Processing**: Uses FFmpeg for reliable video codec support across formats
- **Configurable Thresholds**: Adjust sensitivity for different video types
- **Batch Processing**: Process multiple videos or organize scene detection results

## Project Structure

```
video-processing-poc/
├── src/
│   ├── __init__.py
│   ├── config.py              # Configuration and constants
│   ├── scene_detector.py      # Scene detection logic
│   ├── video_processor.py     # Main video processing pipeline
│   └── utils.py               # Utility functions
├── tests/                      # Unit tests
├── config/                     # Configuration files
├── data/                       # Input video files
├── output/                     # Extracted scenes and keyframes
├── requirements.txt            # Project dependencies
└── README.md                   # This file
```

## Prerequisites

### FFmpeg Installation (Required)

This project requires FFmpeg to be installed on your system for video processing.

**Windows** (using Chocolatey):
```bash
choco install ffmpeg
```

**macOS** (using Homebrew):
```bash
brew install ffmpeg
```

**Linux** (Debian/Ubuntu):
```bash
sudo apt-get install ffmpeg
```

Verify installation:
```bash
ffmpeg -version
ffprobe -version
```

## Installation

1. **Create Virtual Environment**:
   ```bash
   python -m venv venv
   ```

2. **Activate Virtual Environment**:
   - Windows:
     ```bash
     venv\Scripts\activate
     ```
   - macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

3. **Install Python Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Verify Installation**:
   ```bash
   python validate_ffmpeg_integration.py
   ```

## Usage

### Basic Scene Detection

```python
from src.video_processor import VideoProcessor
from src.config import Config

# Initialize processor with default config
config = Config()
processor = VideoProcessor(config)

# Process a video file
video_path = "data/sample_video.mp4"
scenes = processor.detect_scenes(video_path)

# Extract keyframes at scene boundaries
keyframes = processor.extract_keyframes(video_path, scenes)
```

### Advanced Configuration

```python
from src.config import Config

# Custom configuration
config = Config(
    scene_threshold=27.0,      # Lower = more sensitive
    min_scene_length=0.5,       # Minimum scene duration (seconds)
    frame_skip=2,               # Process every Nth frame
    extract_keyframes=True
)
```

## How It Works

### Complete Processing Flow

```
User Input Video
      ↓
[1] Video Metadata Extraction (ffprobe)
    └─ Get: fps, frame_count, resolution, duration
      ↓
[2] Frame Sampling Strategy
    └─ Skip N frames based on frame_skip parameter
      ↓
[3] For Each Frame:
    ├─ Extract frame at timestamp (ffmpeg)
    ├─ Load image (Pillow/PIL)
    ├─ Convert RGB → HSV color space (scikit-image)
    ├─ Compute histogram (numpy) - 50 bins × 3 channels = 150 values
    ├─ Compare with previous frame using Bhattacharyya distance
    └─ If distance > threshold → Potential scene boundary
      ↓
[4] Scene Boundary Detection
    ├─ Identify significant histogram changes
    ├─ Filter out very short scenes (min_scene_length)
    └─ Create Scene objects with metadata (start/end time, confidence)
      ↓
[5] Keyframe Extraction
    ├─ Extract frame at scene boundary
    ├─ Resize if height > max_frame_height
    ├─ Save as JPEG with quality setting
    └─ Record metadata
      ↓
[6] Output Generation
    ├─ JSON metadata file (scene boundaries, timestamps, confidence)
    ├─ JPEG keyframe images (preview/thumbnails)
    └─ Return results dictionary
```

### Scene Detection Algorithm (Detailed)

1. **Frame Extraction Strategy**
   - Uses FFmpeg for reliable codec support
   - Extracts frames at specified intervals (frame_skip)
   - Converts timestamps to frame numbers based on FPS

2. **Histogram Computation**
   - Each frame converted from RGB to HSV color space
   - HSV chosen because it's more robust to lighting changes:
     - **H (Hue)**: Color (0-180)
     - **S (Saturation)**: Color purity (0-1)
     - **V (Value)**: Brightness (0-1)
   - Computes 3 histograms (50 bins each):
     - Hue: 0-180 range → 50 bins
     - Saturation: 0-1 range → 50 bins
     - Value: 0-1 range → 50 bins
   - Total feature vector: 150 values per frame

3. **Distance Calculation (Bhattacharyya)**
   - Measures histogram similarity between consecutive frames
   - Formula: `distance = sqrt(1 - sum(sqrt(h1[i] * h2[i])))`
   - Scaled to 0-100 range for interpretability
   - **Score meaning**:
     - 0-10: Nearly identical frames
     - 10-25: Minor changes (lighting, motion)
     - 25-40: Noticeable changes
     - 40-100: Significant scene change

4. **Threshold Detection**
   - Compares distance against `scene_threshold` parameter
   - If distance > threshold → Mark as potential scene boundary
   - Default threshold: 27.0 (middle of sensitivity range)

5. **Scene Filtering**
   - Removes very short scenes (< min_scene_length)
   - Calculates confidence score based on histogram distance
   - Creates final Scene objects with all metadata

### Why FFmpeg Instead of OpenCV?

| Aspect | FFmpeg | OpenCV |
|--------|--------|--------|
| **Codec Support** | ✅ Universal (all codecs/containers) | ⚠️ Build-dependent, limited support |
| **Error Handling** | ✅ Graceful recovery from corruption | ❌ Can crash on bad data |
| **Memory Usage** | ✅ Streams frames, low memory | ❌ Keeps entire video in memory |
| **File Locking** | ✅ Releases after each frame | ❌ Locks file for duration |
| **Speed** | ⚠️ Slightly slower (subprocess overhead) | ✅ Faster (direct memory access) |
| **Reliability** | ✅ Production-grade | ⚠️ Development-focused |

### Key Moments Extraction

- Scenes are identified at points where visual content changes dramatically
- Keyframes are extracted at scene boundaries for preview/thumbnail generation
- Output includes timestamps and frame indices for video editing
- Confidence scores indicate reliability of detection (0-100%)

## Configuration Parameters

| Parameter | Default | Range | Description |
|-----------|---------|-------|-------------|
| `scene_threshold` | 27.0 | 10-50 | Sensitivity to scene changes (lower = more sensitive). Typical: 15-20 (sensitive), 27-35 (balanced), 40-50 (strict) |
| `min_scene_length` | 0.5 | 0.1-10 | Minimum scene duration in seconds. Filters out false positives from brief flashes or transitions |
| `frame_skip` | 2 | 1-10 | Process every N frames (higher = faster but less accurate). Balance: skip=2-4, skip=1 (precise), skip=6+ (fast) |
| `max_frame_height` | 720 | 180-1080 | Maximum frame height for analysis (scales down for speed). Lower = 3-4x faster but less detail |
| `extract_keyframes` | True | - | Whether to extract and save keyframe images at scene boundaries |
| `keyframe_quality` | 95 | 1-100 | JPEG quality for saved keyframes (lower = smaller files, lower quality) |
| `output_dir` | `output/` | - | Root directory for all output files |
| `verbose` | True | - | Enable detailed logging output for debugging |
| `color_space` | `hsv` | hsv/rgb/bgr | Color space for histogram computation (HSV recommended) |

## Dependencies

### System Requirements
- **FFmpeg**: Command-line tool for video codec support and frame extraction
- **Python 3.10+**: Core runtime

### Python Packages
- **numpy**: Numerical computations for histogram analysis
- **Pillow**: Image loading and saving for keyframe extraction
- **scikit-image**: HSV color space conversion for scene detection
- **matplotlib**: Visualization (optional)
- **tqdm**: Progress bars for batch processing

See [requirements.txt](requirements.txt) for exact versions.

## Performance Notes

### Processing Speed Analysis

Processing is **CPU-intensive** due to per-frame histogram analysis:

**Current Performance (Default Settings):**
- Video: 1 minute (1,500 frames)
- Settings: frame_skip=4, max_frame_height=360
- Frames analyzed: ~375 (25% of total)
- Processing time: ~6-7 minutes
- Speed: ~55 frames/minute

**Speed Breakdown Per Frame:**
- FFmpeg extraction: 0.3s (subprocess overhead)
- Image loading: 0.1s (PIL from disk)
- RGB→HSV conversion: 0.3s (numpy pixel math)
- Histogram computation: 0.2s (150 bins × pixels)
- Distance calculation: 0.1s (Bhattacharyya)
- Keyframe JPEG export: 0.1s (disk I/O)
- **Total: ~1.1 seconds per frame**

### Speed Optimization

Higher `frame_skip` values = faster processing but less accuracy:

| Config | Frames Analyzed | Time | Speed | Accuracy |
|--------|-----------------|------|-------|----------|
| skip=2, h=720 | 750 | 14 min | 50 f/min | Excellent |
| skip=4, h=360 | 375 | 6.5 min | 55 f/min | Good |
| skip=6, h=180 | 250 | 2.5 min | 100 f/min | Fair |
| skip=10, h=360 | 150 | 1.5 min | 100 f/min | Poor |

**Recommendations:**
- Professional work: `frame_skip=2, max_frame_height=720`
- Balanced: `frame_skip=4, max_frame_height=360` (current)
- Quick preview: `frame_skip=6-8, max_frame_height=180`

### Why FFmpeg is Slower Than OpenCV

- **Subprocess overhead**: Each frame extraction spawns a new process (~0.3s overhead)
- **Codec handling**: Universal codec support adds processing cost
- **Reliability**: Error handling checks slow down slightly
- **Tradeoff**: Worth it for robustness and compatibility

Consider GPU acceleration (CUDA/VAAPI) or batch processing for production use.

### Memory Usage

- **Memory efficient**: Processes one frame at a time
- **Typical usage**: 100-200 MB (mostly temporary files)
- **Peak usage**: During histogram computation (200-300 MB)
- **Disk I/O**: Creates temporary frame files (cleaned up after processing)

## Future Enhancements

- GPU acceleration for faster processing
- Machine learning-based scene classification
- Multi-threading for batch processing
- Web UI for interactive configuration
- Object detection at scene boundaries
- Temporal segmentation for content analysis

## License

MIT License - See LICENSE file for details

## Troubleshooting

### Issue: No scenes detected
**Solutions:**
- Lower the `scene_threshold` value (try 15-20 instead of 27)
  ```python
  config = Config(scene_threshold=20.0)
  ```
- Reduce `frame_skip` to analyze more frames (try 1-2 for better accuracy)
  ```python
  config = Config(frame_skip=1)
  ```
- Check video format is supported: `ffprobe your_video.mp4`
- Verify FFmpeg installation: `ffmpeg -version`

### Issue: Too many false positives
**Solutions:**
- Increase the `scene_threshold` (try 35-40 for stricter detection)
  ```python
  config = Config(scene_threshold=35.0)
  ```
- Increase `min_scene_length` to filter short scenes (try 1-2 seconds)
  ```python
  config = Config(min_scene_length=2.0)
  ```
- Increase `frame_skip` to reduce noise sensitivity (try 4-6)
  ```python
  config = Config(frame_skip=6)
  ```

### Issue: Slow processing
**Solutions:**
- Increase `frame_skip` value (4 → 8 gives ~2x speedup)
  ```python
  config = Config(frame_skip=8)
  ```
- Reduce `max_frame_height` (720 → 360 gives ~2x speedup)
  ```python
  config = Config(max_frame_height=360)
  ```
- Process shorter video clips separately
- Check CPU usage: processing should be CPU-bound at 90-100%

### Issue: "FFmpeg not found" error
**Solutions:**
- **Windows**: Install via Chocolatey (run PowerShell as admin)
  ```bash
  choco install ffmpeg
  ```
- **macOS**: Install via Homebrew
  ```bash
  brew install ffmpeg
  ```
- **Linux**: Install via apt
  ```bash
  sudo apt-get install ffmpeg
  ```
- Verify installation:
  ```bash
  ffmpeg -version
  ffprobe -version
  ```
- Restart VS Code/Python after installation (PATH needs to refresh)

### Issue: "Cannot create directory" or "Permission denied"
**Solutions:**
- Ensure `output/` directory exists with write permissions
  ```bash
  mkdir output
  mkdir output/scenes
  mkdir output/keyframes
  ```
- Check file permissions: `ls -la output/`
- Run script from correct directory: `cd /path/to/project`

### Issue: Video file not found
**Solutions:**
- Use absolute path: `"C:/Users/name/Videos/video.mp4"`
- Or use relative path: `"data/video.mp4"` (from project root)
- Check file exists: `ls data/your_video.mp4`
- Verify filename spelling (case-sensitive on Linux/macOS)

### Issue: Out of memory on large videos
**Solutions:**
- Reduce `max_frame_height` (720 → 180)
- Increase `frame_skip` (2 → 8)
- Split large videos into segments and process separately
- Run on system with more RAM available

## Practical Examples

### Example 1: Quick Preview (Speed Priority)
```python
from src.video_processor import VideoProcessor
from src.config import Config

config = Config(
    scene_threshold=30.0,     # Less sensitive
    frame_skip=6,             # Skip 5 of 6 frames
    max_frame_height=180,     # 180p processing
    extract_keyframes=False   # Skip image saving
)

processor = VideoProcessor(config)
results = processor.process_video("data/test.mp4")
print(f"Found {results['total_scenes']} scenes in ~2 minutes")
```

### Example 2: Accurate Detection (Quality Priority)
```python
from src.video_processor import VideoProcessor
from src.config import Config

config = Config(
    scene_threshold=20.0,     # More sensitive
    frame_skip=1,             # Analyze every frame
    max_frame_height=720,     # Full resolution
    extract_keyframes=True    # Save all keyframes
)

processor = VideoProcessor(config)
results = processor.process_video("data/test.mp4")
print(f"Found {results['total_scenes']} scenes with high accuracy")
```

### Example 3: Balanced/Recommended
```python
from src.video_processor import VideoProcessor
from src.config import Config

config = Config(
    scene_threshold=27.0,     # Balanced sensitivity
    frame_skip=4,             # Skip 3 of 4 frames
    max_frame_height=360,     # Medium resolution
    extract_keyframes=True    # Save keyframes
)

processor = VideoProcessor(config)
results = processor.process_video("data/test.mp4")
print(f"Found {results['total_scenes']} scenes (balanced speed/accuracy)")
```

### Example 4: Batch Processing Multiple Videos
```python
from src.video_processor import VideoProcessor
from src.config import Config
import os

config = Config(scene_threshold=27.0, frame_skip=4)
processor = VideoProcessor(config)

videos = [f for f in os.listdir("data/") if f.endswith(('.mp4', '.mkv', '.avi'))]

for video in videos:
    print(f"Processing: {video}")
    results = processor.process_video(f"data/{video}")
    print(f"  → Found {results['total_scenes']} scenes")
    print(f"  → Saved to: {results['output_dir']}")
```

### Example 5: Reading Results JSON
```python
import json

with open("output/scenes/video_scenes.json") as f:
    data = json.load(f)

print(f"Total scenes: {data['total_scenes']}")
for idx, scene in enumerate(data['scenes'], 1):
    print(f"Scene {idx}: {scene['start_time']:.1f}s - {scene['end_time']:.1f}s "
          f"(confidence: {scene['confidence']:.0f}%)")
```

## Output Format

### JSON Metadata Structure
```json
{
  "video_path": "data/video.mp4",
  "video_name": "video",
  "total_scenes": 5,
  "scenes": [
    {
      "start_frame": 0,
      "end_frame": 250,
      "start_time": 0.0,
      "end_time": 10.0,
      "duration": 10.0,
      "confidence": 85.5
    }
  ],
  "keyframes": [
    {
      "scene_index": 0,
      "type": "start",
      "frame": 0,
      "timestamp": 0.0,
      "file": "video_scene_000_start.jpg",
      "path": "output/keyframes/video_scene_000_start.jpg"
    }
  ]
}
```

### Output Directory Structure
```
output/
├── scenes/
│   ├── video1_scenes.json
│   ├── video2_scenes.json
│   └── ...
└── keyframes/
    ├── video1_scene_000_start.jpg
    ├── video1_scene_001_start.jpg
    ├── video2_scene_000_start.jpg
    └── ...
```
