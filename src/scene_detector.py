"""
Scene detection module.
Detects scene boundaries in videos using histogram-based analysis.
Uses FFmpeg for frame extraction and numpy/scikit-image for histogram processing.
"""

import numpy as np
import tempfile
import os
import subprocess
from typing import List, Tuple, Optional
from dataclasses import dataclass
from pathlib import Path
from PIL import Image

from src.utils import get_video_info, log_message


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
    
    Uses FFmpeg for frame extraction instead of OpenCV because:
    - FFmpeg handles codec/container edge cases better
    - More efficient frame extraction (doesn't load entire video)
    - Superior support for various video formats and codecs
    - Better error recovery for corrupted files
    - More consistent behavior across different video sources
    
    Algorithm:
    1. Extracts frames using FFmpeg command-line tool
    2. Converts frames to HSV color space
    3. Computes histogram for each frame
    4. Compares consecutive frames using histogram distance
    5. Detects significant changes above threshold
    6. Groups nearby detections into scene boundaries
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
        Detect scenes in a video file using FFmpeg frame extraction.
        
        Args:
            video_path: Path to video file
            frame_skip: Process every N frames for speed
            
        Returns:
            List of detected Scene objects
        """
        # Get video metadata using ffprobe
        try:
            video_info = get_video_info(video_path)
        except Exception as e:
            raise ValueError(f"Cannot extract video info: {e}")
        
        fps = video_info['fps']
        total_frames = video_info['frame_count']
        
        if fps == 0 or total_frames == 0:
            raise ValueError(f"Invalid video properties: fps={fps}, frames={total_frames}")
        
        # Create temporary directory for frame extraction
        temp_dir = tempfile.mkdtemp(prefix='ffmpeg_frames_')
        
        try:
            frame_count = 0
            prev_histogram = None
            scene_boundaries = []
            last_boundary_frame = 0
            min_frame_gap = int(self.min_scene_length * fps)
            
            # Extract frames using FFmpeg and analyze them
            for frame_num in range(0, total_frames, frame_skip):
                timestamp = frame_num / fps if fps > 0 else 0
                
                # Extract single frame using FFmpeg
                temp_frame_path = os.path.join(temp_dir, 'temp_frame.jpg')
                
                try:
                    cmd = [
                        'ffmpeg', '-y', '-loglevel', 'error',
                        '-ss', f'{timestamp:.3f}',
                        '-i', video_path,
                        '-vframes', '1',
                        '-q:v', '2',
                        temp_frame_path
                    ]
                    
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        timeout=30
                    )
                    
                    if result.returncode != 0 or not os.path.exists(temp_frame_path):
                        frame_count += 1
                        continue
                    
                    # Load frame and convert to HSV
                    frame = Image.open(temp_frame_path)
                    frame_array = np.array(frame)
                    
                    # Convert RGB (PIL) to HSV using skimage
                    from skimage.color import rgb2hsv
                    
                    if frame_array.ndim == 2:
                        # Grayscale - skip
                        frame_count += 1
                        continue
                    
                    hsv_frame = rgb2hsv(frame_array)
                    
                    # Compute histogram
                    histogram = self._compute_histogram(hsv_frame)
                    
                    # Compare with previous frame
                    if prev_histogram is not None:
                        difference = self._histogram_difference(prev_histogram, histogram)
                        
                        # Check if difference exceeds threshold
                        if difference > self.threshold:
                            # Enforce minimum scene length
                            if frame_num - last_boundary_frame >= min_frame_gap:
                                scene_boundaries.append({
                                    'frame': frame_num,
                                    'time': timestamp,
                                    'difference': difference
                                })
                                last_boundary_frame = frame_num
                    
                    prev_histogram = histogram
                    
                    # Clean up temp frame
                    if os.path.exists(temp_frame_path):
                        os.remove(temp_frame_path)
                    
                except subprocess.TimeoutExpired:
                    pass
                except Exception:
                    pass
                finally:
                    frame_count += 1
            
            # Convert boundaries to Scene objects
            scenes = self._boundaries_to_scenes(
                scene_boundaries, 
                total_frames, 
                fps
            )
            
            return scenes
            
        finally:
            # Clean up temporary directory
            try:
                import shutil
                shutil.rmtree(temp_dir, ignore_errors=True)
            except Exception:
                pass
    
    def _compute_histogram(self, hsv_frame: np.ndarray) -> np.ndarray:
        """
        Compute HSV histogram for a frame.
        
        Processes all 3 HSV channels independently for robust color-based
        scene change detection.
        
        Args:
            hsv_frame: Frame in HSV color space (numpy array)
            
        Returns:
            Normalized histogram array (concatenated H, S, V channels)
        """
        # Ensure valid shape
        if hsv_frame.ndim != 3 or hsv_frame.shape[2] < 3:
            return np.zeros(150)
        
        # Compute histogram for each channel
        # H: 0-180 (reduced from 0-360 in standard HSV), bins=50
        # S: 0-1.0 in scikit-image, bins=50
        # V: 0-1.0 in scikit-image, bins=50
        
        hist_h = np.histogram(hsv_frame[:, :, 0] * 180, bins=50, range=(0, 180))[0]
        hist_s = np.histogram(hsv_frame[:, :, 1], bins=50, range=(0, 1))[0]
        hist_v = np.histogram(hsv_frame[:, :, 2], bins=50, range=(0, 1))[0]
        
        # Normalize each histogram
        hist_h = hist_h / (hist_h.sum() + 1e-6)
        hist_s = hist_s / (hist_s.sum() + 1e-6)
        hist_v = hist_v / (hist_v.sum() + 1e-6)
        
        return np.concatenate([hist_h, hist_s, hist_v])
    
    def _histogram_difference(
        self, 
        hist1: np.ndarray, 
        hist2: np.ndarray
    ) -> float:
        """
        Compute difference between two histograms using Bhattacharyya distance.
        
        Bhattacharyya distance is robust to histogram bin variations and
        provides intuitive 0-100 scale for sensitivity thresholding.
        
        Args:
            hist1: First histogram
            hist2: Second histogram
            
        Returns:
            Distance value scaled to 0-100 (0 = identical, higher = more different)
        """
        # Bhattacharyya distance: sum of sqrt(hist1[i] * hist2[i])
        # Then distance = sqrt(1 - bhattacharyya_coefficient)
        
        bc = np.sum(np.sqrt(hist1 * hist2))
        distance = np.sqrt(max(0, 1 - bc))
        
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
            boundaries: List of detected boundaries with 'frame', 'time', 'difference' keys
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
                end_time=total_frames / fps if fps > 0 else 0,
                duration=total_frames / fps if fps > 0 else 0,
                confidence=100.0
            )]
        
        scenes = []
        start_frame = 0
        
        for boundary in boundaries:
            end_frame = boundary['frame']
            duration = (end_frame - start_frame) / fps if fps > 0 else 0
            
            scenes.append(Scene(
                start_frame=start_frame,
                end_frame=end_frame,
                start_time=start_frame / fps if fps > 0 else 0,
                end_time=end_frame / fps if fps > 0 else 0,
                duration=duration,
                confidence=min(100.0, boundary['difference'])
            ))
            
            start_frame = end_frame
        
        # Add final scene
        duration = (total_frames - start_frame) / fps if fps > 0 else 0
        scenes.append(Scene(
            start_frame=start_frame,
            end_frame=total_frames,
            start_time=start_frame / fps if fps > 0 else 0,
            end_time=total_frames / fps if fps > 0 else 0,
            duration=duration,
            confidence=100.0
        ))
        
        return scenes
