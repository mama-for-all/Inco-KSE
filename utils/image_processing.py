import io
import os
import logging
import tempfile
from PIL import Image
from nudenet import NudeDetector

NSFW_THRESHOLD = 0.10
FACE_CONFIDENCE_THRESHOLD = 0.4
IMAGE_RESIZE_TARGET = (320, 320)
MAX_IMAGE_SIZE = 1280

UNSAFE_CLASSES = [
    'FEMALE_GENITALIA_EXPOSED', 'FEMALE_GENITALIA_COVERED',
    'MALE_GENITALIA_EXPOSED', 'MALE_GENITALIA_COVERED',
    'BUTTOCKS_EXPOSED', 'BUTTOCKS_COVERED',
    'ANUS_EXPOSED', 'ANUS_COVERED',
    'FEMALE_BREAST_EXPOSED', 'FEMALE_BREAST_COVERED',
    'MALE_BREAST_EXPOSED'
]

try:
    nude_detector = NudeDetector()
except Exception as e:
    logging.error(f"Failed to initialize NudeDetector: {e}")
    nude_detector = None

def is_nsfw(image_bytes: bytes) -> bool:
    if not nude_detector:
        logging.error("NudeDetector is not initialized. BLOCKING content by default.")
        return True

    temp_path = None
    try:
        img = Image.open(io.BytesIO(image_bytes))
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        img.thumbnail(IMAGE_RESIZE_TARGET)
        
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as temp:
            img.save(temp, format='JPEG')
            temp_path = temp.name

        detections = nude_detector.detect(temp_path)
        
        has_face = False
        
        for detection in detections:
            label = detection['class']
            score = detection['score']
            
            if label in ['FACE_FEMALE', 'FACE_MALE'] and score > FACE_CONFIDENCE_THRESHOLD:
                has_face = True
            
            if label in UNSAFE_CLASSES and score > NSFW_THRESHOLD:
                logging.info(f"NSFW detected (Aggressive): {label} ({score:.2f})")
                return True
        
        if has_face:
            logging.warning("Face detected. Allowing (Age Check Disabled).")
            
        return False
        
    except Exception as e:
        logging.error(f"Error in NSFW check: {e}")
        return True
        
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

def process_image(image_bytes: bytes) -> bytes:
    img = Image.open(io.BytesIO(image_bytes))
    
    if img.mode != 'RGB':
        img = img.convert('RGB')
        
    if max(img.size) > MAX_IMAGE_SIZE:
        img.thumbnail((MAX_IMAGE_SIZE, MAX_IMAGE_SIZE))
        
    data = img.getdata()
    clean_img = Image.new(img.mode, img.size)
    clean_img.putdata(data)
    
    output = io.BytesIO()
    clean_img.save(output, format='JPEG', quality=85, optimize=True)
    return output.getvalue()
