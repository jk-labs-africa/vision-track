import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from deepface import DeepFace

logger = logging.getLogger(__name__)


class FaceRecognitionEngine:
    """Detect and identify faces against a known employee embedding database."""

    def __init__(self, config: dict):
        self.confidence_threshold: float = config.get("confidence_threshold", 0.75)
        self.model_name: str = config.get("model_name", "Facenet")
        self.detector_backend: str = config.get("detector_backend", "opencv")
        self.frame_skip: int = config.get("frame_skip", 3)
        self.cooldown_minutes: int = config.get("cooldown_minutes", 5)

        # Haar cascade is fast enough for edge devices
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )

        self._embeddings: Dict[str, np.ndarray] = {}
        self._names: Dict[str, str] = {}
        self._last_detection: Dict[str, Optional[datetime]] = defaultdict(lambda: None)
        self._frame_count: int = 0

        logger.info("FaceRecognitionEngine ready (model=%s)", self.model_name)

    # ── Data loading ───────────────────────────────────────────────────────────

    def load_embeddings(self, employees: List[Dict]):
        """Replace the in-memory embedding database with fresh data from the cloud."""
        self._embeddings.clear()
        self._names.clear()

        for emp in employees:
            eid = emp.get("employee_id")
            embedding = emp.get("face_embedding")
            name = emp.get("full_name")

            if eid and embedding and name:
                self._embeddings[eid] = np.array(embedding)
                self._names[eid] = name

        logger.info("%d employees loaded into recognition engine.", len(self._embeddings))

    # ── Core detection pipeline ────────────────────────────────────────────────

    def process_frame(
        self, frame: np.ndarray
    ) -> Tuple[np.ndarray, List[Dict]]:
        """Run detection and recognition on a single frame.

        Returns the annotated frame and a list of detection dicts:
        ``{employee_id, full_name, confidence, bbox, can_register}``
        """
        detections: List[Dict] = []
        faces = self._detect_faces(frame)

        # Only run the heavy recognition step every N frames
        should_recognize = self._frame_count % self.frame_skip == 0
        self._frame_count += 1

        for (x, y, w, h) in faces:
            face_roi = self._extract_roi(frame, x, y, w, h)
            color = (0, 165, 255)  # default: orange (unknown)

            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)

            if not should_recognize or face_roi.size == 0:
                continue

            embedding = self._extract_embedding(face_roi)
            if embedding is None:
                continue

            match = self._find_best_match(embedding)
            if match is None:
                continue

            employee_id, confidence = match
            full_name = self._names[employee_id]
            can_register = self._can_register(employee_id)

            detections.append(
                {
                    "employee_id": employee_id,
                    "full_name": full_name,
                    "confidence": confidence,
                    "bbox": (x, y, w, h),
                    "can_register": can_register,
                }
            )

            color = (0, 255, 0) if can_register else (0, 165, 255)
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            cv2.putText(
                frame,
                f"{full_name} ({confidence:.2f})",
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2,
            )

            if not can_register:
                cv2.putText(
                    frame,
                    "COOLDOWN",
                    (x, y + h + 20),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 165, 255),
                    1,
                )

        return frame, detections

    # ── Cooldown management ────────────────────────────────────────────────────

    def _can_register(self, employee_id: str) -> bool:
        last = self._last_detection.get(employee_id)
        if last is None:
            return True
        return datetime.now() - last >= timedelta(minutes=self.cooldown_minutes)

    def register_detection(self, employee_id: str):
        """Mark an employee as recently detected to enforce the cooldown window."""
        self._last_detection[employee_id] = datetime.now()

    # ── Private helpers ────────────────────────────────────────────────────────

    def _detect_faces(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(50, 50)
        )

    @staticmethod
    def _extract_roi(
        frame: np.ndarray, x: int, y: int, w: int, h: int, margin: int = 20
    ) -> np.ndarray:
        h_frame, w_frame = frame.shape[:2]
        y1, y2 = max(0, y - margin), min(h_frame, y + h + margin)
        x1, x2 = max(0, x - margin), min(w_frame, x + w + margin)
        return frame[y1:y2, x1:x2]

    def _extract_embedding(self, face_img: np.ndarray) -> Optional[np.ndarray]:
        try:
            result = DeepFace.represent(
                img_path=face_img,
                model_name=self.model_name,
                detector_backend=self.detector_backend,
                enforce_detection=False,
            )
            if result:
                return np.array(result[0]["embedding"])
        except Exception as exc:
            logger.debug("Embedding extraction failed: %s", exc)
        return None

    def _find_best_match(
        self, embedding: np.ndarray
    ) -> Optional[Tuple[str, float]]:
        if not self._embeddings:
            return None

        norm = embedding / np.linalg.norm(embedding)
        best_id, min_dist = None, float("inf")

        for eid, db_emb in self._embeddings.items():
            db_norm = db_emb / np.linalg.norm(db_emb)
            dist = float(np.linalg.norm(norm - db_norm))
            if dist < min_dist:
                min_dist, best_id = dist, eid

        # Convert distance to a [0, 1] confidence score
        confidence = 1.0 - min(min_dist / 2.0, 1.0)
        logger.debug("Best match: %s  dist=%.3f  confidence=%.3f", best_id, min_dist, confidence)

        return (best_id, confidence) if confidence >= self.confidence_threshold else None

    # ── Stats ──────────────────────────────────────────────────────────────────

    def get_stats(self) -> dict:
        return {
            "employees_loaded": len(self._embeddings),
            "frames_processed": self._frame_count,
            "confidence_threshold": self.confidence_threshold,
            "model": self.model_name,
        }
