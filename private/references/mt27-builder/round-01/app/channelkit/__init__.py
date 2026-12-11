

def matrix_dimension(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError("dimension must be a positive integer")
    return value
