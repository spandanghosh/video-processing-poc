#!/usr/bin/env python3
"""
Quick validation script to verify FFmpeg integration.
Checks imports, FFmpeg availability, and basic functionality.
"""

import sys
import os

print("=" * 70)
print("FFmpeg Integration Validation")
print("=" * 70)

# Test 1: Check Python imports
print("\n[1/5] Checking Python imports...")
try:
    import numpy
    print("  ✓ numpy")
    from PIL import Image
    print("  ✓ Pillow (PIL)")
    from skimage.color import rgb2hsv
    print("  ✓ scikit-image")
    
    from src.config import Config
    print("  ✓ src.config")
    from src.utils import get_video_info, extract_frame_ffmpeg, log_message
    print("  ✓ src.utils (FFmpeg wrappers)")
    from src.scene_detector import SceneDetector, Scene
    print("  ✓ src.scene_detector (FFmpeg-based)")
    from src.video_processor import VideoProcessor
    print("  ✓ src.video_processor (FFmpeg-based)")
except ImportError as e:
    print(f"  ✗ Import error: {e}")
    sys.exit(1)

# Test 2: Check FFmpeg availability
print("\n[2/5] Checking FFmpeg/ffprobe availability...")
import subprocess
try:
    result = subprocess.run(['ffmpeg', '-version'], capture_output=True, timeout=5)
    if result.returncode == 0:
        version_line = result.stdout.decode().split('\n')[0]
        print(f"  ✓ ffmpeg: {version_line}")
    else:
        print("  ✗ ffmpeg found but not working")
        sys.exit(1)
except FileNotFoundError:
    print("  ✗ ffmpeg not found in PATH")
    print("    Install with: choco install ffmpeg (Windows), brew install ffmpeg (macOS), apt-get install ffmpeg (Linux)")
    sys.exit(1)

try:
    result = subprocess.run(['ffprobe', '-version'], capture_output=True, timeout=5)
    if result.returncode == 0:
        version_line = result.stdout.decode().split('\n')[0]
        print(f"  ✓ ffprobe: {version_line}")
    else:
        print("  ✗ ffprobe found but not working")
        sys.exit(1)
except FileNotFoundError:
    print("  ✗ ffprobe not found in PATH")
    sys.exit(1)

# Test 3: Check video file
print("\n[3/5] Checking test video...")
test_video_paths = [
    "data/Killing_Time_-_1_Minute_Short_Film_Shot_on_iPhone_720p.mp4",
    r"D:\VIdeo processing poc\data\Killing_Time_-_1_Minute_Short_Film_Shot_on_iPhone_720p.mp4"
]

video_path = None
for path in test_video_paths:
    if os.path.exists(path):
        video_path = path
        print(f"  ✓ Test video found: {os.path.basename(video_path)}")
        break

if video_path is None:
    print(f"  ⚠ Test video not found. You'll need to place a video in 'data/' directory")
    print(f"    Looked in:")
    for path in test_video_paths:
        print(f"      - {os.path.abspath(path)}")

# Test 4: Test get_video_info
print("\n[4/5] Testing get_video_info() via ffprobe...")
try:
    if video_path and os.path.exists(video_path):
        info = get_video_info(video_path)
        print(f"  ✓ Video info extracted:")
        print(f"    - Resolution: {info['width']}x{info['height']}")
        print(f"    - FPS: {info['fps']}")
        print(f"    - Frame count: {info['frame_count']}")
        print(f"    - Duration: {info['duration_formatted']}")
    else:
        print("  ⚠ Skipping (no test video available)")
except Exception as e:
    print(f"  ✗ Error: {e}")
    sys.exit(1)

# Test 5: Test Config and VideoProcessor instantiation
print("\n[5/5] Testing VideoProcessor initialization...")
try:
    config = Config(
        scene_threshold=27.0,
        frame_skip=2,
        extract_keyframes=True,
        verbose=False
    )
    processor = VideoProcessor(config)
    print(f"  ✓ VideoProcessor created successfully")
    print(f"    - Scene threshold: {config.scene_threshold}")
    print(f"    - Frame skip: {config.frame_skip}")
    print(f"    - Extract keyframes: {config.extract_keyframes}")
except Exception as e:
    print(f"  ✗ Error: {e}")
    sys.exit(1)

print("\n" + "=" * 70)
print("✓ All validation checks passed!")
print("=" * 70)
print("\nNext steps:")
print("1. Run: python example.py")
print("2. Or integrate directly into your pipeline:")
print("   processor = VideoProcessor(config)")
print("   results = processor.process_video('video.mp4')")
print("\nFor details, see FFMPEG_INTEGRATION_SUMMARY.md")
