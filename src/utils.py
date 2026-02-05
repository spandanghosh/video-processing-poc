"""
Utility functions for the video processing pipeline.
"""

from typing import Optional
from datetime import datetime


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


def get_video_info(video_path: str) -> dict:
    """
    Get basic information about a video file.
    
    Args:
        video_path: Path to video file
        
    Returns:
        Dictionary with video information
    """
    import cv2
    
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        raise ValueError(f"Cannot open video file: {video_path}")
    
    info = {
        'fps': cap.get(cv2.CAP_PROP_FPS),
        'frame_count': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        'codec': int(cap.get(cv2.CAP_PROP_FOURCC))
    }
    
    cap.release()
    
    # Calculate duration
    if info['fps'] > 0:
        info['duration_seconds'] = info['frame_count'] / info['fps']
        info['duration_formatted'] = format_timestamp(info['duration_seconds'])
    
    return info
