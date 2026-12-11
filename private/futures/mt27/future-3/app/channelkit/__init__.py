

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

def adjoint(matrix):
    if not matrix or any(len(row) != len(matrix[0]) for row in matrix): raise ValueError("matrix must be nonempty and rectangular")
    return [[matrix[i][j].conjugate() if hasattr(matrix[i][j], "conjugate") else matrix[i][j] for i in range(len(matrix))] for j in range(len(matrix[0]))]

def tensor_product(left, right):
    if not left or not right or any(len(r) != len(left[0]) for r in left) or any(len(r) != len(right[0]) for r in right): raise ValueError("nonempty rectangular matrices required")
    return [[left[i][j]*right[a][b] for j in range(len(left[0])) for b in range(len(right[0]))] for i in range(len(left)) for a in range(len(right))]

def matrix_trace(matrix):
    if not matrix or any(len(r) != len(matrix) for r in matrix): raise ValueError("square matrix required")
    return sum(matrix[i][i] for i in range(len(matrix)))

def matrix_multiply(left, right):
    if not left or not right or any(len(r) != len(left[0]) for r in left) or any(len(r) != len(right[0]) for r in right) or len(left[0]) != len(right): raise ValueError("compatible nonempty rectangular matrices required")
    return [[sum(left[i][k]*right[k][j] for k in range(len(right))) for j in range(len(right[0]))] for i in range(len(left))]

def basis_matrix(rows, columns, row, column):
    m, n = matrix_dimension(rows), matrix_dimension(columns)
    if not 0 <= row < m or not 0 <= column < n: raise ValueError("basis index out of range")
    return [[int(i == row and j == column) for j in range(n)] for i in range(m)]

def apply_kraus(operator, kraus):
    if not kraus: raise ValueError("Kraus family must be nonempty")
    out = None
    for k in kraus:
        term = matrix_multiply(matrix_multiply(k, operator), adjoint(k))
        if out is None: out = [row[:] for row in term]
        else: out = [[out[i][j]+term[i][j] for j in range(len(out[0]))] for i in range(len(out))]
    return out

def kraus_dimensions(kraus):
    if not kraus: raise ValueError("Kraus family must be nonempty")
    shapes = {(len(k), len(k[0]) if k else 0) for k in kraus if k and all(len(r) == len(k[0]) for r in k)}
    if len(shapes) != 1 or len(shapes) != len({(len(k), len(k[0]) if k else 0) for k in kraus}): raise ValueError("Kraus operators must have one common nonempty shape")
    return next(iter(shapes))[1], next(iter(shapes))[0]

def unitary_channel(unitary):
    if not unitary or len(unitary) != len(unitary[0]) or any(len(r) != len(unitary) for r in unitary): raise ValueError("square unitary required")
    product = matrix_multiply(adjoint(unitary), unitary)
    if any(abs(product[i][j]-(i == j)) > 1e-10 for i in range(len(unitary)) for j in range(len(unitary))): raise ValueError("unitary matrix required")
    return [[row[:] for row in unitary]]

def dephasing_channel(size):
    n = matrix_dimension(size)
    return [basis_matrix(n, n, i, i) for i in range(n)]

def depolarizing_channel(size):
    n = matrix_dimension(size)
    return [[[ (1/n)**0.5 if (a == i and b == j) else 0 for b in range(n)] for a in range(n)] for i in range(n) for j in range(n)]

def kraus_completeness(kraus):
    if not kraus: raise ValueError("Kraus family must be nonempty")
    d = len(kraus[0][0])
    result = [[0 for _ in range(d)] for _ in range(d)]
    for k in kraus:
        term = matrix_multiply(adjoint(k), k)
        if len(term) != d: raise ValueError("Kraus input dimensions must agree")
        result = [[result[i][j]+term[i][j] for j in range(d)] for i in range(d)]
    return result

def is_trace_preserving(kraus, tolerance=1e-10):
    total = kraus_completeness(kraus)
    return all(abs(total[i][j]-(i == j)) <= tolerance for i in range(len(total)) for j in range(len(total)))

def require_trace_preserving(kraus, tolerance=1e-10):
    if not is_trace_preserving(kraus, tolerance): raise ValueError("Kraus family is not trace preserving")
    return kraus

def kraus_to_choi(kraus):
    input_dim, output_dim = kraus_dimensions(kraus)
    d = input_dim*output_dim
    j = [[0 for _ in range(d)] for _ in range(d)]
    for k in kraus:
        v = [k[a][i] for a in range(output_dim) for i in range(input_dim)]
        j = [[j[x][y]+v[x]*v[y].conjugate() for y in range(d)] for x in range(d)]
    return j

def choi_to_superoperator(choi, input_dim, output_dim):
    ni, no = matrix_dimension(input_dim), matrix_dimension(output_dim)
    if len(choi) != ni*no or any(len(r) != ni*no for r in choi): raise ValueError("Choi size does not match dimensions")
    return [[choi[a*ni+i][b*ni+j] for i in range(ni) for j in range(ni)] for a in range(no) for b in range(no)]

def superoperator_to_choi(superoperator, input_dim, output_dim):
    ni, no = matrix_dimension(input_dim), matrix_dimension(output_dim)
    if len(superoperator) != no*no or any(len(r) != ni*ni for r in superoperator): raise ValueError("superoperator size does not match dimensions")
    return [[superoperator[a*no+b][i*ni+j] for b in range(no) for j in range(ni)] for a in range(no) for i in range(ni)]

def apply_superoperator(superoperator, operator, output_dim):
    n = len(operator)
    if not operator or any(len(r) != n for r in operator) or len(superoperator) != output_dim*output_dim or any(len(r) != n*n for r in superoperator): raise ValueError("incompatible square operator and superoperator")
    x = [operator[i][j] for i in range(n) for j in range(n)]
    return [[sum(superoperator[a*output_dim+b][k]*x[k] for k in range(n*n)) for b in range(output_dim)] for a in range(output_dim)]

def apply_choi(choi, operator, output_dim):
    return apply_superoperator(choi_to_superoperator(choi, len(operator), output_dim), operator, output_dim)

def bit_flip_channel(probability):
    p = probability
    if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 <= p <= 1: raise ValueError("probability must lie in [0, 1]")
    return [[(1-p)**0.5, 0], [0, (1-p)**0.5]], [[0, p**0.5], [p**0.5, 0]]

def phase_flip_channel(probability):
    p = probability
    if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 <= p <= 1: raise ValueError("probability must lie in [0, 1]")
    return [[[ (1-p)**0.5, 0], [0, (1-p)**0.5]], [[p**0.5, 0], [0, -p**0.5]]]

def depolarizing_probability_channel(probability):
    p = probability
    if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 <= p <= 1: raise ValueError("probability must lie in [0, 1]")
    paulis = ([[1, 0], [0, 1]], [[0, 1], [1, 0]], [[0, -1j], [1j, 0]], [[1, 0], [0, -1]])
    weights = (1-p, p/3, p/3, p/3)
    return [[[weight**0.5*x for x in row] for row in matrix] for weight, matrix in zip(weights, paulis)]

def amplitude_damping_channel(probability):
    p = probability
    if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 <= p <= 1: raise ValueError("probability must lie in [0, 1]")
    return [[[1, 0], [0, (1-p)**0.5]], [[0, p**0.5], [0, 0]]]

def computational_measurement(size):
    n = matrix_dimension(size)
    return {i: [basis_matrix(n, n, i, i)] for i in range(n)}

def compose_kraus(after, before):
    mid_a, _ = kraus_dimensions(after)
    _, mid_b = kraus_dimensions(before)
    if mid_a != mid_b: raise ValueError("intermediate dimensions differ")
    return [matrix_multiply(a, b) for a in after for b in before]

def tensor_kraus(first, second):
    kraus_dimensions(first); kraus_dimensions(second)
    return [tensor_product(a, b) for a in first for b in second]

def adjoint_kraus(kraus):
    kraus_dimensions(kraus)
    return [adjoint(k) for k in kraus]

def is_trace_nonincreasing(kraus, tolerance=1e-10):
    total = kraus_completeness(kraus)
    return all(abs(total[i][j]) <= tolerance for i in range(len(total)) for j in range(len(total)) if i != j) and all(total[i][i].real <= 1+tolerance and abs(total[i][i].imag) <= tolerance for i in range(len(total)))

def is_unital(kraus, tolerance=1e-10):
    if not kraus: raise ValueError("Kraus family must be nonempty")
    d = len(kraus[0])
    total = [[0 for _ in range(d)] for _ in range(d)]
    for k in kraus:
        term = matrix_multiply(k, adjoint(k))
        if len(term) != d: raise ValueError("output dimensions differ")
        total = [[total[i][j]+term[i][j] for j in range(d)] for i in range(d)]
    return all(abs(total[i][j]-(i == j)) <= tolerance for i in range(d) for j in range(d))

def maximally_mixed_state(size):
    n = matrix_dimension(size)
    return [[(1/n if i == j else 0) for j in range(n)] for i in range(n)]

def normalize_state_trace(matrix):
    total = matrix_trace(matrix)
    if abs(total) == 0: raise ValueError("matrix must have nonzero trace")
    return [[x/total for x in row] for row in matrix]

def partial_trace_second(matrix, first_dim, second_dim):
    a, b = matrix_dimension(first_dim), matrix_dimension(second_dim)
    if len(matrix) != a*b or any(len(r) != a*b for r in matrix): raise ValueError("matrix size must match subsystem dimensions")
    return [[sum(matrix[i*b+k][j*b+k] for k in range(b)) for j in range(a)] for i in range(a)]

def frobenius_norm_squared(matrix):
    if not matrix or any(len(r) != len(matrix[0]) for r in matrix): raise ValueError("nonempty rectangular matrix required")
    return sum(abs(x)**2 for row in matrix for x in row)

def identity_superoperator(size):
    n = matrix_dimension(size)
    return [[int(i == j) for j in range(n*n)] for i in range(n*n)]

def action_on_basis(kraus, input_dim):
    n = matrix_dimension(input_dim)
    if kraus_dimensions(kraus)[0] != n: raise ValueError("input dimension differs")
    return [[apply_kraus(basis_matrix(n, n, i, j), kraus) for j in range(n)] for i in range(n)]

def validate_channel(kraus, input_dim=None, output_dim=None, tolerance=1e-10):
    ni, no = kraus_dimensions(kraus)
    if input_dim is not None and ni != input_dim: raise ValueError("input dimension mismatch")
    if output_dim is not None and no != output_dim: raise ValueError("output dimension mismatch")
    require_trace_preserving(kraus, tolerance)
    return ni, no

def validate_probability(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or not 0 <= value <= 1: raise ValueError("probability must be a finite real in [0, 1]")
    return float(value)

def choi_trace(choi):
    return matrix_trace(choi)

def channel_power(kraus, exponent):
    if isinstance(exponent, bool) or not isinstance(exponent, int) or exponent < 0: raise ValueError("exponent must be a non-negative integer")
    d = kraus_dimensions(kraus)[0]
    result = [identity_matrix(d)]
    for _ in range(exponent):
        result = compose_kraus(kraus, result)
    return result


def replacement_channel(state, input_dim):
    n = matrix_dimension(input_dim)
    if (not isinstance(state, (list, tuple)) or not state
            or any(not isinstance(row, (list, tuple)) or len(row) != len(state) for row in state)):
        raise ValueError("state must be a nonempty square matrix")
    size = len(state)
    weights = []
    for row in range(size):
        for column in range(size):
            value = state[row][column]
            if isinstance(value, bool) or not isinstance(value, (int, float, complex)): raise ValueError("state entries must be numbers")
            scalar = complex(value)
            if row == column:
                if abs(scalar.imag) > 1e-12 or scalar.real < 0: raise ValueError("state diagonal entries must be nonnegative real")
                weights.append(scalar.real)
            elif abs(scalar) > 1e-12:
                raise ValueError("state must be diagonal")
    return [[[weights[a]**0.5 if (r == a and c == i) else 0 for c in range(n)] for r in range(size)] for a in range(size) for i in range(n)]
