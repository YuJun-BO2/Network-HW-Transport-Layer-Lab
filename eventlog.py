"""Line-delimited JSON events; fixed support file."""
import json
import time

class EventLogger:
    def __init__(self, path):
        self.path = path
        self.f = open(path, 'w', encoding='utf-8', buffering=1) if path else None

    def write(self, event, **items):
        record = {'ts': round(time.monotonic(), 6), 'event': event, **items}
        if self.f:
            self.f.write(json.dumps(record, ensure_ascii=False) + '\n')
        print(json.dumps(record, ensure_ascii=False), flush=True)
