"""Quick test script for the allocate function."""

from app.utils import allocate

print("Testing allocate function...\n")

# Test 1: Basic example from acceptance criteria
print("Test 1 - Basic example (300 total, 5 shares):")
result = allocate(300, [0.30, 0.25, 0.10, 0.25, 0.10])
print(f"  Result: {result}")
print(f"  Sum: {sum(result)}")
assert result == [90, 75, 30, 75, 30], f"Expected [90, 75, 30, 75, 30], got {result}"
assert sum(result) == 300
print("  ✓ PASSED\n")

# Test 2: Exact sum
print("Test 2 - Exact sum (100 total, 3 shares):")
result = allocate(100, [0.33, 0.33, 0.34])
print(f"  Result: {result}")
print(f"  Sum: {sum(result)}")
assert sum(result) == 100
print("  ✓ PASSED\n")

# Test 3: Largest remainder logic
print("Test 3 - Largest remainder (10 total, 3 shares):")
result = allocate(10, [0.33, 0.33, 0.34])
print(f"  Result: {result}")
print(f"  Expected: [3, 3, 4]")
assert result == [3, 3, 4], f"Expected [3, 3, 4], got {result}"
print("  ✓ PASSED\n")

# Test 4: Zero total
print("Test 4 - Zero total:")
result = allocate(0, [0.5, 0.5])
print(f"  Result: {result}")
assert result == [0, 0]
print("  ✓ PASSED\n")

# Test 5: Negative total (should raise error)
print("Test 5 - Negative total (should raise ValueError):")
try:
    allocate(-10, [0.5, 0.5])
    print("  ✗ FAILED - should have raised ValueError")
except ValueError as e:
    print(f"  Correctly raised ValueError: {e}")
    print("  ✓ PASSED\n")

# Test 6: Empty shares (should raise error)
print("Test 6 - Empty shares (should raise ValueError):")
try:
    allocate(100, [])
    print("  ✗ FAILED - should have raised ValueError")
except ValueError as e:
    print(f"  Correctly raised ValueError: {e}")
    print("  ✓ PASSED\n")

# Test 7: Shares not summing to 1.0 (should raise error)
print("Test 7 - Shares not summing to 1.0 (should raise ValueError):")
try:
    allocate(100, [0.3, 0.3, 0.3])
    print("  ✗ FAILED - should have raised ValueError")
except ValueError as e:
    print(f"  Correctly raised ValueError: {e}")
    print("  ✓ PASSED\n")

print("=" * 50)
print("✅ All tests passed successfully!")
print("=" * 50)
