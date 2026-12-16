"""Face detector used by detect_content.py and compute_reframe.py.

Local addition (not upstream). The upstream scripts call mediapipe's legacy
`mp.solutions.face_detection`, which newer mediapipe releases (0.10.30+, the only
ones built for Python 3.13+) no longer ship. This returns that legacy detector when
it exists, and otherwise an OpenCV Haar-cascade detector with the same interface:
.process(rgb) -> results.detections[i].location_data.relative_bounding_box
(xmin, ymin, width, height, all 0-1), and .close().
"""
from types import SimpleNamespace


def make_face_detector(min_confidence=0.5):
    try:
        import mediapipe as mp
        if hasattr(mp, "solutions"):
            return mp.solutions.face_detection.FaceDetection(
                model_selection=1, min_detection_confidence=min_confidence
            )
    except ImportError:
        pass
    return _OpenCVFaceDetector()


class _OpenCVFaceDetector:
    def __init__(self):
        import cv2
        self._cv2 = cv2
        self._cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )

    def process(self, rgb):
        cv2 = self._cv2
        h, w = rgb.shape[:2]
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        min_side = max(24, int(min(h, w) * 0.06))
        faces = self._cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=6, minSize=(min_side, min_side)
        )
        detections = [
            SimpleNamespace(location_data=SimpleNamespace(
                relative_bounding_box=SimpleNamespace(
                    xmin=x / w, ymin=y / h, width=fw / w, height=fh / h)))
            for (x, y, fw, fh) in faces
        ]
        return SimpleNamespace(detections=detections)

    def close(self):
        pass
