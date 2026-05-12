from flask import Blueprint, request, jsonify
import time
import redis
from typing import cast

limit_2 = Blueprint('limit_bp2' ,__name__)

WINDOW_SIZE = 60
MAX_REQUESTS = 3

request_log = {}

@limit_2.route("/limit-v1-r1")
def limit_v1_r1():
    user_id = request.headers.get('X-User-ID')

    if not user_id:
        return jsonify({ "error": "User ID missing!" }), 400

    current_time = time.time()

    start_time = current_time - WINDOW_SIZE

    user_timestamps = request_log.get(user_id, [])

    filtered_timestamps = [ t for t in user_timestamps if t > start_time ]

    if  len(filtered_timestamps) < MAX_REQUESTS:
        filtered_timestamps.append(current_time)
        request_log[user_id] = filtered_timestamps

    else: 
        return jsonify({ "error": "Too Many Requests!" }), 429
    
    return jsonify({ "message": "Request successful", "request_remaining": MAX_REQUESTS - len(filtered_timestamps) }), 200




r = redis.Redis(host='localhost', port=6379, decode_responses=True)

@limit_2.route("/limit-v1-r2")
def limit_v1_r2():
    user_id = request.headers.get('X-User-ID')
    if not user_id:
        return jsonify({"error": "User ID missing!"}), 400

    current_time = time.time()
    start_time = current_time - WINDOW_SIZE
    redis_key = f"rate:{user_id}"

    # 1. Remove timestamps older than the window
    r.zremrangebyscore(redis_key, 0, start_time)

    # 2. Count existing requests in the window (before adding this one)
    current_count = cast(int, r.zcard(redis_key))

    # 3. Check limit
    if current_count >= MAX_REQUESTS:
        # Rate limit exceeded
        retry_after = r.ttl(redis_key)
        return jsonify({
            "error": "Too Many Requests",
            "retry_after_seconds": retry_after
        }), 429

    # 4. Add current request
    r.zadd(redis_key, {str(current_time): current_time})
    r.expire(redis_key, WINDOW_SIZE)  # Set TTL on first write

    remaining = MAX_REQUESTS - current_count - 1
    return jsonify({
        "message": "Request successful",
        "remaining_requests": remaining
    }), 200


@limit_2.route("/limit-v1-r3")
def limit_v1_r3():
    user_id = request.headers.get('X-User-ID')
    if not user_id:
        return jsonify({"error": "User ID missing!"}), 400

    current_time = time.time()
    half_window = WINDOW_SIZE / 2

    # Window boundaries
    current_window_start = current_time - half_window
    previous_window_start = current_time - WINDOW_SIZE

    redis_key = f"rate:counter:{user_id}"

    # Remove timestamps older than the full window
    r.zremrangebyscore(redis_key, 0, previous_window_start)

    # Count in previous and current windows using zcount (more efficient)
    previous_count = cast(int, r.zcount(redis_key, previous_window_start, current_window_start))
    current_count = cast(int, r.zcount(redis_key, current_window_start, current_time))

    # Weighted count: previous window requests decay by 0.5
    weight = half_window / WINDOW_SIZE  # 0.5
    weighted_previous = previous_count * weight
    total_estimated = current_count + weighted_previous

    # Check limit
    if total_estimated >= MAX_REQUESTS:
        retry_after = int(half_window)
        return jsonify({
            "error": "Too Many Requests",
            "retry_after_seconds": retry_after,
            "estimated_count": round(total_estimated, 2)
        }), 429

    # Add current request
    r.zadd(redis_key, {str(current_time): current_time})
    r.expire(redis_key, WINDOW_SIZE)

    remaining = max(0, MAX_REQUESTS - int(total_estimated) - 1)
    return jsonify({
        "message": "Request successful",
        "remaining_requests": remaining,
        "current_window_count": current_count + 1,
        "previous_window_count": previous_count,
        "estimated_total": round(total_estimated + 1, 2)
    }), 200

