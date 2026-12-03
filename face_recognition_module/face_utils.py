"""
VoteX Face Recognition Module
Handles face encoding, storage, and recognition using
OpenCV + face_recognition library
"""

import os
import base64
import numpy as np
import logging

# ── Optional imports with graceful fallback ──────────────────────
try:
    import face_recognition
    import cv2
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    logging.warning(
        "face_recognition or cv2 not installed. "
        "Face recognition will run in DEMO MODE. "
        "Install with: pip install face_recognition opencv-python"
    )

logger = logging.getLogger(__name__)


def is_available():
    """Check if face recognition libraries are available"""
    return FACE_RECOGNITION_AVAILABLE


def decode_base64_image(base64_string):
    """
    Convert a base64 encoded image string to a NumPy array.
    Handles both raw base64 and data-URI format.
    """
    try:
        # Strip data URI prefix if present (data:image/jpeg;base64,...)
        if ',' in base64_string:
            base64_string = base64_string.split(',')[1]

        # Decode base64 → bytes → numpy array → BGR image
        img_bytes = base64.b64decode(base64_string)
        img_array = np.frombuffer(img_bytes, dtype=np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

        if img is None:
            raise ValueError("Could not decode image from base64 data")

        return img
    except Exception as e:
        logger.error(f"Error decoding base64 image: {e}")
        return None


def extract_face_encoding(image_data):
    """
    Extract the 128-dimensional face encoding from an image.

    Args:
        image_data: Can be a file path (str) or base64 string

    Returns:
        numpy array (128,) face encoding or None if no face detected
    """
    if not FACE_RECOGNITION_AVAILABLE:
        logger.warning("face_recognition not available — returning demo encoding")
        return np.random.rand(128).tolist()   # Demo mode

    try:
        # Load image from path or base64
        if isinstance(image_data, str) and os.path.isfile(image_data):
            img_rgb = face_recognition.load_image_file(image_data)
        else:
            img_bgr = decode_base64_image(image_data)
            if img_bgr is None:
                return None
            img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

        # Detect face locations
        face_locations = face_recognition.face_locations(img_rgb, model='hog')

        if not face_locations:
            logger.info("No face detected in the image")
            return None

        if len(face_locations) > 1:
            logger.warning(f"Multiple faces detected ({len(face_locations)}), using the first one")

        # Compute 128-d face encoding
        encodings = face_recognition.face_encodings(img_rgb, known_face_locations=face_locations)

        if not encodings:
            return None

        return encodings[0].tolist()   # Convert numpy array to list for JSON/DB storage

    except Exception as e:
        logger.error(f"Error extracting face encoding: {e}")
        return None


def save_face_image(base64_string, voter_id, dataset_folder):
    """
    Save a face image captured from webcam to the dataset folder.

    Args:
        base64_string: Base64 encoded image from webcam
        voter_id: Unique voter ID (used as filename)
        dataset_folder: Path to save images

    Returns:
        Tuple (file_path, encoding_list) or (None, None) on failure
    """
    try:
        os.makedirs(dataset_folder, exist_ok=True)

        if ',' in base64_string:
            base64_string = base64_string.split(',')[1]

        img_bytes = base64.b64decode(base64_string)
        filename = f"{voter_id}.jpg"
        file_path = os.path.join(dataset_folder, filename)

        with open(file_path, 'wb') as f:
            f.write(img_bytes)

        # Extract and return face encoding
        encoding = extract_face_encoding(file_path)

        return file_path, encoding

    except Exception as e:
        logger.error(f"Error saving face image: {e}")
        return None, None


def recognize_face(captured_base64, stored_encoding_list, tolerance=0.5):
    """
    Compare a live captured face against a stored encoding.

    Args:
        captured_base64: Base64 string of the live capture
        stored_encoding_list: List of floats (the stored face encoding)
        tolerance: Match threshold (lower = stricter, default 0.5)

    Returns:
        dict with keys:
            - matched (bool)
            - confidence (float, 0–1)
            - message (str)
    """
    if not FACE_RECOGNITION_AVAILABLE:
        # Demo mode: always return matched for testing
        return {
            'matched': True,
            'confidence': 0.95,
            'message': 'DEMO MODE: Face recognition libraries not installed. '
                       'Install face_recognition and opencv-python for real verification.'
        }

    try:
        # Get encoding of the captured face
        live_encoding = extract_face_encoding(captured_base64)

        if live_encoding is None:
            return {
                'matched': False,
                'confidence': 0.0,
                'message': 'No face detected in the captured image. Please try again.'
            }

        # Convert lists back to numpy arrays
        live_np    = np.array(live_encoding)
        stored_np  = np.array(stored_encoding_list)

        # Compute Euclidean distance
        distance = face_recognition.face_distance([stored_np], live_np)[0]
        confidence = max(0.0, 1.0 - float(distance))

        matched = bool(distance <= tolerance)

        return {
            'matched':    matched,
            'confidence': round(confidence * 100, 1),
            'message':    'Face verified successfully!' if matched else 'Face not recognized. Please try again.'
        }

    except Exception as e:
        logger.error(f"Face recognition error: {e}")
        return {
            'matched':    False,
            'confidence': 0.0,
            'message':    f'Recognition error: {str(e)}'
        }


def validate_face_in_image(base64_string):
    """
    Quick check — does the image contain exactly one face?

    Returns:
        dict with keys: valid (bool), count (int), message (str)
    """
    if not FACE_RECOGNITION_AVAILABLE:
        return {'valid': True, 'count': 1, 'message': 'Demo mode: face assumed valid'}

    try:
        img_bgr = decode_base64_image(base64_string)
        if img_bgr is None:
            return {'valid': False, 'count': 0, 'message': 'Could not read image'}

        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(img_rgb, model='hog')
        count = len(face_locations)

        if count == 0:
            return {'valid': False, 'count': 0, 'message': 'No face detected. Please face the camera clearly.'}
        if count > 1:
            return {'valid': False, 'count': count, 'message': f'{count} faces detected. Only one person allowed during registration.'}

        return {'valid': True, 'count': 1, 'message': 'Face detected successfully!'}

    except Exception as e:
        logger.error(f"Face validation error: {e}")
        return {'valid': False, 'count': 0, 'message': str(e)}
