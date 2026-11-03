---
name: python-test-best-practice
description: >
  A set of Python testing practices for clear, reliable, maintainable tests.
---

## Checklist

### Readability

- [ ] Does each test verify one behaviour, with assertions that describe the same outcome?
- [ ] Does each test name explain the scenario and expected result?
- [ ] Are Arrange, Act, and Assert easy to identify?
- [ ] Is test logic straightforward, with explicit expectations rather than duplicated production logic?
- [ ] Would each test fail if its required behaviour were broken, with a useful failure message?

### Behaviour and Coverage

- [ ] Are happy paths, unhappy paths, and relevant edge cases covered?
- [ ] Do tests verify observable behaviour rather than internal mechanics?

### Reliability and Speed

- [ ] Are time, randomness, environment, and external inputs controlled?
- [ ] Can tests run independently, in any order, with state isolated and resources cleaned up?
- [ ] Are tests fast enough for frequent feedback, with expensive checks run deliberately?
- [ ] Are flaky failures investigated instead of hidden by retries or longer sleeps?

### Fixtures and Dependencies

- [ ] Do small, explicit fixtures remove useful duplication without hiding scenario setup?
- [ ] Are fixtures shared through the nearest relevant `conftest.py` only when several modules need them?
- [ ] Are mocks limited to external boundaries, with real objects used where practical?
- [ ] Does `monkeypatch` restore temporary changes to dependencies and environment?

### Organisation

- [ ] Does parametrization give variations of one behaviour explicit expectations and useful case names?
- [ ] Are test categories expressed through registered pytest markers?
- [ ] Are files and plain test functions used for organisation, with classes only where they add value?

## Readability

### Test One Behaviour Per Test

Keep each test focused on one outcome. Split unrelated scenarios so a failure makes the broken requirement obvious.

```python
# ❌ BAD: creation, login, and logout can fail independently
def test_user() -> None:
    user = create_user("Ada", password="secret")
    assert user.name == "Ada"
    user.login("secret")
    assert user.authenticated
    user.logout()
    assert not user.authenticated


# ✅ GOOD: each test describes one behaviour
def test_user_creation_preserves_name() -> None:
    user = create_user("Ada", password="secret")

    assert user.name == "Ada"


def test_valid_credentials_authenticate_user() -> None:
    user = create_user("Ada", password="secret")

    user.login("secret")

    assert user.authenticated


def test_logout_ends_authenticated_session() -> None:
    user = authenticated_user()

    user.logout()

    assert not user.authenticated
```

Importance nuance: One behaviour does **not** mean one assertion. These assertions all describe the result of creating an order:

```python
def test_order_creation_sets_initial_details() -> None:
    order = create_order(customer_id=42, amount=100)

    assert order.customer_id == 42
    assert order.amount == 100
    assert order.status == "pending"
```

**Rule of thumb for spotting violations**: several independent actions and outcomes usually indicate scenarios that should be split.

### Use Descriptive Test Names

Name the subject, scenario, and expected behaviour. A reader should understand the requirement from the failure name, without needing to read the test body.

```python
# ❌ BAD: the name gives no scenario or expectation
def test_discount() -> None:
    assert discounted_total(100, percentage=10) == 90


# ✅ GOOD: the name explains the business rule
def test_discounted_total__ten_percent_discount__returns_ninety() -> None:
    assert discounted_total(100, percentage=10) == 90
```

A good test name often follows:
`test_<subject>__<scenario>__<expected_behaviour>`

**Rule of thumb for spotting violations**: if the name could describe many unrelated requirements, make it more specific.

### Follow Arrange–Act–Assert

Separate setup, the action being tested, and verification. Use blank lines and comments where they help readers see the structure.

```python
# ❌ BAD: substantial setup and execution are buried in the assertion
def test_checkout() -> None:
    assert checkout(
        Cart(items=[Item(price=100, quantity=1)]),
        customer=Customer(tier="standard"),
        tax_rate=0.2,
    ).total == 120


# ✅ GOOD: setup, execution, and verification are distinct
def test_checkout_total_includes_tax() -> None:
    # Arrange
    cart = Cart(items=[Item(price=100, quantity=1)])
    customer = Customer(tier="standard")

    # Act
    receipt = checkout(cart, customer=customer, tax_rate=0.2)

    # Assert
    assert receipt.total == 120
```

Simple one-line tests do not need ceremonial comments or extra variables. The goal is a clear action and outcome.

**Rule of thumb for spotting violations**: if readers must trace nested calls to discover what is being tested, separate the phases.

### Keep Test Logic Simple

Use straightforward inputs and explicit expected values. Avoid branches that decide what to assert, and do not copy the implementation to calculate the expected result: the same mistake could then make both agree.

```python
# ❌ BAD: the expectation repeats the calculation being tested
def test_discounted_total() -> None:
    subtotal = 100
    percentage = 10
    expected = subtotal - subtotal * percentage / 100

    assert discounted_total(subtotal, percentage=percentage) == expected


# ✅ GOOD: the expected result comes from the requirement
def test_ten_percent_discount_reduces_total_to_ninety() -> None:
    assert discounted_total(100, percentage=10) == 90
```

**Rule of thumb for spotting violations**: if the test needs its own explanation of an algorithm, simplify its inputs and expectations.

### Make Tests Fail For Meaningful Reasons

Assert the specific outcome the requirement promises. A test that merely runs code, checks a truthy result, or accepts any exception can pass despite broken behaviour. Use direct assertions so pytest can show the actual and expected values.

```python
# ❌ BAD: an unrelated error would also satisfy this test
def test_rejects_negative_quantity() -> None:
    with pytest.raises(Exception):
        create_order(quantity=-1)


# ✅ GOOD: checks the intended rejection and its reason
def test_negative_quantity_raises_validation_error() -> None:
    with pytest.raises(ValueError, match="quantity must be positive"):
        create_order(quantity=-1)
```

Keep only the action expected to raise inside `pytest.raises`. Match error text when it is part of the requirement; avoid coupling tests to incidental wording. When adding or fixing behaviour, first confirm the test fails for the missing behaviour, rather than an import error or broken setup.

**Rule of thumb for spotting violations**: ask whether returning the wrong value, skipping the action, or raising an unrelated error would still let the test pass.

## Behaviour And Coverage

### Cover Happy Paths, Unhappy Paths, And Edge Cases

Cover **happy paths** (normal success), **unhappy paths** (invalid inputs and errors), and **edge cases** (boundaries, empty collections, and unusual but valid inputs).

```python
# ❌ BAD: normal success is the only covered path
def test_divide() -> None:
    assert divide(10, 2) == 5


# ✅ GOOD: success, failure, and a boundary each have a clear test
# Happy path
def test_divide_returns_quotient() -> None:
    assert divide(10, 2) == 5


# Unhappy path
def test_divide_rejects_zero_divisor() -> None:
    with pytest.raises(ZeroDivisionError):
        divide(10, 0)


# Edge case: zero numerator is valid
def test_divide_accepts_zero_numerator() -> None:
    assert divide(0, 2) == 0
```

Use comments to label the path when useful, and names that explain the requirement.

**Rule of thumb for spotting violations**: if every test supplies ordinary valid data, look for missing rejection rules, empty inputs, and boundaries.

### Test Observable Behaviour Rather Than Implementation

Tests should verify outcomes, not internal mechanics.

A test should care about what your code does, not how your code does it. If the implementation changes but the behavior remains the same, the test should still pass.

This is one of the most important principles of writing maintainable tests because it determines whether your tests protect functionality or simply enforce a particular implementation.

Verify returned values, public state, persisted results, or required external effects. Avoid locking tests to private helpers, internal call order, or data structures that callers cannot observe.

```python
# ❌ BAD: requires a particular internal helper without checking the total
@patch("app.orders.calculate_tax")
def test_order_calls_tax_helper(mock_tax: Mock) -> None:
    order = Order(subtotal=100, tax_rate=0.2)

    order.total()

    mock_tax.assert_called_once()


# ✅ GOOD: protects the result customers depend on
def test_order_total_includes_tax() -> None:
    order = Order(subtotal=100, tax_rate=0.2)

    assert order.total() == 120
```

An interaction assertion is appropriate when the interaction is the requirement: for example, sending one confirmation to the correct recipient. Assert the meaningful boundary effect and its arguments, not incidental internal choreography.

Tests of observable behaviour survive refactoring while still detecting broken functionality.

**Rule of thumb for spotting violations**: if a rewrite preserves the public contract, the test should usually keep passing.

## Reliability And Speed

### Make Tests Deterministic

The same inputs and environment should produce the same result. A test should pass or fail for the same reason every time / the same scenario should produce the same outcome on every machine.

Control time, randomness, network responses, environment variables, and external state. 

```python
# ❌ BAD: the assertion depends on how quickly the test runs
def test_token_is_valid() -> None:
    token = create_token()

    assert token.expires_at > datetime.now(timezone.utc)


# ✅ GOOD: an explicit clock input fixes the reference time
# This API accepts the current time as a dependency.
def test_token_expires_after_one_hour() -> None:
    now = datetime(2025, 1, 1, 10, tzinfo=timezone.utc)

    token = create_token(now=now)

    assert token.expires_at == datetime(2025, 1, 1, 11, tzinfo=timezone.utc)
```

**Rule of thumb for spotting violations**: a result that depends on machine speed, wall-clock time, network availability, or a developer's environment needs a controlled dependency.

### Tests Should Not Depend On Other Tests

Each test must run independently, alone or in any order. Avoid shared mutable objects and reliance on records, files, or services left behind by another test.

```python
# ❌ BAD: tests share a file and the second test depends on the first
def test_write_report() -> None:
    write_report(Path("report.txt"), "ready")


def test_read_report() -> None:
    assert read_report(Path("report.txt")) == "ready"


# ✅ GOOD: the test owns its setup and uses a unique temporary directory
def test_report_round_trip_preserves_content(tmp_path: Path) -> None:
    path = tmp_path / "report.txt"
    write_report(path, "ready")

    assert read_report(path) == "ready"
```

Use function-scoped mutable fixtures by default. For integration tests, own the service lifecycle and test data; isolate database state with rollback where applicable or explicit cleanup. Avoid uncontrolled public services.

Tie resource cleanup to fixtures or context managers so it still runs after assertion failures:

```python
@pytest.fixture
def connection(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(tmp_path / "test.db")
    try:
        yield connection
    finally:
        connection.close()
```

Establish cleanup immediately after acquisition. Teardown after `yield` is not reached if earlier fixture setup fails, so keep acquisition steps small and protect already acquired resources.

**Rule of thumb for spotting violations**: a test that passes alone but fails in a suite probably leaks or depends on shared state; investigate ordering and cleanup.

### Keep Tests Fast

Keep routine feedback quick. Test pure rules directly, minimise setup, and reserve real infrastructure for tests that need to verify it.

```python
# ❌ BAD: a pricing rule unnecessarily starts the entire application
def test_vip_discount(full_application: Application) -> None:
    customer = full_application.database.create_customer(tier="VIP")

    assert full_application.checkout.quote(customer, subtotal=100) == 90


# ✅ GOOD: the same rule is checked with a small real domain object
def test_vip_customer_gets_ten_percent_discount() -> None:
    customer = Customer(name="Ada", tier="VIP")

    assert calculate_price(100, customer) == 90
```

Use `pytest --durations=10` to find slow tests and setup. Mark expensive tests for deliberate selection, and keep them in the appropriate CI run. Share expensive infrastructure only when each test's mutable state remains isolated; retain real integration coverage.

**Rule of thumb for spotting violations**: starting a database, browser, or server to test a calculation usually means the setup is broader than the requirement.

### Investigate Flaky Tests

Find the cause of flaky tests, instead of adding retries or longer sleeps.

```python
# ❌ BAD: an arbitrary delay guesses when the worker has finished
def test_worker_processes_job(worker: Worker) -> None:
    worker.submit("job-42")
    time.sleep(2)

    assert worker.result("job-42") == "done"


# ✅ GOOD: the worker signals completion after storing the result
def test_worker_processes_job_after_completion(worker: Worker) -> None:
    completed = Event()
    worker.submit("job-42", on_complete=completed.set)

    assert completed.wait(timeout=5), "worker did not signal completion"
    assert worker.result("job-42") == "done"
```

Reproduce failures with the same order, seed, and parallelism; capture useful logs and inspect shared resources. Retries can hide the symptom without resolving it.

**Rule of thumb for spotting violations**: “rerun until green” or “increase the sleep” is a prompt to investigate, not a fix.

## Fixtures And Dependencies

### Extract Shared Setup Into Small Fixtures Where They Help

Avoid repeating setup in every test. Use fixtures to reduce duplication and make intent cleaner. 

- Don't overuse fixtures. If a fixture is only used in one test, it may be clearer to keep the setup in that test.
- Prefer small, explicit fixtures that prepare only what a test needs.
- Use fixtures to name reusable setup and manage resource lifetimes.

```python
# ❌ BAD: every test silently starts unrelated systems
@pytest.fixture(autouse=True)
def full_setup(
    database: Database,
    redis: Redis,
    smtp: SmtpServer,
    browser: Browser,
) -> None:
    seed_database(database)
    reset_cache(redis)
    configure_email(smtp)
    configure_browser(browser)


# ✅ GOOD: tests request a small, named piece of shared setup
@pytest.fixture
def vip_customer() -> Customer:
    return Customer(name="Ada", tier="VIP")


def test_vip_customer_gets_discount(vip_customer: Customer) -> None:
    assert calculate_price(100, vip_customer) == 90


def test_vip_customer_gets_priority_support(vip_customer: Customer) -> None:
    assert support_queue_for(vip_customer) == "priority"
```

**Rule of thumb for spotting violations**: long fixture dependency chains, unrelated records, or hidden setup make a small test unnecessarily hard to understand.

### Share Fixtures Through The Nearest Relevant conftest.py

Define a fixture in its test module first. Move it to the nearest relevant `conftest.py` when several test modules need the same setup.

```python
# ❌ BAD: one test module imports another module's fixture
# tests/orders/test_discounts.py
from tests.orders.test_totals import vip_customer


# ✅ GOOD: pytest discovers shared fixtures without explicit imports
# tests/orders/conftest.py
@pytest.fixture
def vip_customer() -> Customer:
    return Customer(name="Ada", tier="VIP")


# tests/orders/test_discounts.py
def test_vip_customer_gets_discount(vip_customer: Customer) -> None:
    assert calculate_price(100, vip_customer) == 90
```

Keep order-specific fixtures under `tests/orders/`; promote them to `tests/conftest.py` only when the wider suite needs them. Fixture discovery follows directory visibility; moving a fixture does not require widening its lifetime scope.

**Rule of thumb for spotting violations**: fixtures used by one feature should not crowd the root `conftest.py`, and test modules should not import each other for setup.

### Prefer Real Objects And Mock External Boundaries Selectively

Use `unittest.mock.patch`, `Mock`, and `MagicMock` to replace external dependencies when a test needs to control a response or verify an important side effect. Keep domain objects and the logic under test real where practical; mocking every collaborator can make a test pass while hiding broken behaviour.

```python
# ❌ BAD: mocked domain data bypasses the price calculation
def test_checkout_charges_customer() -> None:
    order = Mock()
    order.total.return_value = 80
    payment_gateway = Mock()

    checkout(order, payment_gateway)

    payment_gateway.charge.assert_called_once_with(80)


# ✅ GOOD: real order data exercises the calculation; only the external boundary is mocked
def test_checkout_charges_customer() -> None:
    order = Order(items=[Item(price=40, quantity=2)])
    payment_gateway = Mock()

    checkout(order, payment_gateway)

    payment_gateway.charge.assert_called_once_with(80)
```

Use carefully chosen mocks in unit tests to keep logic isolated and fast. Keep integration tests with real components and controlled resources to catch wiring, serialisation, and persistence problems that mocks cannot detect. A passing mocked test does not prove those components work together.

**Rule of thumb for spotting violations**: if a test mocks the code whose behaviour it should verify, replace that mock with a real object or add an integration test that exercises the collaboration.

### Use monkeypatch For Temporary Changes

Use pytest's `monkeypatch` fixture to change environment variables, attributes, or configuration temporarily. Apply changes before the application reads the dependency.

```python
# ❌ BAD: the environment change leaks into later tests
def test_config_reads_region() -> None:
    os.environ["APP_REGION"] = "eu-west-2"

    assert load_config().region == "eu-west-2"


# ✅ GOOD: pytest restores the original environment after the test
def test_config_reads_selected_region(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_REGION", "eu-west-2")

    assert load_config().region == "eu-west-2"
```

**Rule of thumb for spotting violations**: direct assignment to shared configuration or manual save-and-restore code usually belongs in `monkeypatch` or a scoped patch.

## Organisation

### Use Parametrized Tests For Variations

When the behavior is the same, vary the inputs. Give cases useful IDs so failures identify the scenario.

```python
# ❌ BAD: a loop hides cases and stops at the first failing assertion
def test_shipping_costs() -> None:
    for subtotal in [0, 50, 100]:
        if subtotal >= 100:
            assert shipping_cost(subtotal) == 0
        else:
            assert shipping_cost(subtotal) == 10


# ✅ GOOD: pytest reports every scenario as a separate case
@pytest.mark.parametrize(
    "subtotal, expected",
    [
        pytest.param(0, 10, id="empty-cart"),
        pytest.param(50, 10, id="below-threshold"),
        pytest.param(99, 10, id="boundary-below"),
        pytest.param(100, 0, id="free-shipping-threshold"),
        pytest.param(150, 0, id="above-threshold"),
    ],
)
def test_shipping_cost(subtotal: int, expected: int) -> None:
    assert shipping_cost(subtotal) == expected
```

Parametrization removes repetitive tests while preserving independent reports. Prefer separate named tests when scenarios represent substantially different business rules; avoid adding flags and branches to force unrelated scenarios into one table.

**Rule of thumb for spotting violations**: repeated test bodies with different values suggest parametrization; branching test bodies suggest scenarios that need separating.

### Use Registered pytest Markers To Categorise Tests

Use markers such as `unit`, `integration`, and `slow` for test selection. Register custom markers and reject unknown names so typos do not silently change which tests run.

```python
# ❌ BAD: a name alone does not put this test in the integration category
def test_integration_order_repository(repository: OrderRepository) -> None:
    order = Order(id="order-42", subtotal=100)
    repository.save(order)

    assert repository.get("order-42") == order


# ✅ GOOD: the category is explicit and selectable with -m
@pytest.mark.integration
def test_order_repository_round_trip(repository: OrderRepository) -> None:
    order = Order(id="order-42", subtotal=100)
    repository.save(order)

    assert repository.get("order-42") == order
```

Register the categories in `pytest.ini`:

```ini
[pytest]
addopts = --strict-markers
markers =
    unit: isolated logic with no external services
    integration: real component interactions in a controlled environment
    slow: expensive tests selected deliberately
```

This allows `pytest -m "unit and not slow"` for a focused subset; `pytest -m integration` for integration tests; and `pytest` for the full suite.

**Rule of thumb for spotting violations**: if test selection depends on naming tricks or custom scripts, consider a registered marker with a clear meaning.

### Prefer Plain pytest Functions Unless Classes Add Value

Organise files by feature, use functions for individual cases, and use markers for categories. Add a class only when it provides useful grouping, such as tests sharing a class-scoped resource.

```python
# ❌ BAD: a class adds ceremony without shared organisation or setup
class TestDiscount:
    def test_ten_percent(self) -> None:
        assert discounted_total(100, percentage=10) == 90


# ✅ GOOD: the feature file and function provide enough structure
# tests/pricing/test_discounts.py
def test_ten_percent_discount_reduces_total_to_ninety() -> None:
    assert discounted_total(100, percentage=10) == 90
```

Classes are useful when they make a coherent group easier to navigate or scope expensive setup meaningfully. Keep each method independent: class organisation does not justify shared mutable scenario state or execution-order dependencies.

**Rule of thumb for spotting violations**: if removing the class loses no useful meaning or fixture grouping, use plain functions.
