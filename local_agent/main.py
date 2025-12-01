import json
import logging
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

import cv2

from sync.auto_sync import AutoSync
from sync.cloud_api import CloudAPI
from sync.offline_queue import OfflineQueue
from vision.camera_stream import CameraStream
from vision.face_engine import FaceRecognitionEngine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.FileHandler("agent.log"),
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger(__name__)


class VisionTrackAgent:
    """Local agent: captures video, identifies faces, and syncs attendance to the cloud."""

    def __init__(self, config_path: str = "settings.json"):
        self.config = self._load_config(config_path)
        self.device_id = self._get_or_create_device_id()

        self.camera: CameraStream = None
        self.face_engine: FaceRecognitionEngine = None
        self.cloud_api: CloudAPI = None
        self.offline_queue: OfflineQueue = None
        self.auto_sync: AutoSync = None
        self.is_running: bool = False

        logger.info("Agent initialized (device_id=%s)", self.device_id)

    # ── Setup ──────────────────────────────────────────────────────────────────

    def _load_config(self, path: str) -> dict:
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error("Config file not found: %s", path)
            sys.exit(1)
        except json.JSONDecodeError as exc:
            logger.error("Invalid JSON in config: %s", exc)
            sys.exit(1)

    def _get_or_create_device_id(self) -> str:
        id_file = Path("data/device_id.txt")
        id_file.parent.mkdir(parents=True, exist_ok=True)

        if id_file.exists():
            return id_file.read_text().strip()

        device_id = str(uuid.uuid4())
        id_file.write_text(device_id)
        logger.info("New device ID assigned: %s", device_id)
        return device_id

    def _init_components(self):
        self.cloud_api = CloudAPI(self.config["company"])
        self.offline_queue = OfflineQueue()
        self.face_engine = FaceRecognitionEngine(self.config["recognition"])
        self.camera = CameraStream(self.config["camera"])

        self.auto_sync = AutoSync(
            self.cloud_api, self.offline_queue, self.config["sync"]
        )
        self.auto_sync.on_online = self._on_cloud_online
        self.auto_sync.on_offline = self._on_cloud_offline
        self.auto_sync.on_sync_success = self._on_sync_success

    # ── Lifecycle ──────────────────────────────────────────────────────────────

    def start(self):
        self._init_components()
        self._register_agent()
        self._sync_employees()

        if self.config["sync"].get("auto_sync_on_start", True):
            self.auto_sync.start(self.device_id)

        if not self.camera.connect():
            logger.error("Camera connection failed. Exiting.")
            return

        self.is_running = True
        self._run_loop()

    def stop(self):
        logger.info("Shutting down agent...")
        self.is_running = False

        if self.auto_sync:
            self.auto_sync.stop()
        if self.camera:
            self.camera.disconnect()
        if self.offline_queue:
            self.offline_queue.close()

        cv2.destroyAllWindows()
        logger.info("Agent stopped cleanly.")

    # ── Cloud interactions ─────────────────────────────────────────────────────

    def _register_agent(self):
        payload = {
            "device_id": self.device_id,
            "device_name": self.config["agent"].get("device_name", "Local Agent"),
            "camera_type": (
                "IP" if self.config["camera"]["source_type"] == "ip" else "WEBCAM"
            ),
        }
        result = self.cloud_api.register_agent(payload)
        if result and result.get("success"):
            logger.info("Agent registered with cloud.")
        else:
            logger.warning("Could not register agent — running in offline mode.")

    def _sync_employees(self) -> bool:
        result = self.cloud_api.fetch_employees()
        if result and result.get("success"):
            employees = result.get("employees", [])
            self.face_engine.load_embeddings(employees)
            logger.info("%d employees synced.", len(employees))
            return True
        logger.warning("Employee sync failed — continuing with cached data.")
        return False

    # ── Main video loop ────────────────────────────────────────────────────────

    def _run_loop(self):
        logger.info("Video loop started.")
        fps_start = time.time()
        fps_count = 0
        fps = 0.0

        while self.is_running:
            try:
                ret, frame = self.camera.read_frame()

                if not ret or frame is None:
                    logger.warning("Empty frame — attempting reconnect.")
                    if not self.camera.reconnect():
                        logger.error("Reconnect failed. Stopping.")
                        break
                    continue

                annotated, detections = self.face_engine.process_frame(frame)

                for detection in detections:
                    self._handle_detection(detection)

                fps_count += 1
                if fps_count >= 30:
                    fps = fps_count / (time.time() - fps_start)
                    fps_start, fps_count = time.time(), 0

                if self.config["display"].get("show_fps", True):
                    cv2.putText(
                        annotated, f"FPS: {fps:.1f}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2,
                    )

                pending = self.offline_queue.get_pending_count()
                if pending > 0:
                    cv2.putText(
                        annotated, f"Pending sync: {pending}", (10, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2,
                    )

                if self.config["agent"].get("enable_gui", True):
                    cv2.imshow("VisionTrack", annotated)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        logger.info("Quit requested by user.")
                        break

            except KeyboardInterrupt:
                break
            except Exception as exc:
                logger.error("Error in video loop: %s", exc, exc_info=True)
                time.sleep(1)

        self.stop()

    def _handle_detection(self, detection: dict):
        employee_id = detection["employee_id"]
        confidence = detection["confidence"]
        full_name = detection["full_name"]

        if not detection.get("can_register", False):
            logger.debug("Cooldown active for %s — skipping.", full_name)
            return

        logger.info("Identified: %s (confidence=%.2f)", full_name, confidence)
        self.face_engine.register_detection(employee_id)

        # Ask the server for the correct attendance type when online
        attendance_type = None
        if self.cloud_api.is_online():
            attendance_type = self.cloud_api.get_next_attendance_type(employee_id)

        payload = {
            "employee_id": employee_id,
            "timestamp": datetime.now().isoformat(),
            "confidence": confidence,
            "offline_id": f"{self.device_id}_{uuid.uuid4().hex[:8]}",
        }
        if attendance_type:
            payload["type"] = attendance_type

        if self.cloud_api.is_online():
            result = self.cloud_api.log_attendance(payload, auto_type=True)
            if result and result.get("success"):
                logger.info("Attendance logged to cloud for %s.", full_name)
                return

        # Fall back to local storage when offline
        if "type" not in payload:
            payload["type"] = "ENTREE"
        oid = self.offline_queue.push(payload)
        logger.info("Attendance queued offline (id=%s).", oid)

    # ── Sync callbacks ─────────────────────────────────────────────────────────

    def _on_cloud_online(self):
        logger.info("Cloud connection restored — refreshing employees.")
        self._sync_employees()

    def _on_cloud_offline(self):
        logger.warning("Cloud unreachable — switching to offline mode.")

    def _on_sync_success(self, count: int):
        logger.info("Offline sync completed: %d records uploaded.", count)


def main():
    try:
        agent = VisionTrackAgent("settings.json")
        agent.start()
    except Exception as exc:
        logger.error("Fatal error: %s", exc, exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
