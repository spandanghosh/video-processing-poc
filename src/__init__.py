"""
Video Processing POC - Scene Detection Pipeline

A Python package for automatic scene detection and key moment extraction from videos.
"""

__version__ = "0.1.0"
__author__ = "Video Processing Team"

from src.video_processor import VideoProcessor
from src.scene_detector import SceneDetector
from src.config import Config

__all__ = ["VideoProcessor", "SceneDetector", "Config"]
