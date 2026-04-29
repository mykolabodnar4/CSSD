from collections import defaultdict
from time import time

REQUEST_LIMIT = 60  # 60 requests per minute
WINDOW_SIZE = 60  # 60 seconds

_user_requests = defaultdict(list)

def allow_request(user_id: str) -> bool:
    now = time()
    requests = _user_requests[user_id]
    requests = [t for t in requests if now - t <= WINDOW_SIZE]
    _user_requests[user_id] = requests + [now]
    return len(requests) < REQUEST_LIMIT
