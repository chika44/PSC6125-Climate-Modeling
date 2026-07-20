import numpy as np

# Change values here to test different cases
A = 3
B = 2

print("A =", A, "type:", type(A))
print("B =", B, "type:", type(B))

print("\nBasic operations")
print("A + B =", A + B)
print("A - B =", A - B)
print("A * B =", A * B)
print("A ** B =", A ** B)

print("\nDivision behavior")
print("Default: A / B =", A / B)
print("Integer: A / B =", int(A / B))
print("Round:   A / B =", round(A / B))

print("\nCheck floating-point precision")
print("A - B =", A - B)
