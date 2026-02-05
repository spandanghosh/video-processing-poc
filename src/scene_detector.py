"""
Scene detection module.
Detects scene boundaries in videos using histogram-based analysis.
"""

import cv2
import numpy as np
from typing import List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class Scene:
    """Represents a detected scene in a video."""
    
    start_frame: int
    """Frame index where scene starts."""
    
    end_frame: int
    """Frame index where scene ends."""
    
    start_time: float
    """Timestamp where scene starts (seconds)."""
    
    end_time: float
    """Timestamp where scene ends (seconds)."""
    
    duration: float
    """Scene duration in seconds."""
    
    confidence: float
    """Confidence score of scene boundary detection (0-100)."""
    
    def __str__(self) -> str:
        return (
            f"Scene({self.start_time:.2f}s - {self.end_time:.2f}s, "
            f"duration={self.duration:.2f}s, confidence={self.confidence:.1f}%)"
        )


class SceneDetector:
    """
    Detects scene boundaries in videos using histogram comparison.
    
    Algorithm:
    1. Computes HSV histogram for each frame
    2. Compares consecutive frames using histogram difference
    3. Detects significant changes above threshold
    4. Groups nearby detections into scene boundaries
    """
    
    def __init__(self, threshold: float = 27.0, min_scene_length: float = 0.5):
        """
        Initialize scene detector.
        
        Args:
            threshold: Sensitivity threshold for scene detection (lower = more sensitive)
            min_scene_length: Minimum scene duration in seconds
        """
        self.threshold = threshold
        self.min_scene_length = min_scene_length
        self.histogram_cache = {}
    
    def detect_scenes(
        self, 
        video_path: str, 
        frame_skip: int = 2
    ) -> List[Scene]:
        """
        Detect scenes in a video file.
        
        Args:
            video_path: Path to video file
            frame_skip: Process every N frames for speed
            
        Returns:
            List of detected Scene objects
        """
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        if fps == 0:
            raise ValueError(f"Cannot determine FPS for video: {video_path}")
        
        frame_count = 0
        prev_histogram = None
        scene_boundaries = []
        last_boundary_frame = 0
        min_frame_gap = int(self.min_scene_length * fps)
        
        while True:
            ret, frame = cap.read()
            
            if not ret:
                break
            
            # Process only every Nth frame
            if frame_count % frame_skip != 0:
                frame_count += 1
                continue
            
            # Compute HSV histogram
            hsv_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            histogram = self._compute_histogram(hsv_frame)
            
            # Compare with previous frame
            if prev_histogram is not None:
                difference = self._histogram_difference(prev_histogram, histogram)
                
                # Check if difference exceeds threshold
                if difference > self.threshold:
                    # Enforce minimum scene length
                    if frame_count - last_boundary_frame >= min_frame_gap:
                        scene_boundaries.append({
                            'frame': frame_count,
                            'time': frame_count / fps,
                            'difference': difference
                        })
                        last_boundary_frame = frame_count
            
            prev_histogram = histogram
            frame_count += 1
        
        cap.release()
        
        # Convert boundaries to Scene objects
        scenes = self._boundaries_to_scenes(
            scene_boundaries, 
            total_frames, 
            fps
        )
        
        return scenes
    
    def _compute_histogram(self, hsv_frame: np.ndarray) -> np.ndarray:
        """
        Compute HSV histogram for a frame.
        
        Args:
            hsv_frame: Frame in HSV color space
            
        Returns:
            Normalized histogram array
        """
        # Compute histogram for each channel
        hist_h = cv2.calcHist([hsv_frame], [0], None, [50], [0, 180])
        hist_s = cv2.calcHist([hsv_frame], [1], None, [50], [0, 256])
        hist_v = cv2.calcHist([hsv_frame], [2], None, [50], [0, 256])
        
        # Normalize and concatenate
        hist_h = cv2.normalize(hist_h, hist_h).flatten()
        hist_s = cv2.normalize(hist_s, hist_s).flatten()
        hist_v = cv2.normalize(hist_v, hist_v).flatten()
        
        return np.concatenate([hist_h, hist_s, hist_v])
    
    def _histogram_difference(
        self, 
        hist1: np.ndarray, 
        hist2: np.ndarray
    ) -> float:
        """
        Compute difference between two histograms using Bhattacharyya distance.
        
        Args:
            hist1: First histogram
            hist2: Second histogram
            
        Returns:
            Distance value (0 = identical, higher = more different)
        """
        # Bhattacharyya distance
        distance = cv2.compareHist(
            hist1.reshape(-1, 1),
            hist2.reshape(-1, 1),
            cv2.HISTCMP_BHATTACHARYYA
        )
        return float(distance) * 100  # Scale to 0-100
    
    def _boundaries_to_scenes(
        self,
        boundaries: List[dict],
        total_frames: int,
        fps: float
    ) -> List[Scene]:
        """
        Convert detected boundaries to Scene objects.
        
        Args:
            boundaries: List of detected boundaries
            total_frames: Total frames in video
            fps: Frames per second
            
        Returns:
            List of Scene objects
        """
        if not boundaries:
            # Return entire video as single scene
            return [Scene(
                start_frame=0,
                end_frame=total_frames,
                start_time=0.0,
                end_time=total_frames / fps,
                duration=total_frames / fps,
                confidence=100.0
            )]
        
        scenes = []
        start_frame = 0
        
        for boundary in boundaries:
            end_frame = boundary['frame']
            duration = (end_frame - start_frame) / fps
            
            scenes.append(Scene(
                start_frame=start_frame,
                end_frame=end_frame,
                start_time=start_frame / fps,
                end_time=end_frame / fps,
                duration=duration,
                confidence=min(100.0, boundary['difference'])
            ))
            
            start_frame = end_frame
        
        # Add final scene
        duration = (total_frames - start_frame) / fps
        scenes.append(Scene(
            start_frame=start_frame,
            end_frame=total_frames,
            start_time=start_frame / fps,
            end_time=total_frames / fps,
            duration=duration,
            confidence=100.0
        ))
        
        return scenes
