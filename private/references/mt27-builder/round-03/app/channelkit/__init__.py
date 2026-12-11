

def matrix_dimension(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError("dimension must be a positive integer")
    return value

def identity_matrix(size):
    n = matrix_dimension(size)
    return [[int(i == j) for j in range(n)] for i in range(n)]

def diagonal_matrix(values):
    values = list(values)
    if not values: raise ValueError("diagonal must be nonempty")
    return [[values[i] if i == j else 0 for j in range(len(values))] for i in range(len(values))]
