import math

def _finite_real(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)

def _items(values):
    if isinstance(values, (str, bytes)):
        raise ValueError("Expected a finite sequence.")
    try:
        result = list(values)
    except TypeError as error:
        raise ValueError("Expected a finite sequence.") from error
    return result

def _probabilities(values, normalized=True):
    p = _items(values)
    if not p or not all(_finite_real(x) and x >= 0 for x in p):
        raise ValueError("Expected nonempty finite nonnegative probabilities.")
    p = [float(x) for x in p]
    if normalized and not math.isclose(sum(p), 1.0, rel_tol=0.0, abs_tol=1e-12):
        raise ValueError("Probabilities must sum to one.")
    return p

def _same(a, b):
    if len(a) != len(b):
        raise ValueError("Dimensions must match.")

def validate_distribution(values):
    return _probabilities(values)

def normalize_weights(weights):
    values = _probabilities(weights, normalized=False)
    total = sum(values)
    if total <= 0:
        raise ValueError("Weights must have positive sum.")
    return [x / total for x in values]

def distribution_overlap(p, q):
    a, b = _probabilities(p), _probabilities(q)
    _same(a, b)
    return sum(x*y for x,y in zip(a,b))

def classical_fidelity(p, q):
    a, b = _probabilities(p), _probabilities(q)
    _same(a, b)
    return sum(math.sqrt(x*y) for x,y in zip(a,b))

def total_variation(p, q):
    a, b = _probabilities(p), _probabilities(q)
    _same(a, b)
    return sum(abs(x-y) for x,y in zip(a,b)) / 2

def euclidean_distance(p, q):
    a, b = _probabilities(p), _probabilities(q)
    _same(a, b)
    return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))

def purity(p):
    values = _probabilities(p)
    return sum(x*x for x in values)

def shannon_entropy(p):
    values = _probabilities(p)
    return -sum(x*math.log2(x) for x in values if x > 0)

def renyi_entropy(p, alpha):
    values = _probabilities(p)
    if not _finite_real(alpha) or alpha <= 0:
        raise ValueError("alpha must be positive and finite.")
    if abs(alpha-1) < 1e-8:
        return -sum(x*math.log2(x) for x in values if x > 0)
    return math.log2(sum(x**alpha for x in values if x > 0))/(1-alpha)

def support_size(p, tol=0):
    values = _probabilities(p)
    if not _finite_real(tol) or tol < 0:
        raise ValueError("tol must be finite and nonnegative.")
    return sum(x > tol for x in values)

def maximum_probability(p):
    return max(_probabilities(p))

def min_entropy(p):
    return -math.log2(max(_probabilities(p)))

def validate_amplitudes(values):
    raw = _items(values)
    try:
        vector = [complex(x) for x in raw]
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("Expected finite amplitudes.") from error
    if not vector or any(not math.isfinite(z.real) or not math.isfinite(z.imag) for z in vector):
        raise ValueError("Expected finite amplitudes.")
    if not math.isclose(sum(abs(z)**2 for z in vector), 1, rel_tol=0, abs_tol=1e-12):
        raise ValueError("Amplitudes must have unit norm.")
    return vector

def pure_overlap(a, b):
    x, y = validate_amplitudes(a), validate_amplitudes(b)
    _same(x,y)
    return abs(sum(u.conjugate()*v for u,v in zip(x,y)))

def pure_fidelity(a, b):
    return pure_overlap(a,b)**2

def pure_trace_distance(a, b):
    return math.sqrt(max(0.0, 1-pure_fidelity(a,b)))

def phase_equivalent(a,b,tol=1e-12):
    x,y=validate_amplitudes(a),validate_amplitudes(b)
    _same(x,y)
    if not _finite_real(tol) or tol < 0:
        raise ValueError("tol must be finite and nonnegative.")
    overlap=sum(u.conjugate()*v for u,v in zip(x,y))
    if abs(overlap) == 0:
        return False
    phase=overlap/abs(overlap)
    return math.sqrt(sum(abs(v-phase*u)**2 for u,v in zip(x,y))) <= tol

def validate_diagonal_state(diagonal):
    return _probabilities(diagonal)

def diagonal_overlap(a,b):
    x,y=_probabilities(a),_probabilities(b)
    _same(x,y)
    return sum(u*v for u,v in zip(x,y))

def diagonal_fidelity(a,b):
    x,y=_probabilities(a),_probabilities(b)
    _same(x,y)
    return sum(math.sqrt(u*v) for u,v in zip(x,y))

def diagonal_trace_distance(a,b):
    x,y=_probabilities(a),_probabilities(b)
    _same(x,y)
    return sum(abs(u-v) for u,v in zip(x,y))/2

def diagonal_euclidean_distance(a,b):
    x,y=_probabilities(a),_probabilities(b)
    _same(x,y)
    return math.sqrt(sum((u-v)**2 for u,v in zip(x,y)))

def diagonal_purity(diagonal):
    return sum(x*x for x in _probabilities(diagonal))

def diagonal_entropy(diagonal):
    return -sum(x*math.log2(x) for x in _probabilities(diagonal) if x>0)

def diagonal_renyi_entropy(diagonal,alpha):
    return renyi_entropy(diagonal,alpha)

def dephase_amplitudes(amplitudes):
    return [abs(z)**2 for z in validate_amplitudes(amplitudes)]

def measurement_probabilities(amplitudes):
    return dephase_amplitudes(amplitudes)

def relative_entropy(p,q):
    a,b=_probabilities(p),_probabilities(q)
    _same(a,b)
    if any(x>0 and y==0 for x,y in zip(a,b)):
        return math.inf
    return sum(x*math.log2(x/y) for x,y in zip(a,b) if x>0)

def _orientation(orientation):
    if not isinstance(orientation,str) or orientation not in ("column","row"):
        raise ValueError("orientation must be 'column' or 'row'.")
    return orientation=="row"

def _transpose(matrix):
    return [list(column) for column in zip(*matrix)]

def validate_stochastic(matrix,*,orientation="column"):
    row_major=_orientation(orientation)
    rows=_items(matrix)
    if not rows:
        raise ValueError("Channel must have rows.")
    data=[]
    for row in rows:
        values=_items(row)
        if not values or not all(_finite_real(x) and x>=0 for x in values):
            raise ValueError("Channel entries must be finite and nonnegative.")
        data.append([float(x) for x in values])
    width=len(data[0])
    if any(len(row)!=width for row in data):
        raise ValueError("Channel must be rectangular.")
    sums=[sum(row) for row in data] if row_major else [sum(row[j] for row in data) for j in range(width)]
    if any(not math.isclose(total,1,rel_tol=0,abs_tol=1e-12) for total in sums):
        raise ValueError("Each channel %s must sum to one." % ("row" if row_major else "column"))
    return data

def apply_stochastic(channel,p,*,orientation="column"):
    matrix=validate_stochastic(channel,orientation=orientation)
    if orientation=="row": matrix=_transpose(matrix)
    values=_probabilities(p)
    if len(matrix[0])!=len(values):
        raise ValueError("Channel input dimension must match distribution.")
    return [sum(row[j]*values[j] for j in range(len(values))) for row in matrix]

def compose_stochastic(after,before,*,orientation="column"):
    a,b=validate_stochastic(after,orientation=orientation),validate_stochastic(before,orientation=orientation)
    if orientation=="row": a,b=_transpose(a),_transpose(b)
    if len(a[0])!=len(b):
        raise ValueError("Channel dimensions do not match.")
    product=[[sum(a[i][k]*b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]
    return _transpose(product) if orientation=="row" else product

def identity_stochastic(size,*,orientation="column"):
    _orientation(orientation)
    if isinstance(size,bool) or not isinstance(size,int) or size<1:
        raise ValueError("size must be a positive integer.")
    return [[1.0 if i==j else 0.0 for j in range(size)] for i in range(size)]

def permutation_stochastic(permutation,*,orientation="column"):
    row=_orientation(orientation)
    order=_items(permutation)
    n=len(order)
    if not n or any(isinstance(x,bool) or not isinstance(x,int) for x in order) or sorted(order)!=list(range(n)):
        raise ValueError("Expected a permutation of coordinate indices.")
    matrix=[[0.0]*n for _ in range(n)]
    for j,i in enumerate(order): matrix[i][j]=1.0
    return _transpose(matrix) if row else matrix

def mix_distributions(distributions,weights):
    parts=[_probabilities(p) for p in distributions]
    w=_probabilities(weights)
    if not parts or len(parts)!=len(w): raise ValueError("One weight is required per distribution.")
    if any(len(p)!=len(parts[0]) for p in parts): raise ValueError("Distribution dimensions must match.")
    return [sum(w[k]*parts[k][i] for k in range(len(parts))) for i in range(len(parts[0]))]

def stochastic_power(channel,exponent,*,orientation="column"):
    matrix=validate_stochastic(channel,orientation=orientation)
    if len(matrix)!=len(matrix[0]): raise ValueError("Channel powers require a square channel.")
    if isinstance(exponent,bool) or not isinstance(exponent,int) or exponent<0: raise ValueError("exponent must be a nonnegative integer.")
    result=identity_stochastic(len(matrix))
    for _ in range(exponent): result=compose_stochastic(matrix,result,orientation=orientation)
    return result

def channel_output(channel,p,*,orientation="column"):
    return apply_stochastic(channel,p,orientation=orientation)

def output_entropy(channel,p,*,orientation="column"):
    return shannon_entropy(apply_stochastic(channel,p,orientation=orientation))

def output_pair_metrics(channel_a,channel_b,p,*,orientation="column"):
    a,b=apply_stochastic(channel_a,p,orientation=orientation),apply_stochastic(channel_b,p,orientation=orientation)
    return {"overlap":distribution_overlap(a,b),"fidelity":classical_fidelity(a,b),"total_variation":total_variation(a,b),"euclidean":euclidean_distance(a,b)}

def distribution_report(p,q):
    a,b=_probabilities(p),_probabilities(q)
    _same(a,b)
    return {"overlap":sum(x*y for x,y in zip(a,b)),"fidelity":sum(math.sqrt(x*y) for x,y in zip(a,b)),"total_variation":sum(abs(x-y) for x,y in zip(a,b))/2,"euclidean":math.sqrt(sum((x-y)**2 for x,y in zip(a,b))),"purity_a":sum(x*x for x in a),"purity_b":sum(x*x for x in b),"entropy_a":-sum(x*math.log2(x) for x in a if x>0),"entropy_b":-sum(x*math.log2(x) for x in b if x>0)}

def pairwise_report(distributions):
    parts=[_probabilities(p) for p in distributions]
    if not parts: raise ValueError("At least one distribution is required.")
    if any(len(p)!=len(parts[0]) for p in parts): raise ValueError("Distribution dimensions must match.")
    return [(i,j,distribution_report(parts[i],parts[j])) for i in range(len(parts)) for j in range(i+1,len(parts))]

def weighted_pairwise_report(distributions,weights):
    parts=[_probabilities(p) for p in distributions]
    w=_probabilities(weights)
    if not parts or len(parts)!=len(w): raise ValueError("One weight is required per distribution.")
    if any(len(p)!=len(parts[0]) for p in parts): raise ValueError("Distribution dimensions must match.")
    return [(i,j,w[i]*w[j],distribution_report(parts[i],parts[j])) for i in range(len(parts)) for j in range(i+1,len(parts))]
