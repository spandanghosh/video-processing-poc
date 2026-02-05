"""
Example script demonstrating basic usage of the video processing pipeline.

This script shows how to:
1. Configure the scene detector
2. Process a video file
3. Extract keyframes at scene boundaries
4. View results
"""

from src.video_processor import VideoProcessor
from src.config import Config
from src.utils import get_video_info, format_timestamp


def main():
    """Run example video processing pipeline."""
    
    print("=" * 70)
    print("VIDEO PROCESSING POC - SCENE DETECTION EXAMPLE")
    print("=" * 70)
    
    # Configure the processor
    config = Config(
        scene_threshold=27.0,      # Sensitivity (lower = more scenes)
        min_scene_length=0.5,       # Minimum scene duration in seconds
        frame_skip=4,               # Process every 4th frame (faster processing)
        max_frame_height=360,       # Process at 360p resolution (faster)
        extract_keyframes=True,     # Save keyframe images
        verbose=True                # Show detailed logging
    )
    
    print("\nConfiguration:")
    print(config)
    
    # Create video processor
    processor = VideoProcessor(config)
    
    # Example: Process a video file
    # Place your video in the 'data/' directory and update the path below
    
    video_path = "data/Imagine_for_1_Minute_720p.mp4"
    
    # Check if sample video exists
    import os
    if not os.path.exists(video_path):
        print(f"\n[!] Sample video not found at '{video_path}'")
        print("\nTo use this example:")
        print(f"1. Place a video file in: {video_path}")
        print("2. Run this script again")
        print("\nExample usage in your own code:")
        print("""
    # Process a video
    results = processor.process_video("your_video.mp4")
    
    # Access results
    print(f"Detected {results['total_scenes']} scenes")
    for scene in results['scenes']:
        print(f"  Scene at {scene['start_time']:.2f}s - {scene['end_time']:.2f}s")
        """)
    else:
        print(f"\n[+] Processing video: {video_path}\n")
        
        # Get video information
        try:
            video_info = get_video_info(video_path)
            print(f"Video Information:")
            print(f"  Resolution: {video_info['width']}x{video_info['height']}")
            print(f"  FPS: {video_info['fps']}")
            print(f"  Duration: {video_info['duration_formatted']}")
            print(f"  Total Frames: {video_info['frame_count']}")
        except Exception as e:
            print(f"  Could not read video info: {e}")
        
        print("\nProcessing...")
        
        try:
            # Process the video
            results = processor.process_video(video_path)
            
            # Display results
            print(f"\n[OK] Successfully processed video!")
            print(f"\nResults:")
            print(f"  Total Scenes Detected: {results['total_scenes']}")
            print(f"  Keyframes Extracted: {len(results['keyframes'])}")
            
            print(f"\nScene Breakdown:")
            for idx, scene in enumerate(results['scenes'], 1):
                print(f"  Scene {idx}:")
                print(f"    Time: {format_timestamp(scene['start_time'])} - "
                      f"{format_timestamp(scene['end_time'])}")
                print(f"    Duration: {scene['duration']:.2f}s")
                print(f"    Confidence: {scene['confidence']:.1f}%")
            
            print(f"\n[OK] Metadata saved to: output/scenes/")
            print(f"[OK] Keyframes saved to: output/keyframes/")
            
        except Exception as e:
            print(f"[ERROR] Error processing video: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 70)
    print("For more information, see README.md")
    print("=" * 70)


if __name__ == "__main__":
    main()
