import json
import time
import threading
import win32pipe
import win32file
import pywintypes
from pathlib import Path

class MPVIPCClient:
    def __init__(self, pipe_name=r'\\.\pipe\mpvsocket'):
        self.pipe_name = pipe_name
        self.running = False
        self.on_update = None  # callback(path, position, duration)

    def _send_command(self, handle, command, request_id):
        command["request_id"] = request_id
        msg = json.dumps(command).encode('utf-8') + b'\n'
        win32file.WriteFile(handle, msg)

    def _poll(self):
        request_ids = {
            "time-pos": 1,
            "duration": 2,
            "path": 3,
        }

        while self.running:
            try:
                handle = win32file.CreateFile(
                    self.pipe_name,
                    win32file.GENERIC_READ | win32file.GENERIC_WRITE,
                    0, None, win32file.OPEN_EXISTING, 0, None
                )
            except pywintypes.error:
                time.sleep(1)
                continue

            print("[IPC] Подключено к mpv.")

            buffer = b""
            while self.running:
                try:
                    # Отправка 3 команд
                    self._send_command(handle, {"command": ["get_property", "time-pos"]}, request_ids["time-pos"])
                    self._send_command(handle, {"command": ["get_property", "duration"]}, request_ids["duration"])
                    self._send_command(handle, {"command": ["get_property", "path"]}, request_ids["path"])

                    got = {}
                    start_time = time.time()

                    while time.time() - start_time < 2.0 and len(got) < 3:
                        result, chunk = win32file.ReadFile(handle, 4096)
                        buffer += chunk

                        while b"\n" in buffer:
                            line, buffer = buffer.split(b"\n", 1)
                            try:
                                response = json.loads(line.decode("utf-8"))
                            except Exception:
                                continue

                            rid = response.get("request_id")
                            if response.get("error") != "success":
                                continue

                            if rid == request_ids["time-pos"]:
                                got["position"] = response["data"]
                            elif rid == request_ids["duration"]:
                                got["duration"] = response["data"]
                            elif rid == request_ids["path"]:
                                got["path"] = response["data"]

                    if len(got) == 3 and self.on_update:
                        self.on_update(got["path"], got["position"], got["duration"])

                    time.sleep(1)  # Интервал обновления

                except Exception as e:
                    print("[IPC] Ошибка чтения из mpv:", e)
                    break

            try:
                win32file.CloseHandle(handle)
            except Exception:
                pass

            print("[IPC] Отключено от mpv.")
            time.sleep(1)

    def start(self):
        if not self.running:
            self.running = True
            threading.Thread(target=self._poll, daemon=True).start()

    def stop(self):
        self.running = False