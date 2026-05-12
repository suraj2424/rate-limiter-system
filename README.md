# Rate Limiter System Design

## Purpose

- Regulates how often requests are allowed, ensuring fairness and preventing abuse.

## Class Diagram

![Rate Limiter Class Diagram](./public/Class%20Diagram%20RateLimiter.png)

## Traffic Pattern VS Algorithm

![Rate Limiter Traffic Problem](./public/Pattern%20vs%20Solution.webp)

## Strategies

### Fixed Window Strategy

- Divides time into equal discrete intervals (e.g., one-minute slots) and counts requests within each interval.
- Very efficient and easy to implement.

**Endpoints:** `/limit-v0-r1` (in-memory), `/limit-v0-r2` (Redis)

**Trade-Offs:**

1. **Boundary Problem** - Allows bursts at window edges:
   - User makes 3 requests at second 59, then 3 more at second 61
   - Total: 6 requests in ~2 seconds (violates rate limit intent)

2. **Not Thread-Safe** - Global dict causes race conditions in multi-threaded environments

3. **Memory Growth** - In-memory version never cleans up old entries

4. **Clock Drift** - Distributed systems may have unsynchronized clocks

5. **Time Precision** - Using `time.time()` (float seconds); integer timestamps preferred in production

---

### Sliding Window Strategy

- Counts requests over a rolling time frame, smoothing boundary issues.

**Endpoints:** `/limit-v1-r1` (in-memory log), `/limit-v1-r2` (Redis sorted set), `/limit-v1-r3` (elastic window)

**Trade-Offs:**

1. **Memory Overhead** - Storing all timestamps requires O(n) memory per user

2. **Computational Cost** - Filtering old timestamps on each request

3. **Short Bursts Allowed** - Edge cases still permit brief traffic spikes

---

### Elastic Window Strategy (Hybrid)

- Combines sliding window with weighted estimation.
- Counts current window fully, previous window partially (50% weight).
- Provides smoother rate limiting than fixed window while being more memory-efficient than full sliding window.

**Endpoint:** `/limit-v1-r3`

