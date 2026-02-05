"""
Main video processing pipeline module.
Orchestrates scene detection and keyframe extraction.
"""

import os
import json
import cv2
from typing import List, Optional, Dict, Any
from pathlib import Path

from src.scene_detector import SceneDetector, Scene
from src.config import Config
from src.utils import log_message


class VideoProcessor:
    """
    Main video processing pipeline.
    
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
        Extract keyframes at scene boundaries.
        
        Args:
            video_path: Path to input video file
            scenes: List of detected Scene objects
            
        Returns:
            List of keyframe metadata dictionaries
        """
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        video_name = Path(video_path).stem
        keyframes = []
        
        for idx, scene in enumerate(scenes):
            # Extract frame at scene start
            cap.set(cv2.CAP_PROP_POS_FRAMES, scene.start_frame)
            ret, frame = cap.read()
            
            if ret:
                # Resize if needed
                frame = self._resize_frame(frame)
                
                # Save keyframe
                keyframe_name = f"{video_name}_scene_{idx:03d}_start.{self.config.keyframe_format}"
                keyframe_path = os.path.join(
                    self.config.get_output_keyframes_dir(),
                    keyframe_name
                )
                
                self._save_frame(frame, keyframe_path)
                
                keyframes.append({
                    'scene_index': idx,
                    'type': 'start',
                    'frame': scene.start_frame,
                    'timestamp': round(scene.start_time, 3),
                    'file': keyframe_name,
                    'path': keyframe_path
                })
        
        cap.release()
        return keyframes
    
    def _resize_frame(self, frame: 'cv2.Mat') -> 'cv2.Mat':
        """
        Resize frame to maximum height if needed.
        
        Args:
            frame: Input frame
            
        Returns:
            Resized frame
        """
        height = frame.shape[0]
        
        if height > self.config.max_frame_height:
            scale = self.config.max_frame_height / height
            width = int(frame.shape[1] * scale)
            frame = cv2.resize(
                frame,
                (width, self.config.max_frame_height),
                interpolation=cv2.INTER_AREA
            )
        
        return frame
    
    def _save_frame(self, frame: 'cv2.Mat', output_path: str) -> None:
        """
        Save frame to file.
        
        Args:
            frame: Frame to save
            output_path: Output file path
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        if self.config.keyframe_format.lower() == 'jpg':
            cv2.imwrite(
                output_path,
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, self.config.keyframe_quality]
            )
        else:
            cv2.imwrite(output_path, frame)
    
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
