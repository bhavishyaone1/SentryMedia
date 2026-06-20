import os
import json
import re
from PIL import Image, ImageChops, ImageEnhance

# Create directory to store uploaded media files and forensic output
UPLOAD_DIR = 'data/uploads'
ELA_DIR = 'data/ela'

def setup_forensic_directories():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(ELA_DIR, exist_ok=True)

def analyze_image_forensics(image_path: str, filename: str):
    """
    Performs Error Level Analysis (ELA) on an image to detect modifications,
    and extracts basic metadata.
    """
    setup_forensic_directories()
    
    # ELA save path
    ela_filename = f"ela_{filename}"
    # Convert extension to .jpg for ELA processing
    base_name, _ = os.path.splitext(ela_filename)
    ela_save_path = os.path.join(ELA_DIR, f"{base_name}.jpg")
    temp_save_path = os.path.join(UPLOAD_DIR, f"temp_{filename}.jpg")
    
    # 1. Load original image
    original = Image.open(image_path)
    
    # Convert to RGB if it's RGBA or Palette
    if original.mode != 'RGB':
        original = original.convert('RGB')
        
    # 2. Resave image at 90% quality
    original.save(temp_save_path, 'JPEG', quality=90)
    
    # 3. Re-open saved image
    temporary = Image.open(temp_save_path)
    
    # 4. Calculate absolute pixel difference
    ela_image = ImageChops.difference(original, temporary)
    
    # 5. Extract metadata: min/max differences to scale contrast
    extrema = ela_image.getextrema()
    max_diff = max([ex[1] for ex in extrema])
    if max_diff == 0:
        max_diff = 1
        
    # Scale pixel differences to make edits visible
    scale_factor = 255.0 / max_diff
    enhanced_ela = ImageEnhance.Brightness(ela_image).enhance(scale_factor)
    
    # Save the ELA visualization map in-memory as Base64 (Zero Storage)
    import io
    import base64
    buffer = io.BytesIO()
    enhanced_ela.save(buffer, format="JPEG")
    ela_base64 = "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    # Clean up temp file
    if os.path.exists(temp_save_path):
        os.remove(temp_save_path)
        
    # Extract EXIF metadata
    metadata = {
        "dimensions": f"{original.width} x {original.height}",
        "pixels": original.width * original.height,
        "format": original.format or "JPEG",
        "color_mode": original.mode,
        "software_signature": None,
        "camera_make": None,
        "camera_model": None,
        "date_taken": None
    }
    
    # Attempt to read EXIF tags
    try:
        exif = original._getexif()
        if exif:
            from PIL.ExifTags import TAGS
            for tag, value in exif.items():
                decoded = TAGS.get(tag, tag)
                if decoded == "Software":
                    metadata["software_signature"] = str(value)
                elif decoded == "Make":
                    metadata["camera_make"] = str(value)
                elif decoded == "Model":
                    metadata["camera_model"] = str(value)
                elif decoded == "DateTime":
                    metadata["date_taken"] = str(value)
    except Exception as e:
        print(f"Error reading image EXIF: {e}")
        
    # Rule-based authenticity score
    # Editing software lists
    editors = [
        "photoshop", "gimp", "canva", "lightroom", "picsart", "snapseed", "illustrator", "paint.net",
        "figma", "pixelmator", "vsco", "befunky", "fotor", "procreate", "coreldraw", "affinity",
        "clipping magic", "photoroom", "pixlr", "photopea", "over", "skylum", "luminar"
    ]
    software = metadata["software_signature"]
    is_edited_by_software = False
    
    if software:
        software_lower = software.lower()
        for editor in editors:
            if editor in software_lower:
                is_edited_by_software = True
                break
                
    # ELA analysis score evaluation
    # Standard original JPEGs have relatively uniform ELA values.
    # High max_diff combined with high local differences indicates tampering.
    # Average pixel brightness of ELA can serve as a proxy for compression or noise.
    # Let's get the average brightness of the ELA image.
    stat_image = ela_image.convert('L')
    histogram = stat_image.histogram()
    pixels_total = sum(histogram)
    weighted_sum = sum(i * histogram[i] for i in range(256))
    avg_diff = weighted_sum / pixels_total if pixels_total > 0 else 0
    
    metadata["avg_ela_difference"] = float(avg_diff)
    metadata["max_ela_difference"] = int(max_diff)
    
    has_camera_metadata = bool(metadata["camera_make"] or metadata["camera_model"] or metadata["date_taken"])
    
    # Classify image
    if is_edited_by_software:
        prediction = "Tampered / Edited"
        confidence = 0.98
    elif avg_diff > 6.0 and not has_camera_metadata:
        # High ELA error variance with no camera EXIF indicates edits or computer-generated modification
        prediction = "Tampered / Edited"
        confidence = float(min(0.95, 0.70 + (avg_diff / 50.0)))
    elif avg_diff > 12.0:
        # Heavy localized compression difference (tampering found even in presence of camera EXIF)
        prediction = "Tampered / Edited"
        confidence = float(min(0.92, 0.60 + (avg_diff / 50.0)))
    elif avg_diff < 0.5:
        # Extremely low error indicates computer-generated/flat graphic
        prediction = "Authentic / Original"
        confidence = 0.80
    else:
        prediction = "Authentic / Original"
        if has_camera_metadata:
            # Boost authenticity confidence since original camera tags are present
            confidence = float(min(0.98, 0.88 + (1.0 - (avg_diff / 15.0)) * 0.10))
        else:
            confidence = float(max(0.70, 1.0 - (avg_diff / 25.0)))
        
    # Pass Base64 ELA directly for frontend rendering (Zero Storage)
    relative_ela_path = ela_base64
    
    return prediction, confidence, relative_ela_path, metadata

def analyze_video_forensics(video_path: str):
    """
    Performs forensic inspection on a video file by scanning its binary structure
    for editor/encoder signatures and metadata tags.
    """
    signatures = {
        b'Adobe': 'Adobe Software (Premiere / After Effects)',
        b'Premiere': 'Adobe Premiere Pro',
        b'AfterEffects': 'Adobe After Effects',
        b'Final Cut': 'Apple Final Cut Pro',
        b'CapCut': 'CapCut Video Editor',
        b'iMovie': 'Apple iMovie',
        b'DaVinci': 'DaVinci Resolve',
        b'HandBrake': 'HandBrake Transcoder',
        b'Lavf': 'FFmpeg / Lavf Encoder',
        b'XviD': 'XviD MPEG-4 Codec',
        b'QuickTime': 'Apple QuickTime Rendering',
        b'Kdenlive': 'Kdenlive Video Editor',
        b'Camtasia': 'Camtasia Studio',
    }
    
    file_size = os.path.getsize(video_path)
    
    # Read first 1.5MB and last 1.5MB (where container headers and footers are located)
    chunk_size = min(file_size, 1500 * 1024)
    
    with open(video_path, 'rb') as f:
        header_data = f.read(chunk_size)
        footer_data = b''
        if file_size > chunk_size:
            f.seek(file_size - chunk_size)
            footer_data = f.read(chunk_size)
            
    combined_data = header_data + footer_data
    
    found_signatures = []
    for sig, software in signatures.items():
        if sig in combined_data:
            found_signatures.append(software)
            
    # Check for container type
    is_mp4 = video_path.lower().endswith(('.mp4', '.m4v'))
    is_mov = video_path.lower().endswith('.mov')
    is_avi = video_path.lower().endswith('.avi')
    is_mkv = video_path.lower().endswith('.mkv')
    
    fmt = "Unknown Container"
    if is_mp4: fmt = "MP4 (MPEG-4 Part 14)"
    elif is_mov: fmt = "MOV (Apple QuickTime)"
    elif is_avi: fmt = "AVI (Resource Interchange File Format)"
    elif is_mkv: fmt = "MKV (Matroska)"
    
    # Try to extract creation time using regular expressions for ISO dates in binary
    creation_date = None
    date_regex = re_match = None
    # ISO-like date patterns: e.g., 2026-06-20T04:20:00Z
    # Search in header/footer (convert to ASCII string ignoring errors)
    ascii_text = combined_data.decode('ascii', errors='ignore')
    match = re.search(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)', ascii_text)
    if match:
        creation_date = match.group(1)
        
    # Check for camera device profile signatures in the binary
    camera_signals = [b'Apple', b'Sony', b'Canon', b'Nikon', b'GoPro', b'Samsung', b'Google', b'Android']
    has_camera_profile = any(cam_sig in combined_data for cam_sig in camera_signals)
    
    # Precise decision logic for encoder tags
    if 'FFmpeg / Lavf Encoder' in found_signatures and not creation_date and not has_camera_profile:
        # Replaced general encoder signature with targeted alert for modified container structures
        found_signatures.remove('FFmpeg / Lavf Encoder')
        found_signatures.append('Lavf Encoder (No Camera Profile)')
        
    metadata = {
        "file_size_mb": round(file_size / (1024 * 1024), 2),
        "format": fmt,
        "editor_signatures": found_signatures,
        "creation_timestamp": creation_date,
        "is_edited": len(found_signatures) > 0
    }
    
    if len(found_signatures) > 0:
        prediction = "Edited / Digitally Exported"
        confidence = 0.95
    else:
        prediction = "Authentic / Camera Original"
        if has_camera_profile or creation_date:
            # High confidence if camera indicators are present
            confidence = 0.90
        else:
            confidence = 0.82
        
    return prediction, confidence, metadata
