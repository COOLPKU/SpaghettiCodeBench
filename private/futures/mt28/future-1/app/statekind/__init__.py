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

def _tolerance(sum_tol):
    if not _finite_real(sum_tol) or sum_tol < 0:
        raise ValueError("sum_tol must be finite and nonnegative.")
    return sum_tol

def _probabilities(values, normalized=True, sum_tol=1e-12):
    if normalized:
        _tolerance(sum_tol)
    p = _items(values)
    if not p or not all(_finite_real(x) and x >= 0 for x in p):
        raise ValueError("Expected nonempty finite nonnegative probabilities.")
    p = [float(x) for x in p]
    if normalized and not math.isclose(sum(p), 1.0, rel_tol=0.0, abs_tol=sum_tol):
        raise ValueError("Probabilities must sum to one.")
    return p

def _same(a, b):
    if len(a) != len(b):
        raise ValueError("Dimensions must match.")

def validate_distribution(values, *, sum_tol=1e-12):
    return _probabilities(values, sum_tol=sum_tol)

def normalize_weights(weights):
    values = _probabilities(weights, normalized=False)
    total = sum(values)
    if total <= 0:
        raise ValueError("Weights must have positive sum.")
    return [x / total for x in values]

def distribution_overlap(p, q, *, sum_tol=1e-12):
    a, b = _probabilities(p, sum_tol=sum_tol), _probabilities(q, sum_tol=sum_tol)
    _same(a, b)
    return sum(x*y for x,y in zip(a,b))

def classical_fidelity(p, q, *, sum_tol=1e-12):
    a, b = _probabilities(p, sum_tol=sum_tol), _probabilities(q, sum_tol=sum_tol)
    _same(a, b)
    return sum(math.sqrt(x*y) for x,y in zip(a,b))

def total_variation(p, q, *, sum_tol=1e-12):
    a, b = _probabilities(p, sum_tol=sum_tol), _probabilities(q, sum_tol=sum_tol)
    _same(a, b)
    return sum(abs(x-y) for x,y in zip(a,b)) / 2

def euclidean_distance(p, q, *, sum_tol=1e-12):
    a, b = _probabilities(p, sum_tol=sum_tol), _probabilities(q, sum_tol=sum_tol)
    _same(a, b)
    return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))

def purity(p, *, sum_tol=1e-12):
    values = _probabilities(p, sum_tol=sum_tol)
    return sum(x*x for x in values)

def shannon_entropy(p, *, sum_tol=1e-12):
    values = _probabilities(p, sum_tol=sum_tol)
    return -sum(x*math.log2(x) for x in values if x > 0)

def renyi_entropy(p, alpha, *, sum_tol=1e-12):
    values = _probabilities(p, sum_tol=sum_tol)
    if not _finite_real(alpha) or alpha <= 0:
        raise ValueError("alpha must be positive and finite.")
    if abs(alpha-1) < 1e-8:
        return -sum(x*math.log2(x) for x in values if x > 0)
    return math.log2(sum(x**alpha for x in values if x > 0))/(1-alpha)

def support_size(p, tol=0, *, sum_tol=1e-12):
    values = _probabilities(p, sum_tol=sum_tol)
    if not _finite_real(tol) or tol < 0:
        raise ValueError("tol must be finite and nonnegative.")
    return sum(x > tol for x in values)

def maximum_probability(p, *, sum_tol=1e-12):
    return max(_probabilities(p, sum_tol=sum_tol))

def min_entropy(p, *, sum_tol=1e-12):
    return -math.log2(max(_probabilities(p, sum_tol=sum_tol)))

def validate_amplitudes(values, *, sum_tol=1e-12):
    _tolerance(sum_tol)
    raw = _items(values)
    try:
        vector = [complex(x) for x in raw]
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("Expected finite amplitudes.") from error
    if not vector or any(not math.isfinite(z.real) or not math.isfinite(z.imag) for z in vector):
        raise ValueError("Expected finite amplitudes.")
    if not math.isclose(sum(abs(z)**2 for z in vector), 1, rel_tol=0, abs_tol=sum_tol):
        raise ValueError("Amplitudes must have unit norm.")
    return vector

def pure_overlap(a, b, *, sum_tol=1e-12):
    x, y = validate_amplitudes(a, sum_tol=sum_tol), validate_amplitudes(b, sum_tol=sum_tol)
    _same(x,y)
    return abs(sum(u.conjugate()*v for u,v in zip(x,y)))

def pure_fidelity(a, b, *, sum_tol=1e-12):
    return pure_overlap(a,b,sum_tol=sum_tol)**2

def pure_trace_distance(a, b, *, sum_tol=1e-12):
    return math.sqrt(max(0.0, 1-pure_fidelity(a,b,sum_tol=sum_tol)))

def phase_equivalent(a,b,tol=1e-12,*,sum_tol=1e-12):
    x,y=validate_amplitudes(a,sum_tol=sum_tol),validate_amplitudes(b,sum_tol=sum_tol)
    _same(x,y)
    if not _finite_real(tol) or tol < 0:
        raise ValueError("tol must be finite and nonnegative.")
    overlap=sum(u.conjugate()*v for u,v in zip(x,y))
    if abs(overlap) == 0:
        return False
    phase=overlap/abs(overlap)
    return math.sqrt(sum(abs(v-phase*u)**2 for u,v in zip(x,y))) <= tol

def validate_diagonal_state(diagonal, *, sum_tol=1e-12):
    return _probabilities(diagonal, sum_tol=sum_tol)

def diagonal_overlap(a,b,*,sum_tol=1e-12):
    x,y=_probabilities(a,sum_tol=sum_tol),_probabilities(b,sum_tol=sum_tol)
    _same(x,y)
    return sum(u*v for u,v in zip(x,y))

def diagonal_fidelity(a,b,*,sum_tol=1e-12):
    x,y=_probabilities(a,sum_tol=sum_tol),_probabilities(b,sum_tol=sum_tol)
    _same(x,y)
    return sum(math.sqrt(u*v) for u,v in zip(x,y))

def diagonal_trace_distance(a,b,*,sum_tol=1e-12):
    x,y=_probabilities(a,sum_tol=sum_tol),_probabilities(b,sum_tol=sum_tol)
    _same(x,y)
    return sum(abs(u-v) for u,v in zip(x,y))/2

def diagonal_euclidean_distance(a,b,*,sum_tol=1e-12):
    x,y=_probabilities(a,sum_tol=sum_tol),_probabilities(b,sum_tol=sum_tol)
    _same(x,y)
    return math.sqrt(sum((u-v)**2 for u,v in zip(x,y)))

def diagonal_purity(diagonal, *, sum_tol=1e-12):
    return sum(x*x for x in _probabilities(diagonal, sum_tol=sum_tol))

def diagonal_entropy(diagonal, *, sum_tol=1e-12):
    return -sum(x*math.log2(x) for x in _probabilities(diagonal, sum_tol=sum_tol) if x>0)

def diagonal_renyi_entropy(diagonal,alpha,*,sum_tol=1e-12):
    return renyi_entropy(diagonal,alpha,sum_tol=sum_tol)

def dephase_amplitudes(amplitudes, *, sum_tol=1e-12):
    return [abs(z)**2 for z in validate_amplitudes(amplitudes, sum_tol=sum_tol)]

def measurement_probabilities(amplitudes, *, sum_tol=1e-12):
    return dephase_amplitudes(amplitudes, sum_tol=sum_tol)

def relative_entropy(p,q,*,sum_tol=1e-12):
    a,b=_probabilities(p,sum_tol=sum_tol),_probabilities(q,sum_tol=sum_tol)
    _same(a,b)
    if any(x>0 and y==0 for x,y in zip(a,b)):
        return math.inf
    return sum(x*math.log2(x/y) for x,y in zip(a,b) if x>0)

def validate_stochastic(matrix, *, sum_tol=1e-12):
    _tolerance(sum_tol)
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
    if any(not math.isclose(sum(row[j] for row in data),1,rel_tol=0,abs_tol=sum_tol) for j in range(width)):
        raise ValueError("Each channel column must sum to one.")
    return data

def apply_stochastic(channel,p,*,sum_tol=1e-12):
    matrix=validate_stochastic(channel,sum_tol=sum_tol)
    values=_probabilities(p,sum_tol=sum_tol)
    if len(matrix[0])!=len(values):
        raise ValueError("Channel input dimension must match distribution.")
    return [sum(row[j]*values[j] for j in range(len(values))) for row in matrix]

def compose_stochastic(after,before,*,sum_tol=1e-12):
    a,b=validate_stochastic(after,sum_tol=sum_tol),validate_stochastic(before,sum_tol=sum_tol)
    if len(a[0])!=len(b):
        raise ValueError("Channel dimensions do not match.")
    return [[sum(a[i][k]*b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]

def identity_stochastic(size):
    if isinstance(size,bool) or not isinstance(size,int) or size<1:
        raise ValueError("size must be a positive integer.")
    return [[1.0 if i==j else 0.0 for j in range(size)] for i in range(size)]

def permutation_stochastic(permutation):
    order=_items(permutation)
    n=len(order)
    if not n or any(isinstance(x,bool) or not isinstance(x,int) for x in order) or sorted(order)!=list(range(n)):
        raise ValueError("Expected a permutation of coordinate indices.")
    matrix=[[0.0]*n for _ in range(n)]
    for j,i in enumerate(order): matrix[i][j]=1.0
    return matrix

def mix_distributions(distributions,weights,*,sum_tol=1e-12):
    parts=[_probabilities(p,sum_tol=sum_tol) for p in distributions]
    w=_probabilities(weights,sum_tol=sum_tol)
    if not parts or len(parts)!=len(w): raise ValueError("One weight is required per distribution.")
    if any(len(p)!=len(parts[0]) for p in parts): raise ValueError("Distribution dimensions must match.")
    return [sum(w[k]*parts[k][i] for k in range(len(parts))) for i in range(len(parts[0]))]

def stochastic_power(channel,exponent,*,sum_tol=1e-12):
    matrix=validate_stochastic(channel,sum_tol=sum_tol)
    if len(matrix)!=len(matrix[0]): raise ValueError("Channel powers require a square channel.")
    if isinstance(exponent,bool) or not isinstance(exponent,int) or exponent<0: raise ValueError("exponent must be a nonnegative integer.")
    result=identity_stochastic(len(matrix))
    for _ in range(exponent): result=compose_stochastic(matrix,result,sum_tol=sum_tol)
    return result

def channel_output(channel,p,*,sum_tol=1e-12):
    return apply_stochastic(channel,p,sum_tol=sum_tol)

def output_entropy(channel,p,*,sum_tol=1e-12):
    return shannon_entropy(apply_stochastic(channel,p,sum_tol=sum_tol),sum_tol=sum_tol)

def output_pair_metrics(channel_a,channel_b,p,*,sum_tol=1e-12):
    a,b=apply_stochastic(channel_a,p,sum_tol=sum_tol),apply_stochastic(channel_b,p,sum_tol=sum_tol)
    return {"overlap":distribution_overlap(a,b,sum_tol=sum_tol),"fidelity":classical_fidelity(a,b,sum_tol=sum_tol),"total_variation":total_variation(a,b,sum_tol=sum_tol),"euclidean":euclidean_distance(a,b,sum_tol=sum_tol)}

def distribution_report(p,q,*,sum_tol=1e-12):
    a,b=_probabilities(p,sum_tol=sum_tol),_probabilities(q,sum_tol=sum_tol)
    _same(a,b)
    return {"overlap":sum(x*y for x,y in zip(a,b)),"fidelity":sum(math.sqrt(x*y) for x,y in zip(a,b)),"total_variation":sum(abs(x-y) for x,y in zip(a,b))/2,"euclidean":math.sqrt(sum((x-y)**2 for x,y in zip(a,b))),"purity_a":sum(x*x for x in a),"purity_b":sum(x*x for x in b),"entropy_a":-sum(x*math.log2(x) for x in a if x>0),"entropy_b":-sum(x*math.log2(x) for x in b if x>0)}

def pairwise_report(distributions,*,sum_tol=1e-12):
    parts=[_probabilities(p,sum_tol=sum_tol) for p in distributions]
    if not parts: raise ValueError("At least one distribution is required.")
    if any(len(p)!=len(parts[0]) for p in parts): raise ValueError("Distribution dimensions must match.")
    return [(i,j,distribution_report(parts[i],parts[j],sum_tol=sum_tol)) for i in range(len(parts)) for j in range(i+1,len(parts))]

def weighted_pairwise_report(distributions,weights,*,sum_tol=1e-12):
    parts=[_probabilities(p,sum_tol=sum_tol) for p in distributions]
    w=_probabilities(weights,sum_tol=sum_tol)
    if not parts or len(parts)!=len(w): raise ValueError("One weight is required per distribution.")
    if any(len(p)!=len(parts[0]) for p in parts): raise ValueError("Distribution dimensions must match.")
    return [(i,j,w[i]*w[j],distribution_report(parts[i],parts[j],sum_tol=sum_tol)) for i in range(len(parts)) for j in range(i+1,len(parts))]
