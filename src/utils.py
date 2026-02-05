"""
Utility functions for the video processing pipeline.
Includes FFmpeg/ffprobe CLI wrappers for video I/O operations.
"""

import subprocess
import json
import os
import tempfile
from typing import Optional, Dict, Any
from datetime import datetime
from pathlib import Path


def log_message(config: 'Config', message: str) -> None:
    """
    Log a message if verbose mode is enabled.
    
    Args:
        config: Configuration object
        message: Message to log
    """
    if config.verbose:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")


def format_timestamp(seconds: float) -> str:
    """
    Format timestamp in seconds to HH:MM:SS format.
    
    Args:
        seconds: Time in seconds
        
    Returns:
        Formatted timestamp string
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def _check_ffmpeg_available() -> bool:
    """
    Check if FFmpeg/ffprobe is available in system PATH.
    
    Returns:
        True if both ffmpeg and ffprobe are available
    """
    try:
        subprocess.run(['ffmpeg', '-version'], 
                      capture_output=True, 
                      timeout=5)
        subprocess.run(['ffprobe', '-version'], 
                      capture_output=True, 
                      timeout=5)
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def get_video_info(video_path: str) -> Dict[str, Any]:
    """
    Get basic information about a video file using ffprobe.
    
    FFmpeg is superior to OpenCV for production use because:
    - Supports virtually all codec formats and containers
    - More reliable metadata extraction for edge cases
    - Better error handling for corrupted files
    - Doesn't lock the file for extended periods
    - More consistent across different platforms and video sources
    
    Args:
        video_path: Path to video file
        
    Returns:
        Dictionary with video information (fps, frame_count, width, height, duration_seconds, duration_formatted)
        
    Raises:
        RuntimeError: If ffprobe is not installed or fails
        ValueError: If video file cannot be analyzed
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")
    
    if not _check_ffmpeg_available():
        raise RuntimeError(
            "FFmpeg/ffprobe not found. Install via:\n"
            "  Windows: choco install ffmpeg\n"
            "  macOS: brew install ffmpeg\n"
            "  Linux: apt-get install ffmpeg"
        )
    
    try:
        # Use ffprobe to extract metadata
        cmd = [
            'ffprobe', '-v', 'error',
            '-select_streams', 'v:0',
            '-show_entries', 'stream=r_frame_rate,nb_frames,width,height,duration',
            '-of', 'json',
            video_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode != 0:
            raise ValueError(f"ffprobe failed to analyze video: {result.stderr}")
        
        probe_data = json.loads(result.stdout)
        
        if not probe_data.get('streams'):
            raise ValueError("No video stream found in file")
        
        stream = probe_data['streams'][0]
        
        # Parse frame rate (may be in "num/den" format)
        fps_str = stream.get('r_frame_rate', '30/1')
        if '/' in fps_str:
            num, den = map(float, fps_str.split('/'))
            fps = num / den if den != 0 else 30.0
        else:
            fps = float(fps_str)
        
        # Get frame count - ffprobe may not always provide it directly
        frame_count = None
        if 'nb_frames' in stream:
            frame_count = int(stream['nb_frames'])
        elif 'duration' in stream:
            # Calculate from duration if nb_frames unavailable
            duration = float(stream['duration'])
            frame_count = int(duration * fps)
        
        if frame_count is None:
            # Fallback: use -show_entries format=duration if stream duration missing
            cmd_alt = [
                'ffprobe', '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'json',
                video_path
            ]
            result_alt = subprocess.run(cmd_alt, capture_output=True, text=True, timeout=30)
            if result_alt.returncode == 0:
                format_data = json.loads(result_alt.stdout)
                duration = float(format_data.get('format', {}).get('duration', 0))
                frame_count = int(duration * fps)
            else:
                frame_count = 0
        
        duration_seconds = frame_count / fps if fps > 0 else 0
        
        info = {
            'fps': fps,
            'frame_count': frame_count,
            'width': int(stream.get('width', 0)),
            'height': int(stream.get('height', 0)),
            'duration_seconds': duration_seconds,
            'duration_formatted': format_timestamp(duration_seconds)
        }
        
        return info
        
    except subprocess.TimeoutExpired:
        raise RuntimeError("ffprobe timeout - video file may be corrupted")
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse ffprobe output: {e}")
    except Exception as e:
        raise ValueError(f"Error extracting video info: {e}")


def extract_frame_ffmpeg(
    video_path: str,
    frame_number: int,
    fps: float,
    output_path: str
) -> bool:
    """
    Extract a single frame from video at specified frame number using FFmpeg.
    
    FFmpeg advantages over OpenCV:
    - Handles codec edge cases and corrupted frames gracefully
    - More efficient memory usage - doesn't decode entire video
    - Supports direct JPEG encoding without intermediate buffers
    - Better handling of various pixel formats and color spaces
    
    Args:
        video_path: Path to source video
        frame_number: Frame number to extract (0-indexed)
        fps: Frames per second of video
        output_path: Where to save the extracted frame (JPEG)
        
    Returns:
        True if successful, False otherwise
        
    Raises:
        RuntimeError: If ffmpeg is not installed
    """
    if not _check_ffmpeg_available():
        raise RuntimeError(
            "FFmpeg not found. Install via:\n"
            "  Windows: choco install ffmpeg\n"
            "  macOS: brew install ffmpeg\n"
            "  Linux: apt-get install ffmpeg"
        )
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Calculate timestamp from frame number
    timestamp = frame_number / fps if fps > 0 else 0
    time_str = format_timestamp(timestamp)
    
    try:
        # Use FFmpeg to extract frame at specific timestamp
        # This is more efficient than seeking frame-by-frame
        cmd = [
            'ffmpeg',
            '-y',  # Overwrite output file without asking
            '-ss', f'{timestamp:.3f}',  # Seek to timestamp
            '-i', video_path,
            '-vframes', '1',  # Extract only 1 frame
            '-q:v', '2',  # Quality (2 = high quality JPEG)
            '-f', 'image2',  # Output format
            output_path
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            return False
        
        return os.path.exists(output_path)
        
    except subprocess.TimeoutExpired:
        return False
    except Exception:
        return False
