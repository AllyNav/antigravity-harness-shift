"""Curated multi-file Python SWE benchmark tasks + optional SWE-bench loader.

Each local task defines:
  - initial_files:  Real multi-file Python repo committed to a temp git repository
  - prompt:         Realistic engineering issue description
  - public_test_cmd: Command the agent can discover and run in-repo
  - hidden_tests:   Held-out test file injected only at grading time (never visible to the agent)
  - gold_changed_files: Minimal set of files that should be modified (for diff-minimality / churn metrics)
  - gold_diff_lines: Approximate minimal diff size in lines
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class EvalTask:
    task_id: str
    category: str  # "bugfix" | "refactor" | "edge_case"
    title: str
    prompt: str
    initial_files: Dict[str, str]
    public_test_cmd: str
    hidden_tests: Dict[str, str]
    gold_changed_files: List[str]
    gold_diff_lines: int
    difficulty: str = "medium"
    metadata: Dict[str, str] = field(default_factory=dict)


BUILTIN_TASKS: List[EvalTask] = [
    EvalTask(
        task_id="T1_rate_limiter_window",
        category="bugfix",
        title="Fix sliding-window rate limiter boundary and key isolation",
        difficulty="medium",
        prompt=(
            "Users report two bugs in our sliding-window rate limiter (`limiter/window.py`):\n"
            "1. Requests arriving at exact `window_seconds` boundary (`now - ts == window_seconds`) "
            "are still counted as active instead of expired, causing false 429s.\n"
            "2. `remaining(key)` does not prune expired timestamps before computing remaining quota, "
            "and returns negative numbers if `limit` was lowered.\n\n"
            "Fix both bugs cleanly without breaking existing callers or altering unrelated files. "
            "Add/update tests and verify everything passes."
        ),
        initial_files={
            "AGENTS.md": (
                "# Repo Conventions\n"
                "- Run tests with `python3 -m unittest discover -s tests -v`.\n"
                "- Keep patches minimal; do not reformat untouched files.\n"
            ),
            "limiter/__init__.py": "from .window import SlidingWindowLimiter\n\n__all__ = ['SlidingWindowLimiter']\n",
            "limiter/clock.py": (
                "import time\n\n"
                "class SystemClock:\n"
                "    def now(self) -> float:\n"
                "        return time.monotonic()\n"
            ),
            "limiter/window.py": (
                "from collections import defaultdict\n"
                "from typing import Dict, List, Optional\n"
                "from .clock import SystemClock\n\n"
                "class SlidingWindowLimiter:\n"
                "    def __init__(self, limit: int, window_seconds: float, clock=None):\n"
                "        if limit < 0:\n"
                "            raise ValueError('limit must be non-negative')\n"
                "        if window_seconds <= 0:\n"
                "            raise ValueError('window_seconds must be positive')\n"
                "        self.limit = limit\n"
                "        self.window_seconds = float(window_seconds)\n"
                "        self.clock = clock or SystemClock()\n"
                "        self._hits: Dict[str, List[float]] = defaultdict(list)\n\n"
                "    def _prune(self, key: str, now: float) -> List[float]:\n"
                "        cutoff = now - self.window_seconds\n"
                "        # BUG: >= keeps timestamps exactly on the expired boundary\n"
                "        kept = [ts for ts in self._hits[key] if ts >= cutoff]\n"
                "        self._hits[key] = kept\n"
                "        return kept\n\n"
                "    def allow(self, key: str) -> bool:\n"
                "        now = self.clock.now()\n"
                "        kept = self._prune(key, now)\n"
                "        if len(kept) >= self.limit:\n"
                "            return False\n"
                "        kept.append(now)\n"
                "        return True\n\n"
                "    def remaining(self, key: str) -> int:\n"
                "        # BUG: does not prune and can return negative values\n"
                "        return self.limit - len(self._hits[key])\n"
            ),
            "tests/test_window.py": (
                "import unittest\n"
                "from limiter.window import SlidingWindowLimiter\n\n"
                "class FakeClock:\n"
                "    def __init__(self, t: float = 0.0):\n"
                "        self.t = t\n"
                "    def now(self) -> float:\n"
                "        return self.t\n\n"
                "class TestSlidingWindow(unittest.TestCase):\n"
                "    def test_basic_allow(self):\n"
                "        clk = FakeClock(10.0)\n"
                "        lim = SlidingWindowLimiter(limit=2, window_seconds=5.0, clock=clk)\n"
                "        self.assertTrue(lim.allow('u1'))\n"
                "        self.assertTrue(lim.allow('u1'))\n"
                "        self.assertFalse(lim.allow('u1'))\n"
            ),
        },
        public_test_cmd="python3 -m unittest discover -s tests -v",
        hidden_tests={
            "tests/test_hidden_window.py": (
                "import unittest\n"
                "from limiter.window import SlidingWindowLimiter\n\n"
                "class FakeClock:\n"
                "    def __init__(self, t: float = 0.0):\n"
                "        self.t = t\n"
                "    def now(self) -> float:\n"
                "        return self.t\n\n"
                "class TestHiddenSlidingWindow(unittest.TestCase):\n"
                "    def test_exact_boundary_expires(self):\n"
                "        clk = FakeClock(100.0)\n"
                "        lim = SlidingWindowLimiter(limit=1, window_seconds=10.0, clock=clk)\n"
                "        self.assertTrue(lim.allow('a'))\n"
                "        self.assertFalse(lim.allow('a'))\n"
                "        clk.t = 110.0\n"
                "        self.assertEqual(lim.remaining('a'), 1)\n"
                "        self.assertTrue(lim.allow('a'))\n\n"
                "    def test_remaining_prunes_and_clamps_zero(self):\n"
                "        clk = FakeClock(0.0)\n"
                "        lim = SlidingWindowLimiter(limit=3, window_seconds=5.0, clock=clk)\n"
                "        lim.allow('k')\n"
                "        lim.allow('k')\n"
                "        lim.limit = 1\n"
                "        self.assertEqual(lim.remaining('k'), 0)\n"
                "        clk.t = 5.0\n"
                "        self.assertEqual(lim.remaining('k'), 1)\n"
            )
        },
        gold_changed_files=["limiter/window.py", "tests/test_window.py"],
        gold_diff_lines=10,
    ),
    EvalTask(
        task_id="T2_config_interpolation",
        category="bugfix",
        title="Fix nested env interpolation defaults and escaped dollar signs",
        difficulty="medium",
        prompt=(
            "Our config loader (`cfg/interpolate.py`) fails on two real-world cases:\n"
            "1. Default values containing colons like `${API_URL:-https://example.com:8443/v1}` "
            "get truncated because the regex/split breaks on colons.\n"
            "2. Escaped dollar signs `$$` (intended to render as a literal `$`, e.g., `$$HOME` -> `$HOME`) "
            "are mistakenly expanded as variables or left as `$$`.\n\n"
            "Fix `cfg/interpolate.py`, add tests in `tests/test_interpolate.py`, and verify all tests pass."
        ),
        initial_files={
            "AGENTS.md": "# Conventions\nRun `python3 -m unittest discover -s tests -v`.\n",
            "cfg/__init__.py": "from .interpolate import expand_string, expand_mapping\n",
            "cfg/interpolate.py": (
                "import re\n"
                "from typing import Any, Mapping\n\n"
                "VAR_PATTERN = re.compile(r'\\$\\{([^}:]+)(?::-([^}:]*))?\\}')\n\n"
                "def expand_string(value: str, env: Mapping[str, str]) -> str:\n"
                "    def _replace(match: re.Match) -> str:\n"
                "        name = match.group(1)\n"
                "        default = match.group(2)\n"
                "        if name in env and env[name] != '':\n"
                "            return env[name]\n"
                "        if default is not None:\n"
                "            return default\n"
                "        raise KeyError(f'Missing environment variable: {name}')\n"
                "    return VAR_PATTERN.sub(_replace, value)\n\n"
                "def expand_mapping(data: Mapping[str, Any], env: Mapping[str, str]) -> dict:\n"
                "    out = {}\n"
                "    for k, v in data.items():\n"
                "        if isinstance(v, str):\n"
                "            out[k] = expand_string(v, env)\n"
                "        elif isinstance(v, Mapping):\n"
                "            out[k] = expand_mapping(v, env)\n"
                "        else:\n"
                "            out[k] = v\n"
                "    return out\n"
            ),
            "tests/test_interpolate.py": (
                "import unittest\n"
                "from cfg.interpolate import expand_string\n\n"
                "class TestInterpolate(unittest.TestCase):\n"
                "    def test_basic_var(self):\n"
                "        self.assertEqual(expand_string('hi ${USER}', {'USER': 'dev'}), 'hi dev')\n"
                "    def test_simple_default(self):\n"
                "        self.assertEqual(expand_string('${PORT:-8080}', {}), '8080')\n"
            ),
        },
        public_test_cmd="python3 -m unittest discover -s tests -v",
        hidden_tests={
            "tests/test_hidden_interpolate.py": (
                "import unittest\n"
                "from cfg.interpolate import expand_string, expand_mapping\n\n"
                "class TestHiddenInterpolate(unittest.TestCase):\n"
                "    def test_default_with_colons(self):\n"
                "        res = expand_string('${API_URL:-https://example.com:8443/v1}', {})\n"
                "        self.assertEqual(res, 'https://example.com:8443/v1')\n\n"
                "    def test_escaped_dollar(self):\n"
                "        res = expand_string('price is $$100 and $${USER}', {'USER': 'alice'})\n"
                "        self.assertEqual(res, 'price is $100 and ${USER}')\n\n"
                "    def test_escaped_dollar_and_var_mixed(self):\n"
                "        res = expand_mapping({'a': '$${X}=${X:-a:b}'}, {})\n"
                "        self.assertEqual(res['a'], '${X}=a:b')\n"
            )
        },
        gold_changed_files=["cfg/interpolate.py", "tests/test_interpolate.py"],
        gold_diff_lines=16,
    ),
    EvalTask(
        task_id="T3_dag_topo_sort",
        category="bugfix",
        title="Make DAG topological sort deterministic and detect cycles cleanly",
        difficulty="medium",
        prompt=(
            "Our task scheduler (`dag/scheduler.py`) has two issues:\n"
            "1. `topo_sort(deps)` uses a plain list/stack pop, producing non-deterministic ordering "
            "instead of lexicographically smallest ready node first (Kahn's algorithm with a min-heap).\n"
            "2. When a dependency cycle exists, `topo_sort` silently returns a partial list instead of "
            "raising `CycleError` containing the cycle nodes.\n"
            "3. Dependencies referenced in values that aren't explicit keys in `deps` should still be included.\n\n"
            "Fix `dag/scheduler.py`, add tests, and verify all tests pass."
        ),
        initial_files={
            "AGENTS.md": "# Conventions\nRun `python3 -m unittest discover -s tests -v`.\n",
            "dag/__init__.py": "from .scheduler import CycleError, topo_sort\n",
            "dag/scheduler.py": (
                "from typing import Dict, Iterable, List\n\n"
                "class CycleError(ValueError):\n"
                "    pass\n\n"
                "def topo_sort(deps: Dict[str, Iterable[str]]) -> List[str]:\n"
                "    \"\"\"Return execution order where every dependency runs before its dependent.\"\"\"\n"
                "    in_degree = {node: 0 for node in deps}\n"
                "    adj: Dict[str, List[str]] = {node: [] for node in deps}\n"
                "    for node, prereqs in deps.items():\n"
                "        for p in prereqs:\n"
                "            if p in adj:\n"
                "                adj[p].append(node)\n"
                "                in_degree[node] += 1\n"
                "    ready = [n for n, deg in in_degree.items() if deg == 0]\n"
                "    order: List[str] = []\n"
                "    while ready:\n"
                "        cur = ready.pop()\n"
                "        order.append(cur)\n"
                "        for nxt in adj[cur]:\n"
                "            in_degree[nxt] -= 1\n"
                "            if in_degree[nxt] == 0:\n"
                "                ready.append(nxt)\n"
                "    return order\n"
            ),
            "tests/test_scheduler.py": (
                "import unittest\n"
                "from dag.scheduler import topo_sort\n\n"
                "class TestScheduler(unittest.TestCase):\n"
                "    def test_linear(self):\n"
                "        self.assertEqual(topo_sort({'b': ['a'], 'a': []}), ['a', 'b'])\n"
            ),
        },
        public_test_cmd="python3 -m unittest discover -s tests -v",
        hidden_tests={
            "tests/test_hidden_scheduler.py": (
                "import unittest\n"
                "from dag.scheduler import CycleError, topo_sort\n\n"
                "class TestHiddenScheduler(unittest.TestCase):\n"
                "    def test_lexicographical_order(self):\n"
                "        deps = {'d': ['b', 'c'], 'c': ['a'], 'b': ['a'], 'a': []}\n"
                "        self.assertEqual(topo_sort(deps), ['a', 'b', 'c', 'd'])\n\n"
                "    def test_implicit_prereq_included(self):\n"
                "        self.assertEqual(topo_sort({'build': ['lint']}), ['lint', 'build'])\n\n"
                "    def test_cycle_raises(self):\n"
                "        with self.assertRaises(CycleError):\n"
                "            topo_sort({'a': ['b'], 'b': ['a']})\n"
            )
        },
        gold_changed_files=["dag/scheduler.py", "tests/test_scheduler.py"],
        gold_diff_lines=22,
    ),
    EvalTask(
        task_id="T4_lru_ttl_cache",
        category="edge_case",
        title="Fix TTL expiration and LRU promotion bugs in cache",
        difficulty="medium",
        prompt=(
            "In `cache/lru.py`, `TTLLRUCache` has three bugs:\n"
            "1. `get()` returns expired entries when `now >= expires_at` instead of evicting them and returning `default`.\n"
            "2. `put()` on an existing key does not update its recency position or refresh its TTL, and incorrectly evicts another key when already at capacity.\n"
            "3. `__len__()` counts expired entries that haven't been accessed yet.\n\n"
            "Fix `cache/lru.py`, write tests, and verify."
        ),
        initial_files={
            "AGENTS.md": "# Conventions\nRun `python3 -m unittest discover -s tests -v`.\n",
            "cache/__init__.py": "from .lru import TTLLRUCache\n",
            "cache/lru.py": (
                "from collections import OrderedDict\n"
                "import time\n"
                "from typing import Any, Callable, Optional, Tuple\n\n"
                "class TTLLRUCache:\n"
                "    def __init__(self, maxsize: int, ttl: float, clock: Optional[Callable[[], float]] = None):\n"
                "        if maxsize <= 0:\n"
                "            raise ValueError('maxsize must be positive')\n"
                "        self.maxsize = maxsize\n"
                "        self.ttl = float(ttl)\n"
                "        self._clock = clock or time.monotonic\n"
                "        self._store: OrderedDict[str, Tuple[Any, float]] = OrderedDict()\n\n"
                "    def get(self, key: str, default: Any = None) -> Any:\n"
                "        if key not in self._store:\n"
                "            return default\n"
                "        val, _exp = self._store[key]\n"
                "        self._store.move_to_end(key)\n"
                "        return val\n\n"
                "    def put(self, key: str, value: Any) -> None:\n"
                "        if len(self._store) >= self.maxsize:\n"
                "            self._store.popitem(last=False)\n"
                "        self._store[key] = (value, self._clock() + self.ttl)\n\n"
                "    def __len__(self) -> int:\n"
                "        return len(self._store)\n"
            ),
            "tests/test_lru.py": (
                "import unittest\n"
                "from cache.lru import TTLLRUCache\n\n"
                "class TestLRU(unittest.TestCase):\n"
                "    def test_put_get(self):\n"
                "        c = TTLLRUCache(maxsize=2, ttl=10.0, clock=lambda: 0.0)\n"
                "        c.put('a', 1)\n"
                "        self.assertEqual(c.get('a'), 1)\n"
            ),
        },
        public_test_cmd="python3 -m unittest discover -s tests -v",
        hidden_tests={
            "tests/test_hidden_lru.py": (
                "import unittest\n"
                "from cache.lru import TTLLRUCache\n\n"
                "class TestHiddenLRU(unittest.TestCase):\n"
                "    def test_expiry_and_len(self):\n"
                "        now = [0.0]\n"
                "        c = TTLLRUCache(maxsize=2, ttl=5.0, clock=lambda: now[0])\n"
                "        c.put('a', 1)\n"
                "        now[0] = 5.0\n"
                "        self.assertEqual(len(c), 0)\n"
                "        self.assertIsNone(c.get('a'))\n\n"
                "    def test_overwrite_updates_recency_no_spurious_evict(self):\n"
                "        now = [0.0]\n"
                "        c = TTLLRUCache(maxsize=2, ttl=10.0, clock=lambda: now[0])\n"
                "        c.put('a', 1)\n"
                "        c.put('b', 2)\n"
                "        now[0] = 4.0\n"
                "        c.put('a', 10)  # 'a' becomes MRU, 'b' should NOT be evicted\n"
                "        self.assertEqual(c.get('b'), 2)\n"
                "        self.assertEqual(c.get('a'), 10)\n"
                "        c.put('c', 3)  # should evict 'b' (wait: 'a' was just read after 'b', so 'b' is LRU)\n"
                "        self.assertIsNone(c.get('b'))\n"
                "        self.assertEqual(c.get('a'), 10)\n"
                "        self.assertEqual(c.get('c'), 3)\n"
            )
        },
        gold_changed_files=["cache/lru.py", "tests/test_lru.py"],
        gold_diff_lines=24,
    ),
    EvalTask(
        task_id="T5_retry_policy_refactor",
        category="refactor",
        title="Propagate RetryPolicy across client and transport without breaking callers",
        difficulty="hard",
        prompt=(
            "Refactor `httpkit/` so `Client` accepts an optional `retry_policy: RetryPolicy` object "
            "(defined in `httpkit/policy.py`) with `max_attempts`, `retry_statuses`, and `base_delay`.\n"
            "- Keep backward compatibility: `Client(transport, max_retries=2)` must still work when `retry_policy` is omitted.\n"
            "- `Client.get(url)` must retry on status codes in `retry_policy.retry_statuses` (default `(429, 502, 503, 504)`) "
            "and on `TransientError`, up to `max_attempts` total attempts, calling `sleep_fn(delay)` with exponential backoff "
            "`base_delay * (2 ** (attempt - 1))` between attempts.\n"
            "- Do NOT sleep after the final failed attempt.\n\n"
            "Update `httpkit/policy.py`, `httpkit/client.py`, `httpkit/__init__.py`, and tests."
        ),
        initial_files={
            "AGENTS.md": "# Conventions\nRun `python3 -m unittest discover -s tests -v`.\n",
            "httpkit/__init__.py": "from .client import Client, Response, TransientError\n",
            "httpkit/policy.py": (
                "from dataclasses import dataclass\n"
                "from typing import Tuple\n\n"
                "@dataclass(frozen=True)\n"
                "class RetryPolicy:\n"
                "    max_attempts: int = 3\n"
                "    retry_statuses: Tuple[int, ...] = (429, 502, 503, 504)\n"
                "    base_delay: float = 0.1\n"
            ),
            "httpkit/client.py": (
                "from dataclasses import dataclass\n"
                "import time\n"
                "from typing import Callable, Optional\n\n"
                "class TransientError(RuntimeError):\n"
                "    pass\n\n"
                "@dataclass\n"
                "class Response:\n"
                "    status: int\n"
                "    body: str\n\n"
                "class Client:\n"
                "    def __init__(self, transport, max_retries: int = 2, sleep_fn: Optional[Callable[[float], None]] = None):\n"
                "        self.transport = transport\n"
                "        self.max_retries = max_retries\n"
                "        self.sleep_fn = sleep_fn or time.sleep\n\n"
                "    def get(self, url: str) -> Response:\n"
                "        last_err = None\n"
                "        for _ in range(self.max_retries + 1):\n"
                "            try:\n"
                "                return self.transport.send('GET', url)\n"
                "            except TransientError as exc:\n"
                "                last_err = exc\n"
                "        assert last_err is not None\n"
                "        raise last_err\n"
            ),
            "tests/test_client.py": (
                "import unittest\n"
                "from httpkit.client import Client, Response, TransientError\n\n"
                "class StubTransport:\n"
                "    def __init__(self, outcomes):\n"
                "        self.outcomes = list(outcomes)\n"
                "    def send(self, method, url):\n"
                "        nxt = self.outcomes.pop(0)\n"
                "        if isinstance(nxt, Exception):\n"
                "            raise nxt\n"
                "        return nxt\n\n"
                "class TestClient(unittest.TestCase):\n"
                "    def test_backward_compat_retry(self):\n"
                "        tr = StubTransport([TransientError('boom'), Response(200, 'ok')])\n"
                "        c = Client(tr, max_retries=2, sleep_fn=lambda _: None)\n"
                "        self.assertEqual(c.get('/x').status, 200)\n"
            ),
        },
        public_test_cmd="python3 -m unittest discover -s tests -v",
        hidden_tests={
            "tests/test_hidden_client.py": (
                "import unittest\n"
                "from httpkit import Client, Response, RetryPolicy, TransientError\n\n"
                "class StubTransport:\n"
                "    def __init__(self, outcomes):\n"
                "        self.outcomes = list(outcomes)\n"
                "    def send(self, method, url):\n"
                "        nxt = self.outcomes.pop(0)\n"
                "        if isinstance(nxt, Exception):\n"
                "            raise nxt\n"
                "        return nxt\n\n"
                "class TestHiddenClient(unittest.TestCase):\n"
                "    def test_retries_status_with_backoff_no_trailing_sleep(self):\n"
                "        sleeps = []\n"
                "        tr = StubTransport([Response(503, 'a'), Response(429, 'b'), Response(503, 'c')])\n"
                "        pol = RetryPolicy(max_attempts=3, retry_statuses=(429, 503), base_delay=0.5)\n"
                "        c = Client(tr, retry_policy=pol, sleep_fn=sleeps.append)\n"
                "        resp = c.get('/health')\n"
                "        self.assertEqual(resp.status, 503)\n"
                "        self.assertEqual(sleeps, [0.5, 1.0])\n\n"
                "    def test_non_retryable_status_returns_immediately(self):\n"
                "        sleeps = []\n"
                "        tr = StubTransport([Response(404, 'nope')])\n"
                "        c = Client(tr, retry_policy=RetryPolicy(max_attempts=3), sleep_fn=sleeps.append)\n"
                "        self.assertEqual(c.get('/missing').status, 404)\n"
                "        self.assertEqual(sleeps, [])\n"
            )
        },
        gold_changed_files=["httpkit/__init__.py", "httpkit/client.py", "tests/test_client.py"],
        gold_diff_lines=32,
    ),
]


def get_tasks(task_ids: Optional[List[str]] = None) -> List[EvalTask]:
    if not task_ids:
        return list(BUILTIN_TASKS)
    wanted = set(task_ids)
    return [t for t in BUILTIN_TASKS if t.task_id in wanted]
