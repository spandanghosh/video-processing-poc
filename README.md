# Video Processing POC - Scene Detection

A Python-based video processing pipeline that automatically detects and extracts key moments from video files using intelligent scene change detection.

## Features

- **Automatic Scene Detection**: Identifies scene transitions and cuts in videos using histogram-based analysis
- **Frame Extraction**: Captures keyframes at scene boundaries
- **Efficient Processing**: Uses OpenCV for fast frame analysis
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

## Installation

1. **Clone/Create Virtual Environment**:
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

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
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

### Scene Detection Algorithm

1. **Frame Extraction**: Video is read frame-by-frame at specified intervals
2. **Histogram Computation**: For each frame, HSV histogram is computed
3. **Change Detection**: Compares histograms between consecutive frames
4. **Threshold Analysis**: Detects significant changes exceeding sensitivity threshold
5. **Scene Boundaries**: Marks transitions as potential scene boundaries

### Key Moments Extraction

- Scenes are identified at points where visual content changes dramatically
- Keyframes are extracted at scene boundaries for preview/thumbnail generation
- Output includes timestamps and frame indices for video editing

## Configuration Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `scene_threshold` | 27.0 | Sensitivity to scene changes (lower = more sensitive) |
| `min_scene_length` | 0.5 | Minimum scene duration in seconds |
| `frame_skip` | 2 | Process every N frames for speed |
| `extract_keyframes` | True | Whether to save keyframe images |
| `output_dir` | `output/` | Directory for extracted scenes |

## Dependencies

- **opencv-python**: Video I/O and frame processing
- **numpy**: Numerical computations for histogram analysis
- **scenedetect**: Scene boundary detection algorithms
- **ffmpeg-python**: FFmpeg wrapper for advanced video operations
- **Pillow**: Image processing and saving
- **scikit-image**: Additional image processing tools
- **matplotlib**: Visualization (optional)
- **tqdm**: Progress bars for batch processing

## Performance Notes

- Processing speed depends on video resolution and frame skip setting
- Higher `frame_skip` values = faster processing but less accuracy
- Scene detection is CPU-bound; consider GPU acceleration for batch processing
- Adjust `scene_threshold` based on your video content type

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
- Lower the `scene_threshold` value
- Check video quality and format compatibility
- Verify FFmpeg installation for format support

### Issue: Too many false positives
- Increase the `scene_threshold` value
- Increase `min_scene_length` to filter short scenes
- Increase `frame_skip` to reduce noise sensitivity

### Issue: Slow processing
- Increase `frame_skip` value
- Reduce video resolution
- Process shorter video clips
