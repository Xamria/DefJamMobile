"""Infer candidate EAGL skeleton hierarchy by matching local TRS to matrices.

Hypothesis: first matrix is root; each subsequent matrix is followed by
its local TRS and bone ordinal. Matrices are row-vector inverse globals:
child_inverse_global @ child_local == parent_inverse_global.
Only return a candidate graph when all matches are unique and acyclic.
"""
import math
import struct


def mul(a, b):
    return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def local_matrix(words):
    f = struct.unpack("<12f", struct.pack("<12I", *words))
    sx, sy, sz = f[:3]
    x, y, z, w = f[4:8]
    if not all(math.isfinite(v) for v in f[:11]) or abs(x*x+y*y+z*z+w*w-1) > 1e-4:
        raise ValueError("invalid candidate TRS")
    # Transposed quaternion rotation, row-vector convention.
    return [
        [sx*(1-2*(y*y+z*z)), sx*2*(x*y+z*w), sx*2*(x*z-y*w), 0],
        [sy*2*(x*y-z*w), sy*(1-2*(x*x+z*z)), sy*2*(y*z+x*w), 0],
        [sz*2*(x*z+y*w), sz*2*(y*z-x*w), sz*(1-2*(x*x+y*y)), 0],
        [f[8], f[9], f[10], 1],
    ]


def infer_hierarchy(data, start, count, tolerance=1e-3):
    if count < 2 or start < 0 or start+(count-1)*112+64 > len(data):
        return {"status": "invalid_bounds"}
    matrices = []
    for k in range(count):
        v = struct.unpack_from("<16f", data, start+k*112)
        if not all(math.isfinite(x) for x in v):
            return {"status": "invalid_matrix"}
        matrices.append([list(v[i:i+4]) for i in range(0,16,4)])
    indices = [0]
    locals_ = [None]
    for k in range(1,count):
        words = struct.unpack_from("<12I", data, start+(k-1)*112+64)
        indices.append(words[11])
        try:
            locals_.append(local_matrix(words))
        except ValueError:
            return {"status": "invalid_trs"}
    if sorted(indices) != list(range(count)):
        return {"status": "invalid_indices"}
    parents = {0: None}
    matches = []
    unresolved = []
    for k in range(1,count):
        expected = mul(matrices[k], locals_[k])
        errors = sorted((math.sqrt(sum((expected[a][b]-matrices[j][a][b])**2
                                      for a in range(4) for b in range(4))), j)
                        for j in range(count) if j != k)
        viable = [(error, j) for error, j in errors if error <= tolerance]
        if len(viable) != 1:
            unresolved.append({"bone_index": indices[k], "matrix_index": k,
                               "best_error": errors[0][0],
                               "candidate_parent_indices": [indices[j] for _, j in viable]})
            continue
        error, j = errors[0]
        parents[indices[k]] = indices[j]
        matches.append({"bone_index": indices[k], "parent_index": indices[j],
                        "matrix_index": k, "error": error})
    if unresolved:
        return {"status": "partial_ambiguous", "matches": matches, "unresolved": unresolved}
    for i in range(count):
        seen = set()
        p = i
        while p is not None:
            if p in seen:
                return {"status": "cycle"}
            seen.add(p)
            p = parents[p]
    return {"status": "candidate_verified_by_matrix_relation",
            "root_matrix_index": 0, "parents_by_bone_index": [parents[i] for i in range(count)],
            "matches": matches, "interpretation": "Candidate hierarchy inferred from matrix relation; not yet validated against skin palette or animation."}

def inverse(a):
    """Invert a finite 4x4 matrix with pivoting."""
    rows = [list(a[i]) + [float(i == j) for j in range(4)] for i in range(4)]
    for i in range(4):
        pivot = max(range(i, 4), key=lambda j: abs(rows[j][i]))
        if abs(rows[pivot][i]) < 1e-12:
            raise ValueError("singular matrix")
        rows[i], rows[pivot] = rows[pivot], rows[i]
        scale = rows[i][i]
        rows[i] = [x / scale for x in rows[i]]
        for j in range(4):
            if j != i:
                scale = rows[j][i]
                rows[j] = [x - scale*y for x,y in zip(rows[j], rows[i])]
    return [row[4:] for row in rows]


def candidate_rest_pose(data, start, count, hierarchy):
    """Return row-vector rest transforms in bone ordinal order, not skin weights."""
    if hierarchy.get("status") != "candidate_verified_by_matrix_relation":
        return {"status": "hierarchy_unavailable"}
    if count < 1 or start < 0 or start+(count-1)*112+64 > len(data):
        return {"status": "invalid_bounds"}
    parents = hierarchy["parents_by_bone_index"]
    if len(parents) != count:
        return {"status": "invalid_hierarchy"}
    matrices = {}
    local = {}
    try:
        for k in range(count):
            idx = 0 if k == 0 else struct.unpack_from("<I", data, start+(k-1)*112+108)[0]
            if idx in matrices or idx >= count:
                return {"status": "invalid_indices"}
            v = struct.unpack_from("<16f", data, start+k*112)
            if not all(math.isfinite(x) for x in v):
                return {"status": "invalid_matrix"}
            matrices[idx] = [list(v[i:i+4]) for i in range(0,16,4)]
            if k:
                local[idx] = local_matrix(struct.unpack_from("<12I", data, start+(k-1)*112+64))
        global_rest = {i: inverse(matrices[i]) for i in range(count)}
        local[0] = global_rest[0]
        errors = []
        for i in range(1,count):
            p = parents[i]
            if p is None or not 0 <= p < count:
                return {"status": "invalid_hierarchy"}
            reconstructed = mul(local[i], global_rest[p])
            errors.append(max(abs(reconstructed[a][b]-global_rest[i][a][b])
                              for a in range(4) for b in range(4)))
    except (ValueError, struct.error):
        return {"status": "invalid_matrix"}
    return {"status": "candidate_rest_pose", "convention": "source row vectors; no axis or unit conversion",
            "max_global_reconstruction_error": max(errors, default=0),
            "bones": [{"index": i, "parent": parents[i], "local": local[i],
                       "global": global_rest[i], "inverse_bind": matrices[i]} for i in range(count)]}
