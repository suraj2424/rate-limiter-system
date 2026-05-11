# Rate Limiter System Design

## Purpose

- Regulates how often requests are allowed, ensuring fairness and preventing abuse.

## Class Diagram

![Rate Limiter Class Diagram](./public/Class%20Diagram%20RateLimiter.png)

## Strategies

### Fixed Window Strategy

- It divides time into equal discrete intervals-
for example, `one minute slots`- and counts requests within each interval

- This approach is straightforward, easy to implement, and very efficient.

### Trade Offs

**1. Boundary problem (major flaw in fixed window)**

- My approach suffers from this:

Example:

- User makes 3 requests at 59th second
- Then 3 more at 61st second
- 👉 Total = 6 requests in ~2 seconds ❌

This violates the spirit of rate limiting.

- Bursts of requests at the edge of window can lead to unfairness

**2. Not thread-safe**
- requests_counts is a global dict
- In real backend (multi-threaded / multi-worker):
    - race conditions ❌
    - inconsistent counts ❌

**3. Memory growth issue** (If stored with in-memory storage)
- I never clean up old users
- This will grow indefinitely ❌
- Requests queue up

**4. Clock Drift**
- Clock drift refers to slight discrepancies betweeen the system clocks of different servers. If clocks arent perfectly synchronized, the boundaries of the time windows could shift slightly, causing some users to either unfairly hit the limit or sneak through when they shouldn't. This is a subtle risk, especially in distributed systems.

**4. Time precision**
- Using time.time() (float seconds)
- Fine, but in real systems:
- prefer integer timestamps (ms) for consistency

---

### Sliding Window Strategy

- It smooths out those boundary issues by continuously counting requests over a rolling time frame.
- Easy to implement

**Trade Offs**
- Has very low computational overhead, also allows short bursts of traffic at the edges of the window, leading to possible unfairness.
- It doesnt adapt to gradual changes in traffic, so it might reject legitimate users if a sudden spike occurs.
- Its tied to discrete intervals, it doesnt smooth out demand over time.

