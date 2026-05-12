from flask import Blueprint, request, jsonify
import time
import redis
from typing import cast

limit_1 = Blueprint('limit_1', __name__)

# Global dictionary
requests_counts = {}

# Fixed Window
WINDOW_SIZE = 60

# Define Max Requests
MAX_REQUESTS = 3

@limit_1.route("/limit-v0-r1")
def limit_v0_r1():
    user_id = request.headers.get('X-User-ID')
    if not user_id:
        return jsonify({ "error": "User ID missing" }), 400 
    current_time = time.time()
    if user_id in requests_counts:
        user_data = requests_counts[user_id]
        if current_time - user_data['timestamps'] < WINDOW_SIZE:
            if user_data['count'] >= MAX_REQUESTS:
                return jsonify({ "error": "Too Many Requests" }), 429
            else:
                user_data['count'] += 1
        else:
            # Reset Window
            requests_counts[user_id] = { 'count': 1, 'timestamps': current_time }
    else:
        requests_counts[user_id] = { 'count': 1, 'timestamps': current_time }
    
    return jsonify({ "message": "Request successful", "requests_remaining": MAX_REQUESTS - requests_counts[user_id]['count'] }), 200





# NOW LETS TRY REDIS TTL CONFIG

# Redis Client
r = redis.Redis(host='localhost', port=6379, decode_responses=True)

@limit_1.route("/limit-v0-r2")
def limit_v0_r2():
    
    user_id = request.headers.get('X-User-ID')
    
    if not user_id:
        return jsonify({ "error": "User ID missing!" }), 400
    
    current_window = int(time.time() / WINDOW_SIZE)

    redis_key = f"rate:{user_id}:{current_window}"

    count = cast(int, r.incr(redis_key))
    
    # First request in the window
    if count == 1:
        r.expire(redis_key, WINDOW_SIZE)
    
    # If Limit is reached
    if count > MAX_REQUESTS:
        retry_after = r.ttl(redis_key)
        return jsonify ({ "error": "Too Many Requests!", "retry_after_seconds": retry_after }), 429
    

    return jsonify({ "message": "Request successful", "remaining_requests": MAX_REQUESTS - count })







