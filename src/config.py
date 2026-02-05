"""
Configuration module for video processing pipeline.
Centralized configuration for scene detection and processing parameters.
"""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class Config:
    """Configuration class for video processing parameters."""
    
    # Scene Detection Parameters
    scene_threshold: float = 27.0
    """
    Sensitivity threshold for scene change detection.
    Lower values = more sensitive to changes (more scenes detected)
    Higher values = less sensitive (fewer scenes detected)
    Typical range: 15-50
    """
    
    min_scene_length: float = 0.5
    """Minimum scene duration in seconds. Filters out very short scenes."""
    
    frame_skip: int = 2
    """Process every N frames. Higher values = faster but less accurate."""
    
    # Frame Extraction Parameters
    extract_keyframes: bool = True
    """Whether to extract and save keyframe images at scene boundaries."""
    
    keyframe_format: str = "jpg"
    """Format for saving keyframes: 'jpg' or 'png'."""
    
    keyframe_quality: int = 95
    """JPEG quality for saved keyframes (0-100)."""
    
    # Output Parameters
    output_dir: str = "output"
    """Directory for storing extracted keyframes and metadata."""
    
    scenes_dir: str = "scenes"
    """Subdirectory for scene metadata and logs."""
    
    keyframes_dir: str = "keyframes"
    """Subdirectory for extracted keyframe images."""
    
    # Video Processing Parameters
    max_frame_height: int = 720
    """Maximum frame height for processing (scales down for speed)."""
    
    color_space: str = "hsv"
    """Color space for histogram computation: 'hsv', 'rgb', or 'bgr'."""
    
    # Logging Parameters
    verbose: bool = True
    """Enable detailed logging output."""
    
    save_metadata: bool = True
    """Save scene detection metadata to JSON files."""
    
    def get_output_scenes_dir(self) -> str:
        """Get the full path for scenes directory."""
        return os.path.join(self.output_dir, self.scenes_dir)
    
    def get_output_keyframes_dir(self) -> str:
        """Get the full path for keyframes directory."""
        return os.path.join(self.output_dir, self.keyframes_dir)
    
    def create_output_dirs(self) -> None:
        """Create output directories if they don't exist."""
        os.makedirs(self.get_output_scenes_dir(), exist_ok=True)
        os.makedirs(self.get_output_keyframes_dir(), exist_ok=True)
    
    def __str__(self) -> str:
        """String representation of configuration."""
        return (
            f"Config(\n"
            f"  scene_threshold={self.scene_threshold},\n"
            f"  min_scene_length={self.min_scene_length},\n"
            f"  frame_skip={self.frame_skip},\n"
            f"  extract_keyframes={self.extract_keyframes},\n"
            f"  output_dir='{self.output_dir}'\n"
            f")"
        )


# Default configuration instance
DEFAULT_CONFIG = Config()
