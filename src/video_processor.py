"""
Main video processing pipeline module.
Orchestrates scene detection and keyframe extraction.
Uses FFmpeg/ffprobe for video I/O operations instead of OpenCV.
"""

import os
import json
from typing import List, Optional, Dict, Any
from pathlib import Path
from PIL import Image

from src.scene_detector import SceneDetector, Scene
from src.config import Config
from src.utils import log_message, extract_frame_ffmpeg, get_video_info


class VideoProcessor:
    """
    Main video processing pipeline using FFmpeg for video I/O.
    
    Benefits of FFmpeg over OpenCV:
    - Supports broader range of codec formats and containers
    - Better error handling and recovery for edge cases
    - More stable performance across different video sources
    - Superior memory efficiency for large files
    - Handles codec-specific issues transparently
    - Better platform compatibility
    
    Handles:
    - Scene detection in videos
    - Keyframe extraction at scene boundaries
    - Metadata generation and saving
    - Results organization
    """
    
    def __init__(self, config: Optional[Config] = None):
        """
        Initialize video processor.
        
        Args:
            config: Configuration object (uses default if None)
        """
        self.config = config or Config()
        self.scene_detector = SceneDetector(
            threshold=self.config.scene_threshold,
            min_scene_length=self.config.min_scene_length
        )
        self.config.create_output_dirs()
    
    def process_video(self, video_path: str) -> Dict[str, Any]:
        """
        Process a complete video: detect scenes and extract keyframes.
        
        Uses FFmpeg for efficient frame extraction and ffprobe for metadata.
        
        Args:
            video_path: Path to input video file
            
        Returns:
            Dictionary with processing results
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        log_message(self.config, f"Processing video: {video_path}")
        
        # Detect scenes
        scenes = self.detect_scenes(video_path)
        log_message(self.config, f"Detected {len(scenes)} scenes")
        
        # Extract keyframes if enabled
        keyframes = []
        if self.config.extract_keyframes:
            keyframes = self.extract_keyframes(video_path, scenes)
            log_message(self.config, f"Extracted {len(keyframes)} keyframes")
        
        # Save metadata
        results = {
            'video_path': video_path,
            'video_name': Path(video_path).stem,
            'total_scenes': len(scenes),
            'scenes': [self._scene_to_dict(scene) for scene in scenes],
            'keyframes': keyframes
        }
        
        if self.config.save_metadata:
            self._save_metadata(video_path, results)
        
        return results
    
    def detect_scenes(self, video_path: str) -> List[Scene]:
        """
        Detect scenes in a video.
        
        Args:
            video_path: Path to input video file
            
        Returns:
            List of detected Scene objects
        """
        return self.scene_detector.detect_scenes(
            video_path,
            frame_skip=self.config.frame_skip
        )
    
    def extract_keyframes(
        self, 
        video_path: str, 
        scenes: List[Scene]
    ) -> List[Dict[str, Any]]:
        """
        Extract keyframes at scene boundaries using FFmpeg.
        
        FFmpeg is superior to OpenCV for keyframe extraction because:
        - Efficient frame seeking without decoding entire file
        - Direct codec-specific optimizations
        - Handles corrupted frames gracefully
        - Supports more pixel formats and color spaces
        - Better memory management for large videos
        - More reliable JPEG encoding quality settings
        
        Args:
            video_path: Path to input video file
            scenes: List of detected Scene objects
            
        Returns:
            List of keyframe metadata dictionaries
        """
        video_name = Path(video_path).stem
        keyframes = []
        
        # Get video info for FPS
        try:
            video_info = get_video_info(video_path)
            fps = video_info['fps']
        except Exception as e:
            log_message(self.config, f"Warning: Could not get video info: {e}")
            fps = 30.0  # Fallback
        
        for idx, scene in enumerate(scenes):
            # Extract frame at scene start using FFmpeg
            keyframe_name = f"{video_name}_scene_{idx:03d}_start.{self.config.keyframe_format}"
            keyframe_path = os.path.join(
                self.config.get_output_keyframes_dir(),
                keyframe_name
            )
            
            # Use FFmpeg to extract frame
            try:
                success = extract_frame_ffmpeg(
                    video_path,
                    scene.start_frame,
                    fps,
                    keyframe_path
                )
                
                if success:
                    # Post-process frame if needed (resize, quality adjustment)
                    self._post_process_keyframe(keyframe_path)
                    
                    keyframes.append({
                        'scene_index': idx,
                        'type': 'start',
                        'frame': scene.start_frame,
                        'timestamp': round(scene.start_time, 3),
                        'file': keyframe_name,
                        'path': keyframe_path
                    })
            except Exception as e:
                log_message(self.config, f"Warning: Could not extract keyframe {idx}: {e}")
        
        return keyframes
    
    def _post_process_keyframe(self, keyframe_path: str) -> None:
        """
        Post-process extracted keyframe (resize, quality adjustment).
        
        Args:
            keyframe_path: Path to extracted keyframe
        """
        if not os.path.exists(keyframe_path):
            return
        
        try:
            # Open with Pillow
            img = Image.open(keyframe_path)
            
            # Resize if needed
            height = img.height
            if height > self.config.max_frame_height:
                scale = self.config.max_frame_height / height
                new_width = int(img.width * scale)
                img = img.resize((new_width, self.config.max_frame_height), Image.Resampling.LANCZOS)
            
            # Re-save with quality settings if JPEG
            if self.config.keyframe_format.lower() in ['jpg', 'jpeg']:
                img.save(
                    keyframe_path,
                    'JPEG',
                    quality=self.config.keyframe_quality,
                    optimize=True
                )
            else:
                img.save(keyframe_path)
        
        except Exception as e:
            log_message(self.config, f"Warning: Could not post-process keyframe: {e}")
    
    def _scene_to_dict(self, scene: Scene) -> Dict[str, Any]:
        """Convert Scene object to dictionary."""
        return {
            'start_frame': scene.start_frame,
            'end_frame': scene.end_frame,
            'start_time': round(scene.start_time, 3),
            'end_time': round(scene.end_time, 3),
            'duration': round(scene.duration, 3),
            'confidence': round(scene.confidence, 2)
        }
    
    def _save_metadata(
        self, 
        video_path: str, 
        results: Dict[str, Any]
    ) -> None:
        """
        Save processing results to JSON file.
        
        Args:
            video_path: Original video path
            results: Processing results dictionary
        """
        video_name = Path(video_path).stem
        metadata_path = os.path.join(
            self.config.get_output_scenes_dir(),
            f"{video_name}_scenes.json"
        )
        
        os.makedirs(os.path.dirname(metadata_path), exist_ok=True)
        
        with open(metadata_path, 'w') as f:
            json.dump(results, f, indent=2)
        
        log_message(
            self.config, 
            f"Saved metadata to: {metadata_path}"
        )
