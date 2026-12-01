from collections import deque
from datetime import datetime
import time

class FatigueEngine:
    """Transparent rule-based indicator fusion. Not a medical classifier."""
    def __init__(self):
        self.eye_samples = deque()
        self.last_blink = False
        self.last_yawn = False
        self.eye_closed_since = None
        self.yawn_since = None
        self.last_alert_time = 0.0
        self.last_status = "WAITING"
        self.alert_count = 0
        self.blink_count = 0
        self.yawn_count = 0
        self.drowsy_seconds = 0.0
        self.last_tick = None
        self.events = []
        self.history = []
        self.session_start = time.monotonic()
        self._last_history = 0.0

    def update(self, now, ear_value, mar_value, pitch, config):
        dt = 0.0 if self.last_tick is None else max(0.0, min(now - self.last_tick, 1.0))
        self.last_tick = now
        closed = ear_value < config["ear_threshold"]
        yawning = mar_value > config["mar_threshold"]

        if closed and self.eye_closed_since is None:
            self.eye_closed_since = now
        if not closed and self.eye_closed_since is not None:
            duration = now - self.eye_closed_since
            if 0.08 <= duration <= 1.0:
                self.blink_count += 1
            self.eye_closed_since = None

        if yawning and self.yawn_since is None:
            self.yawn_since = now
        if not yawning and self.yawn_since is not None:
            duration = now - self.yawn_since
            if duration >= config["yawn_seconds"]:
                self.yawn_count += 1
                self._event("Yawn detected", now)
            self.yawn_since = None

        window = config["perclos_window"]
        self.eye_samples.append((now, 1 if closed else 0))
        while self.eye_samples and now - self.eye_samples[0][0] > window:
            self.eye_samples.popleft()
        perclos = 100.0 * sum(v for _, v in self.eye_samples) / max(len(self.eye_samples), 1)

        eye_duration = now - self.eye_closed_since if self.eye_closed_since is not None else 0.0
        downward_head = pitch > config["pitch_threshold"]

        # A deliberately simple, inspectable heuristic score.
        score = 0
        if eye_duration >= config["eye_close_seconds"]:
            score += 55
        elif eye_duration >= 0.5:
            score += 25
        if perclos >= config["perclos_warning"]:
            score += 30
        if yawning:
            score += 10
        if downward_head:
            score += 20
        score = min(100, score)

        if eye_duration >= config["eye_close_seconds"] or (perclos >= config["perclos_warning"] and (downward_head or yawning)):
            status = "DROWSY"
        elif score >= 20 or yawning or downward_head:
            status = "WARNING"
        else:
            status = "SAFE"

        if status == "DROWSY":
            self.drowsy_seconds += dt
            if now - self.last_alert_time >= 8:
                self.alert_count += 1
                self.last_alert_time = now
                self._event("Drowsiness alert", now)
        if status != self.last_status and status in ("WARNING", "DROWSY"):
            self._event(f"Status changed to {status}", now)
        self.last_status = status

        if now - self._last_history >= 0.5:
            self.history.append({
                "elapsed": round(now - self.session_start, 1),
                "ear": round(ear_value, 3),
                "mar": round(mar_value, 3),
                "perclos": round(perclos, 1),
                "score": score,
            })
            self.history = self.history[-600:]
            self._last_history = now

        return {
            "ear": ear_value, "mar": mar_value, "perclos": perclos,
            "eye_duration": eye_duration, "pitch": pitch, "score": score,
            "status": status, "closed": closed, "yawning": yawning,
            "message": self._message(status, eye_duration, perclos, downward_head),
        }

    def _event(self, message, now):
        self.events.append({"time": datetime.now().strftime("%H:%M:%S"), "event": message})
        self.events = self.events[-100:]

    @staticmethod
    def _message(status, eye_duration, perclos, downward_head):
        if status == "DROWSY":
            return "Possible drowsiness detected — stop driving safely and rest."
        if status == "WARNING":
            return "Fatigue indicator detected. Stay alert and monitor yourself."
        return "No sustained fatigue indicators detected."

    def snapshot(self, latest=None):
        latest = latest or {}
        elapsed = max(0.0, time.monotonic() - self.session_start)
        return {
            **latest,
            "status": latest.get("status", self.last_status),
            "blink_count": self.blink_count,
            "yawn_count": self.yawn_count,
            "alert_count": self.alert_count,
            "drowsy_seconds": self.drowsy_seconds,
            "events": list(self.events),
            "history": list(self.history),
            "session_seconds": elapsed,
        }
